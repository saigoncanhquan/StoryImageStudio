"""Phát hiện công cụ và snapshot trong workspace."""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from paths import PathManager, SOURCE_ROOT

DOWNLOADS = json.loads((SOURCE_ROOT/"DOWNLOADS.json").read_text(encoding="utf-8"))
MODELS = {entry["id"]: entry["repo"] for entry in DOWNLOADS["models"] if entry["backend"]=="cpu"}
CPU_MODEL_ALIASES = {"sdxs": "sdxs", "lcm": "sd15-lcm-int8"}


class ModelFormatError(ValueError):
    """Đã tìm thấy model nhưng backend hiện tại không đọc được định dạng."""


def is_flat_lcm(path):
    return all((path/f"{part}.{ext}").is_file()
               for part in ("unet","text_encoder","vae_decoder") for ext in ("xml","bin"))


def godot_binary(custom=None, paths=None):
    paths = paths or PathManager()
    explicit = custom or os.getenv("GODOT_BIN")
    candidates = [shutil.which(explicit) or explicit] if explicit else [
        *(path for folder in paths.godot_folders() for pattern in ("*console.exe","Godot*.exe")
          for path in sorted(folder.glob(pattern),reverse=True)),
        shutil.which("godot"), shutil.which("godot4"),
    ]
    for candidate in filter(None, candidates):
        try:
            path = Path(candidate).resolve(strict=True)
            version = subprocess.check_output([str(path), "--version"], text=True, timeout=10).strip()
            if re.match(r"^4\.", version):
                return path, version
        except (OSError, subprocess.SubprocessError):
            continue
    item = DOWNLOADS["godot"]
    raise ValueError(f"Cần Godot 4.x standard. Tải {item['url']}, giải nén vào {paths.data/item['destination']}.")


def model_path(profile, custom=None, paths=None, check_runtime=True):
    paths = paths or PathManager()
    repo = MODELS[profile]
    folder = repo.split("/")[1]
    override = custom or os.getenv(f"STORY_{profile.upper()}_MODEL")
    candidates = ([Path(override).expanduser().resolve()] if override else
                  paths.model_candidates(folder,"cpu") +
                  paths.model_candidates(CPU_MODEL_ALIASES[profile],"cpu"))
    required = ["model_index.json", "scheduler/scheduler_config.json"]
    required += [f"{part}/openvino_model.{ext}"
                 for part in ("unet", "text_encoder", "vae_decoder") for ext in ("xml", "bin")]
    def missing_files(folder):
        missing = [name for name in required if not (folder/name).is_file()]
        if not (folder/"tokenizer").is_dir():
            missing.append("tokenizer/")
        return missing

    path = next((p for p in candidates if not missing_files(p)
                 or (profile == "lcm" and is_flat_lcm(p))), None)
    if path is None:
        path = next((p for p in candidates if p.is_dir()), candidates[0])
    missing = missing_files(path)
    if missing:
        if profile == "lcm":
            if is_flat_lcm(path):
                flat_required = ("vocab.json","merges.txt","tokenizer_config.json")
                absent = [name for name in flat_required if not (path/name).is_file()]
                if absent:
                    raise ModelFormatError(f"Bộ IR FastSD tại {path} thiếu tokenizer: {', '.join(absent)}.")
                missing = []
        if missing and profile == "lcm":
            item = next(entry for entry in DOWNLOADS["models"] if entry["id"] == profile)
            raise ValueError(f"Thiếu snapshot Diffusers/OpenVINO tại {path}. "
                             f"{item['note']} {item['url']}")
    if missing:
        raise ValueError(f"Thiếu {', '.join(missing)} tại {path}. "
                         f"Tải cả snapshot từ https://huggingface.co/{repo}/tree/main vào {path}. "
                         f"Có thể tiếp tục tải bằng hf download {repo} --local-dir \"{path}\".")
    modules = ("openvino","diffusers","torch","transformers")
    if profile != "lcm" or not is_flat_lcm(path):
        modules += ("optimum",)
    runtime = [name for name in modules
               if importlib.util.find_spec(name) is None]
    if check_runtime and runtime:
        raise ValueError("Thiếu package Python: " + ", ".join(runtime) +
                         ". Dùng môi trường riêng với optimum-intel[openvino] và diffusers.")
    return path


def nvidia_devices():
    binary = shutil.which("nvidia-smi")
    if not binary:
        binary = Path(os.environ.get("SystemRoot", "C:/Windows"))/"System32/nvidia-smi.exe"
    try:
        result = subprocess.check_output(
            [str(binary), "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            text=True, timeout=5, stderr=subprocess.DEVNULL)
        return [{"name": name.strip(), "vram_mib": int(memory)}
                for name, memory in (line.rsplit(",",1) for line in result.splitlines())]
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


if __name__ == "__main__":
    report = {}
    for name, probe in [("godot", godot_binary), *((p, lambda p=p: model_path(p)) for p in MODELS)]:
        try:
            report[name] = str(probe())
        except ValueError as error:
            report[name] = str(error)
    report["nvidia"] = nvidia_devices()
    print(json.dumps(report, indent=2, ensure_ascii=True))
