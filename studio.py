"""CLI dựng truyện và đo thời gian xuất toàn bộ lô PNG."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from uuid import uuid4

from dependencies import MODELS, godot_binary, is_flat_lcm, model_path, nvidia_devices
from paths import PathManager, SOURCE_ROOT


def launch_worker(command, timeout, memory, environment):
    with subprocess.Popen(command, env=environment) as process:
        deadline = time.monotonic()+timeout
        while True:
            memory.sample()
            code = process.poll()
            if code is not None:
                if code:
                    raise subprocess.CalledProcessError(code,command)
                return
            if time.monotonic() >= deadline:
                process.kill()
                process.wait()
                raise subprocess.TimeoutExpired(command,timeout)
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
    if not 1 <= len(cast) <= 3 or not data["shots"]:
        raise ValueError("Cần 1–3 nhân vật và ít nhất một cảnh.")
    for actor in cast.values():
        if not {"species", "coat", "scarf"} <= actor.keys() or actor["species"] not in {"fox","bear","rabbit"}:
            raise ValueError("Hồ sơ nhân vật không hợp lệ.")
        if not all(re.fullmatch(r"#[0-9a-fA-F]{6}", actor[key]) for key in ("coat","scarf")):
            raise ValueError("Màu nhân vật phải có dạng #RRGGBB.")
    for shot in data["shots"]:
        actors = shot["actors"]
        if not actors or len(set(actors)) != len(actors) or not set(actors) <= cast.keys():
            raise ValueError("Danh sách nhân vật trong cảnh không hợp lệ.")
        if shot["setting"] not in data.get("environments", sprite.PALETTES) or shot["prop"] not in data.get("props", {"map","tower","lantern"}):
            raise ValueError("Bối cảnh hoặc đạo cụ chưa được hỗ trợ.")
        if "environments" in data and (shot["camera"] not in production.CAMERAS or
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
            if "image" in entry:
                entry["image"] = production.asset_file(paths.asset(path,entry["image"],category),".png")
    return data


def main():
    started = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=["sprite","godot","hybrid","auto","doctor","runtime"])
    parser.add_argument("--story", type=Path)
    parser.add_argument("--count", type=int, help="Số ảnh. Mặc định mỗi cảnh một ảnh.")
    parser.add_argument("--portrait", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--godot", default=os.environ.get("GODOT_BIN"))
    parser.add_argument("--plates", type=Path, help="Thư mục nền PNG theo tên setting")
    parser.add_argument("--ai", choices=MODELS)
    parser.add_argument("--ai-threads", type=int, choices=range(1,65), default=4)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--renderer", choices=["auto","gl_compatibility","forward_plus"], default="auto")
    parser.add_argument("--atlas", action="store_true", help="Xuất atlas RGBA từ lớp nhân vật Godot của lô hybrid")
    parser.add_argument("--no-cache", action="store_true", help="Đo lại chi phí dựng từng lớp sprite")
    parser.add_argument("--prepare", action="store_true", help="Tạo venv kế thừa cho lệnh runtime")
    parser.add_argument("--base-python", type=Path, help="Python gốc dùng với runtime --prepare")
    args = parser.parse_args()
    try:
        paths = PathManager()
    except ValueError as error:
        parser.error(str(error))
    if args.engine == "doctor":
        from doctor import report
        report(paths,args.story,args.godot,args.ai,args.model)
        return
    from python_runtime import ensure_runtime, inventory, prepare
    if args.engine=="runtime":
        try:
            if args.prepare:
                print(prepare(paths,args.base_python))
            else:
                print(json.dumps(inventory(paths),ensure_ascii=False,indent=2))
        except (ValueError,subprocess.SubprocessError) as error:
            parser.error(str(error))
        return
    try:
        if args.ai:
            snapshot = model_path(args.ai,args.model,paths,check_runtime=False)
            runtime = "lcm-ir" if args.ai == "lcm" and is_flat_lcm(snapshot) else "openvino"
            ensure_runtime(paths,runtime,__file__,sys.argv[1:])
        elif os.getenv("STORYIMAGESTUDIO_PYTHON"):
            ensure_runtime(paths,"core",__file__,sys.argv[1:])
        try:
            from PIL import Image, ImageOps
        except (ImportError,OSError):
            ensure_runtime(paths,"core",__file__,sys.argv[1:])
            from PIL import Image, ImageOps
    except (ImportError,OSError,ValueError) as error:
        parser.error(str(error))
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
    if (args.engine == "hybrid" or args.ai) and not extended:
        parser.error("Chế độ hybrid và AI cần storyboard có thư viện environments.")
    if args.ai and (args.plates or args.engine == "godot"):
        parser.error("--ai dùng với sprite/hybrid và không đi cùng --plates.")
    shots = story["shots"]
    n = len(shots) if args.count is None else args.count
    if not 1 <= n <= 999:
        parser.error("--count phải từ 1 đến 999")
    size = (1080,1920) if args.portrait else (1920,1080)
    frames = [shots[i*len(shots)//n] for i in range(n)]
    if args.engine in {"godot","hybrid"}:
        try:
            binary, version = godot_binary(args.godot,paths)
        except ValueError as error:
            parser.error(str(error))
    out = (output_base/f"{args.engine}-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:8]}").resolve()
    out.mkdir(parents=True)
    job = dict(size_px=size,output=str(out),cast=story["cast"],frames=frames)
    if extended:
        job.update(environments=story["environments"],props=story["props"])
    manifest = out/"job.json"
    manifest.write_text(json.dumps(job,ensure_ascii=False,indent=2),encoding="utf-8")
    start = time.perf_counter()
    extra = {}
    if args.engine in {"godot","hybrid"}:
        worker_dir = out/"layers" if args.engine == "hybrid" else out
        environment = paths.godot_environment(out if args.output else None)
        worker_dir.mkdir(exist_ok=True)
        worker = out/"worker-job.json"
        worker.write_text(json.dumps(dict(job,output=str(worker_dir),transparent=args.engine=="hybrid"),
                                     ensure_ascii=False),encoding="utf-8")
        renderer = args.renderer
        if renderer == "auto":
            renderer = "forward_plus" if nvidia_devices() else "gl_compatibility"
        launches = [renderer] if renderer == "gl_compatibility" else [renderer,"gl_compatibility"]
        for method in launches:
            try:
                launch_worker([str(binary),"--path",str(SOURCE_ROOT/"godot"),"--rendering-method",method,
                               "--log-file",str(out/f"{method}.log"),"--",str(worker)],
                              600,memory,environment)
                metrics = json.loads((worker_dir/"worker.json").read_text(encoding="utf-8"))
                break
            except (OSError, subprocess.SubprocessError):
                if method == launches[-1]:
                    raise
        executables = [binary]
        sibling = binary.with_name(binary.name.replace("_console.exe",".exe"))
        if sibling != binary and sibling.is_file():
            executables.append(sibling)
        extra.update(godot_version=version, runtime_bytes=sum(p.stat().st_size for p in executables),
                     renderer=metrics["renderer"],worker_draw_seconds=metrics["draw_seconds"],
                     worker_png_seconds=metrics["png_seconds"])
    if args.engine != "godot":
        backgrounds = {}
        settings = {s["setting"] for s in frames}
        if args.ai:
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
        for i,shot in enumerate(frames):
            if args.no_cache:
                sprite.character.cache_clear()
                sprite.backdrop.cache_clear()
                production.scenery.cache_clear()
                production.pose_sprite.cache_clear()
            tick = time.perf_counter()
            if args.engine == "hybrid":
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
    elapsed = time.perf_counter()-start
    hashes = set()
    for i in range(n):
        with Image.open(out/f"{i+1:03}.png") as im:
            im.load()
            darkest, brightest = im.convert("L").getextrema()
            if im.format != "PNG" or im.size != size or darkest == brightest:
                raise ValueError(f"Ảnh {i+1} sai kích thước, định dạng hoặc trống.")
            hashes.add(hashlib.sha256(im.tobytes()).digest())
    report = dict(engine=args.engine,frames=n,size=size,render_seconds=round(elapsed,3),
                  seconds_per_frame=round(elapsed/n,4),unique_images=len(hashes),
                  cached=args.engine=="sprite" and not args.no_cache,plates=str(args.plates) if args.plates else None,
                  wall_seconds=time.perf_counter()-started, failure_rate=0,
                  sampled_peak_rss_bytes=memory.peak, peak_vram_bytes=None, **extra)
    if extended:
        production.contact_sheet(out,frames)
    if args.atlas:
        production.sprite_sheet(worker_dir,out,frames)
    (out/"output-manifest.json").write_text(json.dumps([
        dict(scene=shot.get("id",i+1),image=f"{i+1:03}.png",caption=shot["caption"],engine=args.engine)
        for i,shot in enumerate(frames)],ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"benchmark.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(out)
    print(json.dumps(report))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
