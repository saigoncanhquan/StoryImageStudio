"""Tiến trình CUDA riêng. Chỉ đọc model cục bộ và ghi staging của phiên."""
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import threading
import time

from .gpu_protocol import VERSION, identity, packet, receive, validate
from .model_cache import model_fingerprint
from dependencies import gpu_model
from gpu_ai import CudaImageEngine


def main():
    env = json.loads(os.environ.pop("STORY_GPU_SERVICE"))
    root = Path(env["root"])
    folder = root/env["channel"]
    secret = bytes.fromhex(env["secret"])
    session = env["session"]
    hello = dict(session=session, version=VERSION, pid=os.getpid(), channel=env["channel"])
    stopped = threading.Event()

    def heartbeat():
        while not stopped.wait(.25):
            if (folder/"cancel").exists():
                packet(folder/"cancelled", secret, hello)
                return
            packet(folder/"pulse", secret, dict(hello, tick=time.monotonic()))

    monitor = threading.Thread(target=heartbeat, daemon=True)
    monitor.start()
    packet(folder/"ready", secret, hello)
    engine = None
    resident = None
    generation = -1
    try:
        while True:
            if (folder/"shutdown").exists():
                if engine is not None:
                    engine.close()
                    engine = None
                packet(folder/"bye", secret, hello)
                return
            msg = receive(folder/"command", secret)
            if msg is None:
                time.sleep(.035)
                continue
            (folder/"command").unlink()
            validate(msg, {"session":session})
            if msg["generation"] <= generation:
                raise ValueError("Lặp yêu cầu GPU.")
            generation = msg["generation"]
            job = root/msg["job"]
            token = identity(msg)
            try:
                if job.is_symlink() or job.resolve().parent!=root.resolve():
                    raise ValueError("Sai staging.")
                backend = msg["backend"]
                model = gpu_model(backend)
                versions = {k:metadata.version(k) for k in ("torch","diffusers","transformers")}
                if versions!=msg["runtime"] or model_fingerprint(model.path,model.files)!=msg["model"]:
                    raise ValueError("Model hoặc runtime đã đổi.")
                config = (backend,msg["model"],msg["batch"])
                warm = engine is not None
                if warm and resident!=config:
                    raise ValueError("Phải giải phóng model cũ trước khi đổi.")
                if not warm:
                    engine = CudaImageEngine(model,backend,msg["batch"])
                    resident = config
                cuda = engine.torch.cuda
                if warm:
                    cuda.reset_peak_memory_stats(engine.device)
                packet(job/"running", secret, dict(id=token))
                stages, hashes = [], []
                encode = 0.
                for images, seconds in engine.batches(msg["inputs"],tuple(msg["dimensions"])):
                    if (folder/"cancel").exists() or time.monotonic() >= msg["deadline"]:
                        raise TimeoutError("GPU đã hủy hoặc hết hạn.")
                    start = time.monotonic()
                    for image in images:
                        target = job/f"{len(hashes)}.png"
                        with target.open("xb") as stream:
                            image.save(stream,format="PNG",compress_level=2)
                        hashes.append(hashlib.sha256(target.read_bytes()).hexdigest())
                    encode += time.monotonic()-start
                    stages.append(dict(images=len(images), inference_seconds=seconds))
                metrics = engine.metrics()
                if warm:
                    metrics.update(runtime_import_seconds=0.,model_loading_seconds=0.)
                metrics.update(gpu_resident_hit=warm, gpu_service_pid=os.getpid(),
                               gpu_staging_seconds=encode, gpu_allocated=cuda.memory_allocated(engine.device),
                               gpu_reserved=cuda.memory_reserved(engine.device))
                packet(job/"result", secret, dict(id=token,metrics=metrics,stages=stages,sha=hashes))
            except Exception as exc:
                packet(job/"result", secret, dict(id=token,error=f"{type(exc).__name__}: {str(exc)[:500]}"))
                return
    finally:
        stopped.set()
        monitor.join(timeout=1)
        if engine is not None:
            engine.close()


if __name__ == "__main__":
    main()
