"""Kiểm tra cấu hình tại chỗ, không tải dependency."""
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys

from dependencies import DOWNLOADS, ModelFormatError, godot_binary, is_flat_lcm, model_path, nvidia_devices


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


def report(paths, story=None, godot=None, profile=None, model=None):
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
    try:
        result = subprocess.run([sys.executable,"-c",
            "import torch; print(torch.version.cuda or 'CPU'); print(torch.cuda.is_available())"],
            capture_output=True,text=True,timeout=20)
        if result.returncode==0:
            version, available = result.stdout.strip().splitlines()[-2:]
            cuda = {"torch_build":version,"available":available=="True"}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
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
        else:
            folder = item["destination"].split("/")[-1]
            candidates = paths.model_candidates(folder,"gpu")
            weight = next((p/item["filename"] for p in candidates if (p/item["filename"]).is_file()),None)
            pipeline = next((p for p in [*candidates,*paths.model_candidates("lightning4","gpu")]
                             if (p/"model_index.json").is_file()),None)
            models[name] = {"status":"có cấu trúc pipeline" if pipeline else "thiếu pipeline đã ghép",
                            "pipeline":str(pipeline) if pipeline else None,
                            "weights":str(weight) if weight else None,"url":item["url"]}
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
        "nvidia":nvidia, "cuda":cuda, "godot":engine, "packages":packages,
        "python_inventory_command":"python studio.py runtime",
        "models":models, "imported_assets":assets, "storyboards":stories,
        "renderer_auto":"forward_plus" if nvidia else "gl_compatibility",
    },ensure_ascii=False,indent=2))
