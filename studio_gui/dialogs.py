"""Hộp thoại nhập truyện, gán tài nguyên và xem báo cáo."""
from copy import deepcopy
from pathlib import Path
import json
from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QIcon, QPixmap, QImageReader
from PySide6.QtWidgets import (
    QApplication, QDialog, QFileDialog, QLineEdit, QLabel, QInputDialog, QPlainTextEdit,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QCheckBox, QAbstractItemView, QHeaderView,
    QListWidget, QListWidgetItem, QHBoxLayout, QFormLayout, QSizePolicy)
from story_engine.director import LIBRARY, PLACES, ITEMS, read, slug
from story_engine.registry import Registry
from story_engine.schema import SCENE, VIEWS
from .planning import PlanningPanel, SceneChoices, cell
from .services import parse_story, local
from .widgets import row, button, combo, note, header, STYLES_UI
from story_engine.project import ENGINES, BACKENDS, PROFILES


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


class StoryEditor(PlanningPanel,QDialog):
    def __init__(self,parent,registry=None,project=None):
        super().__init__(parent)
        self.project = project
        self.locked = set(project.data["locked"]) if project else set()
        self.raw = None
        self.setWindowTitle("Story Director Lite   /   "+("Kiểm tra truyện" if project else "Tạo dự án"))
        self.resize(1220,820)
        self.registry = registry or Registry()
        self.board = None
        self.bindings = {}
        layout = QVBoxLayout(self)
        source = self.init_pages(layout)
        self.title = QLineEdit("Truyện mới")
        self.kind = combo(["TXT","SRT","JSON"])
        self.repair = QCheckBox("Sửa hàng rào Markdown và dấu phẩy cuối JSON")
        source.addLayout(row(header("TÊN TRUYỆN"),self.title,self.kind,self.repair))
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("Dán văn bản hoặc mở TXT, SRT, storyboard JSON của LLM. Ví dụ “Mi đi đến bến cá.”")
        source.addWidget(self.text,2)
        source.addLayout(row(button("Mở tệp…",self.browse),button("Dán",self.paste),
                             button("Xuất prompt…",self.export_prompt),None,
                             button("Tạo nháp / Đọc JSON",self.build,primary=True)))
        self.notes = QPlainTextEdit()
        self.notes.setReadOnly(True)
        self.notes.setMaximumHeight(44)
        layout.addWidget(self.notes)
        self.style_box = combo(STYLES_UI)
        self.style_box.setMinimumWidth(198)
        self.engine_box = combo(["auto","sprite","hybrid","godot"])
        self.engine_box.setMinimumWidth(105)
        layout.addLayout(row(button("Thêm vai…",self.add_role),button("Thêm địa điểm…",self.add_place),None,
                             QLabel("Phong cách"),self.style_box,QLabel("Engine"),self.engine_box))
        self.table = QTableWidget(0,14)
        self.table.setItemDelegate(SceneChoices(self))
        self.table.currentCellChanged.connect(self.edit_row)
        self.table.setHorizontalHeaderLabels(["ID","Lời kể","Vai 1","Vai 2","Vai 3","Địa điểm","Hành động","Góc máy","Đạo cụ",
                                              "Ánh sáng","Thời điểm","Nền","Chuyển ngày","Cảm xúc vai 1"])
        self.table.setColumnWidth(1,265)
        self.table.setColumnWidth(7,135)
        self.table.setColumnWidth(0,65)
        layout.addWidget(self.table,3)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked|QAbstractItemView.EditTrigger.EditKeyPressed)
        self.slots_box = combo([])
        self.asset_box = combo([])
        self.slots_box.currentIndexChanged.connect(self.load_assets)
        self.asset_box.activated.connect(self.bind)
        self.slots_box.setMinimumWidth(155)
        self.asset_box.setMinimumWidth(148)
        layout.addLayout(row(QLabel("Gán từ thư viện"),self.slots_box,self.asset_box,None,
                             button("Kiểm tra truyện",self.review_story),button("Hủy",self.reject),
                             button("Áp dụng vào dự án" if project else "Tạo dự án…",self.create,primary=True)))
        self.text.textChanged.connect(self.invalidate)
        self.kind.currentIndexChanged.connect(self.invalidate)
        self.repair.toggled.connect(self.invalidate)

        self.tabs.currentChanged.connect(lambda index: self.validate() if index==2 else None)
        if project:
            self.match_button.hide()
            for widget in (self.slots_box,self.asset_box,self.engine_box):
                widget.setEnabled(False)
            self.kind.setCurrentText("JSON")
            self.text.setPlainText(json.dumps(project.data["storyboard"],ensure_ascii=False))
            self.build()
            self.tabs.setTabEnabled(0,False)
            self.tabs.setCurrentIndex(2)

    def review_story(self):
        if self.tabs.currentIndex()==2:
            self.validate()
        else:
            self.tabs.setCurrentIndex(2)

    def invalidate(self):
        self.raw = None
        self.bindings.clear()
        self.roles.setRowCount(0)
        self.history.clear()
        self.ignored.clear()
        self.visible_items.clear()
        self.findings.setRowCount(0)
        self.summary.clear()
        self.caps.clear()
        self.board = None
        self.table.setRowCount(0)
        self.slots_box.clear()
        self.notes.clear()

    def browse(self):
        path,_ = QFileDialog.getOpenFileName(self,"Nhập truyện","","Truyện (*.txt *.srt *.json)")
        if path:
            try:
                file = Path(path)
                raw = file.read_bytes().decode("utf-8-sig")
                self.text.setPlainText(raw)
                self.kind.setCurrentText(file.suffix[1:].upper())
                self.title.setText(file.stem)
                self.raw = raw
            except (OSError,ValueError) as error:
                self.notes.setPlainText(str(error))

    def paste(self):
        raw = QApplication.clipboard().text()
        self.text.setPlainText(raw)
        self.raw = raw

    def original(self):
        return self.raw if self.raw is not None else self.text.toPlainText()

    def export_prompt(self):
        path,_ = QFileDialog.getSaveFileName(self,"Xuất prompt","prompt.txt","Văn bản (*.txt)")
        if path:
            try:
                with Path(path).open("x",encoding="utf-8") as file:
                    file.write(self.prompt_text())
            except (OSError,KeyError,TypeError,ValueError) as error:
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
        self.show_caps()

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
            self.insert_role(key)
            for j in range(2,5):
                self.add_choice(j,key)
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
            self.add_choice(5,key)
            self.notes.setPlainText("Đã thêm "+key+". Nền offline dùng cảnh trí chung.")

    def build(self):
        raw = self.original()
        self.invalidate()
        self.raw = raw
        try:
            b = parse_story(raw,self.kind.currentText(),self.title.text(),
                            self.repair.isChecked(),self.registry,target=self.target_count())
            if self.kind.currentText()=="JSON":
                from story_engine.schema import DIRECTOR, check
                check(b.get("director",{}),DIRECTOR)
                self.title.setText(b["title"])
            else:
                b["style"] = "storybook-premium"
            meta = b.get("director",{})
            self.start_count = meta.get("target",self.target_count())
            self.start_side = meta.get("orientation",self.orientation.currentData())
            idx = self.count_box.findText(str(self.start_count))
            self.count_box.setCurrentIndex(idx if idx>=0 else 4)
            if idx<0:
                self.custom.setValue(self.start_count)
            self.orientation.setCurrentIndex(self.orientation.findData(self.start_side))
            self.style_box.setCurrentIndex(self.style_box.findData(b["style"]))
            self.library = read(LIBRARY) | b["characters"]
            self.props = {key:dict(name=word,kind=key) for word,key in ITEMS.items()} | b["props"]
            self.places = {slug(k):dict(name=k,prompt=v,ground=g,seed=401)
                           for k,(g,v) in PLACES.items()} | b["locations"]
            for group in ("characters","locations","props"):
                for key in b[group]:
                    self.slots_box.addItem(group+"."+key)
            self.setup_choices()
            self.table.setRowCount(len(b["scenes"]))
            for i,s in enumerate(b["scenes"]):
                if len(s["actors"])>3:
                    raise ValueError(f'{s["id"]} vượt 3 vai · {s["actors"]}. Hãy chia cảnh trong nguồn.')
                self.table.setItem(i,0,cell(s["id"]))
                self.table.setItem(i,1,cell(s["caption"],True))
                self.setup_details(i,s)
            self.table.setCurrentCell(0,1)
            self.board = b
            self.fill_roles()
            self.validate()
        except (ValueError,KeyError,TypeError,AttributeError,OSError,IndexError,OverflowError) as error:
            self.board = None
            self.notes.setPlainText(str(error))

    def create(self):
        if self.validate():
            if self.project:
                self.accept()
                return
            self.target = choose_target(self)
            if self.target:
                self.accept()
        elif self.board:
            self.review_story()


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


