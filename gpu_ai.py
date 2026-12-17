"""Suy luận nền CUDA từ snapshot cục bộ."""
from io import BytesIO
import gc
import hashlib
from story_engine.model_cache import model_fingerprint
from story_engine.jobs import worker_stage
import importlib.metadata
import json
import os
import time
from uuid import uuid4

from PIL import Image, ImageOps


def native_size(profile, target):
    if profile == "sdxs-cuda":
        return 512, 512
    width, height = target
    if width == height:
        return 1024, 1024
    return (1344, 768) if width > height else (768, 1344)


class CudaImageEngine:
    def __init__(self, model, profile, requested_batch=0):
        start = time.perf_counter()
        os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
        import torch
        from diffusers import EulerDiscreteScheduler, StableDiffusionPipeline, StableDiffusionXLPipeline
        self.import_seconds = time.perf_counter()-start
        start = time.perf_counter()
        self.torch = torch
        from runtime_probe import smoke
        devices = smoke("torch", torch)["devices"]
        lightning = profile == "lightning4"
        devices = [device for device in devices if device["fp16"] or not lightning]
        if not devices:
            raise ValueError(f"{profile} cần thiết bị CUDA đã qua smoke test" + (" FP16." if lightning else "."))
        self.hardware = max(devices, key=lambda device: torch.cuda.mem_get_info(device["index"])[0])
        self.device = f"cuda:{self.hardware['index']}"
        free, _ = torch.cuda.mem_get_info(self.device)
        self.initial_free_vram_bytes = free
        self.batch = requested_batch or (2 if not lightning and free >= 7*1024**3 else 1)
        self.initial_batch = self.batch
        self.steps = 4 if lightning else 1
        self.offload = False
        self.retries = 0
        self.vae_tiling = lightning and (self.hardware["vram_bytes"] <= 12*1024**3 or free < 13*1024**3)
        self.dtype = torch.float16 if self.hardware["fp16"] else torch.float32
        torch.cuda.reset_peak_memory_stats(self.device)
        options = dict(local_files_only=True, torch_dtype=self.dtype, use_safetensors=True)
        if model.variant:
            options["variant"] = model.variant
        if model.weights:
            from diffusers import UNet2DConditionModel
            from safetensors.torch import load_file
            config = UNet2DConditionModel.load_config(str(model.path), subfolder="unet", local_files_only=True)
            with torch.device("meta"):
                unet = UNet2DConditionModel.from_config(config)
            unet.load_state_dict(load_file(str(model.weights)), strict=True, assign=True)
            options["unet"] = unet.to(dtype=self.dtype)
        loader = StableDiffusionXLPipeline if lightning else StableDiffusionPipeline
        self.pipe = loader.from_pretrained(str(model.path), **options)
        if lightning:
            self.pipe.scheduler = EulerDiscreteScheduler.from_config(
                self.pipe.scheduler.config, timestep_spacing="trailing", prediction_type="epsilon")
        if hasattr(self.pipe.vae, "enable_slicing"):
            self.pipe.vae.enable_slicing()
        if self.vae_tiling:
            self.pipe.vae.enable_tiling()
        self.pipe.set_progress_bar_config(disable=True)
        placed = False
        if free >= (9 if lightning else 4)*1024**3:
            try:
                self.pipe.to(self.device)
                torch.cuda.synchronize(self.device)
                placed = True
            except torch.cuda.OutOfMemoryError:
                self.retries += 1
        if not placed:
            self.enable_offload()
        self.load_seconds = time.perf_counter()-start

    def enable_offload(self):
        self.pipe.to("cpu")
        self.torch.cuda.empty_cache()
        if not self.offload:
            self.pipe.enable_model_cpu_offload(device=self.device)
        if hasattr(self.pipe.vae, "enable_tiling"):
            self.pipe.vae.enable_tiling()
            self.vae_tiling = True
        self.offload = True
        self.batch = 1

    def infer(self, requests, dimensions):
        torch = self.torch
        prompts, seeds = zip(*requests)
        generators = [torch.Generator(device="cpu").manual_seed(seed) for seed in seeds]
        with torch.inference_mode():
            pixels = self.pipe(list(prompts), generator=generators, width=dimensions[0], height=dimensions[1],
                               num_inference_steps=self.steps, guidance_scale=0, output_type="np").images
        torch.cuda.synchronize(self.device)
        import numpy as np
        if not np.isfinite(pixels).all():
            raise ValueError("Kết quả CUDA chứa pixel không hữu hạn.")
        images = self.pipe.numpy_to_pil(pixels)
        for image in images:
            low, high = image.convert("L").getextrema()
            if low == high:
                raise ValueError("CUDA trả về nền một màu.")
        return images

    def batches(self, requests, dimensions):
        cursor = 0
        start = time.perf_counter()
        while cursor < len(requests):
            batch = requests[cursor:cursor+self.batch]
            try:
                images = self.infer(batch, dimensions)
            except self.torch.cuda.OutOfMemoryError:
                if len(batch) == 1 and self.offload:
                    raise
                images = None
            if images is None:
                self.retries += 1
                gc.collect()
                self.torch.cuda.empty_cache()
                if len(batch) > 1:
                    self.batch = max(1, len(batch)//2)
                else:
                    self.enable_offload()
                continue
            cursor += len(batch)
            yield images, time.perf_counter()-start
            start = time.perf_counter()

    def metrics(self):
        cuda = self.torch.cuda
        return dict(model_loading_seconds=self.load_seconds, runtime_import_seconds=self.import_seconds,
                    device=self.hardware, precision=str(self.dtype), cpu_offload=self.offload,
                    oom_retries=self.retries, initial_batch=self.initial_batch, final_batch=self.batch,
                    initial_free_vram_bytes=self.initial_free_vram_bytes, vae_tiling=self.vae_tiling,
                    steps=self.steps, scheduler=type(self.pipe.scheduler).__name__,
                    peak_vram_bytes=cuda.max_memory_allocated(self.device),
                    peak_vram_reserved_bytes=cuda.max_memory_reserved(self.device))

    def close(self):
        del self.pipe
        gc.collect()
        self.torch.cuda.empty_cache()


class BackgroundMiss(Exception):
    """Dừng kiểm tra nhanh trước khi nhập torch."""


def read_plate(path, dimensions):
    data = path.read_bytes()
    stamp = path.with_suffix(".sha256")
    checksum = hashlib.sha256(path.stem.encode()+data).hexdigest()
    if stamp.exists() and stamp.read_text(encoding="ascii")!=checksum:
        raise ValueError("Sai SHA nền.")
    with Image.open(BytesIO(data)) as original:
        if original.format!="PNG" or original.size!=dimensions or original.mode!="RGB":
            raise ValueError("Sai thông số nền.")
        original.verify()
    with Image.open(BytesIO(data)) as original:
        image = original.copy()
    if not stamp.exists():
        # Nền v2 cũ chưa có SHA riêng. Chỉ lập dấu sau khi giải mã và kiểm CRC.
        try:
            seal(path,checksum)
        except OSError:
            pass
    return image


def seal(path, checksum):
    temp = path.with_suffix("."+uuid4().hex+".tmp")
    try:
        temp.write_text(checksum,encoding="ascii")
        temp.replace(path.with_suffix(".sha256"))
    finally:
        temp.unlink(missing_ok=True)


def generate(profile, model, environments, keys, target, cache, batch, sample_memory, dimensions=None,
             milestones=None, *, cache_only=False, expected_hash=None):
    started = time.perf_counter()
    dimensions = dimensions or native_size(profile, target)
    cache.mkdir(parents=True, exist_ok=True)
    model_hash = model_fingerprint(model.path,model.files)
    if expected_hash is not None and expected_hash!=model_hash:
        raise ValueError("Model đã thay đổi từ lúc tạo job.")
    fingerprint_seconds = time.perf_counter()-started
    versions = {name: importlib.metadata.version(name) for name in ("torch", "diffusers", "transformers")}
    images, checkpoints = {}, {}
    hits = 0
    lookup_seconds = 0.0
    metrics = dict(model_loading_seconds=0, runtime_import_seconds=0, peak_vram_bytes=None)
    stages = []
    engine = lease = None
    boundaries = sorted({len(keys), *(n for n in milestones or () if 0 < n < len(keys))})
    try:
        for start, end in zip([0,*boundaries], boundaries):
            pending = []
            for key in keys[start:end]:
                env = environments[key]
                request = (env["prompt"], env["seed"])
                fingerprint = [2, profile, model_hash, versions, dimensions, batch, request]
                path = cache/(hashlib.sha256(json.dumps(fingerprint).encode()).hexdigest()+".png")
                lookup = time.perf_counter()
                try:
                    images[key] = read_plate(path,dimensions)
                    hits += 1
                except (OSError,ValueError,SyntaxError,EOFError,Image.DecompressionBombError) as exc:
                    if cache_only:
                        raise BackgroundMiss(type(exc).__name__) from exc
                    pending.append((key,path,request))
                finally:
                    lookup_seconds += time.perf_counter()-lookup
            if pending:
                if os.environ.get("STORY_GPU_TICKET") and expected_hash is not None:
                    from story_engine.gpu_protocol import fetch, pictures as staged
                    answer, remote, folder = fetch(pending,profile,model_hash,versions,dimensions,batch)
                    metrics.update(remote)
                    batches = staged(answer,folder)
                else:
                    if engine is None:
                        worker_stage("loading_model")
                        if os.name=="nt":
                            from story_engine.gpu_session import device_lease
                            guard = device_lease()
                            guard.__enter__()
                            lease = guard
                        engine = CudaImageEngine(model, profile, batch)
                        sample_memory()
                    worker_stage("generating_background")
                    batches = engine.batches([row[2] for row in pending], dimensions)
                position = 0
                for pictures, seconds in batches:
                    tick = time.perf_counter()
                    for (key, path, _), image in zip(pending[position:position+len(pictures)], pictures):
                        images[key] = image
                        temporary = cache/f"{uuid4().hex}.tmp"
                        try:
                            image.save(temporary, format="PNG", compress_level=2)
                            checksum = hashlib.sha256(path.stem.encode()+temporary.read_bytes()).hexdigest()
                            temporary.replace(path)
                            seal(path,checksum)
                        finally:
                            temporary.unlink(missing_ok=True)
                    sample_memory()
                    position += len(pictures)
                    stages.append(dict(images=len(pictures), inference_seconds=seconds,
                                       png_seconds=time.perf_counter()-tick))
            checkpoints[end] = time.perf_counter()-started
        if engine is not None:
            metrics.update(engine.metrics())
    finally:
        try:
            if engine is not None:
                engine.close()
        finally:
            if lease is not None:
                lease.__exit__(None,None,None)
    tick = time.perf_counter()
    if target:
        images = {key: ImageOps.fit(image, target, Image.Resampling.LANCZOS) for key, image in images.items()}
    return images, dict(metrics, ai_profile=profile, native_size=dimensions, ai_stages=stages,
                        model_fingerprint=model_hash, model_fingerprint_seconds=fingerprint_seconds, ai_upscale_seconds=time.perf_counter()-tick,
                        background_lookup_seconds=lookup_seconds, background_cache_hits=hits, background_cache_requests=len(keys),
                        ai_inference_seconds=sum(row["inference_seconds"] for row in stages),
                        first_inference_seconds=stages[0]["inference_seconds"] if stages else None,
                        warm_inference_seconds=sum(row["inference_seconds"] for row in stages[1:]),
                        to_checkpoint_seconds=checkpoints)
