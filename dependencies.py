"""Phát hiện công cụ và snapshot trong workspace."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from dataclasses import dataclass

from paths import PathManager, SOURCE_ROOT

DOWNLOADS = json.loads((SOURCE_ROOT/"DOWNLOADS.json").read_text(encoding="utf-8"))
MODELS = {entry["id"]: entry["repo"] for entry in DOWNLOADS["models"] if entry["backend"]=="cpu"}
CPU_MODEL_ALIASES = {"sdxs": "sdxs", "lcm": "sd15-lcm-int8"}
GPU_MODELS = ("sdxs-cuda", "lightning4")
LIGHTNING_UNET = "sdxl_lightning_4step_unet.safetensors"


@dataclass(frozen=True)
class GpuModel:
    path: Path
    weights: Path | None
    variant: str | None
    files: tuple


def verify_gpu_snapshots(paths=None):
    """Đối chiếu bộ tải chuẩn mà không sửa tệp runtime."""
    paths = paths or PathManager()
    results = []
    for group in DOWNLOADS["gpu_snapshots"]:
        for item in group["files"]:
            path = paths.data/group["destination"]/item["filename"]
            expected = item["sha256"]
            size = None
            actual = None
            error = None
            try:
                with path.open("rb") as source:
                    size = os.fstat(source.fileno()).st_size
                    digest = hashlib.sha256()
                    for block in iter(lambda: source.read(1024**2), b""):
                        digest.update(block)
                    actual = digest.hexdigest()
            except OSError as failure:
                error = str(failure)
            results.append(dict(group=group["id"], filename=item["filename"], bytes=size,
                                expected_bytes=item["bytes"], sha256=actual, expected_sha256=expected,
                                verified=size == item["bytes"] and actual == expected, error=error))
    return results


def gpu_snapshot_candidates(paths, folders, repo):
    for folder in folders:
        yield from paths.model_candidates(folder, "gpu")
    hf_home = Path(os.getenv("HF_HOME") or Path.home()/".cache/huggingface")
    hubs = (Path(os.getenv("HF_HUB_CACHE") or hf_home/"hub"),
            paths.source.parent/"AI_Shared/cache/huggingface/hub")
    for hub in hubs:
        root = hub/("models--"+repo.replace("/", "--"))
        yield from sorted((root/"snapshots").glob("*"))


def gpu_model(profile, custom=None, weights=None, paths=None):
    paths = paths or PathManager()
    lightning = profile == "lightning4"
    explicit = custom or os.getenv("STORY_LIGHTNING4_MODEL" if lightning else "STORY_SDXS_CUDA_MODEL")
    if not lightning and weights:
        raise ValueError("--lightning-unet chỉ dùng với lightning4.")
    if lightning:
        override = weights or os.getenv("STORY_LIGHTNING4_UNET")
        sources = list(gpu_snapshot_candidates(paths, ("SDXL-Lightning", "lightning4"), "ByteDance/SDXL-Lightning"))
        candidates = [(path, None) for path in sources]
        weight = Path(override).expanduser().resolve() if override else next(
            (p/LIGHTNING_UNET for p in [*sources, *([Path(explicit)] if explicit else [])]
             if (p/LIGHTNING_UNET).is_file()), None)
        if explicit:
            path = Path(explicit).expanduser().resolve()
            if override or path.name.lower() in {"sdxl-base", "stable-diffusion-xl-base-1.0"} or (path/LIGHTNING_UNET).is_file():
                candidates = [(path, weight)]
                if weight is None:
                    raise ValueError(f"Thiếu {LIGHTNING_UNET}. Xem DOWNLOADS.md.")
            else:
                candidates = [(path, None)]
        elif weight is not None:
            candidates += [(p, weight) for p in gpu_snapshot_candidates(
                paths, ("sdxl-base", "stable-diffusion-xl-base-1.0"), "stabilityai/stable-diffusion-xl-base-1.0")]
        if override and not explicit:
            candidates = [(p, w) for p, w in candidates if w]
    else:
        candidates = ([(Path(explicit).expanduser().resolve(), None)] if explicit else
                      [(p, None) for p in gpu_snapshot_candidates(
                          paths, ("sdxs-512-0.9", "sdxs-cuda"), "IDKiro/sdxs-512-0.9")])

    components = {"unet": "diffusion_pytorch_model", "vae": "diffusion_pytorch_model",
                  "text_encoder": "model"}
    if lightning:
        components["text_encoder_2"] = "model"
    configs = ["model_index.json", "scheduler/scheduler_config.json",
               *(f"{name}/config.json" for name in components)]
    tokenizers = ("tokenizer", "tokenizer_2") if lightning else ("tokenizer",)
    configs += [f"{part}/{name}" for part in tokenizers
                for name in ("vocab.json", "merges.txt", "tokenizer_config.json")]
    nearest = None
    for path, weight in candidates:
        if not path.is_dir():
            continue
        indices = path/"model_index.json"
        if indices.is_file():
            try:
                index = json.loads(indices.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            expected = "StableDiffusionXLPipeline" if lightning else "StableDiffusionPipeline"
            if not isinstance(index, dict) or index.get("_class_name") != expected:
                continue
        else:
            index = {}
        metadata = list(configs)
        extractor = index.get("feature_extractor")
        if extractor and extractor[0]:
            metadata.append("feature_extractor/preprocessor_config.json")
        required = {part: stem for part, stem in components.items() if part != "unet" or weight is None}
        for variant in ("fp16", None):
            files = [path/relative for relative in metadata]
            suffix = ".fp16.safetensors" if variant else ".safetensors"
            files.extend(path/part/(stem+suffix) for part, stem in required.items())
            if weight is not None:
                files.append(weight)
            missing = [str(f) for f in files if not f.is_file() or f.stat().st_size == 0]
            if not missing:
                files.extend(path/part/"special_tokens_map.json" for part in tokenizers
                             if (path/part/"special_tokens_map.json").is_file())
                return GpuModel(path, weight, variant, tuple(files))
            if nearest is None or len(missing) < len(nearest):
                nearest = missing
    detail = f" Thiếu: {', '.join(nearest)}." if nearest else ""
    raise ValueError(f"Thiếu snapshot cục bộ tương thích cho {profile}.{detail} Xem DOWNLOADS.md.")


class ModelFormatError(ValueError):
    """Đã tìm thấy model nhưng backend hiện tại không đọc được định dạng."""


def is_flat_lcm(path):
    return all((path/f"{part}.{ext}").is_file()
               for part in ("unet","text_encoder","vae_decoder") for ext in ("xml","bin"))


def godot_candidates(custom=None, paths=None):
    paths = paths or PathManager()
    explicit = custom or os.getenv("GODOT_BIN")
    candidates = [shutil.which(explicit) or explicit] if explicit else [
        *(path for folder in paths.godot_folders() for pattern in ("*console.exe","Godot*.exe")
          for path in sorted(folder.glob(pattern),reverse=True)),
        shutil.which("godot"), shutil.which("godot4"),
    ]
    return list(filter(None,candidates))


def godot_binary(custom=None, paths=None):
    paths = paths or PathManager()
    for candidate in godot_candidates(custom,paths):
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
            [str(binary), "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"],
            text=True, timeout=5, stderr=subprocess.DEVNULL)
        return [{"name": name.strip(), "vram_mib": int(memory), "driver": driver.strip()}
                for name, memory, driver in (line.rsplit(",",2) for line in result.splitlines())]
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-gpu", action="store_true", help="Xác minh kích thước và SHA-256 của snapshot chuẩn")
    if parser.parse_args().verify_gpu:
        results = verify_gpu_snapshots()
        print(json.dumps(results, indent=2, ensure_ascii=True))
        raise SystemExit(0 if all(row["verified"] for row in results) else 1)
    report = {}
    for name, probe in [("godot", godot_binary), *((p, lambda p=p: model_path(p)) for p in MODELS)]:
        try:
            report[name] = str(probe())
        except ValueError as error:
            report[name] = str(error)
    for name in GPU_MODELS:
        try:
            model = gpu_model(name)
            report[name] = {"path": str(model.path), "weights": str(model.weights) if model.weights else None}
        except ValueError as error:
            report[name] = str(error)
    report["nvidia"] = nvidia_devices()
    print(json.dumps(report, indent=2, ensure_ascii=True))
