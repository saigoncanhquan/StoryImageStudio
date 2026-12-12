"""Đo Phase 3 theo storyboard Phase 2 và đối chiếu với máy Dell."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from threading import Event, Thread
from uuid import uuid4

from dependencies import GPU_MODELS, gpu_model
from paths import PathManager, SOURCE_ROOT

STORY = SOURCE_ROOT/"examples/production.json"
MILESTONES = (1, 5, 10, 20, 50)
UPSCALE_COUNTS = (1, 5, 10, 20)


def run_command(command, directory, label):
    binary = shutil.which("nvidia-smi")
    samples = []
    monitor = None
    reader = None
    try:
        if binary:
            try:
                monitor = subprocess.Popen(
                    [binary,"--query-gpu=index,memory.used","--format=csv,noheader,nounits","-lms","200"],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            except OSError:
                pass
        if monitor:
            def read_samples():
                for line in monitor.stdout:
                    try:
                        index, mib = [int(value) for value in line.split(",")]
                        samples.append((index,mib))
                    except ValueError:
                        continue
            reader = Thread(target=read_samples, daemon=True)
            reader.start()
        start = time.perf_counter()
        with (directory/f"{label}.log").open("w", encoding="utf-8") as log:
            env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
            peak_rss = None
            with subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env) as process:
                try:
                    import psutil
                    parent = psutil.Process(process.pid)
                except (ImportError, OSError):
                    parent = None
                deadline = time.monotonic()+7200
                while process.poll() is None:
                    if parent:
                        try:
                            rss = sum(p.memory_info().rss for p in [parent,*parent.children(recursive=True)]
                                      if p.is_running())
                            peak_rss = max(peak_rss or 0,rss)
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
                    if time.monotonic() >= deadline:
                        process.kill()
                        break
                    time.sleep(.1)
                status = process.wait()
        elapsed = time.perf_counter()-start
    finally:
        if monitor:
            monitor.terminate()
            monitor.wait(timeout=10)
            reader.join(timeout=5)
            monitor.stdout.close()
    cards = {}
    for index, mib in samples:
        card = cards.setdefault(index, dict(first_mib=mib, peak_mib=mib, samples=0))
        card["peak_mib"] = max(card["peak_mib"],mib)
        card["samples"] += 1
    return dict(label=label, exit_code=status, process_wall_seconds=elapsed,process_peak_rss_bytes=peak_rss,
                adapter_vram_mib_200ms=cards)


def background_run(args, paths):
    from python_runtime import ensure_runtime
    snapshot = gpu_model(args.background_worker,args.model,args.lightning_unet,paths)
    ensure_runtime(paths,"cuda",__file__,sys.argv[1:])
    from PIL import Image
    from gpu_ai import generate, native_size
    from production import contact_sheet
    from studio import Memory, load_story
    story = load_story(STORY,paths)
    settings = list(dict.fromkeys(shot["setting"] for shot in story["shots"]))
    requests = {}
    for index in range(max(MILESTONES)):
        name = settings[index % len(settings)]
        source = story["environments"][name]
        variation = index//len(settings)
        requests[f"{index+1:03}"] = dict(prompt=source["prompt"],seed=source["seed"]+variation*10007,
                                       caption=f"{source['label']} · seed {source['seed']+variation*10007}")
    sizes = {"square":(1024,1024),"wide":(1920,1080),"portrait":(1080,1920)}
    dimensions = native_size(args.background_worker,sizes[args.aspect])
    memory = Memory()
    destination = args.output
    destination.mkdir(parents=True, exist_ok=False)
    cache = args.background_cache or destination/"cache"
    tick = time.perf_counter()
    stop = Event()
    def sample_ram():
        while not stop.wait(.1):
            memory.sample()
    sampler = Thread(target=sample_ram, daemon=True)
    sampler.start()
    try:
        images, report = generate(args.background_worker,snapshot,requests,list(requests),None,cache,
                                  args.batch,lambda: None,dimensions,MILESTONES)
    finally:
        stop.set()
        sampler.join()
    png_seconds = 0.0
    hashes = set()
    for key, image in images.items():
        path = destination/f"{key}.png"
        start = time.perf_counter()
        image.save(path,compress_level=2)
        png_seconds += time.perf_counter()-start
        with Image.open(path) as decoded:
            low, high = decoded.convert("L").getextrema()
            if decoded.format != "PNG" or decoded.size != dimensions or low == high:
                raise ValueError(f"Nền không hợp lệ: {path}")
            hashes.add(hashlib.sha256(decoded.tobytes()).hexdigest())
    if len(hashes) != len(requests):
        raise ValueError("Lô nền có ảnh trùng pixel.")
    (destination/"prompts.json").write_text(json.dumps(requests,ensure_ascii=False,indent=2),encoding="utf-8")
    report.update(png_output_seconds=png_seconds,wall_seconds=time.perf_counter()-tick,
                  failure_rate=0, unique_images=len(hashes), sampled_peak_rss_bytes=memory.peak)
    contact_sheet(destination,list(requests.values()))
    (destination/"benchmark.json").write_text(json.dumps(report,indent=2),encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--godot",type=Path)
    parser.add_argument("--suite",choices=("all","core","ai","upscale"),default="all")
    parser.add_argument("--upscale-exe",type=Path)
    parser.add_argument("--background-worker",choices=GPU_MODELS,help=argparse.SUPPRESS)
    parser.add_argument("--background-cache",type=Path,help=argparse.SUPPRESS)
    parser.add_argument("--aspect",choices=("square","wide","portrait"),default="square")
    parser.add_argument("--model",type=Path)
    parser.add_argument("--lightning-unet",type=Path)
    parser.add_argument("--batch",type=int,choices=range(9),default=0)
    args = parser.parse_args()
    paths = PathManager()
    if args.background_worker:
        if not args.output:
            parser.error("--background-worker cần --output.")
        try:
            background_run(args,paths)
        except (OSError, ValueError, RuntimeError) as error:
            parser.error(str(error))
        return
    base = (args.output or paths.data/"outputs"/f"phase3-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:8]}").resolve()
    base.mkdir(parents=True,exist_ok=False)
    report = dict(story="examples/production.json",runs=[],failures=[])
    dell = json.loads((SOURCE_ROOT/"benchmarks/phase2-dell-7450.json").read_text(encoding="utf-8"))
    studio = [sys.executable,"-B",str(SOURCE_ROOT/"studio.py")]
    story = ["--story",str(STORY)]
    godot = ["--godot",str(args.godot.resolve())] if args.godot else []

    def measure(label, command, output):
        print(label, flush=True)
        run = run_command([*command,"--output",str(output)],base,label)
        matches = list(output.glob("*/benchmark.json"))
        metrics = output/"benchmark.json"
        if not metrics.is_file() and len(matches) == 1:
            metrics = matches[0]
        if run["exit_code"] or not metrics.is_file():
            report["failures"].append(dict(run,log=f"{label}.log"))
        else:
            data = json.loads(metrics.read_text(encoding="utf-8"))
            run.update(data,directory=str(metrics.parent.relative_to(base)))
            report["runs"].append(run)
        return run

    if args.suite in {"all","core"}:
        for engine, renderer in (("sprite",None),("godot","gl_compatibility"),("godot","forward_plus"),
                                 ("hybrid","gl_compatibility"),("hybrid","forward_plus")):
            label = f"{engine}-{renderer}" if renderer else engine
            options = [*godot,"--renderer",renderer] if renderer else []
            for aspect, flags in (("wide",[]),("portrait",["--portrait"])):
                key = f"{label}-{aspect}"
                run = measure(key,[*studio,engine,*story,*options,*flags],base/key)
                reference = next((row for row in dell["runs"]
                                  if row["engine"] == engine and row["size"] == run.get("size")
                                  and (renderer in {None,"gl_compatibility"})),None)
                if reference and "wall_seconds" in run:
                    run["dell_wall_seconds"] = reference["wall_seconds"]
                    run["wall_ratio_to_dell"] = run["wall_seconds"]/reference["wall_seconds"]
    if args.suite in {"all","ai"}:
        for profile in GPU_MODELS:
            options = []
            if profile == "lightning4":
                if args.model:
                    options += ["--model",str(args.model.resolve())]
                if args.lightning_unet:
                    options += ["--lightning-unet",str(args.lightning_unet.resolve())]
            worker = [sys.executable,"-B",__file__,"--background-worker",profile,"--batch",str(args.batch),*options]
            cache = base/f"cache-{profile}-{args.aspect}"
            for state in ("cold","warm"):
                label = f"{profile}-{args.aspect}-{state}"
                run = measure(label,[*worker,"--aspect",args.aspect,"--background-cache",str(cache)],base/label)
                if run["exit_code"]:
                    break
            for aspect, flags in (("wide",[]),("portrait",["--portrait"])):
                cache = base/f"cache-hybrid-{profile}-{aspect}"
                for state in ("cold","warm"):
                    label = f"hybrid-{profile}-{aspect}-{state}"
                    command = [*studio,"hybrid",*story,*godot,*flags,"--ai",profile,*options,
                               "--renderer","gl_compatibility","--match-light","--ai-batch",str(args.batch),
                               "--ai-cache",str(cache)]
                    run = measure(label, command, base/label)
                    if run["exit_code"]:
                        break
    if args.suite in {"all","upscale"}:
        from production import scenery
        from studio import load_story
        source = load_story(STORY,paths)
        settings = list(dict.fromkeys(shot["setting"] for shot in source["shots"]))
        plates = base/"upscale-source"
        plates.mkdir()
        images = []
        for i in range(max(UPSCALE_COUNTS)):
            name = settings[i % len(settings)]
            env = source["environments"][name]
            path = plates/f"{i+1:02}-{name}.png"
            scenery(name,env["tone"],(512,512),env["seed"]+i//len(settings)*10007).save(path)
            images.append(path)
        options = ["--exe",str(args.upscale_exe.resolve())] if args.upscale_exe else []
        for count in UPSCALE_COUNTS:
            label = f"upscale-{count}"
            run = measure(label,[sys.executable,"-B",str(SOURCE_ROOT/"upscale.py"),*map(str,images[:count]),
                                 *options],base/label)
            if run["exit_code"]:
                break
    (base/"benchmark.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(base)
    return bool(report["failures"])


if __name__ == "__main__":
    raise SystemExit(main())
