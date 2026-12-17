"""Tìm và chọn interpreter đã cài, không sửa môi trường global."""
import concurrent.futures
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from paths import SOURCE_ROOT
from runtime_probe import PACKAGES

PROFILES = {
    "core": ("Pillow",),
    "openvino": ("Pillow","numpy","torch","torchvision","transformers","diffusers","openvino","optimum-intel"),
    "lcm-ir": ("Pillow","numpy","torch","transformers","diffusers","openvino"),
    "diffusers": ("Pillow","numpy","torch","transformers","diffusers"),
    "cuda": ("Pillow","numpy","torch","transformers","diffusers","accelerate","safetensors"),
    "cuda-hardware": ("torch",),
}


def python_executable(env):
    return env/("Scripts/python.exe" if os.name=="nt" else "bin/python")


def python_candidates(paths):
    candidates = [Path(sys.executable),python_executable(paths.source/".venv"),
                  python_executable(paths.data/"python/.venv"),
                  python_executable(paths.data/"python/cuda/.venv")]
    if sys.prefix != sys.base_prefix:
        candidates.append(Path(getattr(sys,"_base_executable",sys.executable)))
    for variable in ("VIRTUAL_ENV","CONDA_PREFIX"):
        if os.environ.get(variable):
            prefix=Path(os.environ[variable])
            candidates.extend([python_executable(prefix),prefix/"python.exe"])
    for folder in os.get_exec_path():
        root=Path(folder)
        if "windowsapps" not in str(root).lower():
            names=("python.exe","python3.exe") if os.name=="nt" else ("python3","python")
            candidates.extend(root/name for name in names)
    launcher=shutil.which("py")
    if launcher:
        try:
            listed=subprocess.check_output([launcher,"-0p"],text=True,timeout=8)
            for line in listed.splitlines():
                match=re.search(r"([A-Za-z]:[\\/].+?\.exe)\s*$",line)
                if match:
                    candidates.append(Path(match.group(1)))
        except (OSError,subprocess.SubprocessError):
            pass
    if os.name=="nt":
        uv_root=Path(os.environ.get("UV_PYTHON_INSTALL_DIR",Path.home()/"AppData/Roaming/uv/python"))
        candidates.extend(uv_root.glob("*/python.exe"))
        candidates.extend((Path.home()/"AppData/Local/Programs/Python").glob("Python*/python.exe"))
        for folder in paths.source.parent.glob("*"):
            for name in ("venv",".venv"):
                env=folder/name
                if (env/"pyvenv.cfg").is_file():
                    candidates.append(python_executable(env))
        for folder in (paths.source.parent/"TempsVenv").glob("*"):
            if (folder/"pyvenv.cfg").is_file():
                candidates.append(python_executable(folder))
    override=os.getenv("STORYIMAGESTUDIO_PYTHON")
    if override:
        candidates.insert(0,Path(shutil.which(override) or override).expanduser())
    return list(dict.fromkeys(Path(os.path.abspath(p)) for p in candidates if p.is_file()))


def check_python(python, smoke_names, pip_check=True):
    cmd=[str(python),"-I","-B",str(SOURCE_ROOT/"runtime_probe.py"),*smoke_names]
    try:
        result=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=90)
        if result.returncode:
            return {"executable":str(python),"error":result.stderr.strip() or f"Mã thoát {result.returncode}"}
        info=json.loads(result.stdout.splitlines()[-1])
        if pip_check:
            has_pip=info["packages"]["pip"]["status"]!="missing"
            uv=shutil.which("uv")
            command=([str(python),"-I","-m","pip","check"] if has_pip else
                     ([uv,"--no-cache","pip","check","--python",str(python)] if uv else None))
            if command:
                checked=subprocess.run(command,capture_output=True,text=True,encoding="utf-8",
                                       errors="replace",timeout=30)
                info["pip_check"]={"method":"pip" if has_pip else "uv",
                                   "exit_code":checked.returncode,
                                   "output":(checked.stdout+checked.stderr).strip()}
            else:
                info["pip_check"]={"method":None,"exit_code":None,"output":"Thiếu pip và uv."}
        return info
    except (OSError,ValueError,IndexError,subprocess.TimeoutExpired) as error:
        return {"executable":str(python),"error":str(error)}


