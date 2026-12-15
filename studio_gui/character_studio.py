"""Chỉnh diễn xuất trên bản nháp của Visual Editor."""
from functools import partial
from PySide6.QtCore import Qt, QSize, QSignalBlocker, Slot
from PySide6.QtGui import QPixmap, QIcon, QUndoStack, QShortcut, QKeySequence
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QToolButton, QComboBox, QDoubleSpinBox)

from .character_preview import character_frame
from .preview_controller import PreviewController
from .transform_commands import transformed
from .undo import LayoutCommand
from .widgets import button, combo, row, header

GROUPS = {
    "Đứng và di chuyển":{"look":"Đứng","step":"Bước đi","run":"Chạy"},
    "Ngồi và nghỉ":{"sit":"Ngồi","kneel":"Quỳ"},
    "Giao tiếp":{"talk":"Nói","listen":"Lắng nghe","cheer":"Reo vui"},
    "Cầm và trao đồ":{"carry":"Ôm đồ","reach":"Đưa tay","take":"Nhặt đồ"},
    "Chỉ tay":{"point":"Chỉ tay"},
    "Tương tác":{"hug":"Dang tay ôm","hide":"Che mắt","fear":"Sợ hãi","surprise":"Giật mình"}}
MOODS = dict(neutral="Bình thường",happy="Vui",worried="Lo lắng",afraid="Sợ hãi",
             surprised="Ngạc nhiên",sad="Buồn",determined="Quyết tâm")
FACING = dict(left="Trái",front="Chính diện",right="Phải")
SLOTS = dict(auto="Theo tư thế",hand="Tay",belt="Thắt lưng",head="Đầu",pin="Ghim vào khung")


def pixmap(data):
    pix = QPixmap()
    if not pix.loadFromData(data):
        raise ValueError("Ảnh nháp không hợp lệ.")
    return pix


def display(label,data):
    label.setPixmap(pixmap(data).scaled(label.size(),Qt.AspectRatioMode.KeepAspectRatio,
                                        Qt.TransformationMode.SmoothTransformation))


