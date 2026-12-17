"""Gợi ý chọn interpreter trong tiến trình. Doctor luôn probe thật."""
from copy import deepcopy
from pathlib import Path
import os
import subprocess
import time
from threading import Lock

_cache = {}
_lock = Lock()


def _stat(p):
    try:
        s = p.stat()
        return (str(p),s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_ino)
    except FileNotFoundError:
        return (str(p),None)


def _signature(paths, python, profile, backend, info):
    # Không tái sử dụng môi trường kế thừa các package hệ thống.
    if not info.get("is_venv") or info.get("system_site_packages"):
        return None
    files = [python,Path(info["prefix"])/"pyvenv.cfg",paths.config,
             paths.source/"runtime_probe.py",paths.source/"dependencies.py",
             paths.data/"assets/registries.json",paths.data/"models",paths.data/"models/gpu"]
    for item in info["packages"].values():
        if item.get("module_file"):
            files.append(Path(item["module_file"]))
    for folder in sorted({Path(i["location"]) for i in info["packages"].values() if "location" in i}):
        files.append(folder)
        for dist in sorted(folder.glob("*.dist-info")):
            files.extend([dist/"METADATA",dist/"RECORD"])
    devices = None
    if profile.startswith("cuda"):
        devices = subprocess.check_output(
            ["nvidia-smi","--query-gpu=uuid,driver_version,compute_mode","--format=csv,noheader"],
            timeout=2,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if not devices.strip():
            return None
    overrides = tuple(sorted((k,v) for k,v in os.environ.items() if
                      k.startswith(("STORY","CUDA","NVIDIA","PYTHON","CONDA","TORCH","HF_"))
                      or k in ("PATH","VIRTUAL_ENV")))
    return (profile,backend,str(paths.data),overrides,devices,tuple(map(_stat,files)))


def lookup(paths, python, profile, backend):
    with _lock:
        item = _cache.get(profile)
    if item:
        stamp,signature,info = item
        if time.monotonic()-stamp<45:
            try:
                if signature==_signature(paths,python,profile,backend,info):
                    return deepcopy(info)
            except (OSError,subprocess.SubprocessError):
                pass
        with _lock:
            if _cache.get(profile) is item:
                _cache.pop(profile,None)


def remember(paths, python, profile, backend, info):
    try:
        signature = _signature(paths,python,profile,backend,info)
    except (OSError,subprocess.SubprocessError):
        return
    if signature:
        with _lock:
            _cache[profile] = (time.monotonic(),signature,deepcopy(info))