def inventory(paths):
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(lambda exe:check_python(exe,PACKAGES),python_candidates(paths)))


def runtime_issues(info, profile):
    if "error" in info:
        return [info["error"]]
    required=PROFILES[profile]
    packages=info["packages"]
    issues=[f"{name}: {packages[name].get('error','thiếu hoặc chưa qua smoke test')}"
            for name in required if packages[name]["status"]!="ok"]
    if profile in {"cuda", "cuda-hardware"} and not (packages["torch"].get("details") or {}).get("available"):
        issues.append("CUDA PyTorch chưa chạy được.")
    if profile in {"openvino", "lcm-ir", "diffusers"} and not issues:
        check=info.get("pip_check",{})
        if check.get("exit_code")!=0:
            issues.append(check.get("output") or "Chưa xác minh được dependency bằng pip check.")
    return issues


def select_runtime(paths, profile, *, fresh=False, backend=None):
    from story_engine import runtime_cache
    override=os.getenv("STORYIMAGESTUDIO_PYTHON")
    if override:
        candidates=[Path(shutil.which(override) or override).expanduser().absolute()]
    if os.environ.get("STORYIMAGESTUDIO_RUNTIME_SELECTED"):
        candidates=[Path(sys.executable).absolute()]
    elif not override:
        candidates=python_candidates(paths)
    reports=[]
    for candidate in candidates:
        if not fresh:
            cached = runtime_cache.lookup(paths,candidate,profile,backend)
            if cached is not None:
                return candidate,cached
        # Kiểm tra nhanh metadata trước khi import torch và các package native.
        info=check_python(candidate,(),pip_check=False)
        if "error" not in info and all(info["packages"][name]["status"]!="missing" for name in PROFILES[profile]):
            info=check_python(candidate,PROFILES[profile],pip_check=profile in {"openvino", "lcm-ir", "diffusers"})
        issues=runtime_issues(info,profile)
        if issues:
            runtime_cache.invalidate(paths, candidate, profile)
            reports.append(f"{candidate}: {'; '.join(issues)}")
            continue
        if not fresh:
            runtime_cache.remember(paths,candidate,profile,backend,info)
        return candidate, info
    raise ValueError("Không tìm thấy Python phù hợp cho "+profile+".\n"+"\n".join(reports))


def ensure_runtime(paths, profile, entrypoint, args, *, selected=None):
    candidate = selected or select_runtime(paths, profile)[0]
    if candidate != Path(sys.executable).absolute():
        env = dict(os.environ, STORYIMAGESTUDIO_RUNTIME_SELECTED="1")
        print(f"Dùng Python {candidate} cho profile {profile}.",file=sys.stderr,flush=True)
        raise SystemExit(subprocess.call([str(candidate),str(entrypoint),*args],env=env))


def prepare(paths, base=None, cuda=False):
    """Tạo môi trường kế thừa package từ đúng Python gốc."""
    selected=Path(base or getattr(sys,"_base_executable",sys.executable)).resolve()
    info=check_python(selected,("Pillow","torch"),pip_check=False)
    if "error" in info or info["is_venv"]:
        raise ValueError("Cần executable của Python gốc, không trỏ vào một venv.")
    target=paths.ensure("python/cuda" if cuda else "python")/".venv"
    exe=python_executable(target)
    if target.exists():
        current=check_python(exe,(),pip_check=False)
        if ("error" in current or not current["system_site_packages"] or
                Path(current["base_prefix"]).resolve()!=Path(info["prefix"]).resolve()):
            raise ValueError(f"Môi trường hiện có tại {target} dùng Python gốc khác hoặc không kế thừa site-packages.")
    else:
        command=[str(selected),"-I","-m","venv","--system-site-packages"]
        if info["packages"]["pip"]["status"]!="missing":
            command.append("--without-pip")
        subprocess.run([*command,str(target)],check=True)
    return exe
