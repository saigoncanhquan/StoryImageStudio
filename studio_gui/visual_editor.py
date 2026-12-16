"""Chỉnh bố cục của một cảnh, một hướng. Chỉ Áp dụng mới chuyển về Project."""
from functools import partial
from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QSignalBlocker
from PySide6.QtGui import QPixmap, QPen, QColor, QUndoStack, QShortcut, QKeySequence
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QWidget, QLabel, QListWidget, QDoubleSpinBox, QCheckBox, QPushButton)

from .widgets import Canvas, button, row, combo, CAMERA_UI
from .live_layers import LiveLayers
from .coordinates import normalized_delta, resize_ratio
from .selection import hit_test
from .transform_commands import transformed, DEFAULTS
from .undo import LayoutCommand
from .render_adapter import read_layout, render_draft
from .preview_controller import PreviewController


class SceneView(Canvas):
    selected = Signal(object)
    changed = Signal(dict)

    def __init__(self):
        super().__init__()
        self.objects = {}
        self.key = self.drag = self.ghost = None
        self.guides = True
        self.available = False
        self.list_choice = False

    def frame(self, pix, objects, layers):
        if hasattr(self,"live"):
            self.scene().removeItem(self.live.root)
        self.objects = objects
        if not hasattr(self, "picture"):
            self.picture = self.scene().addPixmap(pix)
            self.scene().setSceneRect(self.picture.boundingRect())
            self.fit()
        else:
            self.picture.setPixmap(pix)
        self.picture.show()
        self.live = LiveLayers(self.scene(),self.sceneRect(),layers)
        self.ghost = None
        self.available = True
        self.viewport().update()

    def handle(self):
        box = QRectF(*self.objects[self.key])
        r = 7/self.transform().m11()
        return QRectF(box.right()-r,box.top()-r,2*r,2*r)

    def drawForeground(self, painter, exposed):
        rect = self.sceneRect()
        if self.guides:
            painter.setPen(QPen(QColor("#fce9ac"),0,Qt.PenStyle.DashLine))
            x,y = rect.width()*.05,rect.height()*.05
            painter.drawRect(rect.adjusted(x,y,-x,-y))
            painter.drawLine(QPointF(0,rect.center().y()),QPointF(rect.width(),rect.center().y()))
            painter.drawLine(QPointF(rect.center().x(),0),QPointF(rect.center().x(),rect.height()))
        if self.key in self.objects:
            box = self.ghost or QRectF(*self.objects[self.key])
            painter.setPen(QPen(QColor("#00e4ff"),2/self.transform().m11()))
            painter.drawRect(box)
            if self.guides and self.ghost is not None:
                painter.setPen(QPen(QColor("#00e4ff"),0,Qt.PenStyle.DotLine))
                painter.drawLine(QPointF(box.center().x(),0),QPointF(box.center().x(),rect.height()))
                painter.drawLine(QPointF(0,box.bottom()),QPointF(rect.width(),box.bottom()))
            if self.ghost is None:
                painter.fillRect(self.handle(),QColor("#00e4ff"))

    def mousePressEvent(self, event):
        if self.available and event.button()==Qt.MouseButton.LeftButton:
            point = self.mapToScene(event.position().toPoint())
            sizing = self.key in self.objects and self.handle().contains(point)
            key = self.key if sizing else hit_test(self.objects,point)
            if key and not sizing and self.key in self.objects and key != self.key:
                # Danh sách cho phép kéo cả lớp bị che hoàn toàn.
                if self.list_choice and QRectF(*self.objects[self.key]).contains(point):
                    key = self.key
            if key:
                self.selected.emit(key)
                self.setFocus()
                self.drag = event.position(), sizing, QRectF(*self.objects[key])
                return
        super().mousePressEvent(event)

    def gesture(self,event):
        start,sizing,box = self.drag
        if sizing:
            actor = self.key[0]=="actors"
            ratio = resize_ratio(box,self.mapToScene(event.position().toPoint()),actor)
            ratio = max(.25,min(2,self.values["scale"]*ratio))/self.values["scale"]
            center = box.center()
            if actor:
                center.setY(box.bottom()-box.height()*ratio/2)
            box = QRectF(QPointF(),box.size()*ratio)
            box.moveCenter(center)
            return box,dict(scale=self.values["scale"]*ratio)
        dx,dy = normalized_delta(self,start,event.position())
        dx = max(-1,min(1,self.values["dx"]+dx))-self.values["dx"]
        dy = max(-1,min(1,self.values["dy"]+dy))-self.values["dy"]
        return box.translated(dx*self.sceneRect().width(),dy*self.sceneRect().height()),dict(
            dx=self.values["dx"]+dx,dy=self.values["dy"]+dy)

    def show_proxy(self,box):
        self.ghost = box
        if box is None:
            self.live.root.hide()
            self.picture.show()
        else:
            self.picture.hide()
            self.live.update(self.key,self.drag[2],box)
        self.viewport().update()

    def mouseMoveEvent(self,event):
        if self.drag:
            self.show_proxy(self.gesture(event)[0])
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self,event):
        if self.drag and event.button()==Qt.MouseButton.LeftButton:
            moved = (event.position()-self.drag[0]).manhattanLength() >= 2
            box,change = self.gesture(event)
            moved = moved and box != self.drag[2]
            self.show_proxy(box if moved else None)
            self.drag = None
            if moved:
                self.changed.emit(change)
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self,event):
        if self.drag:
            if event.key()==Qt.Key.Key_Escape:
                self.show_proxy(None)
                self.drag = None
            return
        steps = {Qt.Key.Key_Left:(-1,0),Qt.Key.Key_Right:(1,0),
                 Qt.Key.Key_Up:(0,-1),Qt.Key.Key_Down:(0,1)}
        if event.key() in steps and self.key:
            dx,dy = steps[event.key()]
            step = .01 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else .001
            self.changed.emit(dict(dx=self.values["dx"]+step*dx,dy=self.values["dy"]+step*dy))
            return
        super().keyPressEvent(event)


