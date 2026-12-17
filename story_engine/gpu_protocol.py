"""IPC cục bộ, JSON giới hạn kích thước và xác thực theo phiên."""
import hashlib
import hmac
from io import BytesIO
import json
import os
from pathlib import Path
import re
import time
from uuid import uuid4

VERSION = 1
LIMIT = 1024 * 1024
ENV = "STORY_GPU_TICKET"
FIELDS = ("version", "session", "generation", "revision", "job", "request", "deadline",
          "backend", "model", "runtime", "dimensions", "batch", "keys")


def packet(path, secret, value):
    raw = json.dumps(value, allow_nan=False, separators=(",", ":")).encode()
    if len(raw) > LIMIT:
        raise ValueError("GPU IPC quá lớn.")
    tmp = path.with_suffix("." + uuid4().hex)
    try:
        with tmp.open("xb") as stream:
            stream.write(hmac.digest(secret, raw, "sha256") + raw)
        for attempt in range(5):
            try:
                tmp.replace(path)
                break
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(.01)
    finally:
        tmp.unlink(missing_ok=True)


def receive(path, secret):
    for attempt in range(5):
        try:
            with path.open("rb") as stream:
                data = stream.read(LIMIT+33)
            break
        except FileNotFoundError:
            return None
        except PermissionError:
            # Windows có thể đang thay bản tin heartbeat đúng lúc mở.
            if attempt == 4:
                raise
            time.sleep(.01)
    if len(data) > LIMIT+32 or not hmac.compare_digest(data[:32], hmac.digest(secret, data[32:], "sha256")):
        raise ValueError("Sai xác thực GPU IPC.")
    value = json.loads(data[32:])
    if not isinstance(value, dict):
        raise ValueError("Sai dữ liệu GPU.")
    return value


def identity(msg):
    return {key: msg[key] for key in FIELDS}


def validate(msg, ticket):
    if (msg["version"] != VERSION or any(msg[key] != val for key,val in ticket.items())
            or not all(re.fullmatch("[a-f0-9]{32}", msg[k]) for k in ("session","job","request"))
            or not time.monotonic() < msg["deadline"] <= time.monotonic()+3601
            or msg["backend"] not in ("sdxs-cuda","lightning4")
            or msg["dimensions"] not in ([[512,512]] if msg["backend"]=="sdxs-cuda"
                                        else [[1344,768],[768,1344],[1024,1024]])
            or type(msg["batch"]) is not int or not 0 <= msg["batch"] <= 32
            or not 0 < len(msg["keys"]) == len(msg["inputs"]) <= 256):
        raise ValueError("Yêu cầu GPU hết hạn hoặc không hợp lệ.")
    for item, key in zip(msg["inputs"], msg["keys"]):
        if (not isinstance(item, list) or len(item)!=2 or not isinstance(item[0],str)
                or type(item[1]) is not int or len(item[0]) > 16384):
            raise ValueError("Sai prompt hoặc seed.")
        value = [2,msg["backend"],msg["model"],msg["runtime"],msg["dimensions"],msg["batch"],item]
        if hashlib.sha256(json.dumps(value).encode()).hexdigest()!=key:
            raise ValueError("Khóa nền không khớp yêu cầu.")


def fetch(pending, profile, model_hash, versions, dimensions, batch):
    """Chỉ worker dựng dùng ticket. Không gửi đường dẫn qua giao thức."""
    ticket = json.loads(os.environ[ENV])
    root = Path(ticket.pop("root"))
    secret = bytes.fromhex(ticket.pop("secret"))
    job = root / ticket["job"]
    msg = dict(ticket, backend=profile, model=model_hash, runtime=versions,
               dimensions=list(dimensions), batch=batch, inputs=[list(x[2]) for x in pending],
               keys=[x[1].stem for x in pending])
    validate(msg, ticket)
    start = time.monotonic()
    packet(job/"need", secret, msg)
    while time.monotonic() < ticket["deadline"]:
        answer = receive(job/"grant", secret)
        if answer is not None:
            if answer.get("id") != identity(msg):
                raise ValueError("Kết quả GPU không thuộc job.")
            metrics = answer["metrics"]
            metrics["gpu_roundtrip_seconds"] = time.monotonic()-start
            return answer, metrics, job
        time.sleep(.025)
    raise TimeoutError("Hết hạn chờ GPU.")


def pictures(answer, job):
    from PIL import Image
    sizes = tuple(answer["id"]["dimensions"])
    hashes = answer["sha"]
    expected = len(answer["id"]["keys"])
    if len(hashes)!=expected or sum(s["images"] for s in answer["stages"])!=expected:
        raise ValueError("Thiếu nền GPU.")
    index = 0
    for step in answer["stages"]:
        images = []
        for _ in range(step["images"]):
            path = job/f"{index}.png"
            if path.is_symlink() or path.stat().st_size > 8*1024**2:
                raise ValueError("Nền GPU bất thường.")
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest()!=hashes[index]:
                raise ValueError("Sai SHA nền GPU.")
            with Image.open(BytesIO(data)) as img:
                if img.format!="PNG" or img.mode!="RGB" or img.size!=sizes:
                    raise ValueError("Sai kích thước nền GPU.")
                img.verify()
            with Image.open(BytesIO(data)) as img:
                images.append(img.copy())
            index += 1
        yield images, step["inference_seconds"]
