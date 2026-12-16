"""Thành phần giao diện dùng chung và bảng thuộc tính."""
from copy import deepcopy
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QDoubleSpinBox, QLabel, QComboBox, QFormLayout, QGraphicsScene, QGraphicsView, QHBoxLayout,
    QPushButton, QPlainTextEdit, QScrollArea, QWidget, QLineEdit, QVBoxLayout, QGroupBox)
from story_engine.project import ENGINES, BACKENDS, PROFILES
from story_engine.director import ITEMS
from story_engine.schema import SCENE, EMOTIONS, VIEWS
from .services import poses
from .render_adapter import supports_visual

STYLES_UI = {"storybook":"Storybook 2D","3d-cartoon":"Cartoon 3D","low-poly":"Nature Low-poly",
             "cartoon":"Cartoon","paper-cut":"Paper-cut",
             "storybook-premium":"Storybook Premium · Sprite",
             "cartoon-premium":"Cartoon Premium · Sprite",
             "paper-cut-premium":"Paper-cut Premium · Sprite"}
ACTION_UI = {"look":"Nhìn","talk":"Nói chuyện","listen":"Lắng nghe","face":"Đối mặt",
             "chase":"Đuổi theo","give":"Trao","point":"Chỉ","hug":"Ôm","walk":"Đi bộ",
             "sit":"Ngồi","run":"Chạy","hide":"Nấp","surprise":"Ngạc nhiên","fear":"Sợ hãi",
             "celebrate":"Ăn mừng","take":"Nhặt / lấy","carry":"Mang","put":"Đặt xuống","kneel":"Quỳ"}
CAMERA_UI = {"establishing":"Toàn cảnh mở","wide":"Toàn cảnh","medium":"Trung cảnh",
             "close_up":"Cận cảnh","over_shoulder":"Qua vai","low_angle":"Góc thấp",
             "high_angle":"Góc cao","two_shot":"Hai nhân vật","group":"Nhóm",
             "action":"Góc hành động"}
POSE_UI = {"look":"Nhìn","step":"Bước","run":"Chạy","carry":"Mang / cầm","reach":"Với tay",
           "point":"Chỉ","hug":"Ôm","sit":"Ngồi","hide":"Nấp","cheer":"Cổ vũ",
           "listen":"Lắng nghe","kneel":"Quỳ","talk":"Nói","fear":"Sợ hãi",
           "surprise":"Ngạc nhiên","take":"Nhặt / lấy"}
LIGHTING_UI = {"warm":"Ánh sáng ấm","soft":"Ánh sáng dịu","cool":"Ánh sáng lạnh","night":"Ánh sáng đêm"}


def combo(options, current=None, optional=False):
    box = QComboBox()
    box.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    box.setMinimumContentsLength(4)
    if optional:
        box.addItem("Tự động",None)
    for key in options:
        box.addItem(str(options[key] if isinstance(options,dict) else key),key)
    if current is not None:
        if box.findData(current)<0:
            box.addItem(str(current)+" ⚠",current)
        box.setCurrentIndex(box.findData(current))
    return box


def button(text, fn, tip="", primary=False):
    b = QPushButton(text)
    b.clicked.connect(lambda:fn())
    b.setToolTip(tip or text)
    b.setAutoDefault(False)
    if primary:
        b.setObjectName("primary")
    return b


def row(*widgets):
    layout = QHBoxLayout()
    layout.setSpacing(5)
    for w in widgets:
        if w is None:
            layout.addStretch()
        else:
            layout.addWidget(w)
    return layout


def header(text):
    label = QLabel(text)
    label.setObjectName("heading")
    return label


def note(text=""):
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    label.setObjectName("note")
    return label


