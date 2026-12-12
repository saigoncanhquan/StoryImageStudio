"""Đo từng cấu hình trên cùng hai storyboard và duyệt ảnh Phase 4.2."""
import argparse
from pathlib import Path
import time

from benchmark_visual import STORIES, frame, sheet
from dependencies import nvidia_devices
from doctor import windows_hardware
from story_engine.director import read
from story_engine.project import Project, write_json
from story_engine.registry import Registry

CONFIGS = {
    "sprite":("sprite","gl_compatibility","offline"),
    "hybrid":("hybrid","gl_compatibility","offline"),
    "forward":("hybrid","forward_plus","offline"),
    "sdxs":("sprite","gl_compatibility","sdxs-cuda"),
    "lightning":("sprite","gl_compatibility","lightning4"),
    "hybrid-sdxs":("hybrid","gl_compatibility","sdxs-cuda"),
    "hybrid-lightning":("hybrid","gl_compatibility","lightning4"),
}
BINDINGS = {
    "lantern":{"characters.mi":"deer","characters.bac":"husky","characters.nau":"fox"},
    "tower":{"characters.an":"knight","characters.linh":"rogue","characters.tien_may":"mage","props.key":"key1"},
}
REVIEW = {"lantern":["s04","s15","s20","s28"],"tower":["s05","s21","s28"]}
METRICS = ("adapter","renderer","worker_wall_seconds","wall_seconds","model_loading_seconds",
           "runtime_import_seconds","model_compilation_seconds","ai_inference_seconds",
           "first_inference_seconds","composition_seconds","background_cache_hits",
           "background_cache_requests","sampled_peak_rss_bytes","peak_vram_bytes","model_fingerprint_seconds")


def compare(project, baseline, side, destination):
    before = Project.load(baseline)
    story = project.root.name
    board = project.data["storyboard"]
    if before.data["storyboard"]["scenes"] != board["scenes"]:
        raise ValueError("Storyboard khác baseline.")
    ids = [scene["id"] for scene in board["scenes"]]
    for label,selected in (("all",ids),("review",REVIEW[story])):
        files = [frame(p,side,sid) for sid in selected for p in (before,project)]
        portrait = side=="portrait"
        columns = (10 if portrait else 6) if label=="all" else (len(files) if portrait else 2)
        sheet(files,destination/f"{story}-{side}-{label}.jpg",columns,portrait)


def measure(project,portrait):
    start = time.perf_counter()
    run = project.render(portrait,timeout=1800)
    elapsed = time.perf_counter()-start
    report = run["report"]
    if report.get("renderer",run["settings"]["renderer"])!=run["settings"]["renderer"]:
        raise ValueError("Renderer thực tế đã fallback.")
    audit = project.technical(portrait)
    if not audit["passed"] or len(run["ready"])!=30:
        raise ValueError(audit["errors"])
    start = time.perf_counter()
    cached = project.render(portrait,timeout=300)
    return dict(**{key:report.get(key) for key in METRICS},total_seconds=elapsed,
                cache_seconds=time.perf_counter()-start,cache_hits=len(cached["ready"])-len(cached["rendered"]),
                frames=len(run["ready"]),sheet=run["sheet"],warnings=audit["warnings"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--manifest",type=Path,required=True)
    parser.add_argument("--before-sprite",type=Path)
    parser.add_argument("--before-hybrid",type=Path)
    args = parser.parse_args()
    pack = Registry(args.manifest)
    devices = nvidia_devices()
    rtx = any("RTX 3060" in device["name"] for device in devices)
    args.out.mkdir(parents=True)
    results = dict(host=windows_hardware(),nvidia=devices,rtx3060=rtx,runs={})
    output = args.out/"results.json"
    for name,(engine,renderer,ai) in CONFIGS.items():
        rows = results["runs"][name] = {}
        directory = args.out/name
        baseline = args.before_hybrid if engine=="hybrid" else args.before_sprite
        if not rtx and (ai!="offline" or renderer=="forward_plus"):
            rows.update(status="not_run",reason="Máy đo thiếu RTX 3060.")
            continue
        for story,bindings in BINDINGS.items():
            settings = dict(engine=engine,renderer=renderer,ai=ai)
            board = read(STORIES/(story+".json"))
            if engine=="hybrid":
                project = pack.create(directory/story,board,bindings,**settings)
            else:
                project = Project.create(directory/story,board,**settings)
            for side in ("wide","portrait"):
                key = story+"-"+side
                try:
                    rows[key] = measure(project,side=="portrait")
                    if baseline:
                        compare(project,baseline/story,side,directory)
                    print(name,key,rows[key]["total_seconds"],flush=True)
                except (ValueError,OSError,KeyError) as error:
                    rows[key] = dict(status="failed",error=str(error))
                    print(name,key,error,flush=True)
                write_json(output,results)
    write_json(output,results)
    if any(row.get("status")=="failed" for group in results["runs"].values()
           for row in group.values() if isinstance(row,dict)):
        raise SystemExit(1)


if __name__=="__main__":
    main()
