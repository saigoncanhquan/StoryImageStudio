"""Fingerprint nội dung model dùng chung cho project và worker."""
import hashlib
import json
from pathlib import Path
from uuid import uuid4

from paths import PathManager
from .scenes import fingerprint


def cpu_files(root):
    return sorted(p for p in root.rglob("*") if p.is_file() and ".cache" not in p.parts)


def metadata(path):
    stat = path.stat()
    return [str(path.resolve()),stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns,stat.st_ino]


def hash_file(path,check):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024**2),b""):
            if check:
                check()
            digest.update(chunk)
    return digest.hexdigest()


def model_fingerprint(root, files, check=None, *, full=False, cache=None):
    paths = list(files)
    if not paths:
        raise ValueError("Model thiếu tệp.")
    if cache is None:
        cache = PathManager().ensure("cache/fingerprints")
    cache.mkdir(parents=True,exist_ok=True)
    names = [p.relative_to(root).as_posix() if p.is_relative_to(root) else p.name for p in paths]
    target = cache/(fingerprint([str(root.resolve()),names])+".json")
    try:
        saved = json.loads(target.read_text(encoding="utf-8"))
        if saved["checksum"]!=fingerprint(saved["files"]):
            raise ValueError
        prior = {row[0][0]:row for row in saved["files"]}
    except (OSError,ValueError,KeyError,IndexError,TypeError):
        prior = {}
    rows = []
    for path in paths:
        if check:
            check()
        info = metadata(path)
        old = prior.get(info[0])
        hit = old is not None and old[0]==info
        if hit and not full:
            digest = old[1]
        else:
            digest = hash_file(path,check)
            if hit and digest!=old[1]:
                raise ValueError(f"Nội dung model sai SHA-256 dù metadata không đổi {path.name}")
        rows.append([info,digest])
    if any(metadata(path)!=row[0] for path,row in zip(paths,rows)):
        raise ValueError("Model thay đổi trong lúc xác minh.")
    if check:
        check()
    if rows!=list(prior.values()):
        temp = target.with_suffix("."+uuid4().hex+".tmp")
        try:
            temp.write_text(json.dumps(dict(files=rows,checksum=fingerprint(rows))),encoding="utf-8")
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)
    return fingerprint([(name,row[1]) for name,row in zip(names,rows)])