class Canvas(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setObjectName("canvas")
        self.setDragMode(self.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(self.ViewportAnchor.AnchorUnderMouse)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.fitted = True
        self.setMinimumSize(165,110)

    def display(self, pixmap=None, key=None):
        if key == getattr(self,"display_key",None):
            return
        old_key = getattr(self,"display_key",None)
        self.display_key = key
        self.scene().clear()
        if pixmap and not pixmap.isNull():
            self.scene().addPixmap(pixmap)
        self.scene().setSceneRect(self.scene().itemsBoundingRect())
        if key != old_key:
            self.resetTransform()
            self.fit()

    def fit(self):
        self.fitted = True
        if self.scene().items():
            self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def zoom(self, factor):
        if self.scene().items() and .025 < self.transform().m11()*factor < 10:
            self.fitted = False
            self.scale(factor,factor)

    def wheelEvent(self,event):
        self.zoom(1.2 if event.angleDelta().y()>0 else 1/1.2)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.fitted:
            self.fit()


class Inspector(QScrollArea):
    edited = Signal()
    apply = Signal()
    discard = Signal()
    backgroundRequested = Signal()

    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setMinimumWidth(200)
        self.timer = QTimer(self,interval=220,singleShot=True)
        self.timer.timeout.connect(self.describe)
        self.loading = False

    def change(self):
        if not self.loading:
            self.edited.emit()
            self.timer.start()

    def field(self, name, label, options, current, optional=False):
        widget = combo(options,current,optional)
        widget.currentIndexChanged.connect(self.change)
        self.fields[name] = widget
        self.form.addRow(label,widget)
        return widget

    def group(self, parent, title, expanded=False):
        box = QGroupBox(title)
        box.setCheckable(True)
        box.setChecked(expanded)
        form = QFormLayout(box)
        form.setVerticalSpacing(4)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        box.toggled.connect(lambda visible,b=box: [b.layout().itemAt(i).widget().setVisible(visible)
                                                  for i in range(b.layout().count())
                                                  if b.layout().itemAt(i).widget()])
        parent.addWidget(box)
        return form

    def load(self, state, scene, direction):
        self.timer.stop()
        scroll = self.verticalScrollBar().value()
        self.loading = True
        self.scene = deepcopy(scene)
        self.side = state.side
        self.locked = scene["id"] in state.project.data["locked"]
        self.board = state.board
        self.config = state.project.data["settings"]
        self.direction = direction
        self.fields = {}
        panel = QWidget()
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(10,6,10,10)
        outer.setSpacing(6)
        self.setWidget(panel)
        outer.addLayout(row(header("THUỘC TÍNH    /    "+scene["id"]),None,
                            button("Bỏ",self.discard.emit),button("Áp dụng",self.apply.emit,primary=True)))
        self.form = self.group(outer,"Phân cảnh",True)
        self.caption = QPlainTextEdit(scene["caption"])
        self.caption.setFixedHeight(58)
        self.caption.setPlaceholderText("Nội dung phân cảnh")
        self.caption.textChanged.connect(self.change)
        self.form.addRow("Nội dung",self.caption)
        board = self.board
        self.field("location","Địa điểm",{k:v["name"] for k,v in board["locations"].items()},scene["location"])
        self.field("action","Hành động",ACTION_UI,scene["action"])
        self.field("camera","Góc máy",CAMERA_UI,scene["camera"])
        self.actors_form = self.group(outer,"Nhân vật",True)
        self.form = self.actors_form
        self.actors_form.addRow(note("Tối đa 3 nhân vật trong một cảnh."))
        names = {k:v["name"]+"  ·  "+k for k,v in board["characters"].items()}
        self.actors = []
        for i, name in enumerate((scene["actors"]+[None,None])[:3]):
            actor = self.field("actor"+str(i),["Chủ thể","Vai 2","Vai 3"][i],names,name,i>0)
            self.actors.append(actor)
        self.props_form = self.group(outer,"Đạo cụ",False)
        self.form = self.props_form
        self.props = {key:dict(kind=key,name=word) for word,key in ITEMS.items()} | board["props"]
        self.field("prop","Đạo cụ",{k:v["name"] for k,v in self.props.items()},scene.get("prop"),True)
        self.background_form = self.group(outer,"Phông nền",False)
        self.form = self.background_form
        self.field("background_variant","Nền",list(board["locations"][scene["location"]].get("backgrounds",{})),
                   scene.get("background_variant"),True)
        self.fields["location"].currentIndexChanged.connect(self.background)
        self.background_form.addRow(button("Thư viện phông nền…",self.backgroundRequested.emit))
        self.lighting_form = self.group(outer,"Ánh sáng",False)
        self.form = self.lighting_form
        self.field("lighting","Ánh sáng",LIGHTING_UI,scene.get("lighting"),True)
        self.acting_form = self.group(outer,"Diễn xuất",False)
        self.form = self.acting_form
        self.person = combo({k:names[k] for k in scene["actors"]})
        self.form.addRow("Chỉnh vai",self.person)
        self.states = deepcopy(scene.get("state",{}))
        self.person.currentIndexChanged.connect(self.switch_actor)
        self.actor_panel = QWidget()
        self.form.addRow(self.actor_panel)
        self.info = note()
        self.form.addRow(self.info)
        outer.addStretch()
        self.person_key = None
        self.switch_actor()
        self.loading = False
        QTimer.singleShot(0, self, lambda:self.verticalScrollBar().setValue(scroll))

    def background(self):
        widget = self.fields["background_variant"]
        widget.clear()
        widget.addItem("Tự động",None)
        for key in self.board["locations"][self.fields["location"].currentData()].get("backgrounds",{}):
            widget.addItem(key,key)

    def capture_actor(self):
        if self.person_key is None:
            return
        changes = self.states.setdefault(self.person_key,{})
        for name,widget in self.actor_fields.items():
            if isinstance(widget,QComboBox):
                value = widget.currentData()
            else:
                value = widget.text().strip().replace(",",".")
                if value:
                    try:
                        value = int(value) if name=="animation_frame" else float(value)
                    except ValueError:
                        pass
                else:
                    value = None
            if value is None:
                changes.pop(name,None)
            else:
                changes[name] = value
        if not changes:
            self.states.pop(self.person_key)

    def switch_actor(self):
        self.capture_actor()
        self.person_key = k = self.person.currentData()
        if not k:
            return
        profile = self.board["characters"][k]
        state = self.states.get(k,{})
        engine = self.config["engine"]
        if engine=="auto":
            engine = self.direction[1]["preview_engine"]
        self.actor_fields = {}
        old = self.actor_panel
        self.actor_panel = QWidget()
        self.acting_form.replaceWidget(old,self.actor_panel)
        old.deleteLater()
        form = QFormLayout(self.actor_panel)
        form.setContentsMargins(0,0,0,0)
        form.setVerticalSpacing(4)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        for key,label,choices,labels in [
            ("variant","Biến thể",["base",*profile.get("variants",{})],None),
            ("pose","Tư thế",poses(profile,engine),POSE_UI),
            ("expression","Biểu cảm",EMOTIONS["enum"],{"neutral":"Bình thường","happy":"Vui","worried":"Lo lắng","afraid":"Sợ","surprised":"Ngạc nhiên","sad":"Buồn","determined":"Quyết tâm"}),
            ("gaze","Hướng nhìn",["left","right","front"],{"left":"Trái","right":"Phải","front":"Thẳng"}),
            ("animation","Hoạt ảnh",list(profile.get("animations",{})),None)]:
            widget = combo(labels or choices,state.get(key),True)
            if labels:
                for value in choices:
                    if widget.findData(value)<0:
                        widget.addItem(value,value)
                if state.get(key) is not None:
                    widget.setCurrentIndex(widget.findData(state[key]))
            if key=="animation" and (engine=="sprite" or not choices):
                widget.setEnabled(False)
            widget.currentIndexChanged.connect(self.change)
            form.addRow(label,widget)
            self.actor_fields[key] = widget
        for key,label,hint in [("animation_frame","Khung","0…"),("x","Vị trí X","0.08 – 0.92"),
                               ("depth","Độ sâu","−0.4 – 0.7"),("scale","Tỷ lệ","0.75 – 1.2"),("yaw","Góc xoay","−360 – 360")]:
            if key=="animation_frame" and not profile.get("animations"):
                continue
            widget = QLineEdit(str(state.get(key,"")))
            widget.setPlaceholderText(hint)
            widget.textChanged.connect(self.change)
            form.addRow(label,widget)
            self.actor_fields[key] = widget
        self.visual_fields = {}
        if supports_visual(self.config) and not self.locked:
            from .render_adapter import read_layout
            from .transform_commands import DEFAULTS
            values = DEFAULTS | read_layout(self.scene,self.side).get("actors",{}).get(k,{})
            form.addRow(note("Bố cục riêng · "+("9:16" if self.side=="portrait" else "16:9")))
            for field,label in [("dx","Dịch X"),("dy","Dịch Y"),("scale","Tỷ lệ riêng")]:
                spin = QDoubleSpinBox()
                spin.setRange(25,200) if field=="scale" else spin.setRange(-100,100)
                spin.setSuffix(" %")
                spin.setValue(100*values[field])
                spin.valueChanged.connect(lambda v,f=field,name=k:self.visual_change(name,f,v))
                form.addRow(label,spin)
                self.visual_fields[field] = spin
        self.describe()

    def visual_change(self,name,field,value):
        from .render_adapter import read_layout, write_layout
        from .transform_commands import transformed
        current = read_layout(self.scene,self.side)
        write_layout(self.scene,self.side,transformed(current,("actors",name),{field:value/100}))
        self.change()

    def describe(self):
        name = self.person_key
        profile = self.board["characters"][name]
        requested,shot = self.direction
        actual = shot["placement"][name]
        pose = actual.get("animation",actual["pose"])
        if actual.get("nuzzle"):
            pose += " (áp đầu)"
        engine = self.config["engine"]
        if engine=="auto":
            engine = shot["preview_engine"]
        supported = poses(profile,engine)
        self.info.setText(f'{shot["preview_engine"]} · {shot["action"]} / {requested[name]["pose"]} → {pose}\n'
                          + "Hỗ trợ · "+(", ".join(supported) or "Chưa khai báo")
                          + ("\nChưa xác nhận blend shape." if profile.get("model") else ""))

    def values(self):
        self.capture_actor()
        s = deepcopy(self.scene)
        s["caption"] = self.caption.toPlainText()
        s["actors"] = [c.currentData() for c in self.actors if c.currentData()]
        state = {k:v for k,v in self.states.items() if k in s["actors"]}
        if state:
            s["state"] = state
        else:
            s.pop("state",None)
        for key in ("location","action","camera","prop","lighting","background_variant"):
            value = self.fields[key].currentData()
            if value is None:
                s.pop(key,None)
            else:
                s[key] = value
        return s
