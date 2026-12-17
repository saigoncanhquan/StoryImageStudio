"""Gợi ý chọn interpreter trong tiến trình và cache bền nhẹ. Doctor luôn probe thật."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import time
from threading import Lock
from uuid import uuid4

from .scenes import fingerprint

_cache = {}
_lock = Lock()
_TTL_SECONDS = 120


def _stat(p):
    try:
        s = p.stat()
        return [str(p), s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_ino]
    except FileNotFoundError:
        return [str(p), None]


def _entry_key(python, profile, backend):
    return f"{Path(python).resolve()}|{profile}|{backend!r}"


def _disk_path(paths):
    return paths.runtime_path("cache") / "runtime-capability-v1.json"


def _read_disk(paths):
    path = _disk_path(paths)
    if not path.parent.is_dir() or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("version") == 1 and isinstance(data.get("entries"), dict):
            return data["entries"]
    except (OSError, ValueError, TypeError, RecursionError):
        pass
    return {}


def _write_disk(paths, entries):
    path = _disk_path(paths)
    if not path.parent.is_dir():
        return
    temp = path.with_name(uuid4().hex + ".tmp")
    try:
        payload = json.dumps(dict(version=1, entries=entries), ensure_ascii=False)
        temp.write_text(payload, encoding="utf-8")
        temp.replace(path)
    except OSError:
        pass
    finally:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass  # Không chặn chạy thật nếu tệp tạm đang bị khóa.


def _signature(paths, python, profile, backend, info):
    # Không tái sử dụng môi trường kế thừa các package hệ thống.
    if not info.get("is_venv") or info.get("system_site_packages"):
        return None
    files = [
        python, Path(info["prefix"]) / "pyvenv.cfg", paths.config,
        paths.source / "DOWNLOADS.json", paths.source / "python_runtime.py",
        paths.source / "runtime_probe.py", paths.source / "dependencies.py", Path(__file__),
        paths.data / "assets/registries.json", paths.data / "models", paths.data / "models/gpu",
    ]
    for item in info["packages"].values():
        if item.get("module_file"):
            files.append(Path(item["module_file"]))
    for folder in sorted({Path(i["location"]) for i in info["packages"].values() if "location" in i}):
        files.append(folder)
        for dist in sorted(folder.glob("*.dist-info")):
            files.extend([dist / "METADATA", dist / "RECORD"])
    devices = None
    if profile.startswith("cuda"):
        raw = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=uuid,driver_version,compute_mode", "--format=csv,noheader"],
            timeout=2, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        devices = raw.decode("utf-8", "replace").strip()
        if not devices:
            return None
    overrides = sorted(
        [k, v] for k, v in os.environ.items()
        if k.startswith(("STORY", "CUDA", "NVIDIA", "PYTHON", "CONDA", "TORCH", "HF_"))
        or k in ("PATH", "VIRTUAL_ENV")
    )
    return fingerprint([profile, backend, str(paths.data), overrides, devices, [_stat(p) for p in files]])


def invalidate(paths, python, profile):
    """Một probe thất bại phủ định cả các backend dùng chung interpreter."""
    prefix = f"{Path(python).resolve()}|{profile}|"
    with _lock:
        for key in list(_cache):
            if key.startswith(prefix):
                _cache.pop(key)
    entries = _read_disk(paths)
    kept = {k:v for k,v in entries.items() if not k.startswith(prefix)}
    if len(kept) != len(entries):
        _write_disk(paths, kept)


def lookup(paths, python, profile, backend):
    key = _entry_key(python, profile, backend)
    now = time.time()
    with _lock:
        item = _cache.get(key)
    if item is None:
        disk = _read_disk(paths).get(key)
        if isinstance(disk, dict) and {"stamp", "signature", "info"} <= disk.keys():
            stamp, signature, info = disk["stamp"], disk["signature"], disk["info"]
            if (type(stamp) in (int, float) and 0 < stamp <= now
                    and isinstance(signature, str) and isinstance(info, dict)
                    and disk.get("checksum") == fingerprint([key, stamp, signature, info])):
                item = (stamp, signature, info)
    if item:
        stamp, signature, info = item
        if 0 <= now - stamp < _TTL_SECONDS:
            try:
                if signature == _signature(paths, python, profile, backend, info):
                    with _lock:
                        _cache[key] = (stamp, signature, deepcopy(info))
                    return deepcopy(info)
            except (OSError, subprocess.SubprocessError, AttributeError, ValueError, KeyError, TypeError):
                pass
        with _lock:
            if _cache.get(key) is item:
                _cache.pop(key, None)
        entries = _read_disk(paths)
        if key in entries:
            entries.pop(key, None)
            _write_disk(paths, entries)


def remember(paths, python, profile, backend, info):
    try:
        signature = _signature(paths, python, profile, backend, info)
    except (OSError, subprocess.SubprocessError):
        return
    if signature:
        key = _entry_key(python, profile, backend)
        now = time.time()
        with _lock:
            _cache[key] = (now, signature, deepcopy(info))
        entries = _read_disk(paths)
        entries[key] = dict(stamp=now, signature=signature, info=deepcopy(info),
                            checksum=fingerprint([key, now, signature, info]))
        _write_disk(paths, entries)
