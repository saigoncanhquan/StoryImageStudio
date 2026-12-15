"""Điều phối worker nền độc lập với CLI và GUI."""
from contextlib import contextmanager
from functools import wraps
import math
from pathlib import Path
from threading import Event, RLock
from concurrent.futures import ThreadPoolExecutor
import os
import signal
import subprocess
import time
from uuid import uuid4

from PIL import Image

from .director import read
from .eventlog import log_event


STAGES = frozenset("""
    preparing validating loading_runtime loading_model compiling_model generating_background
    rendering_character composing verifying saving done cancelled failed
""".split())


def worker_stage(stage, completed=0):
    file = os.environ.get("STORYIMAGESTUDIO_PROGRESS")
    if file and stage in STAGES:
        with Path(file).open("a", encoding="utf-8") as stream:
            stream.write(f"{stage} {completed}\n")


class RenderService:
    """Một worker cho mỗi dịch vụ. GUI đọc sự kiện qua hàng đợi."""
    def __init__(self):
        from queue import SimpleQueue
        self.events = SimpleQueue()
        self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix="story-render")
        self._lock = RLock()
        self._active = {}
        self._closed = False

    def submit(self,project,**options):
        with self._lock:
            if self._closed:
                raise RuntimeError("Dịch vụ đã đóng.")
            cancel = Event()
            future = self.pool.submit(project.render,progress=self.events.put,cancel=cancel,**options)
            self._active[future] = cancel
            future.add_done_callback(self._finished)
            return future,cancel

    def _finished(self, future):
        with self._lock:
            self._active.pop(future, None)

    def close(self):
        with self._lock:
            self._closed = True
            for event in self._active.values():
                event.set()
        self.pool.shutdown(wait=False,cancel_futures=True)


class RenderError(ValueError):
    def __init__(self, code, message, **details):
        super().__init__(message)
        self.details = dict(code=code, message=message, **details)


@contextmanager
def writer_lock(root):
    """Khóa liên tiến trình do hệ điều hành thu hồi khi writer thoát."""
    with (root/".writer.lock").open("a+b") as handle:
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            log_event("project_write_lock_busy", project=root)
            raise RenderError("busy", "Project đang có tiến trình ghi.") from error
        yield  # Đóng tệp cũng nhả khóa.


def exclusive(method):
    @wraps(method)
    def locked(self, *args, **kwargs):
        with writer_lock(self.root):
            path = self.root/"project.json"
            if path.exists() and read(path).get("revision", 0) != self._revision:
                log_event("project_revision_conflict", project=self.root,
                          disk_revision=read(path).get("revision", 0),
                          memory_revision=self._revision)
                raise RenderError("conflict", "Project đã thay đổi. Cần nạp lại trước khi ghi.")
            return method(self, *args, **kwargs)
    return locked


