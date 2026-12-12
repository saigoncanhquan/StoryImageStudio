"""Sinh nền theo thư viện bối cảnh và lưu cache theo nội dung đầu vào."""
import hashlib
from story_engine.model_cache import model_fingerprint
from story_engine.jobs import worker_stage
import importlib.metadata
import json
import time
from uuid import uuid4

from PIL import Image, ImageOps
from dependencies import is_flat_lcm


def generate(profile, model, environments, keys, size, cache, compile_cache, threads, sample_memory):
    cache, *legacy = cache
    cache.mkdir(parents=True, exist_ok=True)
    # hash các tệp để checkpoint bị thay thế tại cùng đường dẫn sinh khóa mới.
    from story_engine.model_cache import cpu_files
    start = time.perf_counter()
    files = cpu_files(model)
    model_bytes = sum(path.stat().st_size for path in files)
    model_hash = model_fingerprint(model,files)
    fingerprint_seconds = time.perf_counter()-start
    packages = ("openvino","diffusers","torch","transformers","tokenizers")
    if profile != "lcm" or not is_flat_lcm(model):
        packages += ("optimum-intel",)
    versions = {name:importlib.metadata.version(name) for name in packages}
    pipe = None
    hits = 0
    plates = {}
    timings = {}
    upscale_seconds = 0.0
    for setting in sorted(keys):
        environment = environments[setting]
        prompt, seed = environment["prompt"], environment["seed"]
        key = hashlib.sha256(json.dumps(
            [2,model_hash,versions,profile,threads,prompt,seed]).encode()).hexdigest()
        target = cache/f"{key}.png"
        try:
            for directory in [cache, *legacy]:
                try:
                    with Image.open(directory/target.name) as cached:
                        if cached.format != "PNG" or cached.size != (512,512) or cached.mode != "RGB":
                            continue
                        image = cached.convert("RGB")
                    hits += 1
                    break
                except OSError:
                    continue
            else:
                raise FileNotFoundError(target)
        except OSError:
            if pipe is None:
                from cpu_ai import CpuImageEngine
                worker_stage("loading_model")
                pipe = CpuImageEngine(model,profile,threads,compile_cache)
                sample_memory()
            worker_stage("generating_background")
            image, timings[setting] = pipe.render(prompt,seed)
            sample_memory()
            temporary = cache/f"{uuid4().hex}.tmp"
            start = time.perf_counter()
            image.save(temporary, format="PNG")
            temporary.replace(target)
            timings[setting]["png"] = time.perf_counter()-start
        start = time.perf_counter()
        plates[setting] = ImageOps.fit(image, size, method=Image.Resampling.LANCZOS)
        upscale_seconds += time.perf_counter()-start
    return plates, dict(model_loading_seconds=pipe.load_seconds if pipe else 0,
                        runtime_import_seconds=pipe.runtime_import_seconds if pipe else 0,
                        model_compilation_seconds=pipe.compile_seconds if pipe else 0,
                        compiled_cache_hits=pipe.compiled_cache_hits if pipe else {},
                        ai_inference_seconds=sum(row["inference"] for row in timings.values()),
                        ai_stages=timings,ai_upscale_seconds=upscale_seconds,ai_threads=threads,
                        model_fingerprint=model_hash, model_fingerprint_seconds=fingerprint_seconds,
                        embedding_cache_hits=pipe.encode.cache_info().hits if pipe else 0,
                        background_cache_hits=hits, background_cache_requests=len(keys), model_bytes=model_bytes)
