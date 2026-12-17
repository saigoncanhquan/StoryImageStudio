"""CLI dựng truyện và đo thời gian xuất toàn bộ lô PNG."""
import time
_ENTRY = time.perf_counter()
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from datetime import datetime
from uuid import uuid4

from dependencies import GPU_MODELS, MODELS, godot_binary, gpu_model, is_flat_lcm, model_path, nvidia_devices
from paths import PathManager, SOURCE_ROOT


def launch_worker(command, timeout, memory, environment, first_image=None):
    with subprocess.Popen(command, env=environment) as process:
        started = time.monotonic()
        deadline = started+timeout
        while True:
            memory.sample()
            code = process.poll()
            if code is not None:
                if code:
                    raise subprocess.CalledProcessError(code,command)
                return
            now = time.monotonic()
            startup_timeout = first_image is not None and now >= started+60 and not first_image.is_file()
            if startup_timeout or now >= deadline:
                process.kill()
                process.wait()
                raise subprocess.TimeoutExpired(command,60 if startup_timeout else timeout)
            time.sleep(.1)


class Memory:
    """Tổng RSS của CLI và tiến trình con tại các điểm lấy mẫu."""
    def __init__(self):
        self.peak = None
        try:
            import psutil
        except ImportError:
            self.process = None
        else:
            self.process = psutil.Process()
            self.errors = (psutil.NoSuchProcess, psutil.AccessDenied)

    def sample(self):
        if self.process is None:
            return
        total = 0
        for process in [self.process, *self.process.children(recursive=True)]:
            try:
                total += process.memory_info().rss
            except self.errors:
                continue
        self.peak = max(total,self.peak or 0)


def load_story(path, paths=None):
    import production
    import sprite

    paths = paths or PathManager()
    data = json.loads(path.read_text(encoding="utf-8"))
    cast = data["cast"]
    directed = data.get("story_version")==1
    if not cast or (not directed and len(cast)>3) or not data["shots"]:
        raise ValueError("Cần 1–3 nhân vật và ít nhất một cảnh.")
    for actor in cast.values():
        if not {"species", "coat", "scarf"} <= actor.keys() or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",actor["species"]):
            raise ValueError("Hồ sơ nhân vật không hợp lệ.")
        if not all(re.fullmatch(r"#[0-9a-fA-F]{6}", actor[key]) for key in ("coat","scarf")):
            raise ValueError("Màu nhân vật phải có dạng #RRGGBB.")
    for shot in data["shots"]:
        actors = shot["actors"]
        if len(actors)>3:
            raise ValueError(f"Cảnh {shot.get('id','')} vượt giới hạn 3 vai.")
        if not actors or len(set(actors)) != len(actors) or not set(actors) <= cast.keys():
            raise ValueError("Danh sách nhân vật trong cảnh không hợp lệ.")
        if shot["setting"] not in data.get("environments", sprite.PALETTES) or shot["prop"] not in data.get("props", {"map","tower","lantern"}):
            raise ValueError("Bối cảnh hoặc đạo cụ chưa được hỗ trợ.")
        if directed:
            from story_engine.scenes import CAMERA
        if "environments" in data and (shot["camera"] not in (CAMERA if directed else production.CAMERAS) or
                                        set(shot["placement"]) != set(actors)):
            raise ValueError("Góc máy hoặc vị trí nhân vật không hợp lệ.")
    for actor in cast.values():
        if "model" in actor:
            model = paths.asset(path, actor["model"], "characters")
            if model.suffix.lower() not in {".glb",".gltf"} or not model.is_file():
                raise ValueError(f"Không tìm thấy tài nguyên glTF: {model}")
            actor["model"] = str(model.resolve())
        for pose, filename in actor.get("sprites", {}).items():
            actor["sprites"][pose] = production.asset_file(paths.asset(path,filename,"sprites"),".png")
    for category in ("environments","props"):
        for entry in data.get(category, {}).values():
            for field in (("image", "foreground") if category == "environments" else ("image",)):
                if field in entry:
                    entry[field] = production.asset_file(paths.asset(path,entry[field],category),".png")
    return data