def attach_tree(process):
    """Đưa worker vào Job Object riêng trước khi nó tạo Godot hoặc runtime AI."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.CreateJobObjectW(None, None)
    if handle:
        if kernel.AssignProcessToJobObject(handle, int(process._handle)):
            return kernel, handle
        kernel.CloseHandle(handle)
    return None


def stop_worker(process, tree=None):
    if tree:
        kernel, handle = tree
        try:
            if kernel.TerminateJobObject(handle, 1):
                process.wait(timeout=10)
                return
        finally:
            kernel.CloseHandle(handle)
    if process.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    finally:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=10)


class RenderJob:
    def __init__(self, orientation, progress, cancel, timeout):
        if timeout is not None and (not math.isfinite(timeout) or timeout <= 0):
            raise RenderError("timeout_config","Timeout phải là số giây dương.")
        self.id = uuid4().hex
        self.orientation = orientation
        self.progress = progress
        self.cancel = cancel
        self.timeout = timeout
        self.started = time.monotonic()
        self.total = 0

    def emit(self, stage, completed=0, **extra):
        if stage not in STAGES:
            raise ValueError(stage)
        if self.progress:
            self.progress(dict(job_id=self.id, orientation=self.orientation, stage=stage,
                               completed=completed, total=self.total, **extra))

    def check(self):
        if self.cancel is not None and self.cancel.is_set():
            raise RenderError("cancelled", "Đã hủy lô dựng.")
        if self.timeout and time.monotonic()-self.started >= self.timeout:
            raise RenderError("timeout", f"Lô dựng quá hạn {self.timeout} giây.")

    def run(self, command, directory):
        self.check()
        events = directory/"progress.txt"
        offset = 0
        def drain():
            nonlocal offset
            if not events.exists():
                return
            with events.open("rb") as stream:
                stream.seek(offset)
                for line in stream:
                    if not line.endswith(b"\n"):
                        break
                    stage, count = line.decode().split()
                    self.emit(stage,int(count))
                    offset += len(line)

        with (directory/"worker.log").open("wb") as log:
            worker = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=os.name != "nt",
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
                env=dict(os.environ, STORYIMAGESTUDIO_PROGRESS=str(events), PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1"))
            tree = attach_tree(worker)
            process_ids = {worker.pid}
            log_event("engine_worker_started", worker_pid=worker.pid, project=directory.parent.parent,
                      output=directory)
            try:
                while worker.poll() is None:
                    snapshot = process_tree_ids(worker.pid)
                    if snapshot is None:
                        process_ids = None
                    elif process_ids is not None:
                        process_ids.update(snapshot)
                    drain()
                    self.check()
                    try:
                        worker.wait(timeout=0.2)
                    except subprocess.TimeoutExpired:
                        pass
                drain()
                self.check()
            finally:
                snapshot = process_tree_ids(worker.pid)
                if snapshot is None:
                    process_ids = None
                elif process_ids is not None:
                    process_ids.update(snapshot)
                stop_worker(worker, tree)
                reaped = wait_for_tree(process_ids)
                log_event("engine_worker_stopped", worker_pid=worker.pid, project=directory.parent.parent,
                          process_tree=sorted(process_ids) if process_ids is not None else [], returncode=worker.returncode,
                          process_tree_reaped=reaped)
            if worker.returncode:
                raise RenderError("worker", f"Lỗi dựng. Xem {directory/'worker.log'}",
                                  returncode=worker.returncode)


def wait_for_tree(process_ids, timeout=12):
    """Chờ trên worker vì Windows có thể vẫn đang thu hồi DLL và handle của tiến trình con."""
    if process_ids is None:
        return None
    deadline = time.monotonic() + timeout
    pending = set(process_ids)
    while pending:
        status = {pid: process_alive(pid) for pid in pending}
        pending = {pid for pid, alive in status.items() if alive is not False}
        if not any(status.values()):
            return None if pending else True
        if time.monotonic() >= deadline:
            return False
        time.sleep(.05)
    return True


def process_tree_ids(pid):
    """Best-effort snapshot used for diagnostics; psutil remains optional."""
    try:
        import psutil
        return [item.pid for item in psutil.Process(pid).children(recursive=True)]
    except ImportError:
        return None
    except OSError:
        return []
    except Exception:
        return []


def process_alive(pid):
    try:
        import psutil
        return psutil.pid_exists(pid)
    except ImportError:
        return None
    except Exception:
        return False


def validate_png(path, portrait):
    with Image.open(path) as image:
        if image.format != "PNG" or image.size != ((1080,1920) if portrait else (1920,1080)):
            raise ValueError(f"{path.name} sai kích thước hoặc định dạng.")
        image.verify()
    with Image.open(path) as image:
        lo, hi = image.convert("L").getextrema()
        if lo == hi:
            raise ValueError(f"{path.name} trống.")


def verify_batch(run, shots, engine, portrait, check=None, validate_images=True):
    """Xác minh toàn bộ lô trước khi ghi trạng thái một cảnh bất kỳ."""
    reports = list(run.glob("*/benchmark.json"))
    if len(reports) != 1:
        raise ValueError("Thiếu hoặc trùng báo cáo worker.")
    folder = reports[0].parent.resolve()
    if folder.parent != run or reports[0].is_symlink() or (folder/"output-manifest.json").is_symlink():
        raise ValueError("Báo cáo nằm ngoài thư mục dựng.")
    report = read(reports[0])
    rows = read(folder/"output-manifest.json")
    size = [1080,1920] if portrait else [1920,1080]
    if (not isinstance(report, dict) or report.get("size") != size or report.get("failure_rate") != 0
            or report.get("frames") != len(shots) or report.get("engine") != engine
            or not isinstance(rows, list) or len(rows) != len(shots)):
        raise ValueError("Báo cáo hoặc danh sách ảnh không khớp yêu cầu.")
    expected_names = {f"{i:03}.png" for i in range(1,len(shots)+1)}
    if {p.name for p in folder.glob("*.png") if p.stem.isdecimal()} != expected_names:
        raise ValueError("Danh sách tệp PNG đánh số không khớp manifest.")
    layout = report.get("layout", [])
    if engine != "godot" and (not isinstance(layout, list) or len(layout) != len(shots)):
        raise ValueError("Thiếu báo cáo bố cục.")
    files = {}
    for index, (row, shot) in enumerate(zip(rows, shots), 1):
        if check:
            check()
        name = f"{index:03}.png"
        sid = shot["id"]
        expected = dict(scene=sid, image=name, engine=engine, caption=shot["caption"])
        if not isinstance(row, dict) or any(row.get(k) != v for k, v in expected.items()):
            raise ValueError(f"Sai manifest tại cảnh {sid}.")
        if engine != "godot":
            audit = layout[index-1]
            if (not isinstance(audit, dict) or audit.get("scene") != sid
                    or not isinstance(audit.get("warnings"), list)
                    or not all(isinstance(w, str) for w in audit["warnings"])
                    or any(not isinstance(audit.get(k),dict) or set(audit[k]) != set(shot["actors"])
                           for k in ("boxes","feet"))):
                raise ValueError(f"Thiếu nhân vật hoặc bố cục tại cảnh {sid}.")
            for actor in shot["actors"]:
                box, foot = audit["boxes"][actor], audit["feet"][actor]
                if (not isinstance(box,list) or len(box)!=4 or not isinstance(foot,list) or len(foot)!=2
                        or not all(type(v) in (int,float) and math.isfinite(v) for v in box+foot)
                        or box[0]>=box[2] or box[1]>=box[3]):
                    raise ValueError(f"Bố cục sai tại {sid} — {actor}.")
        path = folder/name
        if path.is_symlink():
            raise ValueError(f"Ảnh liên kết ngoài tại cảnh {sid}.")
        if validate_images:
            validate_png(path, portrait)
        files[sid] = path
    return report, files
