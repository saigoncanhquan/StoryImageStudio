"""Hồ sơ và kiểm tra trong cùng hộp thoại nhập truyện."""
from copy import deepcopy
import re
from PySide6.QtCore import Qt
from PySide6.QtGui import QUndoStack, QUndoCommand
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QTabWidget, QTableWidget,
    QTableWidgetItem, QLabel, QAbstractItemView, QApplication, QSpinBox, QStyledItemDelegate)
from story_engine.director import prompt
from story_engine.planning import bible, inspect_board, apply_cameras, identities
from story_engine.schema import SCENE, EMOTIONS
from .widgets import row, button, combo, STYLES_UI, LIGHTING_UI, CAMERA_UI, ACTION_UI


class SceneChoices(QStyledItemDelegate):
    """Chỉ tạo combobox cho hàng đang biên tập."""
    def __init__(self,editor):
        super().__init__(editor.table)
        self.editor = editor

    def createEditor(self,parent,option,index):
        if index.column()<2:
            return super().createEditor(parent,option,index)
        box = combo(self.editor.options[index.column()],index.data(Qt.UserRole),index.column() not in (6,7))
        box.setParent(parent)
        box.currentIndexChanged.connect(lambda:self.commitData.emit(box))
        return box

    def setEditorData(self,widget,index):
        if index.column()<2:
            return super().setEditorData(widget,index)
        widget.blockSignals(True)
        widget.setCurrentIndex(widget.findData(index.data(Qt.UserRole)))
        widget.blockSignals(False)

    def setModelData(self,widget,model,index):
        if index.column()<2:
            return super().setModelData(widget,model,index)
        self.editor.set_choice(index.row(),index.column(),widget.currentData())


class TableEdit(QUndoCommand):
    def __init__(self, editor, changes, title):
        super().__init__(title)
        self.editor = editor
        self.changes = changes

    def change(self,field):
        for i,j,item in self.changes:
            self.editor.set_choice(i,j,item[field])
        self.editor.validate()

    def undo(self):
        self.change("old")

    def redo(self):
        self.change("new")


def page(tabs,title):
    widget = QWidget()
    tabs.addTab(widget,title)
    return QVBoxLayout(widget)


def cell(value,editable=False):
    item = QTableWidgetItem(str(value))
    item.setToolTip(str(value))
    if not editable:
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return item


