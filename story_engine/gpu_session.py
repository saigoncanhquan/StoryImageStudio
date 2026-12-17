"""Điều phối một pipeline CUDA tùy chọn bên ngoài cây render."""
from contextlib import contextmanager
from collections import deque
import json
import os
from pathlib import Path
import secrets
import subprocess
from tempfile import TemporaryDirectory
from threading import RLock, Timer
import time
from uuid import uuid4

from paths import PathManager, SOURCE_ROOT
from .director import read
from .gpu_protocol import ENV, VERSION, identity, packet, receive, validate
from .jobs import RenderError, start_tree, stop_worker, writer_lock


@contextmanager
def device_lease():
    if os.name != "nt":
        with writer_lock(PathManager().ensure("cache/gpu-session")):
            yield
        return
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32",use_last_error=True)
    create = kernel.CreateMutexW
    create.argtypes = [wintypes.LPVOID,wintypes.BOOL,wintypes.LPCWSTR]
    create.restype = wintypes.HANDLE
    handle = create(None,False,r"Local\StoryImageStudio.CUDA.v1")
    code = ctypes.get_last_error()
    if not handle:
        raise ctypes.WinError(code)
    try:
        if code==183:
            raise RenderError("gpu_busy","Phiên khác đang giữ GPU. Hãy tắt giữ model ở phiên đó.")
        yield
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))


TRANSITIONS = {
    "STOPPED": {"STARTING"},
    "STARTING": {"EMPTY","CANCELLING","FAILED"},
    "EMPTY": {"LOADING","DRAINING","CANCELLING","FAILED"},
    "LOADING": {"RESIDENT","CANCELLING","FAILED"},
    "RESIDENT": {"RUNNING","EVICTING","DRAINING","CANCELLING","FAILED"},
    "RUNNING": {"RESIDENT","FAILED","CANCELLING"},
    "EVICTING": {"DRAINING","FAILED"},
    "DRAINING": {"STOPPED","FAILED"},
    "CANCELLING": {"STOPPED","FAILED"},
    "FAILED": {"STOPPED"},
}


