"""Chuyển kết quả sang Qt, mỗi lúc chỉ cho phép một thao tác ghi."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from queue import Empty
from time import monotonic

from PySide6.QtCore import QObject, Signal, QTimer
from story_engine.jobs import RenderService
from story_engine.project import Project
from story_engine.registry import Registry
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
        self.timer = QTimer(self,interval=50)
        self.timer.timeout.connect(self.poll)

    @property
    def busy(self):
        return self.future is not None

    def start(self, name, operation, **kwargs):
        if self.busy:
            raise RuntimeError("Đang xử lý tác vụ khác.")
        self.task = name
        self.start_time = monotonic()
        if name=="render":
            self.future,self.cancel_event = self.render.submit(operation,**kwargs)
        else:
            self.future = self.worker.submit(operation)
        self.timer.start()
        self.started.emit(name)

    def poll(self):
        finished = self.future.done()
        while True:
            try:
                self.progress.emit(self.render.events.get_nowait())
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
            self.failed.emit(dict(details,task=self.task))
        else:
            self.completed.emit(self.task,result)

    def cancel(self):
        if self.cancel_event:
            self.cancel_event.set()

    def close(self):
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

    def adopt(self, project):
        self.state.project = project
        self.state.dirty = False
        self.changed.emit()

    def finish(self, name, value):
        if name in ("open","new","save","save_as","review"):
            self.adopt(value)
        elif name=="render":
            self.adopt(self.render_copy)
        self.result.emit(name,value)

    def fail(self, details):
        if details["task"]=="render" and details.get("job_id"):
            self.adopt(self.render_copy)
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
