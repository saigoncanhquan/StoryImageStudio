"""So sánh Real-ESRGAN Vulkan với Lanczos tại cùng kích thước đích."""
import argparse
import json
import re
import subprocess
import time
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw

from paths import PathManager

MODEL = "realesrgan-x4plus-anime"


def upscale_engine(paths, custom=None):
    candidates = ([custom] if custom else [root/"tools/realesrgan/realesrgan-ncnn-vulkan.exe"
                                          for root in (paths.data, paths.source)])
    for candidate in candidates:
        path = candidate.resolve()
        if path.is_file() and all((path.parent/"models"/f"{MODEL}.{suffix}").is_file()
                                  for suffix in ("param", "bin")):
            return path
    raise ValueError(f"Thiếu Real-ESRGAN Vulkan và bộ {MODEL} trong models cạnh EXE. Xem DOWNLOADS.md.")


def compare(binary, inputs, output, tile=0, gpu=None, factor=2):
    output.mkdir(parents=True, exist_ok=False)
    sources = output/"input"
    sources.mkdir()
    lanczos = output/"lanczos"
    lanczos.mkdir()
    attempts = []
    sizes = {}
    captions = {}
    for index, source in enumerate(inputs, 1):
        name = f"{index:03}.png"
        with Image.open(source) as image:
            rgb = image.convert("RGB")
        sizes[name] = (rgb.width*factor, rgb.height*factor)
        captions[name] = source.name
        rgb.save(sources/name, compress_level=2)
    started = time.perf_counter()
    resize_seconds = encoding_seconds = 0.0
    for name, size in sizes.items():
        with Image.open(sources/name) as image:
            image.load()
            tick = time.perf_counter()
            resized = image.resize(size, Image.Resampling.LANCZOS)
            resize_seconds += time.perf_counter()-tick
        tick = time.perf_counter()
        resized.save(lanczos/name, compress_level=2)
        encoding_seconds += time.perf_counter()-tick
    lanczos_wall = time.perf_counter()-started
    started = time.perf_counter()
    commands = [tile, *(value for value in (256,128,64,32) if not tile or value < tile)]
    failure = 1.0
    for current in commands:
        ai = output/f"realesrgan-tile-{current or 'auto'}"
        ai.mkdir()
        command = [str(binary), "-i", str(sources), "-o", str(ai), "-m", str(binary.parent/"models"),
                   "-n", MODEL, "-s", "4", "-t", str(current), "-f", "png"]
        if gpu is not None:
            command.extend(["-g", str(gpu)])
        tick = time.perf_counter()
        result = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=600)
        log = result.stdout+result.stderr
        (ai/"worker.log").write_text(log, encoding="utf-8")
        valid = 0
        for name, size in sizes.items():
            try:
                with Image.open(ai/name) as image:
                    expected = tuple(dimension*4//factor for dimension in size)
                    low, high = image.convert("L").getextrema()
                    valid += image.format == "PNG" and image.size == expected and low != high
            except OSError:
                continue
        failure = 1-valid/len(sizes)
        attempts.append(dict(tile=current, exit_code=result.returncode, failure_rate=failure,
                             worker_seconds=time.perf_counter()-tick))
        if result.returncode == 0 and not failure:
            break
        if not re.search(r"alloc|memory|heap", log, re.I):
            break
    if result.returncode or failure:
        raise ValueError(f"Real-ESRGAN không xuất lô PNG hợp lệ. Xem {ai/'worker.log'}.")
    fitted = output/"realesrgan-fitted"
    fitted.mkdir()
    final_resize = final_png = 0.0
    for name, size in sizes.items():
        with Image.open(ai/name) as image:
            image.load()
            tick = time.perf_counter()
            resized = image.resize(size, Image.Resampling.LANCZOS) if image.size != size else image.copy()
            final_resize += time.perf_counter()-tick
        tick = time.perf_counter()
        resized.save(fitted/name, compress_level=2)
        final_png += time.perf_counter()-tick
    ai_wall = time.perf_counter()-started
    # Hai crop cùng tọa độ để nhìn chi tiết và viền ở kích thước xem thực.
    sheet = Image.new("RGB", (840, (min(len(sizes), 8)*230)+30), "#1e2328")
    painter = ImageDraw.Draw(sheet)
    painter.text((12,8), "Lanczos", fill="white")
    painter.text((432,8), "Real-ESRGAN x4 anime", fill="white")
    for index, (name, size) in enumerate(list(sizes.items())[:8]):
        width, height = min(404,size[0]), min(200,size[1])
        x, y = (size[0]-width)//2,(size[1]-height)//2
        for column, directory in enumerate((lanczos, fitted)):
            left, top = 12+column*420, 30+index*230
            with Image.open(directory/name) as image:
                sheet.paste(image.crop((x,y,x+width,y+height)), (left,top))
            painter.text((left,top+204), captions[name], fill="white")
    sheet.save(output/"comparison.jpg", quality=94)
    return dict(inputs=len(sizes), target_scale=factor, model=MODEL, gpu_index=gpu,
                lanczos=dict(resize_seconds=resize_seconds,png_seconds=encoding_seconds,wall_seconds=lanczos_wall),
                realesrgan=dict(attempts=attempts,resize_seconds=final_resize,png_seconds=final_png,
                                 wall_seconds=ai_wall, failure_rate=failure))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path, nargs="+")
    parser.add_argument("--exe", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--tile", type=int, default=0)
    parser.add_argument("--gpu", type=int)
    parser.add_argument("--factor", type=int, choices=(2,3,4), default=2)
    args = parser.parse_args()
    if args.tile != 0 and args.tile < 32:
        parser.error("--tile cần bằng 0 (tự động) hoặc từ 32.")
    paths = PathManager()
    output = (args.output or paths.data/"outputs"/f"upscale-{uuid4().hex[:8]}").resolve()
    try:
        report = compare(upscale_engine(paths,args.exe), args.images,output,args.tile,args.gpu,args.factor)
        (output/"benchmark.json").write_text(json.dumps(report,indent=2), encoding="utf-8")
        print(output)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
