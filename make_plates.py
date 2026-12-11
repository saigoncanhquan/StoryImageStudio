"""Sinh ba nền một lần bằng snapshot Diffusers đã lưu trên máy."""
import argparse
import json
import os
import sys
from pathlib import Path
import time
from paths import PathManager
from python_runtime import ensure_runtime
from dependencies import model_path

PROMPTS = {
    "dawn": "golden sunrise over a quiet bay, layered distant hills",
    "coast": "daylight along a turquoise cove, coastal footpath and pine trees",
    "night": "moonlit bay, indigo hills, stars and calm water",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--profile", choices=["sdxs","openvino","lightning4"], default="sdxs")
    args = parser.parse_args()
    try:
        paths = PathManager()
        if args.profile == "openvino":
            args.snapshot = model_path("sdxs",args.snapshot,paths,check_runtime=False)
        if args.snapshot is None:
            backend, folder = {
                "sdxs": ("cpu", "sdxs-512-0.9"),
                "lightning4": ("gpu", "SDXL-Lightning"),
            }[args.profile]
            candidates = paths.model_candidates(folder, backend)
            args.snapshot = next((p for p in candidates if (p/"model_index.json").is_file()),candidates[0])
        if args.output is None:
            args.output = paths.data/"outputs"/f"plates-{args.profile}"
    except ValueError as error:
        parser.error(str(error))
    if not (args.snapshot/"model_index.json").is_file():
        parser.error("Cần thư mục pipeline Diffusers đầy đủ trên máy.")
    runtime_profile = {"sdxs":"diffusers","openvino":"openvino","lightning4":"cuda"}[args.profile]
    try:
        ensure_runtime(paths,runtime_profile,__file__,sys.argv[1:])
    except ValueError as error:
        parser.error(str(error))
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    start = time.perf_counter()
    if args.profile == "openvino":
        from cpu_ai import CpuImageEngine
        cache = paths.ensure("cache")/"openvino"/"sdxs/threads-4"
        engine = CpuImageEngine(args.snapshot,"sdxs",4,cache)
        args.output.mkdir(parents=True,exist_ok=False)
        times = {}
        for seed,(setting,scene) in enumerate(PROMPTS.items(),42):
            image, times[setting] = engine.render("storybook landscape, paper cut illustration, empty scene, "+scene,seed)
            image.save(args.output/f"{setting}.png")
        report = dict(profile=args.profile,device="CPU",model=str(args.snapshot),
                      load_seconds=engine.load_seconds,compile_seconds=engine.compile_seconds,
                      plate_seconds={name:row["inference"] for name,row in times.items()},
                      stages=times,total_seconds=time.perf_counter()-start)
        (args.output/"inference.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
        return
    import torch
    from diffusers import DiffusionPipeline, EulerDiscreteScheduler

    devices = range(torch.cuda.device_count()) if torch.cuda.is_available() else []
    best = max(devices,key=lambda i: torch.cuda.get_device_properties(i).total_memory,default=None)
    device = "cpu" if best is None else f"cuda:{best}"
    hardware = torch.cuda.get_device_name(best) if device.startswith("cuda") else "CPU"
    print(hardware)
    lightning = args.profile == "lightning4"
    if lightning and best is None:
        parser.error("Profile Lightning cần PyTorch CUDA và GPU NVIDIA.")
    snapshot = str(args.snapshot.resolve())
    pipe = DiffusionPipeline.from_pretrained(snapshot, local_files_only=True,
        torch_dtype=torch.float16 if best is not None else torch.float32).to(device)
    if lightning:
        pipe.scheduler = EulerDiscreteScheduler.from_config(pipe.scheduler.config,timestep_spacing="trailing")
    args.output.mkdir(parents=True,exist_ok=False)
    load_seconds = time.perf_counter() - start
    times = {}
    for seed,(setting,scene) in enumerate(PROMPTS.items(),42):
        tick = time.perf_counter()
        generator = torch.Generator(device=device).manual_seed(seed)
        with torch.inference_mode():
            image = pipe("storybook landscape, paper cut illustration, empty scene, "+scene,
                         generator=generator,num_inference_steps=4 if lightning else 1,
                         guidance_scale=0).images[0]
        image.save(args.output/f"{setting}.png")
        times[setting] = time.perf_counter() - tick
    report = dict(profile=args.profile,device=hardware,model=snapshot,load_seconds=load_seconds,
                  plate_seconds=times,total_seconds=time.perf_counter()-start)
    (args.output/"inference.json").write_text(json.dumps(report,indent=2),encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