class GpuSession:
    def __init__(self, idle=120):
        self.state = "STOPPED"
        self.session = uuid4().hex
        self.secret = secrets.token_bytes(32)
        self.generation = 0
        self.idle = idle
        self.process = self.timer = self.space = self.lease = self.tree = None
        self.lock = RLock()
        self.history = deque(maxlen=256)
        self.launches = 0
        self.last_used = 0.
        self.start_timeout, self.load_timeout, self.infer_timeout = 30, 360, 900

    def _move(self, state, **details):
        if state not in TRANSITIONS[self.state]:
            raise RuntimeError(f"GPU {self.state} → {state}")
        self.state = state
        self.history.append(dict(state=state,tick=time.monotonic(),**details))

    def _open(self, exe, task, check):
        self._move("STARTING")
        self.channel = uuid4().hex
        self.folder = self.root/self.channel
        self.folder.mkdir()
        lease = device_lease()
        lease.__enter__()
        self.lease = lease
        config = dict(root=str(self.root),session=self.session,secret=self.secret.hex(),channel=self.channel)
        env = dict(os.environ,STORY_GPU_SERVICE=json.dumps(config),PYTHONIOENCODING="utf-8",
                   HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | 0x4 | subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0
        started = time.monotonic()
        self.hello = None
        with (self.folder/"service.log").open("wb") as log:
            self.process = subprocess.Popen([str(exe),"-B","-m","story_engine.gpu_service"],
                cwd=SOURCE_ROOT, stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                creationflags=flags,env=env,close_fds=True,start_new_session=os.name!="nt")
        self.tree = start_tree(self.process)
        self.launches += 1
        while True:
            check()
            hello = receive(self.folder/"ready", self.secret)
            if hello:
                if (hello["channel"],hello["session"],hello["version"]) != (self.channel,self.session,VERSION):
                    raise ValueError("Sai bắt tay GPU.")
                self.hello = hello
                self._move("EMPTY",pid=hello["pid"],launcher=self.process.pid)
                return time.monotonic()-started
            self._alive(started,self.start_timeout)
            time.sleep(.025)

    def _alive(self, started, limit):
        if self.process.poll() is not None:
            raise RenderError("gpu_exit",f"GPU worker thoát {self.process.returncode}.")
        if time.monotonic()-started > limit:
            raise RenderError("timeout",f"GPU quá hạn ở {self.state}.")

    def _stop(self, reason):
        if self.state=="STOPPED":
            return
        if self.timer:
            self.timer.cancel()
            self.timer = None
        proc = self.process
        ack, audit = False, {}
        graceful = reason not in ("cancel","failure")
        if graceful:
            if self.state=="RESIDENT":
                self._move("EVICTING",reason=reason)
            self._move("DRAINING")
        else:
            self._move("CANCELLING" if reason=="cancel" else "FAILED",reason=reason)
        try:
            if proc and proc.poll() is None and reason!="failure":
                signal, reply = ("shutdown","bye") if graceful else ("cancel","cancelled")
                (self.folder/signal).touch()
                end = time.monotonic() + (6 if graceful else .45)
                while time.monotonic()<end:
                    if self.hello and receive(self.folder/reply,self.secret)==self.hello:
                        ack = True
                        break
                    if proc.poll() is not None:
                        break
                    time.sleep(.025)
        except (OSError,ValueError):
            pass
        finally:
            if proc:
                stop_worker(proc,self.tree,audit)
            self.process = self.tree = None
            if self.lease:
                self.lease.__exit__(None,None,None)
                self.lease = None
            self._move("STOPPED",reason=reason,ack=ack,remaining=audit.get("remaining"),
                       members=audit.get("members",[]))

    def release(self, reason="manual"):
        with self.lock:
            self._stop(reason)
            if self.space:
                self.space.cleanup()
                self.space = None

    def _expire(self, generation):
        with self.lock:
            if generation == self.generation:
                self.release("idle")

    @contextmanager
    def bridge(self, task, exe, revision, model, backend, godot, project_file):
        with self.lock:
            if self.timer:
                self.timer.cancel()
            if self.space is None:
                self.space = TemporaryDirectory(prefix="sis-gpu-")
                self.root = Path(self.space.name)
            if self.process and (self.process.poll() is not None or
                                 (godot and self.config[1]=="lightning4")):
                self._stop("before-godot" if self.process.poll() is None else "failure")
            self.generation += 1
            ticket = dict(version=VERSION,session=self.session,generation=self.generation,
                          revision=revision,job=task.id,request=uuid4().hex,
                          backend=backend,model=model,
                          deadline=task.started+min(task.timeout or 1800,3600))
            job = self.root/task.id
            job.mkdir()
            served = False

            def poll(worker):
                nonlocal served
                if served:
                    return
                msg = receive(job/"need", self.secret)
                if msg is None:
                    return
                validate(msg,ticket)
                served = True

                def check():
                    task.check()
                    if time.monotonic() >= ticket["deadline"]:
                        raise RenderError("timeout","Quá hạn yêu cầu GPU.")
                    if worker.poll() is not None:
                        raise RenderError("disconnect","Worker dựng đã ngắt kết nối.")

                try:
                    check()
                    if read(project_file).get("revision")!=revision:
                        raise RenderError("conflict","Project đã đổi trước inference.")
                    answer = self._infer(task,exe,msg,job,check)
                    if self.process.poll() is not None:
                        raise RenderError("gpu_exit","Worker GPU đã dừng trước khi cấp kết quả.")
                    self.last_used = time.monotonic()
                    if godot and backend=="lightning4":
                        self._stop("before-godot")
                    check()
                    if read(project_file).get("revision")!=revision:
                        raise RenderError("conflict","Project đã đổi trước công bố nền.")
                    packet(job/"grant",self.secret,answer)
                except BaseException as exc:
                    cancelled = getattr(exc,"details",{}).get("code") in ("cancelled","timeout","disconnect")
                    self._stop("cancel" if cancelled else "failure")
                    raise

            try:
                yield {ENV:json.dumps(dict(ticket,root=str(self.root),secret=self.secret.hex()))},poll
            finally:
                # Chỉ dọn staging do chính phiên tạo, sau khi cây render đã dừng.
                for f in job.iterdir():
                    f.unlink(missing_ok=True)
                job.rmdir()
                if self.process:
                    remaining = max(0,self.last_used + self.idle - time.monotonic())
                    self.timer = Timer(remaining,self._expire,args=(self.generation,))
                    self.timer.daemon = True
                    self.timer.start()

    def _infer(self, task, exe, msg, job, check):
        environment = {k:v for k,v in os.environ.items()
                       if k.startswith(("CUDA","TORCH","NVIDIA","STORY_","PYTHON"))}
        config = (str(exe),msg["backend"],msg["model"],msg["batch"],msg["runtime"],environment)
        if self.process and config!=self.config:
            self._stop("switch")
        self.config = config
        startup = 0.
        if self.process is None:
            task.emit("loading_model")
            startup = self._open(exe,task,check)
            self._move("LOADING")
        packet(self.folder/"command",self.secret,msg)
        start = last = time.monotonic()
        running = False
        while True:
            check()
            pulse = receive(self.folder/"pulse",self.secret)
            if pulse and pulse["channel"]==self.channel:
                last = max(last,pulse["tick"])
            if time.monotonic()-last > 45:
                raise RenderError("heartbeat","GPU không phản hồi.")
            if not running and (job/"running").exists():
                if receive(job/"running",self.secret)["id"]!=identity(msg):
                    raise RenderError("stale","GPU phản hồi sai yêu cầu.")
                if self.state=="LOADING":
                    self._move("RESIDENT")
                self._move("RUNNING",job=task.id)
                task.emit("generating_background")
                running = True
                start = time.monotonic()
            answer = receive(job/"result",self.secret)
            if answer:
                if answer.get("id")!=identity(msg):
                    raise RenderError("stale","GPU trả sai phiên.")
                if "error" in answer:
                    raise RenderError("gpu",answer["error"])
                if not running:
                    continue
                self._move("RESIDENT")
                answer["metrics"].update(gpu_start_seconds=startup,gpu_launches=int(bool(startup)))
                return answer
            self._alive(start,self.infer_timeout if running else self.load_timeout)
            time.sleep(.025)
