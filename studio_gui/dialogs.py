"""Hộp thoại nhập truyện, gán tài nguyên và xem báo cáo."""
from copy import deepcopy
from pathlib import Path
import json
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QLineEdit, QLabel, QInputDialog, QPlainTextEdit,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QCheckBox, QAbstractItemView, QHeaderView)
from story_engine.director import LIBRARY, PLACES, ITEMS, prompt, read, slug
from story_engine.registry import Registry
from story_engine.schema import SCENE, VIEWS
from story_engine.scenes import compile_board
from .services import parse_story
from .widgets import row, button, combo, note, header, STYLES_UI


def report(parent,title,data):
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    dialog.resize(760,510)
    layout = QVBoxLayout(dialog)
    text = QPlainTextEdit()
    text.setReadOnly(True)
    text.setPlainText(data if isinstance(data,str) else json.dumps(data,indent=2,ensure_ascii=False,default=str))
    layout.addWidget(text)
    layout.addLayout(row(None,button("Đóng",dialog.accept)))
    dialog.exec()


def choose_target(parent):
    path,_ = QFileDialog.getSaveFileName(parent,"Đặt tên thư mục dự án mới","","Thư mục (*)")
    return Path(path) if path else None


class StoryEditor(QDialog):
    def __init__(self,parent,registry=None):
        super().__init__(parent)
        self.setWindowTitle("Story Director   /   Tạo dự án")
        self.resize(1080,640)
        self.registry = registry or Registry()
        self.board = None
        self.bindings = {}
        layout = QVBoxLayout(self)
        self.title = QLineEdit("Truyện mới")
        self.kind = combo(["TXT","SRT","JSON"])
        self.repair = QCheckBox("Sửa hàng rào Markdown và dấu phẩy cuối JSON")
        layout.addLayout(row(header("TÊN TRUYỆN"),self.title,self.kind,self.repair))
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("Dán văn bản hoặc mở TXT, SRT, storyboard JSON của LLM. Ví dụ “Mi đi đến bến cá.”")
        layout.addWidget(self.text,2)
        layout.addLayout(row(button("Mở tệp…",self.browse),button("Dán",self.paste),
                             button("Xuất prompt…",self.export_prompt),None,
                             button("Tạo nháp / Đọc JSON",self.build,primary=True)))
        self.notes = QPlainTextEdit()
        self.notes.setReadOnly(True)
        self.notes.setMaximumHeight(78)
        layout.addWidget(self.notes)
        self.style_box = combo(STYLES_UI)
        self.style_box.setMinimumWidth(155)
        self.engine_box = combo(["auto","sprite","hybrid","godot"])
        self.engine_box.setMinimumWidth(105)
        layout.addLayout(row(button("Thêm vai…",self.add_role),button("Thêm địa điểm…",self.add_place),None,
                             QLabel("Phong cách"),self.style_box,QLabel("Engine"),self.engine_box))
        self.table = QTableWidget(0,9)
        self.table.setHorizontalHeaderLabels(["ID","Lời kể","Vai 1","Vai 2","Vai 3","Địa điểm","Hành động","Góc máy","Đạo cụ"])
        self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0,65)
        layout.addWidget(self.table,3)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.slots_box = combo([])
        self.asset_box = combo([])
        self.slots_box.currentIndexChanged.connect(self.load_assets)
        self.asset_box.activated.connect(self.bind)
        self.slots_box.setMinimumWidth(155)
        self.asset_box.setMinimumWidth(148)
        layout.addLayout(row(QLabel("Gán từ thư viện"),self.slots_box,self.asset_box,None,
                             button("Kiểm tra",self.validate),button("Hủy",self.reject),
                             button("Tạo dự án…",self.create,primary=True)))
        self.text.textChanged.connect(self.invalidate)
        self.kind.currentIndexChanged.connect(self.invalidate)
        self.repair.toggled.connect(self.invalidate)

    def invalidate(self):
        self.board = None
        self.table.setRowCount(0)
        self.slots_box.clear()
        self.notes.clear()

    def browse(self):
        path,_ = QFileDialog.getOpenFileName(self,"Nhập truyện","","Truyện (*.txt *.srt *.json)")
        if path:
            try:
                file = Path(path)
                self.text.setPlainText(file.read_text(encoding="utf-8-sig"))
                self.kind.setCurrentText(file.suffix[1:].upper())
                self.title.setText(file.stem)
            except (OSError,ValueError) as error:
                self.notes.setPlainText(str(error))

    def paste(self):
        self.text.setPlainText(QApplication.clipboard().text())

    def export_prompt(self):
        path,_ = QFileDialog.getSaveFileName(self,"Xuất prompt","prompt.txt","Văn bản (*.txt)")
        if path:
            try:
                with Path(path).open("x",encoding="utf-8") as file:
                    file.write(prompt(self.text.toPlainText()))
            except OSError as error:
                self.notes.setPlainText(str(error))

    def load_assets(self):
        self.asset_box.clear()
        self.asset_box.addItem("Hồ sơ gốc",None)
        slot = self.slots_box.currentText()
        for key,(group,profile,_,_) in self.registry.entries.items():
            if slot.startswith(group+"."):
                self.asset_box.addItem(profile["name"]+" · "+key,key)
        if slot in self.bindings:
            self.asset_box.setCurrentIndex(self.asset_box.findData(self.bindings[slot]))

    def bind(self):
        key = self.slots_box.currentText()
        if self.asset_box.currentData():
            self.bindings[key] = self.asset_box.currentData()
        else:
            self.bindings.pop(key,None)

    def add_role(self):
        if not self.board:
            self.notes.setPlainText("Hãy tạo nháp trước.")
            return
        name,ok = QInputDialog.getText(self,"Nhân vật mới","Tên nhân vật")
        if not ok:
            return
        key = slug(name)
        if not key or key in self.library:
            self.notes.setPlainText("Tên trống hoặc trùng ID.")
            return
        templates = list(read(LIBRARY).values())
        templates.extend(read(Path(__file__).resolve().parents[1]/"examples/stories/tower.json")["characters"].values())
        options = {p["name"]+" · "+p["species"]:p for p in templates}
        label,ok = QInputDialog.getItem(self,"Hồ sơ chung","Dùng tạo hình mẫu",list(options),0,False)
        if ok:
            self.library[key] = dict(deepcopy(options[label]),name=name)
            self.board["characters"][key] = self.library[key]
            self.slots_box.addItem("characters."+key)
            for i in range(self.table.rowCount()):
                for j in range(2,5):
                    self.table.cellWidget(i,j).addItem(key,key)
            self.notes.setPlainText("Đã thêm "+name+" · chọn "+key+" trong cột vai.")

    def add_place(self):
        if not self.board:
            self.notes.setPlainText("Hãy tạo nháp trước.")
            return
        name,ok = QInputDialog.getText(self,"Địa điểm","Tên bối cảnh")
        if not ok:
            return
        key = slug(name)
        if not key or key in self.places:
            self.notes.setPlainText("Địa điểm trống hoặc trùng ID.")
            return
        desc,ok = QInputDialog.getText(self,"Bối cảnh","Mô tả nền cho AI",text=name)
        if ok and desc.strip():
            self.places[key] = dict(name=name,prompt=desc,ground="natural",seed=401+len(self.places))
            self.board["locations"][key] = self.places[key]
            self.slots_box.addItem("locations."+key)
            for i in range(self.table.rowCount()):
                self.table.cellWidget(i,5).addItem(key,key)
            self.notes.setPlainText("Đã thêm "+key+". Nền offline dùng cảnh trí chung.")

    def build(self):
        self.invalidate()
        try:
            b = parse_story(self.text.toPlainText(),self.kind.currentText(),self.title.text(),
                            self.repair.isChecked(),self.registry)
            if self.kind.currentText()=="JSON":
                self.title.setText(b["title"])
            self.bindings = {}
            self.style_box.setCurrentIndex(self.style_box.findData(b["style"]))
            self.library = read(LIBRARY) | b["characters"]
            self.props = {key:dict(name=word,kind=key) for word,key in ITEMS.items()} | b["props"]
            self.places = {slug(k):dict(name=k,prompt=v,ground=g,seed=401)
                           for k,(g,v) in PLACES.items()} | b["locations"]
            for group in ("characters","locations","props"):
                for key in b[group]:
                    self.slots_box.addItem(group+"."+key)
            self.table.setRowCount(len(b["scenes"]))
            for i,s in enumerate(b["scenes"]):
                if len(s["actors"])>3:
                    raise ValueError(f'{s["id"]} vượt 3 vai · {s["actors"]}. Hãy chia cảnh trong nguồn.')
                self.table.setItem(i,0,QTableWidgetItem(s["id"]))
                self.table.setItem(i,1,QTableWidgetItem(s["caption"]))
                for j,key in enumerate(s["actors"]+[None]*(3-len(s["actors"]))):
                    self.table.setCellWidget(i,j+2,combo(list(self.library),key,True))
                self.table.setCellWidget(i,5,combo(list(self.places),s["location"],True))
                self.table.setCellWidget(i,6,combo(SCENE["properties"]["action"]["enum"],s["action"]))
                self.table.setCellWidget(i,7,combo(VIEWS["enum"],s["camera"]))
                self.table.setCellWidget(i,8,combo(list(self.props),s.get("prop"),True))
            self.board = b
            self.validate()
        except (ValueError,KeyError,TypeError,AttributeError,OSError) as error:
            self.notes.setPlainText(str(error))

    def validate(self):
        if not self.board:
            self.notes.setPlainText("Hãy tạo nháp hoặc đọc JSON trước.")
            return False
        b = deepcopy(self.board)
        b["title"] = self.title.text()
        b["style"] = self.style_box.currentData()
        warnings = "\n".join(map(str,b.get("warnings",[]) or []))
        try:
            for i,s in enumerate(b["scenes"]):
                values = [self.table.cellWidget(i,c).currentData() for c in range(2,7)]
                s["actors"] = [v for v in values[:3] if v]
                s["location"],s["action"] = values[3:]
                s["camera"] = self.table.cellWidget(i,7).currentData()
                prop = self.table.cellWidget(i,8).currentData()
                if prop:
                    s["prop"] = prop
                    b["props"].setdefault(prop,self.props[prop])
                else:
                    s.pop("prop",None)
                for k in s["actors"]:
                    b["characters"].setdefault(k,self.library[k])
                if s["location"]:
                    b["locations"].setdefault(s["location"],self.places[s["location"]])
            resolved,_ = self.registry.resolve(b,self.bindings)
            compile_board(resolved,True)
            self.validated = b
            self.notes.setPlainText(f'{len(b["scenes"])} cảnh hợp lệ · Cảnh báo từ nguồn và bản nháp\n'+warnings)
            return True
        except (ValueError,KeyError,TypeError,OSError) as error:
            self.notes.setPlainText(str(error)+"\n"+warnings)
            return False

    def create(self):
        if self.validate():
            self.target = choose_target(self)
            if self.target:
                self.accept()


