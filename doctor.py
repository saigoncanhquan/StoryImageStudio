"""Kiểm tra cấu hình tại chỗ, không tải dependency."""
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from dependencies import DOWNLOADS, GPU_MODELS, ModelFormatError, godot_binary, gpu_model, is_flat_lcm, model_path, nvidia_devices
from python_runtime import select_runtime


def windows_hardware():
    import winreg

    def value(key,name):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,key) as entry:
                return winreg.QueryValueEx(entry,name)[0]
        except OSError:
            return None

    bios = r"HARDWARE\DESCRIPTION\System\BIOS"
    display = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,display) as key:
            adapters = [value(display+"\\"+winreg.EnumKey(key,i),"DriverDesc")
                        for i in range(winreg.QueryInfoKey(key)[0])]
    except OSError:
        adapters = []
    return {"machine":value(bios,"SystemProductName"),
            "cpu":value(r"HARDWARE\DESCRIPTION\System\CentralProcessor\0","ProcessorNameString"),
            "graphics":[name for name in adapters if name]}


def hardware_profile(cuda, intel_gpu=()):
    devices = cuda.get("devices", []) if cuda else []
    if any(device["fp16"] and device["capability"][0] >= 7 and device["vram_bytes"] >= 11.5*1024**3
           for device in devices):
        return "NVIDIA_RTX_12GB"
    if devices:
        return "NVIDIA_CUDA"
    return "INTEL_IGPU" if intel_gpu else "CPU_ONLY"


def godot_probe(executable, paths):
    from PIL import Image
    from studio import load_story
    scene = load_story(paths.source/"examples/beacon.json", paths)
    with TemporaryDirectory(prefix="storyimage-godot-") as directory:
        out = Path(directory)
        job = out/"job.json"
        job.write_text(json.dumps(dict(size_px=[192,108], output=directory,cast=scene["cast"],
                                       frames=scene["shots"][:1]),ensure_ascii=False),encoding="utf-8")
        result = subprocess.run([str(executable),"--path",str(paths.source/"godot"),"--rendering-method",
                                 "gl_compatibility","--",str(job)], env=paths.godot_environment(out),
                                capture_output=True,timeout=20)
        if result.returncode:
            return None
        data = json.loads((out/"worker.json").read_text(encoding="utf-8"))
        with Image.open(out/"001.png") as sample:
            low, high = sample.convert("L").getextrema()
            if sample.size != (192,108) or low == high:
                return None
        adapter = data.get("adapter", "")
        return adapter if data.get("renderer")=="gl_compatibility" else None


def intel_godot_probe(executable, paths):
    adapter = godot_probe(executable, paths) or ""
    if "intel" in adapter.lower() and ("graphics" in adapter.lower() or "iris" in adapter.lower()):
        return adapter
    return None


def document_type(data):
    if isinstance(data,list):
        if data and all(isinstance(r,dict) and "url" in r and "file" in r for r in data):
            return "download_manifest"
    elif isinstance(data,dict):
        if "models" in data or "gpu_snapshots" in data:
            return "download_manifest"
        if "assets" in data:
            if any("profile" in r for r in data["assets"]):
                return "registry"
            return "asset_manifest"
        if "scenes" in data or "shots" in data:
            return "storyboard"
    raise ValueError("Chưa nhận diện được loại tài liệu.")


def inspect_document(file,paths,full):
    from story_engine.director import read
    from story_engine.scenes import compile_board
    from story_engine.registry import Registry
    from studio import load_story
    data = read(file)
    kind = document_type(data)
    row = dict(type=kind,status="đã nhận diện")
    if kind=="storyboard":
        job = compile_board(data) if "scenes" in data else load_story(file,paths)
        row.update(status="hợp lệ",scenes=len(job["shots"]))
    elif kind=="registry":
        row["entries"] = len(data["assets"])
        if full:
            Registry(file)
            row["status"] = "đã đọc hồ sơ và tệp"
    return row


def probe_runtime(profile, timeout):
    from story_engine.jobs import attach_tree, stop_worker
    with subprocess.Popen([sys.executable,"-B",__file__,profile],stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,start_new_session=os.name!="nt",
                          env=dict(os.environ,PYTHONIOENCODING="utf-8")) as process:
        tree = attach_tree(process)
        try:
            output,errors = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            return dict(available=None,status="timeout")
        finally:
            stop_worker(process,tree)
    if process.returncode:
        return dict(available=False,status=errors.decode("utf-8","replace")[-600:])
    return json.loads(output)


