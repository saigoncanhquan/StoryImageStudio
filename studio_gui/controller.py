"""Chuyển kết quả sang Qt, mỗi lúc chỉ cho phép một thao tác ghi."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from queue import Empty
from time import monotonic
from uuid import uuid4

from PySide6.QtCore import QObject, Signal, QTimer
from story_engine.jobs import RenderService
from story_engine.project import Project
from story_engine.registry import Registry
from story_engine.eventlog import log_event
from . import services


@dataclass
class ProjectState:
    project: Project | None = None
    side: str = "wide"
    dirty: bool = False

    @property
    def board(self):
        return self.project.data["storyboard"]

    @property
    def rows(self):
        return self.project.data["outputs"].get(self.side,{})

    def edit(self, board, settings=None):
        self.project.stage_update(board,settings)
        self.dirty = True


class JobManager(QObject):
    progress = Signal(dict)
    completed = Signal(str,object)
    failed = Signal(dict)
    started = Signal(str)

    def __init__(self):
        super().__init__()
        self.worker = ThreadPoolExecutor(1,thread_name_prefix="studio-io")
        self.render = RenderService()
        self.future = self.cancel_event = None
        self.task = ""
        self.request_id = None
        self.timer = QTimer(self,interval=50)
        self.timer.timeout.connect(self.poll)

    @property
    def busy(self):
        return self.future is not None

    def start(self, name, operation, **kwargs):
        if self.busy:
            raise RuntimeError("Đang xử lý tác vụ khác.")
        self.task = name
        self.request_id = uuid4().hex
        self.start_time = monotonic()
        if name=="render":
            self.future,self.cancel_event = self.render.submit(operation,**kwargs)
        else:
            self.future = self.worker.submit(operation)
        self.timer.start()
        self.started.emit(name)
        log_event("job_started", task=name, request_id=self.request_id,
                  process_id=__import__("os").getpid())

    def poll(self):
        finished = self.future.done()
        while True:
            try:
                event = self.render.events.get_nowait()
                log_event("job_progress", **event)
                self.progress.emit(event)
            except Empty:
                break
        if not finished:
            return
        self.timer.stop()
        future, self.future = self.future,None
        self.cancel_event = None
        try:
            result = future.result()
        except Exception as error:
            details = getattr(error,"details",dict(code=type(error).__name__,message=str(error)))
            log_event("job_failed", task=self.task, request_id=self.request_id,
                      duration_seconds=monotonic()-self.start_time,
                      error_code=details.get("code"), message=str(details.get("message",error))[:1000])
            self.failed.emit(dict(details,task=self.task))
        else:
            log_event("job_finished", task=self.task, request_id=self.request_id,
                      duration_seconds=monotonic()-self.start_time,
                      result_job_id=result.get("job_id") if isinstance(result,dict) else None)
            self.completed.emit(self.task,result)

    def cancel(self):
        if self.cancel_event:
            log_event("job_cancel_requested", task=self.task, request_id=self.request_id)
            self.cancel_event.set()

    def close(self):
        log_event("job_manager_closed", task=self.task, busy=self.busy)
        self.render.close()
        self.worker.shutdown(wait=False,cancel_futures=True)


class Controller(QObject):
    changed = Signal()
    result = Signal(str,object)
    error = Signal(dict)

    def __init__(self):
        super().__init__()
        self.state = ProjectState()
        self.jobs = JobManager()
        self.jobs.completed.connect(self.finish)
        self.jobs.failed.connect(self.fail)
        self.render_copy = None
        self.generation = 0
        self.job_context = None
        self.jobs.started.connect(self.capture_context)

    def capture_context(self, name):
        root = self.state.project.root if self.state.project else None
        self.job_context = (name, self.generation, root)

    def context_is_current(self, name):
        context = self.job_context
        root = self.state.project.root if self.state.project else None
        if not context or context[0] != name:
            return True
        return context[1] == self.generation and context[2] == root

    def adopt(self, project):
        if self.jobs.busy and self.jobs.task=="render" and self.jobs.render.gpu:
            self.jobs.cancel()
        self.generation += 1
        self.state.project = project
        self.state.dirty = False
        self.changed.emit()

    def finish(self, name, value):
        if not self.context_is_current(name):
            self.job_context = None
            self.render_copy = None
            log_event("stale_job_result_ignored", task=name,
                      active_project=self.state.project.root if self.state.project else None)
            self.result.emit("stale", dict(task=name))
            return
        if name in ("open","new","save","save_as","review"):
            self.adopt(value)
        elif name=="render":
            self.adopt(self.render_copy)
        self.job_context = None
        self.result.emit(name,value)

    def fail(self, details):
        task = details["task"]
        stale = not self.context_is_current(task)
        self.job_context = None
        if stale:
            details = dict(details, stale_project=True)
            log_event("stale_job_failure_ignored", task=task, code=details.get("code"),
                      active_project=self.state.project.root if self.state.project else None)
        elif task=="render" and details.get("job_id") and self.render_copy:
            self.adopt(self.render_copy)
        self.render_copy = None
        self.error.emit(details)

    def open(self, path):
        self.jobs.start("open",lambda:services.open_project(Path(path)))

    def create(self, path, board, registry=None, bindings=None, **settings):
        self.jobs.start("new",lambda:(registry or Registry()).create(path,board,bindings,**settings))

    def save(self, target=None):
        project = deepcopy(self.state.project)
        if target:
            self.jobs.start("save_as",lambda:services.save_as(project,target))
        else:
            def commit():
                project.save()
                return project
            self.jobs.start("save",commit)

    def produce(self, mode, ids=()):
        if self.jobs.busy:
            raise ValueError("Đang xử lý tác vụ khác.")
        if self.state.dirty:
            raise ValueError("Cần lưu các thay đổi trước khi dựng.")
        selected = None if mode=="all" else list(ids)
        regenerate = mode=="regenerate"
        if mode=="resume":
            selected = [k for k,v in self.state.rows.items() if v["status"] in ("failed","pending","cancelled")]
            last = self.state.project.data.get("last_job",{})
            if last.get("orientation")==self.state.side and last.get("retry"):
                selected = last["retry"]["selected"]
                regenerate = last["retry"]["regenerate"]
            elif not selected:
                raise ValueError("Hướng này không có lô dở dang. Chọn Dựng tất cả để bổ sung ảnh thiếu.")
        if mode=="regenerate" and set(selected).intersection(self.state.project.data["locked"]):
            raise ValueError("Cần mở khóa trước khi dựng lại.")
        if selected==[]:
            raise ValueError("Chọn ít nhất một cảnh.")
        self.render_copy = deepcopy(self.state.project)
        self.jobs.start("render",self.render_copy,portrait=self.state.side=="portrait",
                        selected=selected,regenerate=regenerate,timeout=1800)

    def review(self, ids, decision, issue=""):
        if not ids or self.state.dirty:
            raise ValueError("Hãy lưu dự án và chọn cảnh.")
        p,side = deepcopy(self.state.project),self.state.side
        def apply():
            if decision in ("lock","unlock"):
                if decision=="lock" and any(services.art_status(p,side,k)!="approved" for k in ids):
                    raise ValueError("Hãy duyệt ảnh hiện hành trước khi khóa.")
                p.approve(ids,decision=="lock")
            elif decision=="resolve":
                p.mark(ids,None)
            else:
                p.review_images(ids,side,decision,issue)
            return p
        self.jobs.start("review",apply)

    def preview(self, sid):
        p,side = deepcopy(self.state.project), self.state.side
        self.jobs.start("preview",lambda:services.quick_preview(p,side,sid))

    def export(self, *args):
        if self.state.dirty:
            raise ValueError("Hãy lưu trước khi xuất.")
        p = deepcopy(self.state.project)
        self.jobs.start("export",lambda:services.export_images(p,*args))