class AssetBrowser(QDialog):
    def __init__(self,parent,assets):
        super().__init__(parent)
        self.setWindowTitle("Thư viện tài nguyên")
        self.resize(1000,560)
        layout = QVBoxLayout(self)
        query = QLineEdit()
        query.setPlaceholderText("Tìm ID, tên, giấy phép, pose hoặc clip…")
        capability = combo(sorted({cap for a in assets for cap in a["caps"]}),optional=True)
        capability.setItemText(0,"Mọi khả năng")
        layout.addLayout(row(query,capability))
        table = QTableWidget(len(assets),7)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setHorizontalHeaderLabels(["Asset ID","Tên","Loại","Giấy phép","Pose","Animation","Fingerprint"])
        table.setIconSize(QSize(56,56))
        table.verticalHeader().setDefaultSectionSize(62)
        table.setColumnWidth(0,160)
        table.setColumnWidth(4,190)
        table.setColumnWidth(5,175)
        table.horizontalHeader().setStretchLastSection(True)
        for i,a in enumerate(assets):
            for j,key in enumerate(("id","name","type","license","poses","animations","fingerprint")):
                item = QTableWidgetItem(a[key])
                item.setToolTip(a[key]+"\n"+a["source"])
                if j==0 and a["thumb"]:
                    pix = QPixmap()
                    pix.loadFromData(a["thumb"])
                    item.setIcon(QIcon(pix))
                table.setItem(i,j,item)
        def search():
            for i,a in enumerate(assets):
                hide = (query.text().casefold() not in " ".join(table.item(i,j).text() for j in range(7)).casefold()
                        or capability.currentData() and capability.currentData() not in a["caps"])
                table.setRowHidden(i,bool(hide))
        query.textChanged.connect(search)
        capability.currentIndexChanged.connect(search)
        layout.addWidget(table)
        layout.addWidget(note("Ảnh thu nhỏ từ PNG hoặc bản vẽ Sprite. Ô trống khi thiếu ảnh đại diện. Rê chuột để đọc đầy đủ."))
        layout.addLayout(row(None,button("Đóng",self.accept)))