def report(paths, story=None, godot=None, profile=None, model=None, weights=None,
           *, full=False, timeout=90, register=None, compact=False):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if register is not None:
        register = Path(register)
    try:
        paths.initialize()
    except ValueError as error:
        directory_error = str(error)
    else:
        directory_error = None

    hardware = windows_hardware() if os.name=="nt" else {"cpu":platform.processor()}
    hardware["logical_cpus"] = os.cpu_count()
    try:
        import psutil
        hardware["ram_bytes"] = psutil.virtual_memory().total
    except ImportError:
        hardware["ram_bytes"] = None
    nvidia = nvidia_devices()
    probes = {}
    if full:
        for runtime in ("openvino","lcm-ir","cuda"):
            if runtime!="cuda" or nvidia:
                probes[runtime] = probe_runtime(runtime,timeout)
    cuda_runtime = probes.get("cuda",dict(available=None,status="chưa dò"))
    cuda = cuda_runtime.get("cuda")
    intel = probes.get("openvino",{}).get("intel",[])
    if not intel:
        intel = [v for v in hardware.get("graphics",[]) if "intel" in v.lower()]
    packages = {}
    for name in ("Pillow","numpy","scipy","psutil","torch","torchvision","transformers",
                 "diffusers","openvino","optimum-intel","huggingface-hub"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = "thiếu"
    try:
        exe, version = godot_binary(godot,paths)
        engine = {"status":"có","path":str(exe),"version":version}
        if full and not cuda and not intel:
            try:
                adapter = intel_godot_probe(exe, paths)
                if adapter:
                    intel.append(adapter)
                    engine["intel_adapter_smoke"] = adapter
            except (ImportError, OSError, ValueError, subprocess.SubprocessError):
                pass
    except ValueError as error:
        engine = {"status":"thiếu hoặc không tương thích","detail":str(error)}
    models = {}
    for item in DOWNLOADS["models"]:
        name = item["id"]
        if item["backend"] == "cpu":
            try:
                location = model_path(name,model if name==profile else None,paths,check_runtime=False)
                status = "có IR phẳng cho OpenVINO Runtime" if name == "lcm" and is_flat_lcm(location) else "có cấu trúc snapshot"
                models[name] = {"status":status,"path":str(location)}
            except ModelFormatError as error:
                models[name] = {"status":"có bộ IR FastSD, cần backend tương thích","detail":str(error)}
            except ValueError as error:
                models[name] = {"status":"thiếu snapshot tương thích","detail":str(error)}
    for name in GPU_MODELS:
        try:
            snapshot = gpu_model(name, model if name == profile else None, weights if name == profile else None, paths)
            models[name] = dict(status="có đủ tệp", pipeline=str(snapshot.path), variant=snapshot.variant,
                                weights=str(snapshot.weights) if snapshot.weights else None)
        except ValueError as error:
            models[name] = dict(status="thiếu snapshot tương thích", detail=str(error))
    assets = {}
    for category in ("characters","environments","props","sprites"):
        locations = [root/"assets"/category for root in (paths.data,paths.source)]
        paths_with_files = [str(p) for p in locations if p.is_dir() and any(f.is_file() for f in p.rglob("*"))]
        assets[category] = {"status":"có tệp" if paths_with_files else "chưa có asset nhập", "locations":paths_with_files}
    from story_engine.director import read
    from story_engine.project import write_json
    from story_engine.registry import Registry
    index = paths.data/"assets"/"registries.json"
    registered = read(index) if index.is_file() else []
    if register:
        Registry(register)
        registered = sorted(set(registered+[str(register.resolve())]))
        write_json(index,registered)
    files = [story] if story else [*sorted((paths.source/"examples").rglob("*.json")),paths.source/"DOWNLOADS.json"]
    documents,stories = {},{}
    for file in files+[Path(p) for p in registered]:
        try:
            row = inspect_document(file,paths,full)
            if row["type"]=="storyboard":
                stories[str(file)] = row
            if row["type"]=="registry":
                for asset in read(file)["assets"]:
                    category = {"prop":"props","environment":"environments"}.get(asset["type"],"characters")
                    group = assets[category]
                    if str(file.parent) not in group["locations"]:
                        group["locations"].append(str(file.parent))
                    group["status"] = "đã đăng ký"
        except (OSError,ValueError,KeyError,TypeError,ImportError) as error:
            row = dict(status="lỗi",detail=str(error))
        documents[str(file)] = row
    for name,item in models.items():
        runtime = "cuda" if name in GPU_MODELS else "lcm-ir" if name=="lcm" and "IR phẳng" in item["status"] else "openvino"
        receipt = paths.runtime_path("cache/inference")/(name+".json")
        proof = read(receipt) if receipt.is_file() else None
        item.update(files_present="path" in item or "pipeline" in item,
                    runtime=runtime,runtime_available=probes.get(runtime,{}).get("available"),
                    last_inference=proof)
    disk = paths.data if paths.data.is_dir() else paths.data.parent
    try:
        free_disk = shutil.disk_usage(disk).free
    except OSError:
        free_disk = None
    print(json.dumps({
        "mode":"full" if full else "quick","max_actors":3,"documents":documents,
        "runtime_probes":probes,"registered_libraries":registered,
        "source":str(paths.source), "runtime":str(paths.data), "config_from":paths.origin,
        "runtime_error":directory_error, "directories":{name:(paths.data/name).is_dir() for name in paths.RUNTIME_DIRS},
        "disk_path":str(disk), "free_disk_bytes":free_disk,
        "platform":platform.platform(), "python":sys.version.split()[0], "hardware":hardware,
        "nvidia":nvidia, "cuda":cuda, "cuda_runtime":cuda_runtime, "openvino_intel_gpu":intel,
        "hardware_profile":hardware_profile(cuda, intel), "godot":engine, "packages":packages,
        "python_inventory_command":"python studio.py runtime",
        "models":models, "imported_assets":assets, "storyboards":stories,
        "renderer_auto_candidates":["forward_plus", "gl_compatibility"] if nvidia else ["gl_compatibility"],
    },ensure_ascii=False,indent=None if compact else 2))

if __name__=="__main__":
    from paths import PathManager
    name = sys.argv[1]
    try:
        python,info = select_runtime(PathManager(),name,fresh=True)
        packages = info["packages"]
        result = dict(available=True,python=str(python),status="đã qua smoke test")
        if name=="cuda":
            result["cuda"] = packages["torch"]["details"]
        else:
            result["intel"] = (packages["openvino"].get("details") or {}).get("intel_gpu",[])
    except ValueError as error:
        result = dict(available=False,status=str(error))
    print(json.dumps(result))