def main():
    from story_engine.jobs import worker_stage
    started = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=["sprite","godot","hybrid","auto","doctor","runtime","gui"])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick",action="store_true",help="Chỉ kiểm kê, bỏ qua import runtime AI.")
    mode.add_argument("--full",action="store_true",help="Dò runtime và đọc thư viện.")
    parser.add_argument("--probe-timeout",type=int,default=90)
    parser.add_argument("--json",action="store_true",help="JSON UTF-8 gọn trên một dòng.")
    parser.add_argument("--register-library",type=Path)
    parser.add_argument("--story", type=Path)
    parser.add_argument("--count", type=int, help="Số ảnh. Mặc định mỗi cảnh một ảnh.")
    parser.add_argument("--portrait", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--godot", default=os.environ.get("GODOT_BIN"))
    parser.add_argument("--plates", type=Path, help="Thư mục nền PNG theo tên setting")
    parser.add_argument("--ai", choices=[*MODELS, *GPU_MODELS, "auto"])
    parser.add_argument("--ai-threads", type=int, choices=range(1,65), default=4)
    parser.add_argument("--ai-batch", type=int, choices=range(0,9), default=0)
    parser.add_argument("--ai-cache", type=Path, help="Thư mục cache PNG riêng cho nền CUDA")
    parser.add_argument("--model", type=Path)
    parser.add_argument("--lightning-unet", type=Path)
    parser.add_argument("--renderer", choices=["auto","gl_compatibility","forward_plus"], default="auto")
    parser.add_argument("--msaa", choices=(0,2,4), type=int, default=0)
    parser.add_argument("--match-light", action="store_true", help="Ghép ánh sáng và bóng tiếp xúc theo nền")
    parser.add_argument("--atlas", action="store_true", help="Xuất atlas RGBA từ lớp nhân vật Godot của lô hybrid")
    parser.add_argument("--no-cache", action="store_true", help="Đo lại chi phí dựng từng lớp sprite")
    parser.add_argument("--prepare", action="store_true", help="Tạo venv kế thừa cho lệnh runtime")
    parser.add_argument("--cuda-env", action="store_true", help="Chọn venv riêng cho CUDA khi dùng runtime --prepare")
    parser.add_argument("--base-python", type=Path, help="Python gốc dùng với runtime --prepare")
    parser.add_argument("--layer-cache",type=Path,help=argparse.SUPPRESS)
    parser.add_argument("--force-layers",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--expected-model",help=argparse.SUPPRESS)
    parser.add_argument("--project-worker",action="store_true",help=argparse.SUPPRESS)
    parser.add_argument("--direct-runtime",action="store_true",help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.engine=="gui":
        from studio_gui.window import main as run_gui
        raise SystemExit(run_gui())
    try:
        paths = PathManager()
    except ValueError as error:
        parser.error(str(error))
    if args.engine == "doctor":
        from doctor import report
        if args.probe_timeout<=0:
            parser.error("Giới hạn probe phải dương.")
        report(paths,args.story,args.godot,args.ai,args.model,args.lightning_unet,
               full=args.full,timeout=args.probe_timeout,register=args.register_library,compact=args.json)
        return
    from python_runtime import ensure_runtime, inventory, prepare, select_runtime
    if args.engine=="runtime":
        try:
            if args.prepare:
                print(prepare(paths,args.base_python,args.cuda_env))
            else:
                print(json.dumps(inventory(paths),ensure_ascii=False,indent=2))
        except (ValueError,subprocess.SubprocessError) as error:
            parser.error(str(error))
        return
    ai_auto = args.ai == "auto"
    runtime_t = time.perf_counter()
    cached_ai = None
    miss = None
    override = os.getenv("STORYIMAGESTUDIO_PYTHON")
    direct = bool(args.direct_runtime or (override and Path(shutil.which(override) or override).expanduser().absolute()==Path(sys.executable).absolute()))
    preflight = args.ai in GPU_MODELS and args.expected_model and args.ai_cache and direct
    if args.lightning_unet and args.ai != "lightning4":
        parser.error("--lightning-unet cần --ai lightning4.")
    try:
        if args.ai == "auto":
            if args.model or args.lightning_unet:
                raise ValueError("Chọn backend AI cụ thể khi chỉ định --model hoặc --lightning-unet.")
            args.ai = None
            for choice in ("lightning4", "sdxs-cuda", "sdxs", "lcm"):
                try:
                    if choice in GPU_MODELS:
                        snapshot = gpu_model(choice, paths=paths)
                        runtime = "cuda"
                    else:
                        snapshot = model_path(choice, paths=paths, check_runtime=False)
                        runtime = "lcm-ir" if choice == "lcm" and is_flat_lcm(snapshot) else "openvino"
                    candidate, info = select_runtime(paths, runtime)
                    if choice == "lightning4":
                        from doctor import hardware_profile
                        if hardware_profile(info["packages"]["torch"]["details"]) != "NVIDIA_RTX_12GB":
                            continue
                except ValueError:
                    continue
                args.ai = choice
                ensure_runtime(paths,runtime,__file__,sys.argv[1:],selected=candidate)
                break
        elif args.ai:
            if args.ai in GPU_MODELS:
                snapshot = gpu_model(args.ai,args.model,args.lightning_unet,paths)
                runtime = "cuda"
            else:
                snapshot = model_path(args.ai,args.model,paths,check_runtime=False)
                runtime = "lcm-ir" if args.ai == "lcm" and is_flat_lcm(snapshot) else "openvino"
            if not preflight:
                ensure_runtime(paths,runtime,__file__,sys.argv[1:])
        elif override and not direct:
            ensure_runtime(paths,"core",__file__,sys.argv[1:])
        try:
            from PIL import Image, ImageOps
        except (ImportError,OSError):
            ensure_runtime(paths,"core",__file__,sys.argv[1:])
            from PIL import Image, ImageOps
    except (ImportError,OSError,ValueError) as error:
        parser.error(str(error))
    runtime_seconds = time.perf_counter()-runtime_t
    import production
    import sprite
    story_path = args.story or SOURCE_ROOT/"examples/beacon.json"
    try:
        if args.output is None:
            paths.initialize()
        output_base = args.output or paths.data/"outputs"
    except ValueError as error:
        parser.error(str(error))
    memory = Memory()
    memory.sample()
    story = load_story(story_path, paths)
    extended = "environments" in story
    if args.engine == "auto":
        args.engine = "hybrid" if extended and any("model" in a for a in story["cast"].values()) else "sprite"
    if args.atlas and args.engine != "hybrid":
        parser.error("--atlas cần chế độ hybrid.")
    if (args.engine == "hybrid" or args.ai or ai_auto) and not extended:
        parser.error("Chế độ hybrid và AI cần storyboard có thư viện environments.")
    if (args.ai or ai_auto) and (args.plates or args.engine == "godot"):
        parser.error("--ai dùng với sprite/hybrid và không đi cùng --plates.")
    shots = story["shots"]
    n = len(shots) if args.count is None else args.count
    if not 1 <= n <= 999:
        parser.error("--count phải từ 1 đến 999")
    size = (1080,1920) if args.portrait else (1920,1080)
    frames = [shots[i*len(shots)//n] for i in range(n)]
    if preflight:
        from gpu_ai import generate, BackgroundMiss
        needed = list(dict.fromkeys(s["setting"] for s in frames
                                    if "image" not in story["environments"][s["setting"]]))
        try:
            cached_ai = generate(args.ai,snapshot,story["environments"],needed,size,args.ai_cache,
                                 args.ai_batch,memory.sample,cache_only=True,expected_hash=args.expected_model)
        except (BackgroundMiss,ImportError) as exc:
            miss = str(exc)
            probe = time.perf_counter()
            if not os.environ.get("STORY_GPU_TICKET"):
                ensure_runtime(paths,"cuda",__file__,sys.argv[1:])
            runtime_seconds += time.perf_counter()-probe
    out = (output_base/f"{args.engine}-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:8]}").resolve()
    out.mkdir(parents=True)
    directed = story.get("story_version")==1
    if directed and args.engine in ("godot","hybrid"):
        from story_engine.scenes import direct_rigs
        for frame in frames:
            direct_rigs(frame,story["cast"])
    enhanced = directed or args.match_light or (args.engine == "hybrid" and args.ai == "lightning4")
    job = dict(size_px=size,output=str(out),cast=story["cast"],frames=frames,match_light=enhanced)
    if extended:
        job.update(environments=story["environments"],props=story["props"])
    manifest = out/"job.json"
    manifest.write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding="utf-8")
    start = time.perf_counter()
    extra = dict(runtime_selection_seconds=runtime_seconds,entry_import_seconds=started-_ENTRY,
                 python_start_seconds=_ENTRY-float(os.getenv("STORY_WORKER_CLOCK",_ENTRY)),
                 background_fallback=miss,godot_launches=0,layer_hits=0)
    layer_ids = {}
    batch = None
    if directed and args.engine=="hybrid":
        from story_engine.layer_cache import LayerBatch
        tick = time.perf_counter()
        batch = LayerBatch(args,paths,job)
        extra.update(layer_lookup_seconds=time.perf_counter()-tick,layer_cache=batch.status,
                     layer_requests=batch.count,layer_key=batch.key)
    if batch and batch.layers:
        layer_ids = {k:i for i,k in enumerate(
            ((idx,actor) for idx,s in enumerate(frames) for actor in s["actors"]),1)}
        extra.update(godot_version=batch.version,renderer=args.renderer,renderer_attempts=[],
                     adapter=batch.adapter,worker_msaa=args.msaa,worker_wall_seconds=0,
                     worker_draw_seconds=0,worker_png_seconds=0,layer_hits=batch.count)
    elif args.engine in {"godot","hybrid"}:
        try:
            binary, version = godot_binary(args.godot,paths)
        except ValueError as error:
            parser.error(str(error))
        worker_stage("rendering_character")
        worker_frames = frames
        if directed and args.engine=="hybrid":
            worker_frames = []
            for i,shot in enumerate(frames):
                for name in shot["actors"]:
                    worker_frames.append(dict(shot,actors=[name]))
                    layer_ids[i,name] = len(worker_frames)
        environment = paths.godot_environment(out if args.output else None)
        environment.pop("STORY_GPU_TICKET",None)
        renderer = args.renderer
        if renderer == "auto":
            renderer = "forward_plus" if nvidia_devices() else "gl_compatibility"
        launches = [renderer] if renderer == "gl_compatibility" else [renderer,"gl_compatibility"]
        attempts = []
        worker_start = time.perf_counter()
        for method in launches:
            worker_dir = out/("layers" if args.engine == "hybrid" else "godot-frames")/method
            worker_dir.mkdir(parents=True)
            worker = out/f"worker-job-{method}.json"
            worker.write_text(json.dumps(dict(job,frames=worker_frames,output=str(worker_dir),transparent=args.engine=="hybrid",
                                              msaa=args.msaa),ensure_ascii=False),encoding="utf-8")
            try:
                first_image = worker_dir/"001.png" if method == "forward_plus" else None
                extra["godot_launches"] += 1
                launch_worker([str(binary),"--path",str(SOURCE_ROOT/"godot"),"--rendering-method",method,
                               "--log-file",str(out/f"{method}.log"),"--",str(worker)],
                              600,memory,environment,first_image)
                metrics = json.loads((worker_dir/"worker.json").read_text(encoding="utf-8"))
                if metrics["renderer"] != method:
                    raise ValueError(f"Godot đã chuyển từ {method} sang {metrics['renderer']}.")
                if len(list(worker_dir.glob("*.png"))) != len(worker_frames):
                    raise ValueError(f"Worker không xuất đủ ảnh bằng {method}.")
                with Image.open(worker_dir/"001.png") as sample:
                    extremes = sample.convert("L").getextrema()
                    if args.engine == "hybrid" and sample.mode == "RGBA":
                        low, high = sample.getchannel("A").getextrema()
                        valid_layer = low == 0 and high > 0
                    else:
                        valid_layer = args.engine != "hybrid"
                    if sample.format != "PNG" or sample.size != size or extremes[0] == extremes[1] or not valid_layer:
                        raise ValueError(f"Ảnh smoke test không hợp lệ cho {method}.")
                attempts.append(dict(renderer=method, success=True))
                break
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
                attempts.append(dict(renderer=method, success=False, error=str(error)))
                if method == launches[-1]:
                    raise
        if args.engine == "godot":
            for index in range(1, n+1):
                name = f"{index:03}.png"
                (worker_dir/name).replace(out/name)
            (worker_dir/"worker.json").replace(out/"worker.json")
        executables = [binary]
        sibling = binary.with_name(binary.name.replace("_console.exe",".exe"))
        if sibling != binary and sibling.is_file():
            executables.append(sibling)
        extra.update(godot_version=version, runtime_bytes=sum(p.stat().st_size for p in executables),
                     renderer=metrics["renderer"],renderer_attempts=attempts,adapter=metrics.get("adapter"),
                     worker_msaa=args.msaa,worker_wall_seconds=time.perf_counter()-worker_start,
                     worker_draw_seconds=metrics["draw_seconds"],
                     worker_png_seconds=metrics["png_seconds"],glb_load_ms=metrics.get("glb_load_ms"))
    if args.engine != "godot":
        backgrounds = {}
        settings = list(dict.fromkeys(s["setting"] for s in frames))
        if directed:
            settings = [s for s in settings if "image" not in story["environments"][s]]
            if not settings:
                args.ai = None
        if cached_ai is not None:
            backgrounds, ai_metrics = cached_ai
            extra.update(ai_metrics)
        elif args.ai in GPU_MODELS:
            from gpu_ai import generate
            candidates = [args.ai]
            if ai_auto and args.ai == "lightning4":
                candidates.append("sdxs-cuda")
            failures = []
            selected = args.ai
            for choice in candidates:
                try:
                    model = snapshot if choice == selected else gpu_model(choice,paths=paths)
                    backgrounds, ai_metrics = generate(choice,model,story["environments"],settings,size,
                                                       args.ai_cache or paths.background_roots(args.output)[0],
                                                       args.ai_batch,memory.sample,expected_hash=args.expected_model)
                except (OSError, ValueError, RuntimeError) as error:
                    if not ai_auto:
                        parser.error(str(error))
                    failures.append(dict(profile=choice,error=str(error)))
                    continue
                args.ai = choice
                extra.update(ai_metrics)
                break
            else:
                args.ai = None
            if failures:
                extra["ai_fallbacks"] = failures
        elif args.ai:
            from backgrounds import generate
            compile_cache = paths.ensure("cache")/"openvino"/args.ai/f"threads-{args.ai_threads}"
            backgrounds, ai_metrics = generate(args.ai,snapshot,story["environments"],settings,size,
                                               paths.background_roots(args.output),compile_cache,args.ai_threads,
                                               memory.sample)
            extra.update(ai_profile=args.ai,**ai_metrics)
        if args.plates:
            for setting in settings:
                with Image.open(args.plates/f"{setting}.png") as plate:
                    backgrounds[setting] = ImageOps.fit(plate.convert("RGB"),size)
        compose_seconds = png_seconds = 0.0
        if args.engine=="sprite":
            worker_stage("rendering_character")
        for i,shot in enumerate(frames):
            if args.no_cache:
                sprite.character.cache_clear()
                sprite.backdrop.cache_clear()
                production.scenery.cache_clear()
                production.pose_sprite.cache_clear()
            worker_stage("composing",i)
            tick = time.perf_counter()
            if directed:
                from story_engine.art import compose
                layers = {}
                if args.engine=="hybrid":
                    for name in shot["actors"]:
                        if batch.layers:
                            layers[name] = batch.layers[layer_ids[i,name]]
                            continue
                        with Image.open(worker_dir/f"{layer_ids[i,name]:03}.png") as layer:
                            layers[name] = layer.convert("RGBA")
                        anchors = worker_dir/f"{layer_ids[i,name]:03}.anchors.json"
                        if anchors.is_file():
                            layers[name].info["anchors"] = json.loads(anchors.read_text(encoding="utf-8"))
                frame, audit = compose(job,shot,backgrounds,layers)
                extra.setdefault("layout",[]).append(audit)
            elif args.engine == "hybrid":
                with Image.open(worker_dir/f"{i+1:03}.png") as layer:
                    frame = production.compose(job,shot,backgrounds,layer.convert("RGBA"))
            elif extended:
                frame = production.compose(job,shot,backgrounds)
            else:
                frame = sprite.render(dict(size=size,cast=story["cast"]),shot,i,backgrounds)
            compose_seconds += time.perf_counter()-tick
            tick = time.perf_counter()
            frame.save(out/f"{i+1:03}.png",compress_level=2)
            png_seconds += time.perf_counter()-tick
            memory.sample()
        cache = production.pose_sprite.cache_info() if extended else sprite.character.cache_info()
        extra.update(composition_seconds=compose_seconds,png_seconds=png_seconds,
                     sprite_cache_hits=cache.hits,sprite_cache_requests=cache.hits+cache.misses)
    bg_reused = bool(extra.get("background_cache_hits",0) > 0 and not extra.get("ai_stages"))
    extra["execution"] = ("composition" if batch and batch.layers and not extra.get("ai_stages")
                           else "layers" if batch and batch.key and not batch.layers and not extra.get("ai_stages")
                           else "reused_background" if bg_reused
                           else "full")
    elapsed = time.perf_counter()-start
    hashes = set()
    for i in range(n):
        with Image.open(out/f"{i+1:03}.png") as im:
            im.load()
            darkest, brightest = im.convert("L").getextrema()
            if im.format != "PNG" or im.size != size or darkest == brightest:
                raise ValueError(f"Ảnh {i+1} sai kích thước, định dạng hoặc trống.")
            hashes.add(hashlib.sha256(im.tobytes()).digest())
    if batch and not batch.layers:
        batch.save(worker_dir,binary,version,metrics)
        extra["layer_cache"] = batch.status
    report = dict(engine=args.engine,frames=n,size=size,render_seconds=round(elapsed,3),
                  seconds_per_frame=round(elapsed/n,4),unique_images=len(hashes),
                  cached=args.engine=="sprite" and not args.no_cache,plates=str(args.plates) if args.plates else None,
                  wall_seconds=time.perf_counter()-started, failure_rate=0,
                  sampled_peak_rss_bytes=memory.peak, **({"peak_vram_bytes": None} | extra))
    if ai_auto:
        report["ai_auto_selected"] = args.ai or "offline"
    if extended and not args.project_worker:
        production.contact_sheet(out,frames)
    if args.atlas:
        production.sprite_sheet(worker_dir,out,frames)
    (out/"output-manifest.json").write_text(json.dumps([
        dict(scene=shot.get("id",i+1),image=f"{i+1:03}.png",caption=shot["caption"],engine=args.engine)
        for i,shot in enumerate(frames)],ensure_ascii=False,indent=2),encoding="utf-8")
    report["worker_cpu_seconds"] = time.process_time()
    report["until_report_seconds"] = time.perf_counter()-_ENTRY
    (out/"benchmark.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    if args.ai and report.get("ai_inference_seconds",0)>0:
        from story_engine.project import write_json
        write_json(paths.ensure("cache/inference")/(args.ai+".json"),
                   dict(backend=args.ai,model_fingerprint=report["model_fingerprint"],
                        time=datetime.now().astimezone().isoformat(),report=str(out/"benchmark.json")))
    print(out)
    print(json.dumps(report))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
