"""Cửa sổ sản xuất. I/O và renderer chạy qua controller."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from time import monotonic
import json
import sys

from PySide6.QtCore import Qt, QSettings, QTimer, QSize, Signal
from PySide6.QtGui import QAction, QIcon, QPixmap, QKeySequence, QShortcut, QColor, QBrush
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QSplitter, QVBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QAbstractItemView, QListView, QFileDialog, QMessageBox, QInputDialog,
    QToolBar, QDialog, QFormLayout, QPlainTextEdit, QSizePolicy, QStyle, QLineEdit,
    QToolButton, QMenu)
from paths import SOURCE_ROOT, PathManager
from story_engine.director import read
from story_engine.registry import Registry
from story_engine.project import local
from story_engine.jobs import writer_lock, RenderError
from .controller import Controller
from .dialogs import (StoryEditor, AssetBrowser, BackgroundLibraryDialog, ProjectSettingsDialog,
                      FallbackWarningDialog, choose_target, report)
from .theme import stylesheet
from .widgets import (Canvas, Inspector, header, note, row, button, combo, ACTION_UI, POSE_UI)
from . import services
from .render_adapter import supports_visual
from story_engine.eventlog import log_event

TECH = {"pending":"Chờ dựng","done":"Đã dựng","stale":"Ảnh cũ","failed":"Lỗi","cancelled":"Đã hủy"}
ART = {"pending":"Chưa duyệt","approved":"Đã duyệt","rejected":"Từ chối","issue":"Cần sửa"}
FILTERS = {"all":"Tất cả","pending":"Chờ dựng","done":"Đã dựng","approved":"Đã duyệt",
           "rejected":"Từ chối","warning":"Cảnh báo","failed":"Lỗi","locked":"Đã khóa","issue":"Cần sửa"}
STAGES_UI = {"preparing":"Chuẩn bị","validating":"Xác minh","loading_runtime":"Nạp runtime",
             "loading_model":"Nạp model","compiling_model":"Biên dịch model",
             "generating_background":"Tạo nền","rendering_character":"Dựng nhân vật",
             "composing":"Ghép ảnh","verifying":"Kiểm tra ảnh","saving":"Lưu ảnh",
             "done":"Hoàn tất","cancelled":"Đã hủy","failed":"Lỗi"}
TASKS_UI = {"render":"dựng ảnh","open":"mở project","new":"tạo project","save":"lưu project",
            "save_as":"sao chép project","review":"cập nhật duyệt","preview":"xem nháp",
            "background_import":"nhập ảnh nền","export":"xuất PNG","registry":"nạp registry",
            "assets":"nạp thư viện","quick":"Doctor nhanh","full":"Doctor đầy đủ"}
USER = Qt.ItemDataRole.UserRole


def panel():
    widget = QWidget()
    widget.setObjectName("panel")
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(8,7,8,7)
    layout.setSpacing(6)
    return widget,layout


def elide(text,length):
    return text if len(text)<=length else text[:length-1]+"…"


class Window(QMainWindow):
    thumbs_ready = Signal(object)

    def __init__(self, settings=None):
        super().__init__()
        self.prefs = settings or QSettings("StoryImageStudio","Desktop")
        self.ctrl = Controller()
        self.state,self.jobs = self.ctrl.state,self.ctrl.jobs
        self.registry = Registry()
        self.sid = None
        self.pending = self.closing = self.focus_mode = self.before = False
        self.quick = self.after_save = None
        self.background_context = None
        self.events = []
        self.thumbs = {}
        self.placeholder = self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon)
        self.reader = ThreadPoolExecutor(1,thread_name_prefix="studio-thumbs")
        self.thumb_job = None
        self.thumbs_ready.connect(self.set_thumbs)
        self.dark = self.prefs.value("dark",True,type=bool)
        self.resize(1280,705)
        self.build()
        self.setStyleSheet(stylesheet(self.dark))
        if self.prefs.contains("geometry"):
            self.restoreGeometry(self.prefs.value("geometry"))
        for key,split in (("columns",self.columns),("rows",self.rows)):
            if self.prefs.contains(key):
                split.restoreState(self.prefs.value(key))
        self.ctrl.changed.connect(self.adopt)
        self.ctrl.result.connect(self.finished)
        self.ctrl.error.connect(self.failed)
        self.jobs.started.connect(self.started)
        self.jobs.progress.connect(self.progress)
        self.clock = QTimer(self,interval=250)
        self.clock.timeout.connect(self.tick)
        self.clock.start()
        self.adopt()
        self.recent_menu.aboutToShow.connect(self.recents)
        self.menuBar().setNativeMenuBar(False)
        QShortcut(QKeySequence("Esc"),self,activated=self.escape)
        QShortcut(QKeySequence("Ctrl+Return"),self,activated=lambda:self.produce("selected"))
        QShortcut(QKeySequence("Ctrl+F"),self,activated=lambda:(self.search.setFocus(),self.search.selectAll()))
        QShortcut(QKeySequence("Ctrl+Shift+F"),self,activated=lambda:self.film_action.toggle())
        QShortcut(QKeySequence("Ctrl+R"),self,activated=lambda:self.produce("selected"))
        self.show_info("Sẵn sàng")

    def action(self,menu,title,fn,shortcut=""):
        a = QAction(title,self)
        if shortcut:
            a.setShortcut(shortcut)
        a.triggered.connect(lambda: self.safe(fn))
        menu.addAction(a)
        return a

    def build(self):
        menu = self.menuBar()
        file = menu.addMenu("Dự án")
        self.action(file,"Tạo / nhập truyện…",self.new,"Ctrl+N")
        self.action(file,"Mở dự án…",self.browse,"Ctrl+O")
        self.recent_menu = file.addMenu("Gần đây")
        self.save_action=self.action(file,"Lưu",self.save,"Ctrl+S")
        self.story_action=self.action(file,"Kiểm tra truyện…",self.review_story)
        self.action(file,"Lưu thành…",lambda:self.save(True),"Ctrl+Shift+S")
        self.settings_action=self.action(file,"Thiết lập toàn dự án…",self.project_settings)
        self.action(file,"Đóng dự án",lambda:self.guard(lambda:self.ctrl.adopt(None)),"Ctrl+W")
        self.action(file,"Thoát",self.close,"Alt+F4")
        view = menu.addMenu("Hiển thị")
        self.action(view,"Sáng / tối",self.theme,"Ctrl+T")
        self.action(view,"Toàn màn hình",self.focus,"F11")
        self.action(view,"Hiện lại các bảng",self.reset_panels)
        self.action(view,"Văn bản nguồn",self.source)
        self.action(view,"Cảnh báo",self.warnings)
        self.film_action=view.addAction("Hiện filmstrip")
        self.film_action.setCheckable(True)
        self.film_action.setChecked(bool(self.prefs.value("filmstrip",True,type=bool)))
        self.film_action.toggled.connect(self.toggle_filmstrip)
        render = menu.addMenu("Sản xuất")
        self.render_actions=[]
        for key,label in (("all","Dựng tất cả"),("selected","Dựng đã chọn"),
                          ("regenerate","Dựng lại"),("resume","Tiếp tục lô dở")):
            self.render_actions.append(self.action(render,label,lambda k=key:self.produce(k)))
        self.export_action=self.action(render,"Xuất PNG…",self.export,"Ctrl+Shift+E")
        self.reject_action=self.action(render,"Từ chối ảnh đã chọn",lambda:self.review("rejected"))
        self.issue_action=self.action(render,"Ghi lỗi ảnh đã chọn",lambda:self.review("issue"))
        self.action(render,"Nhật ký worker",self.logs)
        self.action(render,"Giải quyết ghi chú chung từ CLI",lambda:self.review("resolve"))
        tools = menu.addMenu("Tài nguyên")
        self.action(tools,"Thư viện…",self.assets)
        self.action(tools,"Nạp registry…",self.load_registry)
        self.action(tools,"Đối chiếu cảnh báo Lantern · Dell 4.2",self.reference)
        diag = menu.addMenu("Hệ thống")
        for label,key,fn in [
            ("Doctor nhanh","quick",lambda:services.doctor(False)),
            ("Doctor đầy đủ","full",lambda:services.doctor(True)),
            ("Xác minh toàn bộ model","models",services.verify_models),
            ("Kiểm tra ảnh hướng hiện tại","audit",self.audit),
            ("Dung lượng cache (byte)","cache",lambda:services.cache_info(self.state.project))]:
            self.action(diag,label,lambda k=key,f=fn:self.jobs.start(k,f))
        self.action(diag,"Lưu trữ cache dự án…",self.archive)
        self.action(diag,"Đường dẫn và cấu hình",self.paths)
        bar = QToolBar()
        bar.setMovable(False)
        self.addToolBar(bar)
        bar.addWidget(header("  STORY  /  STUDIO   "))
        def add(text,fn,primary=False):
            w = button(text,lambda:self.safe(fn),primary=primary)
            bar.addWidget(w)
            return w
        add("＋ Mới",self.new)
        add("Mở",self.browse)
        self.save_button=add("Lưu",self.save)
        bar.addSeparator()
        self.side = combo({"wide":"16:9   Ngang","portrait":"9:16   Dọc"})
        self.side.setMinimumWidth(119)
        self.side.currentIndexChanged.connect(self.change_side)
        bar.addWidget(self.side)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
        bar.addWidget(spacer)
        self.render_button=add("▶  Dựng tất cả",lambda:self.produce("all"),True)
        self.cancel_button = add("Hủy lô",self.jobs.cancel)
        self.cancel_button.setEnabled(False)
        self.top_buttons = [b for b in bar.findChildren(type(self.cancel_button)) if b is not self.cancel_button]

        self.rows = QSplitter(Qt.Orientation.Vertical)
        self.columns = QSplitter()
        self.setCentralWidget(self.rows)
        self.rows.addWidget(self.columns)
        left,l = panel()
        left.setMinimumWidth(190)
        left.setMaximumWidth(370)
        self.count = header("PHÂN CẢNH")
        self.search = QLineEdit()
        self.search.setPlaceholderText("Tìm cảnh…  Ctrl+F")
        self.search.textChanged.connect(self.refresh)
        self.filter = combo(FILTERS)
        self.filter.setMinimumWidth(90)
        self.filter.currentIndexChanged.connect(self.refresh)
        l.addLayout(row(self.count,None,self.filter))
        l.addWidget(self.search)
        self.list = QListWidget()
        self.list.setIconSize(QSize(62,48))
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.currentItemChanged.connect(self.choose)
        self.list.itemSelectionChanged.connect(self.update_controls)
        self.list.setUniformItemSizes(True)
        l.addWidget(self.list)
        add_scene=button("＋",lambda:self.safe(lambda:self.modify("new")),"Thêm cảnh")
        more=QToolButton()
        more.setText("•••")
        more.setToolTip("Thêm thao tác với cảnh")
        more_menu=QMenu(more)
        for label,key in (("Nhân bản","duplicate"),("Đưa lên","up"),("Đưa xuống","down"),("Xóa cảnh","remove")):
            action=more_menu.addAction(label)
            action.triggered.connect(lambda checked=False,k=key:self.safe(lambda:self.modify(k)))
        more.setMenu(more_menu)
        more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        l.addLayout(row(add_scene,more,None))
        self.columns.addWidget(left)
        center,c = panel()
        self.title = QLabel()
        self.title.setObjectName("title")
        self.title.setMinimumWidth(40)
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
        self.compare_button=button("So sánh",self.compare,"So sánh ảnh hiện hành với ảnh trước")
        self.visual_button = button("Bố cục",lambda:self.safe(self.edit_visual),"Chỉnh trực tiếp · Ctrl+E")
        self.visual_button.setShortcut("Ctrl+E")
        c.addLayout(row(self.title,self.visual_button,self.compare_button,button("−",lambda:self.canvas.zoom(.8)),
                        button("Vừa",lambda:self.canvas.fit()),button("+",lambda:self.canvas.zoom(1.25)),
                        button("F11",self.focus,"Toàn màn hình · F11")))
        self.canvas = Canvas()
        c.addWidget(self.canvas,1)
        self.badge = header("")
        self.badge.setWordWrap(True)
        self.badge.setTextFormat(Qt.TextFormat.PlainText)
        c.addWidget(self.badge)
        self.warnings_button = button("Cảnh báo",self.warnings)
        self.preview_button=button("Nháp",lambda:self.safe(self.preview),"Xem trước bố cục Sprite")
        self.approve_button=button("Duyệt",lambda:self.safe(lambda:self.review("approved")),primary=True)
        self.review_buttons=[self.preview_button,self.approve_button]
        c.addLayout(row(self.preview_button,self.warnings_button,None,self.approve_button))
        self.job_line = note()
        self.job_line.setWordWrap(False)
        self.job_line.setMinimumWidth(75)
        self.job_line.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
        self.lock_button=button("Khóa",lambda:self.safe(lambda:self.review("lock")))
        self.unlock_button=button("Mở khóa",lambda:self.safe(lambda:self.review("unlock")))
        c.addLayout(row(self.job_line,self.lock_button,self.unlock_button))
        self.columns.addWidget(center)
        self.inspector = Inspector()
        self.inspector.edited.connect(self.mark_pending)
        self.inspector.apply.connect(lambda:self.safe(self.apply))
        self.inspector.discard.connect(self.show_scene)
        self.inspector.backgroundRequested.connect(self.background_library)
        self.columns.addWidget(self.inspector)
        self.columns.setStretchFactor(1,1)
        self.film = QListWidget()
        self.film.setViewMode(QListView.ViewMode.IconMode)
        self.film.setMovement(QListView.Movement.Static)
        self.film.setFlow(QListView.Flow.LeftToRight)
        self.film.setWrapping(False)
        self.film.setIconSize(QSize(112,63))
        self.film.setGridSize(QSize(123,91))
        self.film.setMinimumHeight(90)
        self.film.currentItemChanged.connect(self.from_film)
        self.rows.addWidget(self.film)
        self.film.setVisible(bool(self.prefs.value("filmstrip",True,type=bool)))
        self.rows.setStretchFactor(0,1)
        self.reset_panels()
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.statusBar().addWidget(self.status,1)
        self.update_controls()

    def reset_panels(self):
        self.columns.setSizes([292,max(460,self.width()-610),302])
        self.rows.setSizes([max(370,self.height()-217),114])

    def update_scene_title(self):
        if self.sid and self.sid in getattr(self,"by_id",{}):
            caption=self.by_id[self.sid]["caption"].replace("\n"," ")
            self.title.setText(self.sid if self.width()<1100 else self.sid+"   /   "+elide(caption,65))

    def safe(self,fn):
        try:
            fn()
        except Exception as error:
            log_event("validation_failure", component="window",
                      exception_type=type(error).__name__, message=str(error)[:1000])
            QMessageBox.warning(self,"StoryImageStudio",str(error))

    def update_controls(self):
        project=self.state.project is not None
        idle=not self.jobs.busy
        self.save_action.setEnabled(project and idle)
        self.story_action.setEnabled(project and idle)
        self.settings_action.setEnabled(project and idle)
        self.export_action.setEnabled(project and idle)
        selected_ids=self.selected() if project else []
        selected=bool(selected_ids)
        resumable=project and any(row.get("status") in ("pending","failed","cancelled")
                                  for row in self.state.rows.values())
        for index,action in enumerate(self.render_actions):
            valid=project and (index==0 or index==1 and selected or index==2 and selected or index==3 and resumable)
            action.setEnabled(valid and idle)
        for widget in (self.save_button,self.render_button):
            widget.setEnabled(project and idle)
        has_scene=project and bool(self.sid)
        row_data=self.state.rows.get(self.sid,{}) if has_scene else {}
        rendered=row_data.get("status")=="done"
        locked=bool(has_scene and self.sid in self.state.project.data["locked"])
        art=services.art_status(self.state.project,self.state.side,self.sid) if has_scene else "pending"
        selected_reviewable=bool(selected_ids) and all(
            self.state.rows.get(sid,{}).get("status")=="done" and sid not in self.state.project.data["locked"]
            for sid in selected_ids) if project else False
        selected_approved=selected_reviewable and all(
            services.art_status(self.state.project,self.state.side,sid)=="approved" for sid in selected_ids)
        self.visual_button.setVisible(bool(project and supports_visual(self.state.project.data["settings"],self.state.board,self.sid)))
        self.visual_button.setEnabled(has_scene and idle and not locked)
        self.preview_button.setEnabled(has_scene and idle)
        self.approve_button.setEnabled(selected_reviewable and idle and not selected_approved)
        self.reject_action.setEnabled(selected_reviewable and idle)
        self.issue_action.setEnabled(selected_reviewable and idle)
        self.warnings_button.setEnabled(project and idle)
        self.lock_button.setEnabled(has_scene and idle and rendered and art=="approved" and not locked)
        self.unlock_button.setEnabled(has_scene and idle and locked)
        self.side.setEnabled(project and idle)

    def show_info(self,text):
        root = str(self.state.project.root) if self.state.project else "Chưa mở dự án"
        value = f"{text}    •    {root}    •    Runtime  {PathManager().data}"
        self.status.setToolTip(value)
        self.status.setText(value)

    def theme(self):
        self.dark = not self.dark
        self.setStyleSheet(stylesheet(self.dark))

    def toggle_filmstrip(self,visible):
        self.film.setVisible(visible)
        self.prefs.setValue("filmstrip",visible)
        if visible:
            sizes=self.rows.sizes()
            self.rows.setSizes([max(280,sizes[0]-70),114])

    def project_settings(self):
        if not self.state.project or not self.apply():
            return
        dialog=ProjectSettingsDialog(self,self.state.board,self.state.project.data["settings"])
        if not dialog.exec():
            return
        style,settings=dialog.values()
        board=deepcopy(self.state.board)
        board["style"]=style
        try:
            self.state.edit(board,settings)
        except (ValueError,TypeError,KeyError) as error:
            QMessageBox.warning(self,"Không áp dụng được thiết lập",str(error))
            return
        self.refresh()

    def background_library(self):
        if not self.state.project or not self.sid or not self.apply():
            return
        scene=deepcopy(self.by_id[self.sid])
        dialog=BackgroundLibraryDialog(self,deepcopy(self.state.board),self.state.project.root,
                                       scene,self.state.side)
        if not dialog.exec():
            return
        values=dialog.values()
        context=dict(root=self.state.project.root,sid=self.sid,values=values)
        if values["source"]:
            self.background_context=context
            self.jobs.start("background_import",
                            lambda:services.store_background(values["source"],context["root"]))
            return
        self.apply_background(context,None)

    def apply_background(self,context,stored):
        board=deepcopy(self.state.board)
        changed_asset=None
        try:
            values=context["values"]
            location=board["locations"][values["location"]]
            if stored:
                relative,created,_=stored
                changed_asset=(self.state.project.root/relative,created)
                location["image"]=relative
            elif values["existing"]:
                location["image"]=values["existing"]
            target=next(item for item in board["scenes"] if item["id"]==context["sid"])
            target["location"]=values["location"]
            if values["variant"] is None:
                target.pop("background_variant",None)
            else:
                target["background_variant"]=values["variant"]
            self.state.edit(board)
        except (OSError,ValueError,TypeError,KeyError,StopIteration) as error:
            if changed_asset and changed_asset[1]:
                try:
                    with writer_lock(context["root"]):
                        changed_asset[0].unlink(missing_ok=True)
                except (OSError,RenderError):
                    pass
            QMessageBox.warning(self,"Không áp dụng được phông nền",str(error))
            return
        self.pending=False
        self.refresh()
        self.background_context=None

    def focus(self):
        if self.focus_mode:
            self.showNormal()
            if self.maximized:
                self.showMaximized()
            self.columns.restoreState(self.old_columns)
            self.rows.restoreState(self.old_rows)
        else:
            self.maximized = self.isMaximized()
            self.old_columns,self.old_rows = self.columns.saveState(),self.rows.saveState()
            self.columns.setSizes([0,1,0])
            self.rows.setSizes([1,0])
            self.showFullScreen()
        self.focus_mode = not self.focus_mode

    def escape(self):
        if self.focus_mode:
            self.focus()

    def recents(self):
        self.recent_menu.clear()
        for path in self.prefs.value("recent",[],type=list):
            self.action(self.recent_menu,path,lambda p=path:self.guard(lambda:self.ctrl.open(p)))

    def guard(self,fn):
        if self.jobs.busy:
            self.show_info("Hãy chờ tác vụ hiện tại kết thúc.")
            return
        if self.pending or self.state.dirty:
            b = QMessageBox.StandardButton
            choice = QMessageBox.question(self,"Chưa lưu","Lưu thay đổi trước khi tiếp tục?",b.Save|b.Discard|b.Cancel,b.Save)
            if choice==b.Cancel:
                return
            if choice==b.Save:
                if self.apply():
                    self.after_save = fn
                    self.ctrl.save()
                return
        fn()

    def browse(self):
        path,_ = QFileDialog.getOpenFileName(self,"Mở dự án","","Dự án (project.json)")
        if path:
            self.guard(lambda:self.ctrl.open(Path(path).parent))

    def new(self):
        dialog = StoryEditor(self,self.registry)
        if dialog.exec():
            self.guard(lambda:self.ctrl.create(dialog.target,dialog.validated,self.registry,dialog.bindings,
                                               engine=dialog.engine_box.currentData(),ai="offline"))

    def review_story(self):
        if self.jobs.busy or not self.state.project or not self.apply():
            return
        dialog = StoryEditor(self,self.registry,self.state.project)
        if "orientation" not in self.state.board.get("director",{}):
            dialog.start_side = self.state.side
            dialog.orientation.setCurrentIndex(dialog.orientation.findData(self.state.side))
        for i,scene in enumerate(self.state.board["scenes"]):
            if self.sid==scene["id"]:
                dialog.table.setCurrentCell(i,7)
        if dialog.exec():
            try:
                if self.state.board!=dialog.validated:
                    self.state.edit(dialog.validated)
                if dialog.table.currentRow()>=0:
                    self.sid = dialog.table.item(dialog.table.currentRow(),0).text()
                self.side.setCurrentIndex(self.side.findData(dialog.orientation.currentData()))
                self.refresh()
            except (ValueError,KeyError,TypeError) as error:
                QMessageBox.warning(self,"Cần chỉnh lại",str(error))
        dialog.deleteLater()

    def save(self,copy=False):
        if not self.state.project or not self.apply():
            return
        path = choose_target(self) if copy else None
        if not copy or path:
            self.ctrl.save(path)

    def adopt(self):
        self.pending = False
        self.quick = None
        p = self.state.project
        if not p or getattr(self,"last_root",None)!=p.root:
            self.filter.blockSignals(True)
            self.filter.setCurrentIndex(0)
            self.filter.blockSignals(False)
            self.sid = None
            self.last_root = p.root if p else None
            if p and "orientation" in self.state.board.get("director",{}):
                self.state.side = self.state.board["director"]["orientation"]
                self.side.blockSignals(True)
                self.side.setCurrentIndex(self.side.findData(self.state.side))
                self.side.blockSignals(False)
        if p:
            recent = self.prefs.value("recent",[],type=list)
            self.prefs.setValue("recent",[str(p.root)]+[r for r in recent if r!=str(p.root)][:9])
        self.refresh()
        self.show_info("Sẵn sàng")
        self.fetch_thumbs()

    def fetch_thumbs(self):
        if self.thumb_job:
            self.thumb_job.cancel()
        if self.state.project:
            p,side = deepcopy(self.state.project),self.state.side
            group = p.data["outputs"].get(side,{})
            missing = {k:r for k,r in group.items() if r.get("file") and r.get("sha256") not in self.thumbs}
            if not missing:
                return
            p.data["outputs"][side] = missing
            def read_icons():
                self.thumbs_ready.emit((p.root,side,services.thumbnails(p,side)))
            self.thumb_job = self.reader.submit(read_icons)

    def set_thumbs(self,result):
        root,side,items = result
        if not self.state.project or root!=self.state.project.root or side!=self.state.side:
            return
        for key,(sha,data) in items.items():
            pix = QPixmap()
            pix.loadFromData(data)
            self.thumbs[sha] = QIcon(pix)
        for view in (self.list,self.film):
            for i in range(view.count()):
                item = view.item(i)
                sha = self.state.rows.get(item.data(USER),{}).get("sha256")
                if sha in self.thumbs:
                    item.setIcon(self.thumbs[sha])
        if len(self.thumbs)>350:
            self.thumbs = dict(list(self.thumbs.items())[-180:])

    def change_side(self):
        if not self.apply():
            self.side.blockSignals(True)
            self.side.setCurrentIndex(self.side.findData(self.state.side))
            self.side.blockSignals(False)
            return
        self.state.side = self.side.currentData()
        self.refresh()
        self.fetch_thumbs()

    def update_title(self):
        title = self.state.board["title"] if self.state.project else "StoryImageStudio"
        self.setWindowTitle(title+(" *" if self.pending or self.state.dirty else "")+"   ·   StoryImageStudio 5.0")

    def refresh(self):
        if self.pending and not self.apply():
            return
        self.update_title()
        for view in (self.list,self.film):
            view.blockSignals(True)
            view.clear()
        self.by_id,self.messages = {},{}
        p = self.state.project
        current = 0
        if p:
            board = self.state.board
            self.directions = services.directions(board,self.state.side,p.data["settings"],self.state.rows)
            for s in board["scenes"]:
                k = s["id"]
                self.by_id[k] = s
                row_data = self.state.rows.get(k,{})
                tech = row_data.get("status","pending")
                art = services.art_status(p,self.state.side,k)
                locked = k in p.data["locked"]
                messages = [w for w in board.get("warnings",[]) if w.split(" ")[0]==k]
                shot = self.directions[k][1]
                messages.extend(row_data.get("warnings",[]) if tech=="done" else shot.get("rig_warnings",[]))
                if shot["preview_engine"] in ("hybrid","godot"):
                    missing = [a for a in s["actors"] if not board["characters"][a].get("model")
                               and board["characters"][a]["species"] in ("human","fantasy")]
                    if missing:
                        messages.append("Thiếu GLB cho "+", ".join(missing)+
                                        ". Hình học Godot mặc định có thể sai hình dáng. Dùng Sprite hoặc gán rig khi nhập.")
                for record in (row_data.get("art",{}),p.data.get("review",{}).get(k,{})):
                    if record.get("issue"):
                        messages.append(record["issue"])
                if row_data.get("error"):
                    messages.append(row_data["error"]["message"])
                self.messages[k] = messages
                flags = {"all",tech}
                if art!="pending":
                    flags.add(art)
                if tech in ("cancelled","stale"):
                    flags.add("pending")
                if messages:
                    flags.add("warning")
                if locked:
                    flags.add("locked")
                loc = board["locations"][s["location"]]["name"]
                actors_text=" ".join(board["characters"][a]["name"]+" "+a for a in s["actors"])
                prop_text=board.get("props",{}).get(s.get("prop"),{}).get("name",s.get("prop",""))
                haystack=" ".join((k,s["caption"],actors_text,loc,s["action"],s["camera"],prop_text)).casefold()
                if self.search.text().strip().casefold() not in haystack:
                    continue
                if self.filter.currentData() not in flags:
                    continue
                if k==self.sid:
                    current = self.list.count()
                actors = ", ".join(board["characters"][a]["name"] for a in s["actors"])
                desc = f'{k}   {elide(" ".join(s["caption"].split()),25)}\n{actors}  ·  {loc}\n{TECH[tech]}  ·  {ART[art]}'
                if locked:
                    desc += "  ·  Khóa"
                if messages:
                    desc += f"   ⚠ {len(messages)}"
                for view,text in ((self.list,desc),(self.film,k+("  ⚠" if messages else ""))):
                    item = QListWidgetItem(text)
                    item.setData(USER,k)
                    item.setToolTip(s["caption"]+"\n"+desc+"\n"+"\n".join(messages))
                    item.setIcon(self.thumbs.get(row_data.get("sha256"),self.placeholder))
                    color=QColor("#b83232") if tech=="failed" else QColor("#a66a00") if messages else QColor("#2c6a49") if art=="approved" else None
                    if color:
                        item.setForeground(QBrush(color))
                    view.addItem(item)
        for view in (self.list,self.film):
            view.setCurrentRow(current if view.count() else -1)
            view.blockSignals(False)
        self.sid = self.list.currentItem().data(USER) if self.list.currentItem() else None
        self.count.setText(f"PHÂN CẢNH   {self.list.count()}/{len(self.by_id)}")
        self.warnings_button.setText(f"⚠ {sum(map(len,self.messages.values()))}")
        self.warnings_button.setToolTip(f"Mở danh sách cảnh báo · {sum(map(len,self.messages.values()))} mục")
        self.show_scene()
        self.update_controls()

    def from_film(self,item):
        if item:
            sid=item.data(USER)
            for index in range(self.list.count()):
                if self.list.item(index).data(USER)==sid:
                    self.list.setCurrentRow(index)
                    break

    def choose(self,item):
        if item is None:
            return
        k = item.data(USER)
        if self.pending:
            if not self.apply():
                self.sync_selection()
                return
        if not any(self.list.item(i).data(USER)==k for i in range(self.list.count())):
            return
        self.sid = k
        self.show_scene()

    def sync_selection(self):
        for view in (self.list,self.film):
            view.blockSignals(True)
            for i in range(view.count()):
                if view.item(i).data(USER)==self.sid:
                    if view.currentRow()!=i:
                        view.setCurrentRow(i)
                    view.scrollToItem(view.item(i))
                    break
            view.blockSignals(False)

    def show_scene(self):
        self.inspector.timer.stop()
        self.pending = self.before = False
        self.quick = None
        self.update_title()
        self.sync_selection()
        self.inspector.setEnabled(bool(self.sid))
        if not self.sid:
            self.title.setText("StoryImageStudio")
            self.canvas.display()
            start,layout = panel()
            layout.addWidget(header("BẮT ĐẦU"))
            layout.addWidget(button("Tạo từ TXT, SRT hoặc JSON…",self.new,primary=True))
            layout.addWidget(button("Mở dự án…",self.browse))
            layout.addWidget(note("Tạo bản nháp từ truyện hoặc mở dự án để duyệt và dựng ảnh."))
            layout.addStretch()
            self.inspector.setWidget(start)
            self.inspector.setEnabled(True)
            self.compare_button.setEnabled(False)
            self.badge.setText("Không có cảnh phù hợp." if self.state.project else "Tạo dự án từ truyện hoặc mở project.json để bắt đầu.")
            self.update_controls()
            return
        s = self.by_id[self.sid]
        self.inspector.load(self.state,s,self.directions[self.sid])
        row_data=self.state.rows.get(self.sid,{})
        self.compare_button.setEnabled(bool(row_data.get("before") or self.quick))
        self.update_scene_title()
        self.title.setToolTip(s["caption"])
        self.draw()
        self.update_controls()

    def edit_visual(self):
        from .visual_editor import VisualEditor
        from .render_adapter import apply_draft
        if self.jobs.busy or not self.sid or self.sid in self.state.project.data["locked"]:
            return
        preferred = self.inspector.person_key
        if not supports_visual(self.state.project.data["settings"],self.state.board,self.sid):
            return
        if not self.apply():
            return
        side, sid = self.state.side, self.sid
        project = self.state.project
        editor = VisualEditor(self,self.jobs.worker,self.state.project.root,
                              self.state.board,side,sid,preferred,hybrid=self.state.project.data["settings"]["engine"]=="hybrid")
        try:
            if (editor.exec() != QDialog.DialogCode.Accepted or project is not self.state.project
                    or self.state.side!=side or self.sid!=sid):
                return
            board = deepcopy(self.state.board)
            scene = next(s for s in board["scenes"] if s["id"]==sid)
            apply_draft(scene,side,editor.layout_data)
            self.state.edit(board)
            self.refresh()
            if editor.key[0]=="actors":
                self.inspector.person.setCurrentIndex(self.inspector.person.findData(editor.key[1]))
            self.quick = editor.png
            self.draw()
        finally:
            editor.deleteLater()

    def draw(self):
        if not self.sid:
            return
        item = self.state.rows.get(self.sid,{})
        status = item.get("status","pending")
        pix = QPixmap()
        if self.quick and not self.before:
            pix.loadFromData(self.quick)
            label = "NHÁP SPRITE  ·  Không dùng AI, chưa lưu ảnh"
            display_key=("quick",self.sid,self.quick)
        else:
            path = item.get("before" if self.before and not self.quick else "file")
            if path:
                image_path=local(self.state.project.root,path)
                pix.load(str(image_path))
                display_key=(str(image_path),item.get("sha256"),"before" if self.before else "current")
            else:
                display_key=("missing",self.sid,"before" if self.before else "current")
            label = "ẢNH TRƯỚC" if self.before else (
                "HIỆN HÀNH" if status=="done" and not pix.isNull() else TECH[status].upper())
            if pix.isNull():
                label = "Chưa có ảnh trước" if self.before else "Chưa có ảnh  ·  "+TECH[status]
            elif not self.before:
                label += "  ·  "+item.get("settings",{}).get("engine","")+"  ·  "+str(pix.width())+" × "+str(pix.height())
        self.canvas.display(pix,display_key)
        self.compare_button.setText("Hiện hành" if self.before else "So sánh")
        self.badge.setText(("ĐANG SỬA  ·  Ảnh chưa cập nhật" if self.pending else label)
                           +"    /    "+ART[services.art_status(self.state.project,self.state.side,self.sid)]
                           +("    /    Đã khóa" if self.sid in self.state.project.data["locked"] else ""))

    def compare(self):
        if self.sid:
            row_data=self.state.rows.get(self.sid,{})
            if not self.quick and not row_data.get("before"):
                self.before=False
                self.draw()
                return
            if self.quick:
                self.quick = None
                self.before = False
            else:
                self.before = not self.before
            self.draw()

    def mark_pending(self):
        self.pending = True
        self.badge.setText("ĐANG SỬA  ·  Ảnh chưa cập nhật, bấm Áp dụng để kiểm tra.")
        self.update_title()

    def apply(self):
        if not self.pending:
            return True
        try:
            s = self.inspector.values()
            board = deepcopy(self.state.board)
            if s.get("prop"):
                board["props"].setdefault(s["prop"],self.inspector.props[s["prop"]])
            board["scenes"] = [s if old["id"]==self.sid else old for old in board["scenes"]]
            self.state.edit(board)
        except (ValueError,TypeError,KeyError) as error:
            QMessageBox.warning(self,"Cần chỉnh lại",str(error))
            return False
        self.pending = False
        self.refresh()
        return True


    def selected(self):
        ids = {i.data(USER) for i in self.list.selectedItems()}
        return [k for k in self.by_id if k in ids]

    def modify(self,mode):
        if not self.sid or not self.apply():
            return
        board = deepcopy(self.state.board)
        scenes = board["scenes"]
        i = next(i for i,s in enumerate(scenes) if s["id"]==self.sid)
        new_id = self.sid
        if mode=="remove":
            ids = self.selected()
            if QMessageBox.question(self,"Xóa cảnh","Xóa "+", ".join(ids)+" khỏi bản làm việc?")!=QMessageBox.StandardButton.Yes:
                return
            board["scenes"] = [s for s in scenes if s["id"] not in ids]
            new_id = board["scenes"][min(i,len(board["scenes"])-1)]["id"] if board["scenes"] else None
        elif mode in ("up","down"):
            j = i+(-1 if mode=="up" else 1)
            if not 0<=j<len(scenes):
                return
            scenes[i],scenes[j] = scenes[j],scenes[i]
        else:
            new_id = next(f"s{n:03}" for n in range(len(scenes)+1,len(scenes)+1002)
                          if f"s{n:03}" not in self.by_id)
            original = scenes[i]
            new = deepcopy(original)
            if mode=="new":
                text,ok = QInputDialog.getText(self,"Thêm cảnh","Lời kể")
                if not ok:
                    return
                new = dict(caption=text,location=original["location"],actors=original["actors"][:],
                           duration=3,action="look",camera="medium")
            new["id"] = new_id
            scenes.insert(i+1,new)
        self.state.edit(board)
        self.sid = new_id
        self.filter.setCurrentIndex(0)
        self.refresh()

    def require_saved(self,fn):
        if self.state.project and self.apply():
            if self.state.dirty:
                if QMessageBox.question(self,"Lưu dự án","Lưu thay đổi để tiếp tục?")==QMessageBox.StandardButton.Yes:
                    self.after_save = fn
                    self.ctrl.save()
            else:
                fn()

    def produce(self,mode):
        ids = self.selected()
        self.require_saved(lambda:self.ctrl.produce(mode,ids))

    def review(self,decision):
        if not self.sid:
            return
        if self.before or self.quick or self.pending:
            raise ValueError("Hãy quay về ảnh hiện hành trước khi duyệt.")
        ids = self.selected()
        issue = ""
        if decision=="issue":
            issue,ok = QInputDialog.getText(self,"Ghi nhận lỗi","Vấn đề mỹ thuật")
            if not ok or not issue.strip():
                return
        self.require_saved(lambda:self.ctrl.review(ids,decision,issue))

    def preview(self):
        if self.sid and self.apply():
            self.ctrl.preview(self.sid)

    def export(self):
        self.require_saved(self.export_dialog)

    def export_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Xuất ảnh PNG")
        form = QFormLayout(dialog)
        mode = combo({"all":"Tất cả","selected":"Cảnh đã chọn","approved":"Chỉ ảnh đã duyệt"})
        side = combo({"wide":"16:9","portrait":"9:16"},self.state.side)
        names = combo({"index":"001, 002…","id":"Theo ID cảnh"})
        for title,widget in (("Phạm vi",mode),("Tỷ lệ",side),("Tên tệp",names)):
            widget.setMinimumWidth(170)
            form.addRow(title,widget)
        form.addRow(button("Chọn nơi xuất…",dialog.accept,primary=True))
        if not dialog.exec():
            return
        args = side.currentData(),mode.currentData(),self.selected()
        ready,missing,pending = services.export_plan(self.state.project,*args)
        if not ready:
            raise ValueError(f"Không có ảnh hiện hành phù hợp. Thiếu {len(missing)} ảnh.")
        if missing or pending:
            msg = f"Thiếu hoặc cũ · {', '.join(missing)}\nChưa duyệt · {', '.join(pending)}\nXuất {len(ready)} ảnh hợp lệ?"
            if QMessageBox.question(self,"Kiểm tra trước khi xuất",msg)!=QMessageBox.StandardButton.Yes:
                return
        folder = QFileDialog.getExistingDirectory(self,"Chọn thư mục cha")
        if folder:
            self.ctrl.export(*args,folder,names.currentData()=="index",True)

    def source(self):
        if self.state.project:
            report(self,"Văn bản nguồn",self.state.board["source"])

    def warnings(self):
        if self.state.project:
            rows=[]
            known=set()
            board=self.state.board
            for sid,(requested,shot) in self.directions.items():
                for message in shot.get("rig_warnings",[]):
                    actor=next((name for name in shot["actors"] if message.startswith(name+" ")),"")
                    if actor:
                        request=requested.get(actor,{})
                        actual=shot["placement"].get(actor,{})
                        pose=actual.get("animation",actual.get("pose",""))
                        if actual.get("nuzzle"):
                            pose="Áp đầu / cọ má"
                        profile=board["characters"][actor]
                        caps=profile.get("asset",{}).get("capabilities",[])
                        if actual.get("nuzzle") and shot.get("action")=="hug":
                            verdict="Phù hợp theo capability · thay thế gần nghĩa"
                        elif request.get("pose")!=actual.get("pose") and shot.get("action") in ("take","carry","give","put","point"):
                            verdict="Có thể làm mất ý nghĩa cảnh · cần duyệt"
                        else:
                            verdict="Cần chỉnh pose hoặc đổi asset"
                        rows.append(dict(scene=sid,caption=self.by_id[sid]["caption"],actor=profile["name"],
                            asset=profile.get("asset",{}).get("id",profile.get("model","Chưa gán asset")),
                            action=ACTION_UI.get(shot.get("action",""),shot.get("action","")),
                            requested=POSE_UI.get(request.get("pose",""),request.get("pose","")),
                            actual=POSE_UI.get(pose,pose),cause=message,
                            capability=", ".join(caps)+" · "+verdict))
                    else:
                        rows.append(dict(scene=sid,caption=self.by_id[sid]["caption"],cause=message,
                                         capability="Fallback của rig"))
                    known.add((sid,message))
            for sid,messages in self.messages.items():
                for message in messages:
                    if (sid,message) not in known:
                        rows.append(dict(scene=sid,caption=self.by_id[sid]["caption"],cause=message,
                                         capability="Cảnh báo project / render"))
            dialog=FallbackWarningDialog(self,rows)
            dialog.sceneSelected.connect(self.select_warning_scene)
            dialog.exec()

    def select_warning_scene(self,sid):
        self.filter.setCurrentIndex(self.filter.findData("all"))
        self.search.clear()
        for index in range(self.list.count()):
            if self.list.item(index).data(USER)==sid:
                self.list.setCurrentRow(index)
                break

    def reference(self):
        data = read(SOURCE_ROOT/"benchmarks/phase42-rtx3060.json")
        warnings=data["dell_crosscheck"]["hybrid"]["lantern-"+self.state.side]["warnings"]
        from benchmark42 import BINDINGS
        from benchmark_visual import STORIES
        source=read(STORIES/"lantern.json")
        scenes={scene["id"]:scene for scene in source["scenes"]}
        asset_ids={slot.split(".",1)[1]:asset for slot,asset in BINDINGS["lantern"].items()}
        manifest_path=SOURCE_ROOT/data.get("assets",{}).get("manifest","runtime-data/library41/manifest.json")
        try:
            manifest=read(manifest_path)
            assets={item["id"]:item for item in manifest.get("assets",[])}
        except (OSError,ValueError,KeyError,TypeError):
            assets={}
        rows=[]
        for item in warnings:
            sid,message=item["scene"],item["message"]
            actor=message.split(" ",1)[0]
            scene=scenes.get(sid,{})
            action=scene.get("action","")
            requested=scene.get("state",{}).get(actor,{}).get("pose",action)
            nuzzle="áp đầu" in message
            actual="Áp đầu / cọ má" if nuzzle else POSE_UI.get("look","look")
            asset_id=asset_ids.get(actor,"")
            capabilities=assets.get(asset_id,{}).get("capabilities",[])
            if nuzzle and action=="hug":
                verdict="Chấp nhận được · áp đầu/cọ má là thay thế gần nghĩa, không phải ôm humanoid"
            elif action in ("take","carry","give","put","point"):
                verdict="Có thể làm mất ý nghĩa cảnh · đổi asset nếu cần giữ hành động"
            elif action=="sit" and "sit" not in capabilities:
                verdict="Cần đổi asset · manifest rig không có animation ngồi"
            else:
                verdict="Cần chỉnh pose · giữ nội dung lời thoại, hướng nhân vật vào tương tác"
            rows.append(dict(scene=sid,caption=scene.get("caption",""),actor=actor,
                asset=asset_id or "MISSING",action=ACTION_UI.get(action,action),
                requested=POSE_UI.get(requested,requested),actual=actual,
                cause=message,capability=(", ".join(capabilities) if capabilities else "MISSING · capability manifest")
                    +" · "+verdict))
        dialog=FallbackWarningDialog(self,rows)
        dialog.setWindowTitle(f"Lantern · Hybrid GLB · Dell 4.2 · {len(rows)} fallback")
        dialog.sceneSelected.connect(self.select_warning_scene)
        dialog.exec()

    def assets(self):
        self.jobs.start("assets",lambda:services.asset_rows(self.registry,self.state.project))

    def load_registry(self):
        path,_ = QFileDialog.getOpenFileName(self,"Nạp thư viện cho phiên này","","Registry (*.json)")
        if path:
            self.jobs.start("registry",lambda:Registry(path))

    def paths(self):
        paths = PathManager()
        report(self,"Cấu hình",dict(runtime=paths.data,assets=paths.data/"assets",cache=paths.runtime_path("cache"),
               project=self.state.project.root if self.state.project else None,
               settings=self.state.project.data["settings"] if self.state.project else {},registry=list(self.registry.entries)))

    def archive(self):
        p = self.state.project
        if p and QMessageBox.question(self,"Cache","Đổi tên cache dự án thành thư mục dự phòng? Lần dựng mới có thể chậm hơn.")==QMessageBox.StandardButton.Yes:
            self.jobs.start("archive",lambda:services.archive_cache(p))

    def audit(self):
        if not self.state.project:
            raise ValueError("Hãy mở dự án.")
        return self.state.project.technical(self.state.side=="portrait")

    def logs(self):
        log = "\n".join(json.dumps(e,ensure_ascii=False,default=str) for e in self.events)
        if self.state.project:
            last = self.state.project.data.get("last_job",{})
            job_id = self.events[-1].get("job_id") if self.events else None
            job_id = job_id or last.get("job_id")
            if job_id:
                path = local(self.state.project.root,"outputs/"+job_id+"/worker.log")
                log += "\n"+str(path)+"\n"
                if path.exists():
                    with path.open("rb") as file:
                        file.seek(max(0,path.stat().st_size-32768))
                        log += file.read().decode("utf8","replace")
        report(self,"Nhật ký · 32 KiB cuối",log or "Chưa có lô.")

    def started(self,name):
        self.rows.setEnabled(False)
        self.menuBar().setEnabled(False)
        self.side.setEnabled(False)
        for b in self.top_buttons:
            b.setEnabled(False)
        self.cancel_button.setEnabled(name=="render")
        self.show_info("Đang xử lý · "+TASKS_UI.get(name,name))
        if name=="render":
            self.events.clear()
            self.badge.setText("ĐANG DỰNG  ·  Ảnh hiển thị là kết quả trước")
        self.tick()

    def tick(self):
        if self.jobs.busy:
            elapsed = monotonic()-self.jobs.start_time
            label = TASKS_UI.get(self.jobs.task,self.jobs.task)
            if self.jobs.task=="render" and self.events:
                e = self.events[-1]
                label = f'{e["job_id"][:9]}   ·   {STAGES_UI.get(e["stage"],e["stage"])}'
                if e["total"]:
                    label += f'   ·   {e["completed"]}/{e["total"]}'
            self.job_line.setText(f"{label}   ·   {elapsed:.1f} s")
            self.job_line.setToolTip(str(self.events[-1]) if self.events else label)

    def progress(self,e):
        self.events.append(e)
        self.tick()

    def idle(self):
        self.rows.setEnabled(True)
        self.menuBar().setEnabled(True)
        self.side.setEnabled(True)
        for b in self.top_buttons:
            b.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.update_controls()
        self.job_line.setText(f"Hoàn tất   ·   {monotonic()-self.jobs.start_time:.1f} s")
        self.show_info("Sẵn sàng")
        if self.closing:
            QTimer.singleShot(0,self,self.close)
        return self.closing

    def finished(self,name,value):
        if self.idle():
            return
        if name=="stale":
            self.after_save = None
            self.show_info("Đã bỏ kết quả của project đã đóng hoặc đã đổi.")
            return
        if name=="save" and self.after_save:
            fn,self.after_save = self.after_save,None
            self.safe(fn)
        elif name=="render":
            n = len(value["rendered"])
            hits = len(value["ready"])-n
            mode = value.get("execution") or value.get("report",{}).get("execution","full" if n else "exact")
            bg_hits = value.get("report",{}).get("background_cache_hits",0)
            status_label = {
                "exact": "Reused output",
                "composition": "Composition only",
                "reused_background": "Reused background",
                "layers": "Reused background · Rebuilt character layer" if bg_hits else "Rebuilt character layer",
                "full": "Full render",
            }.get(mode,"Full render")
            path = self.state.project.root/"outputs"/value["job_id"] if n else self.state.project.root/"outputs"
            text = f'{value["job_id"][:9]}   ·   {status_label}   ·   {n} ảnh mới   ·   {hits} dùng lại   ·   {monotonic()-self.jobs.start_time:.1f} s'
            self.job_line.setText(text)
            self.job_line.setToolTip(text+"\n"+str(path))
            self.events.append(dict(job_id=value["job_id"],path=str(path),settings=value["settings"],
                                    rendered=value["rendered"],ready=value["ready"],warnings=self.messages,
                                    execution=mode,status_label=status_label,
                                    background_cache_hits=bg_hits))
            self.show_info(str(path))
        elif name=="preview":
            self.quick,self.before = value,False
            self.draw()
        elif name=="background_import":
            context,self.background_context=self.background_context,None
            if context and self.state.project and self.state.project.root==context["root"]:
                self.apply_background(context,value)
            else:
                self.show_info("Đã nhập ảnh nền, nhưng project đã đổi; tệp nền chưa được gán.")
        elif name=="export":
            self.show_info("Đã xuất · "+str(value))
            QMessageBox.information(self,"Đã xuất PNG",str(value))
        elif name=="registry":
            self.registry = value
            self.show_info(f"Đã nạp {len(value.entries)} tài nguyên")
        elif name=="assets":
            AssetBrowser(self,value).exec()
        elif name in ("quick","full","models","cache","audit","archive"):
            report(self,"Kết quả · "+name,value)
        elif name in ("open","new","save_as"):
            self.events.clear()

    def failed(self,error):
        self.after_save = None
        if error.get("task")=="background_import":
            self.background_context=None
        closing = self.idle()
        if error.get("stale_project"):
            self.show_info("Đã bỏ lỗi từ tác vụ thuộc project cũ.")
            return
        if error["task"]=="render":
            self.events.append(error)
            self.draw()
        self.job_line.setText(error["code"]+" · "+error["message"])
        self.job_line.setToolTip(json.dumps(error,ensure_ascii=False))
        if not closing and error["code"]!="cancelled":
            QMessageBox.warning(self,"Lỗi · "+error["code"],error["message"])

    def closeEvent(self,event):
        if self.jobs.busy:
            event.ignore()
            if self.closing:
                return
            msg = "Hủy lô và chờ worker kết thúc?" if self.jobs.cancel_event else "Đóng sau khi tác vụ hiện tại hoàn tất?"
            if QMessageBox.question(self,"Đang xử lý",msg)==QMessageBox.StandardButton.Yes:
                if not self.jobs.busy:
                    QTimer.singleShot(0,self,self.close)
                    return
                self.closing = True
                log_event("gui_shutdown_wait", task=self.jobs.task,
                          project=self.state.project.root if self.state.project else None)
                if self.jobs.cancel_event:
                    log_event("job_cancel_requested", task=self.jobs.task,
                              project=self.state.project.root if self.state.project else None)
                self.jobs.cancel()
                self.show_info("Đang chờ kết thúc an toàn")
                QTimer.singleShot(15000,self,self.close_timeout)
            return
        if self.pending or self.state.dirty:
            self.closing = False
            b = QMessageBox.StandardButton
            choice = QMessageBox.question(self,"Chưa lưu","Lưu thay đổi trước khi thoát?",b.Save|b.Discard|b.Cancel,b.Save)
            if choice!=b.Discard:
                event.ignore()
                if choice==b.Save and self.apply():
                    self.after_save = self.close
                    self.ctrl.save()
                return
        if self.focus_mode:
            self.focus()
        self.prefs.setValue("geometry",self.saveGeometry())
        self.prefs.setValue("columns",self.columns.saveState())
        self.prefs.setValue("rows",self.rows.saveState())
        self.prefs.setValue("dark",self.dark)
        self.prefs.sync()
        log_event("gui_shutdown", project=self.state.project.root if self.state.project else None)
        self.jobs.close()
        self.reader.shutdown(wait=False,cancel_futures=True)
        log_event("gui_shutdown_complete", project=self.state.project.root if self.state.project else None)
        event.accept()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,"title"):
            self.update_scene_title()

    def close_timeout(self):
        if self.closing and self.jobs.busy:
            self.closing = False
            self.show_info("Đã chờ 15 giây. Cửa sổ vẫn mở cho đến khi worker kết thúc an toàn.")


def main():
    started = monotonic()
    app = QApplication.instance() or QApplication([sys.argv[0]])
    app.setStyle("Fusion")
    window = Window()
    window.show()
    log_event("gui_startup", startup_seconds=monotonic()-started,
              runtime=PathManager().data)
    return app.exec()
