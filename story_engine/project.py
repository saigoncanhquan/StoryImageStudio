"""Thao tác project cục bộ và điều phối worker hiện có."""
from copy import deepcopy
from pathlib import Path, PureWindowsPath
import hashlib
import json
import os
import subprocess
import sys
import time
from uuid import uuid4

from PIL import Image, ImageChops, ImageStat

from dependencies import godot_binary, gpu_model
from doctor import godot_probe, hardware_profile
from paths import PathManager, SOURCE_ROOT
from python_runtime import select_runtime
from .director import read
from .scenes import compile_board, fingerprint

DEFAULTS = dict(profile="LITE",engine="auto",ai="auto",renderer="gl_compatibility")
ENGINES = ("auto","sprite","hybrid","godot")
BACKENDS = ("auto","offline","sdxs-cuda","lightning4","sdxs")
PROFILES = ("LITE","FAST","QUALITY")


def choose(settings):
    paths = PathManager()
    profile,engine,ai = (settings[k] for k in ("profile","engine","ai"))
    if profile not in PROFILES or engine not in ENGINES or ai not in BACKENDS:
        raise ValueError("Cấu hình sản xuất không hợp lệ.")
    if engine=="auto":
        engine = "sprite"
        if profile!="LITE":
            try:
                if godot_probe(godot_binary(None,paths)[0],paths):
                    engine = "hybrid"
            except (ValueError,OSError,subprocess.SubprocessError):
                pass
    if ai=="auto":
        ai = "offline"
        options = {"FAST":["sdxs-cuda"],"QUALITY":["lightning4","sdxs-cuda"],"LITE":[]}
        runtime = None
        for candidate in options[profile] if engine!="godot" else []:
            try:
                gpu_model(candidate,paths=paths)
                if runtime is None:
                    _,info = select_runtime(paths,"cuda")
                    runtime = hardware_profile(info["packages"]["torch"]["details"])
                if candidate!="lightning4" or runtime=="NVIDIA_RTX_12GB":
                    ai = candidate
                    break
            except ValueError:
                continue
    if engine=="godot" and ai!="offline":
        raise ValueError("Nền AI dùng với Sprite hoặc Hybrid.")
    if settings["renderer"] not in ("gl_compatibility","forward_plus","auto"):
        raise ValueError("Renderer không hợp lệ.")
    return dict(engine=engine,ai=ai,renderer=settings["renderer"])


def write_json(path,data):
    temp = path.with_name(uuid4().hex+".tmp")
    temp.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    temp.replace(path)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024**2),b""):
            h.update(block)
    return h.hexdigest()


def local(root,name):
    if PureWindowsPath(name).anchor or ":" in str(name):
        raise ValueError(f"Cần đường dẫn tương đối bên trong project cho {name}.")
    path = (root/name).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Cần đường dẫn tương đối bên trong project cho {name}.")
    return path


def asset_fields(obj):
    for key in ("model","image","foreground"):
        if key in obj:
            yield obj,key
    for key in ("sprites","references"):
        for item in obj.get(key,{}):
            yield obj[key],item
    for item in obj.get("variants",{}).values():
        yield from asset_fields(item)


def prepare_assets(root,compiled):
    paths = PathManager()
    assets = {}
    for group in ("cast","environments","props"):
        for obj in compiled[group].values():
            for parent,key in asset_fields(obj):
                ref = parent[key]
                path = local(root,ref)
                if not path.is_file():
                    category = ("characters" if key=="model" else "sprites") if group=="cast" else group
                    path = local((paths.data/"assets"/category).resolve(),ref)
                if not path.is_file():
                    raise ValueError(f"Thiếu tài nguyên {ref}.")
                if path not in assets:
                    assets[path] = [digest(path)]
                    if path.suffix.lower()==".gltf":
                        model = read(path)
                        for resource in model.get("buffers",[])+model.get("images",[]):
                            uri = resource.get("uri","")
                            if uri and not uri.startswith("data:"):
                                assets[path].append(digest(local(path.parent,uri)))
                parent[key] = str(path)
    return {str(p):v for p,v in assets.items()}


def scene_key(job,shot,settings,assets=None):
    people = {k:job["cast"][k] for k in shot["actors"]}
    items = set(shot["ground_props"])
    for name,actor in people.items():
        items.update(actor.get("attachments",{}))
        items.add(shot["placement"][name]["held"])
    props = {k:job["props"][k] for k in items if k}
    env = job["environments"][shot["setting"]]
    # Đường dẫn cục bộ chỉ xuất hiện trong job tạm. Khóa dùng nội dung asset.
    snapshot = deepcopy([people,props,env])
    if assets:
        for obj in [*snapshot[0].values(),*snapshot[1].values(),snapshot[2]]:
            for parent,key in asset_fields(obj):
                parent[key] = assets[parent[key]]
    return fingerprint([1,shot,snapshot,settings])


