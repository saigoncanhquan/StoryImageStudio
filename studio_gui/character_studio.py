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

class HybridStudio(QDialog):
    """Chỉnh lớp GLB của một vai và góc chiếu của cảnh trong cùng phiên."""
    def __init__(self,parent,worker,root,board,side,sid,role,layout):
        super().__init__(parent)
        from .render_adapter import render_draft
        from PySide6.QtWidgets import QFormLayout, QSlider
        self.setWindowTitle("Diễn xuất GLB · "+sid+" · "+side)
        self.session = parent.session
        self.thumb_times = []
        self.role = role
        self.data = layout
        self.stack = QUndoStack(self)
        self.info = self.session.inventory[role]
        self.clips = self.info["clips"]
        asset = board["characters"][role]
        main = QVBoxLayout(self)
        main.addWidget(header(asset["name"]+"  /  "+asset["model"].split("/")[-1]+"  ·  "+asset.get("rig","GLB")))
        self.solo,self.scene = QLabel(),QLabel()
        for label,width in [(self.solo,230),(self.scene,480)]:
            label.setFixedSize(width,270)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("background:#243043")
        main.addLayout(row(self.solo,self.scene))
        form = QFormLayout()
        main.addLayout(form)
        self.clip = combo(sorted(self.clips),optional=True)
        self.clip.setMinimumContentsLength(32)
        self.timeline = QSlider(Qt.Horizontal)
        self.timeline.setTracking(False)
        self.clock = QLabel()
        form.addRow("Clip thật",self.clip)
        form.addRow("Thời điểm",row(self.timeline,self.clock))
        self.fields = {}
        for field,title,low,high in [
                ("turn","Hướng vai (°)",-180,180),("distance","Độ sâu bố cục",-0.4,.7),
                ("scale","Tỷ lệ vai",.25,2),("yaw","Orbit (°)",-180,180),
                ("pitch","Góc cao (°)",-65,65),("rotation","Xoay vật 2D (°)",-180,180)]:
            spin = QDoubleSpinBox()
            spin.setToolTip(title)
            spin.setRange(low,high)
            spin.setKeyboardTracking(False)
            spin.setSingleStep(.05 if high<=2 else 5)
            spin.valueChanged.connect(partial(self.change,field))
            self.fields[field] = spin
        form.addRow("Vai",row(*[x for k,t in [('turn','Xoay °'),('distance','Sâu'),('scale','Cỡ')]
                                 for x in (QLabel(t),self.fields[k])]))
        form.addRow("Camera · riêng hướng",row(QLabel("Orbit °"),self.fields["yaw"],QLabel("Cao °"),
                    self.fields["pitch"],button("Theo góc máy",self.reset_camera)))
        self.bone = combo({k:v for k,v in asset.get("adapter",{}).get("bones",{}).items()
                           if k in ("hand","left","head") and v in self.info["bones"]},optional=True)
        self.bone.setMinimumContentsLength(15)
        self.item = QLabel()
        form.addRow("Vật đang cầm",row(self.item,self.bone,QLabel("Xoay °"),self.fields["rotation"]))
        self.held = ""
        self.bone.setEnabled(False)
        self.fields["rotation"].setEnabled(False)
        self.timeline.setEnabled(False)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        main.addWidget(self.status)
        self.save = button("Dùng trong bố cục",self.accept,primary=True)
        main.addLayout(row(button("Hoàn tác",self.stack.undo),button("Làm lại",self.stack.redo),
                           None,button("Hủy",self.reject),self.save))
        self.clip.activated.connect(self.pick)
        for key,fn in [("Ctrl+Z",self.stack.undo),("Ctrl+Y",self.stack.redo)]:
            QShortcut(QKeySequence(key),self,activated=fn)
        self.timeline.valueChanged.connect(self.seek)
        self.bone.activated.connect(self.attach)
        self.preview = PreviewController(self,worker,partial(render_draft,root,board,side,sid,
                                            live=True,inspect_actor=True,session=self.session))
        self.preview.ready.connect(self.loaded)
        self.preview.failed.connect(self.status.setText)
        self.finished.connect(self.preview.stop)
        self.request(layout,None)

    def commit(self,data):
        if data!=self.data:
            self.stack.push(LayoutCommand(self.request,self.data,data,("actors",self.role)))

    def request(self,data,key):
        self.data = data
        self.save.setEnabled(False)
        self.status.setText("Đang cập nhật…")
        self.preview.request(data)

    @Slot(object)
    def loaded(self,result):
        data,objects,warnings,layers,cast,shot,audit = result
        display(self.scene,data)
        actor = shot["placement"][self.role]
        self.held = actor["held"]
        self.item.setText(self.held or "Không có")
        self.bone.setEnabled(bool(self.held))
        self.fields["rotation"].setEnabled(bool(self.held))
        binding = self.data.get("props",{}).get(self.held,{})
        self.bone.setCurrentIndex(max(0,self.bone.findData(binding.get("bone"))))
        change = self.data.get("actors",{}).get(self.role,{})
        self.clip.setCurrentIndex(max(0,self.clip.findData(change.get("clip"))))
        duration = self.clips.get(change.get("clip"),0)
        with QSignalBlocker(self.timeline):
            self.timeline.setEnabled(duration>0)
            self.timeline.setRange(0,int(duration*1000))
            self.timeline.setValue(round(change.get("seconds",0)*1000))
        self.clock.setText(f"{self.timeline.value()/1000:.3f} / {duration:.3f} s")
        values = dict(turn=actor["yaw"],distance=actor["depth"],scale=change.get("scale",1),
                      rotation=binding.get("rotation",0),yaw=0,pitch=7)
        values.update(self.data.get("orbit",{}))
        for field,spin in self.fields.items():
            with QSignalBlocker(spin):
                spin.setValue(values[field])
        for key,owner,raw,(w,h),pos in layers:
            if key==("actors",self.role) and objects[key]==(*pos,w,h):
                from PySide6.QtGui import QImage
                pix = QPixmap.fromImage(QImage(raw,w,h,w*4,QImage.Format_RGBA8888))
                self.solo.setPixmap(pix.scaled(self.solo.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
                if change.get("clip"):
                    cache = self.session.thumbnails
                    token = (self.session.last_key,self.role)
                    if token not in cache:
                        if len(cache)>=48:
                            cache.pop(next(iter(cache)))
                        from time import perf_counter
                        start = perf_counter()
                        cache[token] = QIcon(pix.scaledToHeight(64))
                        self.thumb_times.append(perf_counter()-start)
                    self.clip.setItemIcon(self.clip.currentIndex(),cache[token])
        self.status.setText(" · ".join(warnings) or "Nháp GLB · Chọn clip để đặt thời điểm. Không có biểu cảm khuôn mặt.")
        self.save.setEnabled(True)

    def actor(self,**changes):
        self.commit(transformed(self.data,("actors",self.role),changes))

    @Slot(int)
    def pick(self,index):
        clip = self.clip.itemData(index)
        self.actor(clip=clip,seconds=0 if clip else None)

    @Slot(int)
    def seek(self,value):
        if self.clip.currentData():
            self.actor(clip=self.clip.currentData(),seconds=value/1000)

    @Slot(int)
    def attach(self,index):
        self.commit(transformed(self.data,("props",self.held),dict(bone=self.bone.itemData(index))))

    def reset_camera(self):
        self.commit({k:v for k,v in self.data.items() if k!="orbit"})

    def change(self,field,value):
        if field in ("yaw","pitch"):
            orbit = dict(yaw=self.fields["yaw"].value(),pitch=self.fields["pitch"].value())
            self.commit(self.data | dict(orbit=orbit))
        elif field=="rotation":
            self.commit(transformed(self.data,("props",self.held),dict(rotation=value)))
        else:
            self.actor(**{field:value})