class ProjectSettingsDialog(QDialog):
    def __init__(self,parent,board,settings):
        super().__init__(parent)
        self.setWindowTitle("Thiết lập toàn dự án")
        self.resize(510,340)
        layout=QVBoxLayout(self)
        form=QFormLayout()
        self.style=combo(STYLES_UI,board["style"])
        self.engine=combo(ENGINES,settings["engine"])
        self.profile=combo(PROFILES,settings["profile"])
        self.ai=combo(BACKENDS,settings["ai"])
        self.renderer=combo({"auto":"Tự động","gl_compatibility":"Compatibility","forward_plus":"Forward+"},settings["renderer"])
        for label,widget in (("Phong cách",self.style),("Engine",self.engine),("Cấu hình",self.profile),
                             ("Backend AI",self.ai),("Renderer Godot",self.renderer)):
            form.addRow(label,widget)
        layout.addLayout(form)
        layout.addWidget(note("Thiết lập này áp dụng cho toàn project. Storybook 2D phù hợp Sprite; Cartoon 3D dùng rig humanoid; Nature Low-poly dùng asset động vật bốn chân."))
        layout.addStretch()
        layout.addLayout(row(None,button("Hủy",self.reject),button("Áp dụng",self.accept,primary=True)))

    def values(self):
        return self.style.currentData(),dict(engine=self.engine.currentData(),profile=self.profile.currentData(),
                                             ai=self.ai.currentData(),renderer=self.renderer.currentData())