class PlanningPanel:
    def init_pages(self,layout):
        self.tabs = QTabWidget()
        self.tabs.setObjectName("storyPages")
        layout.addWidget(self.tabs,3)
        source = page(self.tabs,"1   Nguồn truyện")
        cast = page(self.tabs,"2   Hồ sơ nhân vật")
        review = page(self.tabs,"3   Kiểm tra truyện")
        self.count_box = combo(["20","30","40","50","Tùy chỉnh"],"30")
        self.custom = QSpinBox()
        self.custom.setRange(1,999)
        self.custom.setValue(35)
        self.custom.hide()
        self.count_box.currentTextChanged.connect(lambda t:self.custom.setVisible(t=="Tùy chỉnh"))
        self.orientation = combo({"wide":"YouTube · 16:9","portrait":"TikTok / Shorts · 9:16"})
        self.orientation.setMinimumWidth(180)
        self.count_box.setMinimumWidth(108)
        layout.addLayout(row(QLabel("Số cảnh gợi ý"),self.count_box,self.custom,
                             QLabel("Khổ ưu tiên"),self.orientation,None,
                             button("Sao chép prompt phân cảnh",self.copy_prompt)))
        self.roles = QTableWidget(0,9)
        self.roles.setHorizontalHeaderLabels(["ID","Tên","Bí danh (dấu phẩy)","Quan hệ","Ngoại hình",
                                                "Trang phục","Tỷ lệ","Loại","Phong cách mặc định"])
        for j,w in enumerate([75,100,165,120,170,125,60,80,165]):
            self.roles.setColumnWidth(j,w)
        cast.addWidget(self.roles)
        self.caps = QLabel()
        self.caps.setWordWrap(True)
        cast.addWidget(self.caps)
        self.match_button = button("Gán tên và bí danh cho cảnh chưa nhận diện",self.match_names)
        cast.addLayout(row(self.match_button,None))
        self.roles.currentCellChanged.connect(self.show_caps)
        self.summary = QLabel()
        review.addWidget(self.summary)
        self.findings = QTableWidget(0,6)
        self.findings.setHorizontalHeaderLabels(["Cảnh","Mức","Loại / Khổ","Nội dung","Nguyên nhân","Đề xuất"])
        for j,w in enumerate([75,120,128,240,225,290]):
            self.findings.setColumnWidth(j,w)
        self.findings.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.findings.cellClicked.connect(self.navigate)
        review.addWidget(self.findings)
        self.history = QUndoStack(self)
        self.apply_button = button("Áp dụng mục đã chọn",self.apply_selected,primary=True)
        review.addLayout(row(button("Toàn truyện",self.validate),button("Cảnh hiện tại",lambda:self.validate(True)),
                             button("Xem đề xuất",lambda:self.validate(only_changes=True)),
                             button("Bỏ qua cảnh báo",self.ignore_selected),None,
                             self.apply_button,button("Hoàn tác",self.history.undo),
                             button("Làm lại",self.history.redo)))
        self.ignored = set()
        self.visible_items = []
        return source

    def target_count(self):
        return self.custom.value() if self.count_box.currentIndex()==4 else int(self.count_box.currentText())

    def prompt_text(self):
        board = self.collect() if self.board else None
        if board and self.bindings:
            board,_ = self.registry.resolve(board,self.bindings,validate=False)
        return prompt(board["source"] if board else self.original(),board=board,target=self.target_count(),
                      orientation=self.orientation.currentData(),registry=self.registry)

    def copy_prompt(self):
        try:
            QApplication.clipboard().setText(self.prompt_text())
            self.notes.setPlainText("Đã sao chép. Sau khi nhận phản hồi, chọn JSON và dán để kiểm tra.")
        except (KeyError,ValueError,TypeError) as exc:
            self.notes.setPlainText(str(exc))

    def show_caps(self,*args):
        i = self.roles.currentRow()
        if i<0 or not self.roles.item(i,0):
            return
        key = self.roles.item(i,0).text()
        profile = self.library[key]
        aid = self.bindings.get("characters."+key,profile if isinstance(profile,str) else None)
        if aid in self.registry.entries:
            profile = self.registry.entries[aid][1]
        try:
            info = bible(dict(characters={key:profile},style=self.style_box.currentData()))[key]
            self.caps.setText("   ·   ".join(label+" "+(", ".join(info.get(k,[])) or "—")
               for k,label in [("poses","Tư thế"),("expressions","Biểu cảm"),("animations","Clip")])
               +"   ·   Asset "+str(info.get("asset") or "nội tuyến"))
        except (KeyError,TypeError):
            self.caps.setText("Hồ sơ thiếu dữ liệu.")

    def fill_roles(self):
        self.roles.setRowCount(0)
        for key in self.board["characters"]:
            self.insert_role(key)
        if self.roles.rowCount():
            self.roles.setCurrentCell(0,1)

    def insert_role(self,key):
        p = self.library[key]
        note = self.board.get("director",{}).get("bible",{}).get(key,{})
        i = self.roles.rowCount()
        self.roles.insertRow(i)
        inline = isinstance(p,dict)
        if not inline:
            p = self.registry.entries[p][1] if p in self.registry.entries else {}
        values = [key,p.get("name",key),", ".join(note.get("aliases",[])),note.get("relationship",""),
                  p.get("appearance",""),p.get("outfit",""),p.get("scale",1),p.get("species","")]
        for j,value in enumerate(values):
            self.roles.setItem(i,j,cell(value,j in (2,3) or inline and j in (1,4,5,6)))
        self.roles.setCellWidget(i,8,combo(STYLES_UI,note.get("style"),True))

    def match_names(self):
        if not self.board or self.project or self.kind.currentText()=="JSON":
            self.notes.setPlainText("Chỉ gán vào bản nháp TXT hoặc SRT.")
            return
        try:
            board,_ = self.registry.resolve(self.collect(),self.bindings,validate=False)
            error = next(identities(board),None)
            if error:
                self.notes.setPlainText(error["message"])
                return
            profiles = bible(board)
        except (ValueError,TypeError,KeyError) as exc:
            self.notes.setPlainText(str(exc))
            return
        unknown = {w.split(" — ")[0] for w in board.get("warnings",[]) if "Không nhận diện được nhân vật" in w}
        edits = []
        for i,s in enumerate(board["scenes"]):
            if s["id"] not in unknown or s["actors"]!=self.board["scenes"][i]["actors"]:
                continue
            hits = {}
            for key,p in profiles.items():
                for label in [p["name"],*p.get("aliases",[])]:
                    match = re.search(r"\b"+re.escape(label)+r"\b",s["caption"],re.I)
                    if match:
                        hits[key] = min(hits.get(key,match.start()),match.start())
            if 0<len(hits)<=3:
                for j,key in enumerate(sorted(hits,key=hits.get)+[None]*(3-len(hits)),2):
                    old = self.table.item(i,j).data(Qt.UserRole)
                    if old!=key:
                        edits.append((i,j,dict(old=old,new=key)))
        if edits:
            self.history.push(TableEdit(self,edits,"Gán vai"))
            self.review_story()
        else:
            self.notes.setPlainText("Không có cảnh thiếu vai khớp tên hoặc bí danh mới.")

    def collect(self):
        b = deepcopy(self.board)
        b.update(title=self.title.text(),style=self.style_box.currentData())
        meta = b.get("director",{})
        notes = meta.get("bible",{})
        for i in range(self.roles.rowCount()):
            key,name,aliases,relation,appearance,outfit,scale = [self.roles.item(i,j).text() for j in range(7)]
            p = b["characters"][key]
            if isinstance(p,dict):
                p.update(name=name,appearance=appearance,outfit=outfit)
                if str(p["scale"])!=scale:
                    p["scale"] = float(scale.replace(",","."))
            note = {}
            if aliases.strip():
                note["aliases"] = [a.strip() for a in aliases.split(",")]
            if relation.strip():
                note["relationship"] = relation
            if style:=self.roles.cellWidget(i,8).currentData():
                note["style"] = style
            if note or key in notes:
                notes[key] = note
        if notes:
            meta["bible"] = notes
        if self.orientation.currentData()!=self.start_side or self.kind.currentText()!="JSON":
            meta["orientation"] = self.orientation.currentData()
        if self.target_count()!=self.start_count or self.kind.currentText()!="JSON":
            meta["target"] = self.target_count()
        if meta:
            b["director"] = meta
        for i,s in enumerate(b["scenes"]):
            values = [self.table.item(i,c).data(Qt.UserRole) for c in range(2,14)]
            original_lead = next(iter(s["actors"]),None)
            s["actors"] = [v for v in values[:3] if v]
            s["location"],s["action"],s["camera"] = values[3:6]
            s["caption"] = self.table.item(i,1).text()
            for field,value in zip(("prop","lighting","time","background_variant","transition"),values[6:11]):
                if value is None:
                    s.pop(field,None)
                else:
                    s[field] = value
            old_expression = s.get("state",{}).get(original_lead,{}).get("expression")
            if s["actors"] and values[11]!=old_expression:
                lead = s["actors"][0]
                if values[11]:
                    s.setdefault("state",{}).setdefault(lead,{})["expression"] = values[11]
                elif lead in s.get("state",{}):
                    s["state"][lead].pop("expression",None)
            original = self.board["scenes"][i]
            for group,keys,profiles,prior in (("characters",s["actors"],self.library,original["actors"]),
                    ("locations",[s["location"]],self.places,[original["location"]]),
                    ("props",[s.get("prop")],self.props,[original.get("prop")])):
                for key in keys:
                    if key and key not in prior and key in profiles and key not in b[group]:
                        b[group][key] = deepcopy(profiles[key])
        return b

    def validate(self,current=False,only_changes=False):
        self.findings.setRowCount(0)
        self.visible_items = []
        if not self.board:
            self.notes.setPlainText("Hãy tạo nháp hoặc đọc JSON trước.")
            return False
        try:
            b = self.collect()
            result = inspect_board(b,self.locked,self.orientation.currentData(),
                                   None if self.project else self.registry,self.bindings)
        except (ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
            self.notes.setPlainText(str(exc))
            self.summary.setText("Hãy kiểm tra dữ liệu hồ sơ.")
            return False
        self.report = result
        issues = result["issues"]
        errors = sum(v["level"]=="error" for v in issues)
        warnings = sum(v["level"]=="warning" for v in issues)
        needs = len({v["scene"] for v in issues if v["level"]=="NEEDS_REVIEW" and v["scene"]})
        self.summary.setText(f'{len(b["scenes"])} cảnh   ·   {len(b["characters"])} vai   ·   '
                             f'{len(b["locations"])} địa điểm   ·   {errors} lỗi   ·   '
                             f'{warnings} cảnh báo   ·   {needs} cảnh cần xem lại')
        self.notes.setPlainText(next((v["message"] for v in issues if v["level"]=="error"),
                                     self.summary.text()))
        sid = b["scenes"][max(0,self.table.currentRow())]["id"]
        for v in issues:
            if ((current and v["scene"] not in (None,sid)) or (only_changes and not v.get("camera"))
                    or str(v) in self.ignored):
                continue
            i = len(self.visible_items)
            self.visible_items.append(v)
            self.findings.insertRow(i)
            level = dict(error="Lỗi",warning="Cảnh báo",suggestion="Gợi ý",NEEDS_REVIEW="Cần xem lại")
            hint = ("→ "+CAMERA_UI[v["camera"]]+" · cả hai khổ") if "camera" in v else v["hint"]
            for j,value in enumerate([v["scene"] or "Chung",level[v["level"]],v["code"]+" "+(v["side"] or ""),
                                      v["message"],v["cause"],hint]):
                self.findings.setItem(i,j,cell(value))
        self.validated = b if not errors else None
        return not errors

    def navigate(self,i,column):
        sid = self.visible_items[i]["scene"]
        for k,s in enumerate(self.board["scenes"]):
            if s["id"]==sid:
                self.table.setCurrentCell(k,7)
                self.table.selectRow(k)
                break

    def selected_items(self):
        return [self.visible_items[idx.row()] for idx in self.findings.selectionModel().selectedRows()]

    def ignore_selected(self):
        self.ignored.update(str(v) for v in self.selected_items() if v["level"]=="warning")
        self.validate()

    def apply_selected(self):
        selected = [v for v in self.selected_items() if "camera" in v]
        if not selected:
            self.notes.setPlainText("Chọn một hoặc nhiều dòng có mũi tên đổi góc máy.")
            return
        if not self.validate():
            return
        try:
            if any(v not in self.report["issues"] for v in selected):
                raise ValueError("Đề xuất đã thay đổi. Hãy chọn lại.")
            changed = apply_cameras(self.validated,selected,self.locked)
            if self.project:
                deepcopy(self.project).stage_update(changed)
            else:
                resolved,_ = self.registry.resolve(changed,self.bindings)
                from story_engine.scenes import compile_board
                compile_board(resolved,True)
        except (ValueError,KeyError) as exc:
            self.notes.setPlainText(str(exc))
            return
        index = {s["id"]:i for i,s in enumerate(changed["scenes"])}
        self.history.push(TableEdit(self,[(index[v["scene"]],7,dict(old=v["old"],new=v["camera"]))
                                          for v in selected],"Đổi góc máy"))

    def setup_choices(self):
        backgrounds = sorted({k for p in self.places.values() if isinstance(p,dict)
                              for k in p.get("backgrounds",{})})
        self.options = [None,None,*([list(self.library)]*3),list(self.places),ACTION_UI,CAMERA_UI,
                        list(self.props),LIGHTING_UI,SCENE["properties"]["time"]["enum"],
                        backgrounds,{True:"Có",False:"Không"},EMOTIONS["enum"]]

    def set_choice(self,i,j,value):
        choices = self.options[j]
        if value is None:
            label = "Tự động"
        elif value not in choices:
            label = str(value)+" ⚠"
        else:
            label = choices[value] if isinstance(choices,dict) else value
        item = self.table.item(i,j)
        if not item:
            item = cell(label,True)
            self.table.setItem(i,j,item)
        item.setData(Qt.UserRole,value)
        item.setText(label)
        item.setToolTip(label)

    def setup_details(self,i,s):
        actors = s["actors"]
        lead = next(iter(actors),None)
        expression = s.get("state",{}).get(lead,{}).get("expression")
        values = actors+[None]*(3-len(actors))+[s["location"],s["action"],s["camera"]]
        values.extend(s.get(k) for k in ("prop","lighting","time","background_variant","transition"))
        for j,value in enumerate(values+[expression],2):
            self.set_choice(i,j,value)
        if s["id"] in self.locked:
            for col in range(1,14):
                item = self.table.item(i,col)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)

    def edit_row(self,i,column,old,old_column):
        if old==i:
            return
        for j in range(2,14):
            if old>=0 and self.table.item(old,j):
                self.table.closePersistentEditor(self.table.item(old,j))
            if i>=0 and self.table.item(i,j) and self.table.item(i,0).text() not in self.locked:
                self.table.openPersistentEditor(self.table.item(i,j))

    def add_choice(self,j,key):
        if key not in self.options[j]:
            self.options[j].append(key)
        i = self.table.currentRow()
        if i>=0 and (box:=self.table.cellWidget(i,j)):
            box.addItem(key,key)
