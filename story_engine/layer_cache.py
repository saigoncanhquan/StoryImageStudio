"""Cache cục bộ cho một chuỗi lớp Godot production theo đúng thứ tự dựng."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from uuid import uuid4
import hashlib
import json
import math
import os
import sys
import time
import zipfile
import zlib

from PIL import Image

from paths import SOURCE_ROOT
from .model_cache import metadata, hash_file
from .scenes import fingerprint


def device_key():
    # Windows có thể đổi adapter hoặc driver mà đường dẫn Godot vẫn giữ nguyên.
    if sys.platform != "win32":
        return None
    import winreg
    values = []
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}") as root:
        for i in range(winreg.QueryInfoKey(root)[0]):
            name = winreg.EnumKey(root,i)
            if name.isdigit():
                with winreg.OpenKey(root,name) as sub:
                    values.append([winreg.QueryValueEx(sub,k)[0] for k in
                                   ("DriverDesc","DriverVersion","MatchingDeviceId")])
    return values or None


def renderer_signature():
    """L0 chạy trước worker, nên cũng phải nhận diện thay đổi Godot."""
    from dependencies import godot_candidates
    try:
        binary = Path(godot_candidates()[0]).resolve(strict=True)
        sibling = binary.with_name(binary.name.replace("_console.exe", ".exe"))
        device = device_key()
        if sys.platform == "win32" and not device:
            return None
        source = SOURCE_ROOT / "godot"
        return fingerprint([metadata(binary), metadata(sibling), device,
                            [hash_file(source / name, None) for name in
                             ("batch.gd", "batch.tscn", "project.godot")],
                            {k:v for k,v in os.environ.items() if
                             k.startswith(("GODOT", "VK_", "NVIDIA", "__GL", "CUDA_"))}])
    except (OSError, IndexError, ValueError):
        return None


def dependency_key(job, method, binary, msaa, root):
    """Không bỏ qua bất kỳ trường mới nào. Chỉ loại delta của bước ghép 2D."""
    from .project import asset_fields, ENGINE_VERSION, COMPOSER_VERSION
    device = device_key()
    if not device or method not in ("gl_compatibility","forward_plus"):
        return None
    shots = deepcopy(job["frames"])
    for shot in shots:
        visual = shot.get("visual",{})
        for role,change in list(visual.get("actors",{}).items()):
            for k in ("dx","dy","order","scale"):
                change.pop(k,None)
            if not change:
                del visual["actors"][role]
        if not visual.get("actors"):
            visual.pop("actors",None)
        if not visual:
            shot.pop("visual",None)
    cast = {role:job["cast"][role] for s in shots for role in s["actors"]}
    if not all(Path(p.get("model","")).suffix.lower()==".glb" for p in cast.values()):
        return None
    env = {s["setting"]:job["environments"][s["setting"]] for s in shots}
    files = {Path(parent[k]) for p in [*cast.values(),*env.values(),*job["props"].values()]
             for parent,k in asset_fields(p)}
    if any(p.suffix.lower()==".gltf" or not p.is_absolute() for p in files):
        return None
    renderer = SOURCE_ROOT/"godot"
    files.update(renderer/f for f in ("batch.gd","batch.tscn","project.godot"))
    assets = {str(p):hash_file(p,None) for p in files}
    exe = {binary,binary.with_name(binary.name.replace("_console.exe",".exe"))}
    switches = {k:v for k,v in os.environ.items() if k.startswith(("GODOT","VK_","NVIDIA","__GL","CUDA_"))}
    return fingerprint([1,str(root.resolve()), ENGINE_VERSION, COMPOSER_VERSION, method,
                        [metadata(p) for p in sorted(exe)], device, switches, msaa,
                        job["size_px"],job["match_light"],shots,cast,env,job["props"],assets])


def decode(data, anchors, size):
    with Image.open(BytesIO(data)) as image:
        if image.format!="PNG" or image.mode!="RGBA" or image.size!=tuple(size):
            raise ValueError("Lớp sai định dạng hoặc độ phân giải.")
        low,high = image.getchannel("A").getextrema()
        if low!=0 or high==0:
            raise ValueError("Alpha không hợp lệ.")
        layer = image.copy()
    if not isinstance(anchors,dict) or not all(
            isinstance(point,list) and len(point)==2 and
            all(type(v) in (int,float) and math.isfinite(v) for v in point)
            for point in anchors.values()):
        raise ValueError("Neo không hợp lệ.")
    layer.info["anchors"] = anchors
    return layer


def restore(path, key, count, size):
    # Windows có thể từ chối mở rất ngắn khi writer vừa đổi tên.
    for attempt in range(4):
        try:
            archive = zipfile.ZipFile(path)
            break
        except PermissionError:
            if sys.platform != "win32" or attempt == 3:
                raise
            time.sleep(.005 * (attempt + 1))
    with archive as z:
        manifest = z.getinfo("layers.json")
        if (manifest.file_size > 1024**2 or manifest.compress_type != zipfile.ZIP_STORED
                or len(z.infolist()) != count + 1):
            raise ValueError("Manifest lớp bất thường.")
        info = json.loads(z.read(manifest))
        if (not isinstance(info,dict) or info.get("key")!=key or
                not isinstance(info.get("entries"),list) or len(info["entries"])!=count
                or info["checksum"]!=fingerprint(
                    [key,info["entries"],info["version"],info["adapter"]])):
            raise ValueError("Sai manifest lớp.")
        layers = {}
        for i,entry in enumerate(info["entries"],1):
            item = z.getinfo(f"{i:03}.png")
            if item.file_size>size[0]*size[1]*6 or item.compress_type!=zipfile.ZIP_STORED:
                raise ValueError("Lớp bất thường.")
            data = z.read(item)
            if hashlib.sha256(data).hexdigest()!=entry["sha"]:
                raise ValueError("Sai SHA lớp.")
            layers[i] = decode(data,entry["anchors"],size)
        return layers,info["version"],info["adapter"]


def publish(path, key, folder, count, size, version, adapter):
    """Chỉ công bố một tệp hoàn chỉnh. Lỗi ghi không làm mất bản hợp lệ."""
    path.parent.mkdir(parents=True,exist_ok=True)
    temp = path.with_suffix("."+uuid4().hex+".tmp")
    entries = []
    try:
        with temp.open("xb") as stream:
            with zipfile.ZipFile(stream,"w") as z:
                for i in range(1,count+1):
                    name = f"{i:03}.png"
                    data = (folder/name).read_bytes()
                    sidecar = folder/f"{i:03}.anchors.json"
                    anchors = json.loads(sidecar.read_bytes()) if sidecar.exists() else {}
                    decode(data,anchors,size)
                    entries.append(dict(sha=hashlib.sha256(data).hexdigest(),anchors=anchors))
                    z.writestr(name,data)
                info = dict(key=key,entries=entries,version=version,adapter=adapter,
                            checksum=fingerprint([key,entries,version,adapter]))
                z.writestr("layers.json",json.dumps(info))
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


CACHE_ERRORS = (OSError,ValueError,TypeError,KeyError,IndexError,RuntimeError,zipfile.BadZipFile,
                SyntaxError,OverflowError,EOFError,Image.DecompressionBombError,zlib.error)


class LayerBatch:
    """Tái sử dụng cả chuỗi để giữ thứ tự khởi tạo GLB."""

    def __init__(self, args, paths, job):
        self.layers = {}
        self.key = None
        self.count = sum(len(s["actors"]) for s in job["frames"])
        self.status = "disabled"
        if (not args.layer_cache or args.engine!="hybrid" or args.atlas or args.no_cache
                or self.count>12 or args.renderer=="auto"):
            return
        from dependencies import godot_candidates
        try:
            self.binary = Path(godot_candidates(args.godot,paths)[0]).resolve(strict=True)
            self.inputs = (job,args.renderer,self.binary,args.msaa,args.layer_cache)
            self.key = dependency_key(*self.inputs)
            if not self.key:
                self.status = "unsupported"
                return
            self.path = args.layer_cache/(self.key+".zip")
            if args.force_layers:
                self.status = "forced"
                return
            self.layers,self.version,self.adapter = restore(self.path,self.key,self.count,job["size_px"])
            self.status = "hit"
        except FileNotFoundError:
            self.status = "miss"
        except CACHE_ERRORS as exc:
            self.status = "invalid:"+type(exc).__name__

    def save(self, folder, binary, version, metrics):
        if not self.key or self.binary!=binary or metrics["renderer"]!=self.inputs[1]:
            return
        try:
            if dependency_key(*self.inputs)!=self.key:
                self.status = "dependencies_changed"
                return
            publish(self.path,self.key,folder,self.count,self.inputs[0]["size_px"],version,metrics.get("adapter"))
        except CACHE_ERRORS as exc:
            self.status += ":write_failed:"+type(exc).__name__
