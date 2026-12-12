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
from python_runtime import check_python, select_runtime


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


def report(paths, story=None, godot=None, profile=None, model=None, weights=None):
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
    cuda = None
    cuda_runtime = {"status":"chưa qua smoke test"}
    for profile_name in ("cuda", "cuda-hardware"):
        try:
            interpreter, info = select_runtime(paths, profile_name)
        except ValueError:
            continue
        cuda = dict(info["packages"]["torch"]["details"], python=str(interpreter))
        if profile_name == "cuda":
            cuda_runtime = dict(status="đã qua smoke test", python=str(interpreter),
                                packages={name:info["packages"][name]["version"]
                                          for name in ("torch","diffusers","transformers","accelerate","safetensors")})
        break
    intel = []
    if not cuda:
        from python_runtime import python_candidates
        for executable in python_candidates(paths):
            info = check_python(executable, ("openvino",), pip_check=False)
            intel = (info.get("packages", {}).get("openvino", {}).get("details") or {}).get("intel_gpu", [])
            if intel:
                break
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
        if not cuda and not intel:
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
    from studio import load_story
    stories = {}
    for file in [story] if story else sorted((paths.source/"examples").glob("*.json")):
        if file.name.endswith("manifest.json"):
            continue
        try:
            data = load_story(file,paths)
            stories[str(file)] = {"status":"hợp lệ","scenes":len(data["shots"])}
        except (OSError,ValueError,KeyError,TypeError,ImportError) as error:
            stories[str(file)] = {"status":"lỗi","detail":str(error)}
    disk = paths.data if paths.data.is_dir() else paths.data.parent
    try:
        free_disk = shutil.disk_usage(disk).free
    except OSError:
        free_disk = None
    print(json.dumps({
        "source":str(paths.source), "runtime":str(paths.data), "config_from":paths.origin,
        "runtime_error":directory_error, "directories":{name:(paths.data/name).is_dir() for name in paths.RUNTIME_DIRS},
        "disk_path":str(disk), "free_disk_bytes":free_disk,
        "platform":platform.platform(), "python":sys.version.split()[0], "hardware":hardware,
        "nvidia":nvidia, "cuda":cuda, "cuda_runtime":cuda_runtime, "openvino_intel_gpu":intel,
        "hardware_profile":hardware_profile(cuda, intel), "godot":engine, "packages":packages,
        "python_inventory_command":"python studio.py runtime",
        "models":models, "imported_assets":assets, "storyboards":stories,
        "renderer_auto_candidates":["forward_plus", "gl_compatibility"] if nvidia else ["gl_compatibility"],
    },ensure_ascii=False,indent=2))
