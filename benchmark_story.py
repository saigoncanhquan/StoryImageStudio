"""Nghiệm thu Phase 4 với cache độc lập và 50 mô tả khác nhau."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

from PIL import Image

from paths import PathManager

PLACES = [
    "mossy watermill by a copper forest", "floating bamboo fish market",
    "abandoned blue railway station", "vine covered glass greenhouse",
    "honeycomb bakery with a brick oven", "alpine meadow below a red cable car",
    "village of white clay domes", "lily pond beside a tea pavilion",
    "open air observatory on a volcano", "lavender orchard with a canvas swing",
]
VIEWS = ["front plaza in golden morning haze", "side alley after gentle rain",
         "view from the gate with paper lanterns at dusk",
         "terrace overlooking a valley at noon", "snowy entrance under a full moon"]


def cold_sdxs(out):
    from dependencies import gpu_model
    from gpu_ai import generate
    from python_runtime import ensure_runtime
    paths = PathManager()
    model = gpu_model("sdxs-cuda", paths=paths)
    ensure_runtime(paths, "cuda", __file__, sys.argv[1:])
    out.mkdir(parents=True)
    cache = out/"cache"
    cache.mkdir()
    prompts = [f"Children's book illustration of {place}, {view}, empty foreground, gouache"
               for place in PLACES for view in VIEWS]
    requests = {f"{i:03}": dict(prompt=p, seed=40936) for i,p in enumerate(prompts, 1)}
    if len(set(prompts)) != 50 or any(cache.iterdir()):
        raise ValueError("Cần 50 prompt khác nhau và cache trống.")
    tick = time.perf_counter()
    images, report = generate("sdxs-cuda", model, requests, list(requests), None, cache,
                              0, lambda: None, (512,512), (1,5,10,20,50))
    def fingerprint(im):
        if im.size != (512,512) or im.mode != "RGB" or len(set(im.convert("L").getextrema())) < 2:
            raise ValueError("Nền lỗi.")
        return hashlib.sha256(im.tobytes()).hexdigest()
    hashes = {k:fingerprint(im) for k,im in images.items()}
    disk = []
    for path in cache.glob("*.png"):
        with Image.open(path) as im:
            disk.append(fingerprint(im))
    count = sum(stage["images"] for stage in report["ai_stages"])
    if (report["background_cache_hits"] or count != 50 or len(set(disk)) != 50
            or sorted(disk) != sorted(hashes.values())):
        raise ValueError("Số ảnh sinh, ảnh cache và mã băm không khớp.")
    report.update(verified_seconds=time.perf_counter()-tick, prompts=requests, pixel_sha256=hashes,
                  generated=count, unique_cache_png=len(set(disk)), initial_cache_count=0)
    sheet = Image.new("RGB",(1600,800))
    for i, k in enumerate(requests):
        sheet.paste(images[k].resize((160,160)), (i%10*160,i//10*160))
    sheet.save(out/"contact.jpg",quality=94)
    (out/"benchmark.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(report["to_checkpoint_seconds"], count, len(set(disk)))


def stories(out,profile):
    from story_engine.project import Project,read,write_json
    from paths import SOURCE_ROOT
    out.mkdir(parents=True)
    reports = []
    for name in ("lantern","garden","letter"):
        board = read(SOURCE_ROOT/f"examples/stories/{name}.json")
        project = Project.create(out/name,board,profile=profile)
        for portrait in (False,True):
            data = project.render(portrait)
            result = data["report"]
            layout = result.pop("layout",[])
            warnings = {row["scene"]:row["warnings"] for row in layout if row["warnings"]}
            if data["ready"]!=[s["id"] for s in board["scenes"]] or result["frames"]!=30:
                raise ValueError("Thiếu cảnh hoặc không đúng thứ tự.")
            data.update(story=name,warnings=warnings,cameras=sorted({s["camera"] for s in board["scenes"]}))
            reports.append(data)
            write_json(out/"benchmark.json",reports)
            print(name,data["orientation"],data["settings"],data["seconds"],result["unique_images"],
                  data["near"],warnings,flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--stories",choices=("LITE","FAST","QUALITY"))
    args = parser.parse_args()
    if args.stories:
        stories(args.output,args.stories)
    else:
        cold_sdxs(args.output)
