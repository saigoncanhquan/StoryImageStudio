"""Phiên nháp GLB. Mỗi editor dùng một thư mục riêng và một worker Godot."""
from pathlib import Path
from threading import Event, Lock
from tempfile import TemporaryDirectory
from time import monotonic
import os
import subprocess

from PIL import Image
from dependencies import godot_binary
from paths import PathManager, SOURCE_ROOT
from story_engine.director import read
from story_engine.eventlog import log_event
from story_engine.jobs import start_tree, stop_worker
from story_engine.project import write_json
from story_engine.scenes import direct_rigs, fingerprint


def kill_on_close(tree):
    """JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE khi tiến trình Qt thoát bất thường."""
    import ctypes
    from ctypes import wintypes
    kernel,handle = tree
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, BasicLimitInformation.LimitFlags.
    info = ctypes.create_string_buffer(144 if ctypes.sizeof(ctypes.c_void_p)==8 else 112)
    ctypes.c_uint32.from_buffer(info,16).value = 0x2000
    fn = kernel.SetInformationJobObject
    fn.argtypes = [wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD]
    if not fn(handle,9,ctypes.byref(info),ctypes.sizeof(info)):
        raise ctypes.WinError(ctypes.get_last_error())


class HybridSession:
    def __init__(self):
        self.closed = Event()
        self.lock = Lock()
        self.process = self.tree = self.temp = None
        self.inventory = {}
        self.history = []
        self.thumbnails = {}
        self.cache = {}
        self.hits = 0

    def close(self):
        self.closed.set()
        with self.lock:
            self._stop()

    def _stop(self):
        if self.process:
            audit = {}
            stop_worker(self.process,self.tree,audit)
            log_event("preview_stopped",worker_pid=self.process.pid,shutdown=audit)
            self.audit = audit
            self.process = self.tree = None
        if self.temp:
            self.temp.cleanup()
            self.temp = None
        self.cache.clear()

    def layers(self,job,shot,assets):
        with self.lock:
            if self.closed.is_set():
                raise ValueError("Đã đóng phiên.")
            try:
                if self.process and self.assets != assets:
                    self._stop()
                    self.cache.clear()
                self.assets = assets
                return self._layers(job,shot)
            except Exception:
                self._stop()
                raise

    def _layers(self,job,shot):
        start = monotonic()
        direct_rigs(shot,job["cast"])
        actors = shot["actors"]
        if not all(job["cast"][k].get("model") for k in actors):
            raise ValueError("Cần GLB cho từng vai.")
        key = fingerprint([self.assets,job["cast"],job["size_px"],job["environments"],
                           {k:v for k,v in shot.items() if k!="visual"},shot.get("visual",{}).get("orbit")])
        self.last_key = key
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        if self.process is None:
            binary,_ = godot_binary()
            self.temp = TemporaryDirectory(dir=PathManager().ensure("cache"))
        root = Path(self.temp.name)
        payload = dict(job,frames=[dict(shot,actors=[k]) for k in actors],
                       session=str(root),output=str(root),transparent=True,match_light=True,msaa=2)
        done = root/"done"
        done.unlink(missing_ok=True)
        if self.process is None:
            write_json(root/"start.json",payload)
            with (root/"worker.log").open("wb") as log:
                worker = subprocess.Popen([str(binary),"--path",str(SOURCE_ROOT/"godot"),
                    "--rendering-method","gl_compatibility","--log-file",str(root/"godot.log"),
                    "--",str(root/"start.json")],env=PathManager().godot_environment(root),
                    stdout=log,stderr=subprocess.STDOUT,creationflags=4 if os.name=="nt" else 0,
                    start_new_session=os.name!="nt")
            self.tree = start_tree(worker)
            self.process = worker
            if self.tree:
                kill_on_close(self.tree)
            log_event("preview_started",worker_pid=worker.pid)
        else:
            write_json(root/"next.json",payload)
        while not done.exists():
            if self.closed.wait(.015):
                raise ValueError("Đã hủy nháp.")
            if self.process.poll() is not None or monotonic()-start>40:
                detail = (root/"worker.log").read_text(encoding="utf8",errors="replace")[-600:]
                raise ValueError("Godot dừng hoặc quá hạn. "+detail)
        raw = read(root/"inventory.json")
        self.inventory = {k:raw[job["cast"][k]["model"]] for k in actors}
        layers = {}
        for i,k in enumerate(actors,1):
            with Image.open(root/f"{i:03}.png") as im:
                layers[k] = im.convert("RGBA")
            anchor = root/f"{i:03}.anchors.json"
            if anchor.exists():
                layers[k].info["anchors"] = read(anchor)
                anchor.unlink()
        self.history.append(dict(seconds=monotonic()-start,**read(root/"worker.json")))
        if len(self.cache)>=6:
            self.cache.pop(next(iter(self.cache)))
        self.cache[key] = layers
        return layers
