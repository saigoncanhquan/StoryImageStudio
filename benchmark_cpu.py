"""Benchmark CPU offline. Các mốc lô dùng chung một tiến trình và pipeline."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

from PIL import Image, ImageDraw, ImageOps
from cpu_ai import CpuImageEngine
from dependencies import model_path
from paths import PathManager
from studio import Memory


def prompts(paths):
    story = json.loads((paths.source/"examples/production.json").read_text(encoding="utf-8"))
    for light in ("", ", a passing rain shower and reflections"):
        for item in story["environments"].values():
            yield item["prompt"]+light,item["seed"]+int(bool(light))*100


def run(model, profile, threads, cache, cases, target=None):
    start = time.perf_counter()
    memory = Memory()
    memory.sample()
    engine = CpuImageEngine(model,profile,threads,cache,reuse_embeddings=cache is not None)
    memory.sample()
    initialization = time.perf_counter()-start
    rows, checkpoints = [], {}
    if target:
        target.mkdir()
    for index,(prompt,seed) in enumerate(cases,1):
        image, stages = engine.render(prompt,seed)
        tick = time.perf_counter()
        hd = ImageOps.fit(image,(1920,1080),method=Image.Resampling.LANCZOS)
        upscale = time.perf_counter()-tick
        memory.sample()
        tick = time.perf_counter()
        if target:
            image.save(target/f"{index:03}.png")
            if index == 1:
                hd.save(target/"sample-fullhd.png")
        rows.append(dict(prompt=prompt,seed=seed,**stages,upscale=upscale,png=time.perf_counter()-tick))
        if index in (1,5,10,20):
            checkpoints[str(index)] = time.perf_counter()-start
    result = dict(profile=profile,threads=threads,compiled_cache=str(cache) if cache else None,
                  initialization_seconds=initialization, model_loading_seconds=engine.load_seconds,
                  runtime_import_seconds=engine.runtime_import_seconds,
                  compiled_cache_hits=engine.compiled_cache_hits,
                  model_compilation_seconds=engine.compile_seconds,scheduler=engine.scheduler_name,
                  cold_first_image_seconds=checkpoints["1"],
                  warm_inference_median_seconds=statistics.median([row["inference"] for row in rows[1:]]) if len(rows)>1 else None,
                  peak_rss_sampled_bytes=memory.peak, check_points_seconds=checkpoints,
                  stage_totals_seconds={k:sum(row.get(k,0) for row in rows)
                                        for k in ("text_encoder","unet","vae_decoder","upscale","png","inference")},
                  images=rows,total_seconds=time.perf_counter()-start)
    if cache is not None:
        info = engine.encode.cache_info()
        tick = time.perf_counter()
        engine.encode(prompt)
        result["embedding_probe"] = {"hit":engine.encode.cache_info().hits==info.hits+1,
                                     "lookup_seconds":time.perf_counter()-tick}
    print(json.dumps({k:v for k,v in result.items() if k!="images"}),flush=True)
    return result


def contact_sheet(folder,count):
    sheet=Image.new("RGB",(1000,220*((count+4)//5)),"#242b32")
    draw=ImageDraw.Draw(sheet)
    for index in range(count):
        with Image.open(folder/f"{index+1:03}.png") as image:
            thumb=ImageOps.contain(image,(190,190))
            x,y=index%5*200,index//5*220
            sheet.paste(thumb,(x+5,y))
        draw.text((x+6,y+195),f"{index+1:02}",fill="white")
    sheet.save(folder/"contact-sheet.jpg",quality=92)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",choices=("sdxs","lcm"),default="sdxs")
    parser.add_argument("--output",type=Path)
    parser.add_argument("--count",type=int,choices=(1,2,5,10,20),default=20)
    parser.add_argument("--threads",type=int,choices=(1,2,3,4))
    parser.add_argument("--compare",action="store_true")
    parser.add_argument("--trial",action="store_true",help=argparse.SUPPRESS)
    args=parser.parse_args()
    paths=PathManager()
    output=args.output or paths.ensure("outputs")/f"cpu-ai-{args.profile}-{datetime.now():%Y%m%d-%H%M%S}"
    output.mkdir(parents=True)
    model=model_path(args.profile,paths=paths,check_runtime=False)
    cases=list(prompts(paths))
    if args.trial:
        result=run(model,args.profile,args.threads,None,cases[:args.count])
        (output/"trial.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        return
    comparisons=[]
    selected=args.threads
    if args.compare:
        for threads in (None,1,2,4):
            folder=output/f"trial-{threads or 'auto'}"
            cmd=[sys.executable,__file__,"--profile",args.profile,"--trial","--count","2",
                 "--output",str(folder)]
            if threads:
                cmd.extend(("--threads",str(threads)))
            subprocess.run(cmd,check=True)
            comparisons.append(json.loads((folder/"trial.json").read_text(encoding="utf-8")))
            (output/"trials.json").write_text(json.dumps(comparisons,indent=2),encoding="utf-8")
        selected=min(comparisons,key=lambda row:row["warm_inference_median_seconds"])["threads"]
    cache=paths.ensure("cache")/"openvino"/args.profile/f"threads-{selected or 'auto'}"
    campaign=run(model,args.profile,selected,cache,cases[:args.count],output/"plates")
    contact_sheet(output/"plates",args.count)
    compile_warm = None
    if args.compare:
        import gc
        gc.collect()
        compile_warm = run(model,args.profile,selected,cache,cases[:1])
    report=dict(compared=comparisons,campaign=campaign,compile_cache_reuse=compile_warm)
    (output/"benchmark.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(output.resolve())


if __name__=="__main__":
    main()