def review(paths,destination,portrait):
    tw,th,cols = (162,288,6) if portrait else (320,180,5)
    sheet = Image.new("RGB",((tw+4)*cols,(th+4)*((len(paths)+cols-1)//cols)),"#202330")
    thumbnails,near = {},[]
    for i,(sid,path) in enumerate(paths.items()):
        with Image.open(path) as im:
            thumb = im.convert("RGB").resize((tw,th),Image.Resampling.LANCZOS)
        sheet.paste(thumb,((i%cols)*(tw+4)+2,(i//cols)*(th+4)+2))
        small = thumb.resize((48,48))
        for prev,prior in thumbnails.items():
            score = sum(ImageStat.Stat(ImageChops.difference(small,prior)).mean)/3
            if score<3:
                near.append(dict(scenes=[prev,sid],rgb_mae=round(score,4)))
        thumbnails[sid] = small
    sheet.save(destination,quality=94)
    return near


def recover_frame(root,row,portrait):
    """Chỉ nhận PNG hoàn chỉnh của đúng lượt đang dở, bỏ qua mọi layer tạm."""
    if row.get("status") not in ("pending","failed") or "attempt" not in row:
        return
    run = local(root,row["attempt"])
    candidates = list(run.glob(f"*/{row['frame']:03}.png"))
    if len(candidates)!=1:
        return
    path = local(root,candidates[0].relative_to(root))
    try:
        with Image.open(path) as im:
            if im.format!="PNG" or im.size!=((1080,1920) if portrait else (1920,1080)):
                return
            im.verify()
        with Image.open(path) as im:
            lo,hi = im.convert("L").getextrema()
            if lo==hi:
                return
    except (OSError,SyntaxError,ValueError):
        return
    row.update(status="done",file=path.relative_to(root).as_posix(),sha256=digest(path),recovered=True)


class Project:
    def __init__(self,root,data):
        self.root = Path(root).resolve()
        self.data = data
        if data.get("version")!=1:
            raise ValueError("Phiên bản project chưa hỗ trợ.")

    @classmethod
    def create(cls,root,board,**settings):
        compile_board(board)
        obj = cls(root,dict(version=1,storyboard=deepcopy(board),settings=DEFAULTS|settings,outputs={},locked=[]))
        obj.root.mkdir(parents=True)
        obj.save()
        return obj

    @classmethod
    def load(cls,root):
        return cls(root,read(Path(root)/"project.json"))

    def save(self):
        for group in ("characters","locations","props"):
            for item in self.data["storyboard"][group].values():
                for parent,key in asset_fields(item):
                    local(self.root,parent[key])
        write_json(self.root/"project.json",self.data)

    def update(self,board):
        old = self.data["storyboard"]
        outputs = deepcopy(self.data["outputs"])
        for portrait in (False,True):
            def content(source):
                job = compile_board(source,portrait)
                return {s["id"]:scene_key(job,s,{}) for s in job["shots"]}
            before,after = content(old),content(board)
            if any(before.get(sid)!=after.get(sid) for sid in self.data["locked"]):
                raise ValueError("Thay đổi ảnh hưởng cảnh đã duyệt. Hãy mở khóa trước.")
            group = outputs.get("portrait" if portrait else "wide",{})
            for sid in list(group):
                if sid not in after:
                    del group[sid]
                elif before.get(sid)!=after[sid]:
                    group[sid]["status"]="stale"
        self.data.update(storyboard=deepcopy(board),outputs=outputs)
        self.save()

    def approve(self,ids,locked=True):
        approved = set(self.data["locked"])
        valid = {s["id"] for s in self.data["storyboard"]["scenes"]}
        for sid in ids:
            if sid not in valid:
                raise ValueError(f"Không có cảnh {sid}.")
            if locked:
                eligible = False
                for orientation,group in self.data["outputs"].items():
                    row = group.get(sid,{})
                    if row.get("status")!="done":
                        continue
                    path = local(self.root,row["file"])
                    job = compile_board(self.data["storyboard"],orientation=="portrait")
                    assets = prepare_assets(self.root,job)
                    shot = next(s for s in job["shots"] if s["id"]==sid)
                    if (not path.is_file() or digest(path)!=row["sha256"]
                            or scene_key(job,shot,{},assets)!=row["content"]):
                        raise ValueError(f"{sid} không khớp ảnh đã dựng.")
                    eligible = True
                if not eligible:
                    raise ValueError(f"{sid} chưa có ảnh để duyệt.")
            if locked:
                approved.add(sid)
            else:
                approved.discard(sid)
        self.data["locked"] = sorted(approved)
        self.save()

    def render(self,portrait=False,selected=None,regenerate=False,**override):
        started = time.perf_counter()
        job = compile_board(self.data["storyboard"],portrait)
        settings = choose(self.data["settings"]|override)
        assets = prepare_assets(self.root,job)
        orientation = "portrait" if portrait else "wide"
        group = self.data["outputs"].setdefault(orientation,{})
        all_ids = [s["id"] for s in job["shots"]]
        requested = set(all_ids if selected is None else selected)
        if not requested or requested-set(all_ids):
            raise ValueError("Danh sách cảnh trống hoặc chứa ID lạ.")
        todo,keys,ready = [],{},{}
        for shot in job["shots"]:
            sid = shot["id"]
            key = keys[sid] = scene_key(job,shot,settings,assets)
            row = group.get(sid,{})
            if row.get("key")==key:
                recover_frame(self.root,row,portrait)
            path = local(self.root,row.get("file",""))
            valid = row.get("status")=="done" and path.is_file() and digest(path)==row.get("sha256")
            if sid in self.data["locked"] and row.get("status")=="done":
                if not valid or row.get("content")!=scene_key(job,shot,{},assets):
                    raise ValueError(f"Cảnh khóa {sid} đã thay đổi hoặc mất ảnh. Cần kiểm tra.")
                ready[sid] = path
            elif valid and row["key"]==key and not (regenerate and sid in requested):
                ready[sid] = path
            elif sid in requested:
                todo.append(shot)
            elif row and not valid:
                row["status"]="stale"
        if not todo:
            self.save()
            return dict(rendered=[],ready=list(ready),settings=settings)
        run = self.root/"outputs"/uuid4().hex[:12]
        run.mkdir(parents=True)
        job["shots"] = todo
        write_json(run/"input.json",job)
        cmd = [sys.executable,"-B",str(SOURCE_ROOT/"studio.py"),settings["engine"],
               "--story",str(run/"input.json"),"--output",str(run),"--renderer",settings["renderer"],
               "--match-light","--msaa","2"]
        if portrait:
            cmd.append("--portrait")
        if settings["ai"]!="offline" and any("image" not in job["environments"][s["setting"]] for s in todo):
            cmd += ["--ai",settings["ai"],"--ai-cache",str(self.root/"cache")]
        for index,s in enumerate(todo,1):
            group[s["id"]] = dict(status="pending",key=keys[s["id"]],frame=index,
                                  content=scene_key(job,s,{},assets),settings=settings,
                                  attempt=run.relative_to(self.root).as_posix())
        self.save()
        with (run/"worker.log").open("wb") as log:
            result = subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,
                                    env=dict(os.environ,PYTHONIOENCODING="utf-8",PYTHONDONTWRITEBYTECODE="1"))
        results = list(run.glob("*/benchmark.json"))
        if result.returncode or len(results)!=1:
            for s in todo:
                row = group[s["id"]]
                row["status"]="failed"
                recover_frame(self.root,row,portrait)
            self.save()
            raise ValueError(f"Lô dựng lỗi. Xem {run/'worker.log'}")
        report = read(results[0])
        manifest = read(results[0].with_name("output-manifest.json"))
        if [r["scene"] for r in manifest]!=[s["id"] for s in todo]:
            raise ValueError("Sai thứ tự ảnh trả về.")
        for row,shot in zip(manifest,todo):
            sid = row["scene"]
            path = local(results[0].parent,row["image"])
            group[sid].update(status="done",file=path.relative_to(self.root).as_posix(),
                              sha256=digest(path),content=scene_key(job,shot,{},assets))
            ready[sid] = path
        self.save()
        ordered = {sid:ready[sid] for sid in all_ids if sid in ready}
        near = review(ordered,run/"contact.jpg",portrait)
        summary = dict(orientation=orientation,settings=settings,rendered=[s["id"] for s in todo],
                       ready=list(ordered),near=near,report=report,seconds=time.perf_counter()-started,
                       sheet=(run/"contact.jpg").relative_to(self.root).as_posix())
        write_json(run/"summary.json",summary)
        return summary