class VisualEditor(QDialog):
    def __init__(self,parent,worker,root,board,side,sid,preferred=None,hybrid=False):
        super().__init__(parent)
        self.session = None
        if hybrid:
            from .hybrid import HybridSession
            self.session = HybridSession()
            session = self.session
            def shutdown():
                from threading import Thread
                session.closed.set()
                Thread(target=session.close,name="close-glb",daemon=False).start()
            self.finished.connect(shutdown)
        self.setWindowTitle("Bố cục[*] · "+sid+(" · 9:16" if side=="portrait" else " · 16:9"))
        self.resize(1080,680)
        self.names = {"actors":board["characters"],"props":board["props"]}
        scene = next(s for s in board["scenes"] if s["id"]==sid)
        self.base_camera = scene["camera"]
        self.layout_data = self.original = read_layout(scene,side)
        self.key = ("actors",preferred or scene["actors"][0])
        self.stack = QUndoStack(self)
        self.stack.setUndoLimit(100)
        self.view = SceneView()
        self.view.selected.connect(self.select)
        self.view.changed.connect(self.change)
        main = QVBoxLayout(self)
        guides = QCheckBox("Vùng an toàn 5% và trục giữa")
        guides.setChecked(True)
        guides.toggled.connect(self.toggle_guides)
        undo = button("Hoàn tác",self.stack.undo,"Ctrl+Z")
        redo = button("Làm lại",self.stack.redo,"Ctrl+Y")
        for btn,signal in [(undo,self.stack.canUndoChanged),(redo,self.stack.canRedoChanged)]:
            btn.setEnabled(False)
            signal.connect(btn.setEnabled)
        main.addLayout(row(undo,redo,None,guides,button("−",lambda:self.view.zoom(.8)),
                           button("Vừa",self.view.fit),button("+",lambda:self.view.zoom(1.25))))
        minimum = {"two_shot":2,"over_shoulder":2,"group":3}
        cameras = {k:v for k,v in CAMERA_UI.items() if len(scene["actors"])>=minimum.get(k,1)}
        self.character_context = (worker,root,board,side,sid)
        self.editable_roles = [k for k in scene["actors"] if not board["characters"][k].get("sprites")]
        self.studio_button = button("GLB · Diễn xuất và camera…" if hybrid else "Nhân vật và diễn xuất…",self.open_studio,primary=True)
        self.studio_button.setVisible(bool(self.editable_roles))
        self.camera = combo(cameras,self.base_camera)
        self.camera.setMinimumContentsLength(18)
        self.camera.currentIndexChanged.connect(self.change_camera)
        main.addLayout(row(QLabel("Góc máy · cả hai hướng"),self.camera,None,self.studio_button))
        body = QHBoxLayout()
        main.addLayout(body,1)
        body.addWidget(self.view,1)
        panel = QWidget()
        panel.setFixedWidth(238)
        body.addWidget(panel)
        tools = QVBoxLayout(panel)
        tools.addWidget(QLabel("ĐỐI TƯỢNG"))
        self.listing = QListWidget()
        tools.addWidget(self.listing)
        self.keys = []
        self.listing.currentRowChanged.connect(self.choose)
        self.fields = {}
        form = QFormLayout()
        tools.addLayout(form)
        for field,label in [("dx","Dịch X"),("dy","Dịch Y"),("scale","Tỷ lệ")]:
            spin = QDoubleSpinBox()
            spin.setRange(25,200) if field=="scale" else spin.setRange(-100,100)
            spin.setSuffix(" %")
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(lambda v,k=field:self.change({k:v/100}))
            form.addRow(label,spin)
            self.fields[field] = spin
        self.flip = QCheckBox("Lật ngang")
        self.flip.clicked.connect(lambda on:self.change(dict(mirror=on)))
        tools.addWidget(self.flip)
        self.back = button("Xuống cuối",lambda:self.reorder(-1))
        self.front = button("Lên đầu",lambda:self.reorder(1))
        tools.addLayout(row(self.back,self.front))
        tools.addWidget(button("Đặt lại đối tượng",lambda:self.change(None)))
        tools.addWidget(button("Đặt lại hướng này",lambda:self.commit({k:v for k,v in self.layout_data.items() if k=="camera"})))
        hint = QLabel("Kéo khung để di chuyển, kéo góc trên phải để đổi cỡ. Kéo nền để pan. Phím mũi tên dịch 0,1%, giữ Shift để dịch 1%.")
        hint.setWordWrap(True)
        tools.addWidget(hint)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        main.addWidget(self.status)
        self.save = button("Áp dụng bố cục",self.accept,primary=True)
        main.addLayout(row(QLabel("GLB · Kéo lớp 2D theo màn hình, không đổi mặt đất 3D · Thả để ghép nháp" if hybrid else "Nháp Sprite · Lớp tạm khi kéo · Chưa xuất ảnh"),None,button("Hủy",self.reject),self.save))
        for btn in self.findChildren(QPushButton):
            btn.setAutoDefault(False)
        for seq,fn in [("Ctrl+Z",self.stack.undo),("Ctrl+Y",self.stack.redo),("Ctrl+0",self.view.fit)]:
            QShortcut(QKeySequence(seq),self,activated=fn)
        self.preview = PreviewController(self,worker,partial(render_draft,root,board,side,sid,live=True,session=self.session))
        self.preview.ready.connect(self.loaded)
        self.preview.failed.connect(self.status.setText)
        self.finished.connect(self.preview.stop)
        panel.setEnabled(False)
        self.panel = panel
        self.request(self.layout_data,self.key)

    def open_studio(self):
        from .character_studio import CharacterStudio
        if not self.view.available or not self.editable_roles:
            return
        role = self.key[1] if self.key[0]=="actors" and self.key[1] in self.editable_roles else self.editable_roles[0]
        if self.session:
            from .character_studio import HybridStudio
            dialog = HybridStudio(self,*self.character_context,role,self.layout_data)
        else:
            dialog = CharacterStudio(self,*self.character_context,role,self.layout_data)
        try:
            if dialog.exec()==QDialog.DialogCode.Accepted:
                self.select(("actors",dialog.role))
                self.commit(dialog.data)
        finally:
            dialog.deleteLater()

    def toggle_guides(self,on):
        self.view.guides = on
        self.view.viewport().update()

    def loaded(self,result):
        data,objects,warnings,layers = result
        pix = QPixmap()
        if not pix.loadFromData(data):
            self.status.setText("Không đọc được ảnh nháp.")
            return
        self.png = data
        self.view.frame(pix,objects,layers)
        self.studio_button.setEnabled(True)
        self.keys = list(objects)
        with QSignalBlocker(self.listing):
            self.listing.clear()
            for group,name in self.keys:
                label = self.names[group][name].get("name",name)
                self.listing.addItem(("Vai · " if group=="actors" else "Đạo cụ · ")+label)
                self.listing.item(self.listing.count()-1).setToolTip(name)
        self.panel.setEnabled(True)
        self.listing.setEnabled(True)
        self.select(self.key if self.key in objects else self.keys[0])
        self.status.setText("  ·  ".join(warnings) or "Đã cập nhật bản nháp")
        self.save.setEnabled(self.dirty)

    @property
    def dirty(self):
        return self.layout_data != self.original

    def change_camera(self):
        data = self.layout_data.copy()
        value = self.camera.currentData()
        if value == self.base_camera:
            data.pop("camera",None)
        else:
            data["camera"] = value
        self.commit(data)

    def choose(self,index):
        if index>=0:
            self.select(self.keys[index])
            self.view.list_choice = True

    def select(self,key):
        self.view.list_choice = False
        self.key = self.view.key = key
        with QSignalBlocker(self.listing):
            self.listing.setCurrentRow(self.keys.index(key))
        values = DEFAULTS | self.layout_data.get(key[0],{}).get(key[1],{})
        self.view.values = values
        for field,spin in self.fields.items():
            with QSignalBlocker(spin):
                spin.setValue(100*values[field])
        self.flip.setChecked(values["mirror"])
        actor = key[0]=="actors"
        self.flip.setVisible(actor)
        actors = [k for k in self.keys if k[0]=="actors"]
        for btn,last in [(self.front,-1),(self.back,0)]:
            btn.setVisible(actor and len(actors)>1)
            btn.setEnabled(key != actors[last])
        self.view.viewport().update()

    def reorder(self,direction):
        actors = [k for k in self.keys if k[0]=="actors" and k!=self.key]
        actors.insert(len(actors) if direction>0 else 0,self.key)
        data = self.layout_data
        for index,key in enumerate(actors):
            data = transformed(data,key,dict(order=index))
        self.commit(data)

    def change(self,changes):
        self.commit(transformed(self.layout_data,self.key,changes))

    def commit(self,data):
        if data != self.layout_data:
            self.stack.push(LayoutCommand(self.request,self.layout_data,data,self.key))

    def request(self,data,key):
        if self.view.drag:
            self.view.show_proxy(None)
        self.layout_data,self.key = data,key
        self.view.drag = None
        with QSignalBlocker(self.camera):
            self.camera.setCurrentIndex(self.camera.findData(data.get("camera",self.base_camera)))
        self.setWindowModified(self.dirty)
        self.view.available = False
        self.studio_button.setEnabled(False)
        self.save.setEnabled(False)
        self.status.setText("Đang dựng GLB · Compatibility…" if self.session else "Đang ghép ảnh nháp…")
        self.listing.setEnabled(False)
        if key in self.keys:
            self.select(key)
        self.preview.request(data)