class CharacterStudio(QDialog):
    def __init__(self,parent,worker,root,board,side,sid,role,layout):
        super().__init__(parent)
        self.setWindowTitle("Nhân vật và diễn xuất · "+sid+"[*]")
        self.resize(1030,650)
        self.source = next(s for s in board["scenes"] if s["id"]==sid)
        self.side,self.board = side,board
        self.original = self.data = layout
        self.stack = QUndoStack(self)
        self.frame = None
        names = {k:board["characters"][k]["name"] for k in self.source["actors"]
                 if not board["characters"][k].get("sprites")}
        self.person = combo(names,role)
        self.person.setMinimumContentsLength(12)
        self.facing = QComboBox()
        self.facing.setMinimumWidth(120)
        self.person.currentIndexChanged.connect(self.refresh_role)
        self.facing.activated.connect(lambda i:self.act("gaze",self.facing.itemData(i)))
        main = QVBoxLayout(self)
        main.setContentsMargins(16,12,16,12)
        undo = button("Hoàn tác",self.stack.undo)
        redo = button("Làm lại",self.stack.redo)
        for btn,signal,seq,fn in [(undo,self.stack.canUndoChanged,"Ctrl+Z",self.stack.undo),
                                  (redo,self.stack.canRedoChanged,"Ctrl+Y",self.stack.redo)]:
            btn.setEnabled(False)
            signal.connect(btn.setEnabled)
            QShortcut(QKeySequence(seq),self,activated=fn)
        main.addLayout(row(header("NHÂN VẬT"),self.person,QLabel("Nhìn"),self.facing,None,
                           undo,redo,button("Đặt lại diễn xuất",self.reset_acting)))
        body = QHBoxLayout()
        main.addLayout(body,1)
        left = QVBoxLayout()
        body.addLayout(left)
        self.solo = QLabel()
        self.scene = QLabel()
        for label,h,title in [(self.solo,222,"NHÂN VẬT VÀ VẬT GẮN"),(self.scene,186,"TRONG CẢNH")]:
            left.addWidget(header(title))
            label.setFixedSize(324,h)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet("background:#e8e8e8;border-radius:7px" if label is self.solo
                                else "background:#11151d;border-radius:7px")
            left.addWidget(label)
        self.slot = QComboBox()
        self.slot.setMinimumWidth(158)
        self.slot.activated.connect(lambda i:self.bind(self.slot.itemData(i)))
        self.prop = QLabel()
        self.prop.setTextFormat(Qt.TextFormat.PlainText)
        self.prop.setMaximumWidth(143)
        left.addLayout(row(self.prop,None,self.slot))
        self.grass = QDoubleSpinBox()
        self.grass.setRange(0,100)
        self.grass.setDecimals(0)
        self.grass.setSuffix(" %")
        self.grass.setSingleStep(10)
        self.grass.setKeyboardTracking(False)
        self.grass.valueChanged.connect(self.change_grass)
        if self.source["action"]=="hide":
            left.addLayout(row(QLabel("Độ cao cỏ"),None,self.grass))
        left.addStretch()
        right = QVBoxLayout()
        body.addLayout(right,1)
        self.category = combo({"all":"Tất cả tư thế",**{k:k for k in GROUPS}},"all")
        self.category.setMinimumContentsLength(20)
        self.category.currentIndexChanged.connect(self.filter_cards)
        right.addLayout(row(header("TƯ THẾ"),self.category,None))
        self.grid = QGridLayout()
        self.grid.setSpacing(4)
        right.addLayout(self.grid,1)
        right.addWidget(header("CẢM XÚC"))
        self.moods = QHBoxLayout()
        right.addLayout(self.moods)
        self.cards = {}
        for field,labels in [("pose",{k:v for group in GROUPS.values() for k,v in group.items()}),
                              ("expression",MOODS)]:
            for key,title in labels.items():
                card = QToolButton()
                card.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
                card.setIconSize(QSize(64,55))
                card.setMinimumSize(128 if field=="pose" else 86,90)
                card.setCheckable(True)
                card.setText(title)
                card.setStyleSheet("QToolButton {padding:2px;} QToolButton:checked {background:#285296;color:white;border:2px solid #78b9ff;}")
                card.clicked.connect(lambda checked,f=field,k=key:self.act(f,k))
                self.cards[field,key] = card
                if field=="expression":
                    self.moods.addWidget(card)
                else:
                    card.setParent(self)
                card.hide()
        self.moods.addStretch()
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        main.addWidget(self.status)
        self.apply_button = button("Dùng trong bố cục",self.accept,primary=True)
        scope = "9:16" if side=="portrait" else "16:9"
        main.addLayout(row(QLabel(f"Nháp Sprite · Chỉ cảnh {sid} · {scope}"),None,
                           button("Hủy",self.reject),self.apply_button))
        self.preview = PreviewController(self,worker,partial(character_frame,root,board,side,sid))
        self.preview.ready.connect(self.loaded)
        self.preview.failed.connect(self.status.setText)
        self.finished.connect(self.preview.stop)
        self.request(layout,("actors",role))

    @Slot()
    def refresh_role(self):
        self.request(self.data,("actors",self.person.currentData()))

    @Slot()
    def filter_cards(self):
        group = GROUPS.get(self.category.currentData())
        while self.grid.count():
            self.grid.takeAt(0)
        index = 0
        for (field,key),card in self.cards.items():
            if field!="pose":
                continue
            visible = bool(self.frame and (field,key) in self.frame["choices"] and
                           (not group or key in group))
            card.setVisible(visible)
            if visible:
                self.grid.addWidget(card,index//4,index%4)
                index += 1

    def request(self,data,key):
        self.role = key[1]
        with QSignalBlocker(self.person):
            self.person.setCurrentIndex(self.person.findData(self.role))
        self.data = data
        self.frame = None
        self.setWindowModified(data!=self.original)
        self.apply_button.setEnabled(False)
        self.facing.setEnabled(False)
        self.slot.setEnabled(False)
        for card in self.cards.values():
            card.setEnabled(False)
        self.status.setText("Đang dựng nháp…")
        if self.person.currentData()!=getattr(self,"shown_role",None):
            self.solo.clear()
            self.scene.clear()
            for card in self.cards.values():
                card.hide()
        self.preview.request((self.role,data))

    @Slot(object)
    def loaded(self,result):
        self.frame = result
        self.shown_role = self.role
        display(self.scene,result["scene"])
        display(self.solo,result["solo"])
        state = result["placement"]
        locks = self.board.get("locks",[])
        for pair,card in self.cards.items():
            field,value = pair
            if pair in result["choices"]:
                card.setIcon(QIcon(pixmap(result["choices"][pair])))
                card.setChecked(value==state[field])
                card.setEnabled(f"{self.role}.{field}" not in locks)
            if field=="expression":
                card.setVisible(pair in result["choices"] and abs(state["yaw"])<=100)
        self.filter_cards()
        self.facing.clear()
        for k,label in FACING.items():
            if result["mirror"] and k!="front":
                label = FACING["left" if k=="right" else "right"]
            self.facing.addItem(label,k)
        self.facing.setCurrentIndex(self.facing.findData(state["gaze"]) if abs(state["yaw"])<=100 else -1)
        self.facing.setPlaceholderText("Quay lưng")
        self.facing.setEnabled(f"{self.role}.gaze" not in locks)
        held = state["held"]
        self.slot.clear()
        self.prop.setText(self.board["props"][held]["name"] if held else "Không cầm đồ")
        self.slot.setVisible(bool(held))
        if held:
            binding = self.data.get("props",{}).get(held,{})
            for code,title in SLOTS.items():
                if code in ("auto","pin") or code in result["sockets"]:
                    self.slot.addItem(title,code)
            self.slot.setCurrentIndex(self.slot.findData("pin" if "pin" in binding else binding.get("slot","auto")))
            self.slot.setEnabled(not self.source.get("water_target"))
            self.slot.setVisible(not self.source.get("water_target"))
        with QSignalBlocker(self.grass):
            self.grass.setValue(100*self.data.get("grass",1))
        self.status.setText(" · ".join(result["warnings"]) or "Tư thế chỉ thay đổi hình ảnh. Hành động và lời dẫn được giữ nguyên.")
        self.apply_button.setEnabled(self.data!=self.original)

    def commit(self,data):
        if data!=self.data:
            self.stack.push(LayoutCommand(self.request,self.data,data,("actors",self.role)))

    def act(self,field,value):
        if self.frame is None:
            return
        if value==self.frame["placement"][field] and not (field=="gaze" and abs(self.frame["placement"]["yaw"])>100):
            if (field,value) in self.cards:
                self.cards[field,value].setChecked(True)
            return
        self.commit(transformed(self.data,("actors",self.role),{field:value}))

    def reset_acting(self):
        self.commit(transformed(self.data,("actors",self.role),dict(pose=None,expression=None,gaze=None)))

    @Slot(float)
    def change_grass(self,value):
        data = self.data.copy()
        if value==100:
            data.pop("grass",None)
        else:
            data["grass"] = value/100
        self.commit(data)

    def bind(self,slot):
        item = self.frame["placement"]["held"]
        key = ("props",item)
        change = dict(pin=None,slot=None,dx=0,dy=0)
        if slot=="pin":
            if "pin" in self.data.get("props",{}).get(item,{}):
                return
            x,y,w,h = self.frame["objects"][key]
            width,height = (540,960) if self.side=="portrait" else (960,540)
            change.update(pin=dict(x=(x+w/2)/width,y=(y+h/2)/height,size=max(w,h)/min(width,height)),scale=1)
        elif slot!="auto":
            change["slot"] = slot
        self.commit(transformed(self.data,key,change))