class BackgroundLibraryDialog(QDialog):
    def __init__(self,parent,board,project_root,scene,side):
        super().__init__(parent)
        self.setWindowTitle("Thư viện phông nền")
        self.resize(820,520)
        self.board=board
        self.root=Path(project_root)
        self.scene=scene
        self.side=side
        self.import_source=None
        self.selected_source=None
        layout=QVBoxLayout(self)
        self.location=combo({key:value["name"] for key,value in board["locations"].items()},scene["location"])
        self.variant=combo([],scene.get("background_variant"),True)
        self.search=QLineEdit()
        self.search.setPlaceholderText("Tìm nền theo tên hoặc reference…")
        layout.addLayout(row(QLabel("Địa điểm"),self.location,QLabel("Biến thể"),self.variant))
        layout.addWidget(self.search)
        body=QHBoxLayout()
        self.items=QListWidget()
        self.items.setIconSize(QSize(120,68))
        self.items.setMinimumWidth(320)
        body.addWidget(self.items,1)
        preview=QVBoxLayout()
        self.preview=QLabel("Chưa có ảnh tham chiếu")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(350,235)
        self.preview.setWordWrap(True)
        self.preview.setObjectName("canvas")
        self.details=note()
        preview.addWidget(self.preview,1)
        preview.addWidget(self.details)
        body.addLayout(preview,2)
        layout.addLayout(body,1)
        layout.addLayout(row(button("Nhập ảnh nền…",self.import_image),None,
                             button("Hủy",self.reject),button("Chọn nền",self.accept,primary=True)))
        self.location.currentIndexChanged.connect(self.refresh)
        self.variant.currentIndexChanged.connect(self.update_details)
        self.search.textChanged.connect(self.refresh)
        self.items.currentItemChanged.connect(self.select_item)
        self.refresh()

    def update_variants(self):
        key=self.location.currentData()
        variants=self.board["locations"][key].get("backgrounds",{})
        current=self.scene.get("background_variant") if key==self.scene["location"] else None
        self.variant.blockSignals(True)
        self.variant.clear()
        self.variant.addItem("Tự động",None)
        for value in variants:
            self.variant.addItem(str(value),value)
        if current is not None and self.variant.findData(current)>=0:
            self.variant.setCurrentIndex(self.variant.findData(current))
        self.variant.blockSignals(False)

    def candidates(self,key):
        profile=self.board["locations"][key]
        values=[]
        for group in ("image",):
            value=profile.get(group)
            if value:
                values.append((group,value))
        for group in ("references","views","backgrounds"):
            for name,value in profile.get(group,{}).items():
                if isinstance(value,str):
                    values.append((name,value))
        seen=set()
        for name,value in values:
            try:
                path=local(self.root,value)
            except (ValueError,OSError):
                continue
            if not path.is_file() or path.suffix.lower() not in (".png",".jpg",".jpeg",".webp"):
                continue
            identity=str(path.resolve())
            if identity in seen:
                continue
            seen.add(identity)
            yield name,value,path

    def refresh(self):
        self.update_variants()
        self.items.clear()
        query=self.search.text().casefold().strip()
        for name,value,path in self.candidates(self.location.currentData()):
            if query and query not in (name+" "+str(path)).casefold():
                continue
            item=QListWidgetItem(f"{name} · {path.name}")
            item.setData(Qt.ItemDataRole.UserRole,(value,str(path)))
            item.setToolTip(str(path))
            reader=QImageReader(str(path))
            reader.setScaledSize(QSize(120,68))
            pix=QPixmap.fromImage(reader.read())
            if not pix.isNull():
                item.setIcon(QIcon(pix))
            self.items.addItem(item)
        if self.items.count():
            self.items.setCurrentRow(0)
        else:
            self.selected_source=None
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Chưa có ảnh tham chiếu thật cho địa điểm này.\nCó thể nhập ảnh nền của bạn.")
            self.update_details()

    def select_item(self,item):
        if not item:
            return
        value,path=item.data(Qt.ItemDataRole.UserRole)
        self.selected_source=(value,path)
        reader=QImageReader(path)
        reader.setScaledSize(QSize(620,360))
        pix=QPixmap.fromImage(reader.read())
        self.preview.setPixmap(pix)
        self.update_details(path)

    def update_details(self,path=None):
        key=self.location.currentData()
        scene=self.scene if key==self.scene["location"] else {}
        text=f"{self.board['locations'][key]['name']} · {scene.get('time','chưa khai báo thời gian')} · {scene.get('lighting','ánh sáng tự động')}"
        if path:
            try:
                reader=QImageReader(path)
                size=reader.size()
                width,height=size.width(),size.height()
                if width<=0 or height<=0:
                    raise ValueError("Không đọc được kích thước ảnh.")
                wanted="portrait" if self.side=="portrait" else "landscape"
                ratio=""
                expected=9/16 if wanted=="portrait" else 16/9
                if abs((width/height)/expected-1)>.18:
                    ratio=" · ⚠ Tỷ lệ ảnh khác hướng project; có thể bị cắt hoặc kéo giãn."
                text+=f"\n{width} × {height} · {Path(path).stat().st_size:,} byte · metadata tạm thời{ratio}"
            except (OSError,ValueError) as error:
                text+=f"\nKhông đọc được ảnh: {error}"
        self.details.setText(text)

    def import_image(self):
        path,_=QFileDialog.getOpenFileName(self,"Nhập ảnh nền","","Ảnh nền (*.png *.jpg *.jpeg *.webp)")
        if not path:
            return
        source=Path(path)
        if source.suffix.lower() not in (".png",".jpg",".jpeg",".webp"):
            self.details.setText("Chỉ nhận ảnh nền PNG, JPEG hoặc WebP.")
            return
        try:
            size=source.stat().st_size
        except OSError as error:
            self.details.setText(str(error))
            return
        if size<=0 or size>100*1024*1024:
            self.details.setText("Ảnh nền phải lớn hơn 0 và không quá 100 MiB.")
            return
        self.import_source=source
        self.selected_source=None
        self.preview_from_path(path)
        self.update_details(path)
        self.details.setText(self.details.text()+"\nSẽ sao chép ảnh vào thư mục project khi áp dụng.")

    def preview_from_path(self,path):
        reader=QImageReader(path)
        reader.setScaledSize(QSize(620,360))
        self.preview.setPixmap(QPixmap.fromImage(reader.read()))

    def values(self):
        selected=self.selected_source
        return dict(location=self.location.currentData(),variant=self.variant.currentData(),
                    source=self.import_source,existing=selected[0] if selected else None)


