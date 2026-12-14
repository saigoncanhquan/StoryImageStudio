"""Cửa sổ sản xuất. I/O và renderer chạy qua controller."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from time import monotonic
import json
import sys

from PySide6.QtCore import Qt, QSettings, QTimer, QSize, Signal
from PySide6.QtGui import QAction, QIcon, QPixmap, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QSplitter, QVBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QAbstractItemView, QListView, QFileDialog, QMessageBox, QInputDialog,
    QToolBar, QDialog, QFormLayout, QPlainTextEdit, QSizePolicy, QStyle)
from paths import SOURCE_ROOT, PathManager
from story_engine.director import read
from story_engine.registry import Registry
from story_engine.project import local
from .controller import Controller
from .dialogs import StoryEditor, AssetBrowser, choose_target, report
from .theme import stylesheet
from .widgets import Canvas, Inspector, header, note, row, button, combo
from . import services

TECH = {"pending":"Chờ dựng","done":"Đã dựng","stale":"Ảnh cũ","failed":"Lỗi","cancelled":"Đã hủy"}
ART = {"pending":"Chưa duyệt","approved":"Đã duyệt","rejected":"Từ chối","issue":"Cần sửa"}
FILTERS = {"all":"Tất cả","pending":"Chờ dựng","done":"Đã dựng","approved":"Đã duyệt",
           "rejected":"Từ chối","warning":"Cảnh báo","failed":"Lỗi","locked":"Đã khóa","issue":"Cần sửa"}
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
        self.action(file,"Lưu",self.save,"Ctrl+S")
        self.action(file,"Lưu thành…",lambda:self.save(True),"Ctrl+Shift+S")
        self.action(file,"Đóng dự án",lambda:self.guard(lambda:self.ctrl.adopt(None)),"Ctrl+W")
        self.action(file,"Thoát",self.close,"Alt+F4")
        view = menu.addMenu("Hiển thị")
        self.action(view,"Sáng / tối",self.theme,"Ctrl+T")
        self.action(view,"Toàn màn hình",self.focus,"F11")
        self.action(view,"Hiện lại các bảng",self.reset_panels)
        self.action(view,"Văn bản nguồn",self.source)
        self.action(view,"Cảnh báo",self.warnings)
        render = menu.addMenu("Sản xuất")
        for key,label in (("all","Dựng tất cả"),("selected","Dựng đã chọn"),
                          ("regenerate","Dựng lại"),("resume","Tiếp tục lô dở")):
            self.action(render,label,lambda k=key:self.produce(k))
        self.action(render,"Xuất PNG…",self.export,"Ctrl+E")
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
        add("Lưu",self.save)
        bar.addSeparator()
        add("Thư viện",self.assets)
        self.side = combo({"wide":"16:9   Ngang","portrait":"9:16   Dọc"})
        self.side.setMinimumWidth(119)
        self.side.currentIndexChanged.connect(self.change_side)
        bar.addWidget(self.side)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
        bar.addWidget(spacer)
        add("Tiếp tục",lambda:self.produce("resume"))
        add("Dựng đã chọn",lambda:self.produce("selected"))
        add("▶  Dựng tất cả",lambda:self.produce("all"),True)
        self.cancel_button = add("Hủy lô",self.jobs.cancel)
        self.cancel_button.setEnabled(False)
        add("Xuất PNG",self.export)
        add("Sáng / tối",self.theme).setToolTip("Đổi giao diện sáng / tối")
        self.log_button = add("Nhật ký",self.logs)
        self.top_buttons = [b for b in bar.findChildren(type(self.cancel_button)) if b not in (self.cancel_button,self.log_button)]

        self.rows = QSplitter(Qt.Orientation.Vertical)
        self.columns = QSplitter()
        self.setCentralWidget(self.rows)
        self.rows.addWidget(self.columns)
        left,l = panel()
        left.setMinimumWidth(242)
        left.setMaximumWidth(370)
        self.count = header("PHÂN CẢNH")
        self.filter = combo(FILTERS)
        self.filter.setMinimumWidth(108)
        self.filter.currentIndexChanged.connect(self.refresh)
        l.addLayout(row(self.count,None,self.filter))
        self.list = QListWidget()
        self.list.setIconSize(QSize(62,48))
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.currentItemChanged.connect(self.choose)
        self.list.setUniformItemSizes(True)
        l.addWidget(self.list)
        l.addLayout(row(*[button(t,lambda k=key:self.safe(lambda:self.modify(k)),tip)
                        for t,key,tip in [("＋","new","Thêm cảnh"),("Nhân bản","duplicate","Nhân bản cảnh"),
                                          ("↑","up","Lên"),("↓","down","Xuống"),("Xóa","remove","Xóa cảnh")]]))
        self.columns.addWidget(left)
        center,c = panel()
        self.title = QLabel()
        self.title.setObjectName("title")
        self.title.setMinimumWidth(40)
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
        c.addLayout(row(self.title,button("Trước / Sau",self.compare),button("−",lambda:self.canvas.zoom(.8)),
                        button("Vừa",lambda:self.canvas.fit()),button("+",lambda:self.canvas.zoom(1.25)),
                        button("F11",self.focus,"Toàn màn hình · F11")))
        self.canvas = Canvas()
        c.addWidget(self.canvas,1)
        self.badge = header("")
        self.badge.setWordWrap(True)
        self.badge.setTextFormat(Qt.TextFormat.PlainText)
        c.addWidget(self.badge)
        self.warnings_button = button("Cảnh báo",self.warnings)
        c.addLayout(row(button("Xem nhanh",lambda:self.safe(self.preview)),
                        button("Dựng lại",lambda:self.safe(lambda:self.produce("regenerate"))),
                        self.warnings_button,None,button("Duyệt",lambda:self.safe(lambda:self.review("approved")),primary=True),
                        button("Từ chối",lambda:self.safe(lambda:self.review("rejected"))),
                        button("Ghi lỗi",lambda:self.safe(lambda:self.review("issue")))))
        self.job_line = note()
        self.job_line.setWordWrap(False)
        self.job_line.setMinimumWidth(75)
        self.job_line.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Preferred)
        c.addLayout(row(self.job_line,button("Khóa",lambda:self.safe(lambda:self.review("lock"))),
                        button("Mở khóa",lambda:self.safe(lambda:self.review("unlock")))))
        self.columns.addWidget(center)
        self.inspector = Inspector()
        self.inspector.edited.connect(self.mark_pending)
        self.inspector.apply.connect(lambda:self.safe(self.apply))
        self.inspector.discard.connect(self.show_scene)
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
        self.rows.setStretchFactor(0,1)
        self.reset_panels()
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.statusBar().addWidget(self.status,1)

    def reset_panels(self):
        self.columns.setSizes([292,max(460,self.width()-610),302])
        self.rows.setSizes([max(370,self.height()-217),114])

    def safe(self,fn):
        try:
            fn()
        except Exception as error:
            QMessageBox.warning(self,"StoryImageStudio",str(error))

    def show_info(self,text):
        root = str(self.state.project.root) if self.state.project else "Chưa mở dự án"
        value = f"{text}    •    {root}    •    Runtime  {PathManager().data}"
        self.status.setToolTip(value)
        self.status.setText(value)

    def theme(self):
        self.dark = not self.dark
        self.setStyleSheet(stylesheet(self.dark))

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
                                               engine=dialog.engine_box.currentData()))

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
                if self.filter.currentData() not in flags:
                    continue
                if k==self.sid:
                    current = self.list.count()
                actors = ", ".join(board["characters"][a]["name"] for a in s["actors"])
                loc = board["locations"][s["location"]]["name"]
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
                    view.addItem(item)
        for view in (self.list,self.film):
            view.setCurrentRow(current if view.count() else -1)
            view.blockSignals(False)
        self.sid = self.list.currentItem().data(USER) if self.list.currentItem() else None
        self.count.setText(f"PHÂN CẢNH   {self.list.count()}/{len(self.by_id)}")
        self.warnings_button.setText(f"Cảnh báo  {sum(map(len,self.messages.values()))}")
        self.show_scene()

    def from_film(self,item):
        if item:
            self.list.setCurrentRow(self.film.row(item))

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
            self.badge.setText("Không có cảnh phù hợp." if self.state.project else "Tạo dự án từ truyện hoặc mở project.json để bắt đầu.")
            return
        s = self.by_id[self.sid]
        self.inspector.load(self.state,s,self.directions[self.sid])
        self.title.setText(self.sid+"   /   "+elide(s["caption"].replace("\n"," "),65))
        self.title.setToolTip(s["caption"])
        self.draw()

    def draw(self):
        if not self.sid:
            return
        item = self.state.rows.get(self.sid,{})
        status = item.get("status","pending")
        pix = QPixmap()
        if self.quick and not self.before:
            pix.loadFromData(self.quick)
            label = "NHÁP SPRITE  ·  Không dùng AI, chưa lưu ảnh"
        else:
            path = item.get("before" if self.before and not self.quick else "file")
            if self.before and not path:
                path = item.get("file")
            if path:
                pix.load(str(local(self.state.project.root,path)))
            label = "TRƯỚC  ·  Ảnh tham chiếu" if self.before else (
                "HIỆN HÀNH" if status=="done" and not pix.isNull() else TECH[status].upper())
            if pix.isNull():
                label = "Chưa có ảnh  ·  "+TECH[status]
            elif not self.before:
                label += "  ·  "+item.get("settings",{}).get("engine","")+"  ·  "+str(pix.width())+" × "+str(pix.height())
        self.canvas.display(pix)
        self.badge.setText(("ĐANG SỬA  ·  Ảnh chưa cập nhật" if self.pending else label)
                           +"    /    "+ART[services.art_status(self.state.project,self.state.side,self.sid)]
                           +("    /    Đã khóa" if self.sid in self.state.project.data["locked"] else ""))

    def compare(self):
        if self.sid:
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
            s,style,settings = self.inspector.values()
            board = deepcopy(self.state.board)
            if s.get("prop"):
                board["props"].setdefault(s["prop"],self.inspector.props[s["prop"]])
            board["style"] = style
            board["scenes"] = [s if old["id"]==self.sid else old for old in board["scenes"]]
            self.state.edit(board,settings)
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
            messages = [f"{k}    {w}" for k,items in self.messages.items() for w in items]
            unmatched = [w for w in self.state.board.get("warnings",[]) if w.split(" ")[0] not in self.by_id]
            report(self,"Cảnh báo dự án","\n".join(messages+unmatched) or "Chưa có cảnh báo.")

    def reference(self):
        data = read(SOURCE_ROOT/"benchmarks/phase42-rtx3060.json")
        rows = data["dell_crosscheck"]["hybrid"]["lantern-"+self.state.side]["warnings"]
        report(self,"Lantern · Hybrid GLB · Nghiệm thu Dell 4.2",
               f"{len(rows)} cảnh báo đã ghi nhận trên Dell · {self.side.currentText()}\n\n"+
               "\n".join(r["scene"]+"    "+r["message"] for r in rows))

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
        self.show_info("Đang xử lý · "+name)
        if name=="render":
            self.events.clear()
            self.badge.setText("ĐANG DỰNG  ·  Ảnh hiển thị là kết quả trước")
        self.tick()

    def tick(self):
        if self.jobs.busy:
            elapsed = monotonic()-self.jobs.start_time
            label = self.jobs.task
            if label=="render" and self.events:
                e = self.events[-1]
                label = f'{e["job_id"][:9]}   ·   {e["stage"]}'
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
        self.job_line.setText(f"Hoàn tất   ·   {monotonic()-self.jobs.start_time:.1f} s")
        self.show_info("Sẵn sàng")
        if self.closing:
            QTimer.singleShot(0,self,self.close)
        return self.closing

    def finished(self,name,value):
        if self.idle():
            return
        if name=="save" and self.after_save:
            fn,self.after_save = self.after_save,None
            self.safe(fn)
        elif name=="render":
            n = len(value["rendered"])
            hits = len(value["ready"])-n
            path = self.state.project.root/"outputs"/value["job_id"] if n else self.state.project.root/"outputs"
            text = f'{value["job_id"][:9]}   ·   {n} ảnh mới   ·   {hits} dùng lại   ·   {monotonic()-self.jobs.start_time:.1f} s'
            self.job_line.setText(text)
            self.job_line.setToolTip(text+"\n"+str(path))
            self.events.append(dict(job_id=value["job_id"],path=str(path),settings=value["settings"],
                                    rendered=value["rendered"],ready=value["ready"],warnings=self.messages,
                                    background_cache_hits=value.get("report",{}).get("background_cache_hits")))
            self.show_info(str(path))
        elif name=="preview":
            self.quick,self.before = value,False
            self.draw()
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
        closing = self.idle()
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
        self.jobs.close()
        self.reader.shutdown(wait=False,cancel_futures=True)
        event.accept()

    def close_timeout(self):
        if self.closing and self.jobs.busy:
            self.closing = False
            self.show_info("Đã chờ 15 giây. Cửa sổ vẫn mở cho đến khi worker kết thúc an toàn.")


def main():
    app = QApplication.instance() or QApplication([sys.argv[0]])
    app.setStyle("Fusion")
    window = Window()
    window.show()
    return app.exec()