class FallbackWarningDialog(QDialog):
    sceneSelected=Signal(str)

    def __init__(self,parent,rows):
        super().__init__(parent)
        self.setWindowTitle("Cảnh báo diễn xuất và fallback")
        self.resize(1100,500)
        layout=QVBoxLayout(self)
        self.table=QTableWidget(len(rows),9)
        self.table.setHorizontalHeaderLabels(["Cảnh","Nội dung","Nhân vật","Asset","Action yêu cầu",
                                              "Pose yêu cầu","Thực tế","Nguyên nhân","Capability / đánh giá"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setWordWrap(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        for i,row_data in enumerate(rows):
            values=(row_data.get("scene",""),row_data.get("caption",""),row_data.get("actor",""),
                    row_data.get("asset",""),row_data.get("action",""),row_data.get("requested",""),
                    row_data.get("actual",""),row_data.get("cause",""),row_data.get("capability",""))
            for j,value in enumerate(values):
                item=QTableWidgetItem(str(value))
                item.setToolTip(str(value))
                self.table.setItem(i,j,item)
        self.table.cellDoubleClicked.connect(self.open_scene)
        layout.addWidget(self.table)
        layout.addWidget(note(f"{len(rows)} cảnh báo · Nhấp đúp một dòng để mở cảnh. Action/pose trong dữ liệu không bị tự thay đổi."))
        layout.addLayout(row(None,button("Đóng",self.accept)))

    def open_scene(self,row,column):
        item=self.table.item(row,0)
        if item and item.text():
            self.sceneSelected.emit(item.text())
            self.accept()
