"""Các lớp tạm của art.compose. Không truy cập dự án, file hoặc runtime."""
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QImage, QPixmap, QPen
from PySide6.QtWidgets import QGraphicsPixmapItem, QGraphicsRectItem


class LiveLayers:
    def __init__(self, scene, rect, pixels):
        self.root = QGraphicsRectItem(rect)
        self.root.setPen(QPen(Qt.PenStyle.NoPen))
        self.root.setFlag(self.root.GraphicsItemFlag.ItemClipsChildrenToShape)
        scene.addItem(self.root)
        self.items = []
        for z,(key,owner,rgba,(w,h),(x,y)) in enumerate(pixels):
            image = QImage(rgba,w,h,4*w,QImage.Format.Format_RGBA8888)
            item = QGraphicsPixmapItem(QPixmap.fromImage(image),self.root)
            item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
            item.setShapeMode(item.ShapeMode.BoundingRectShape)
            origin = QPointF(x,y)
            item.setPos(origin)
            item.setZValue(z)
            self.items.append((key,owner,item,origin))
        self.root.hide()

    def update(self,key,source,target):
        ratio = target.width()/source.width()
        for layer,owner,item,origin in self.items:
            if key in (layer,owner):
                item.setPos(target.topLeft()+(origin-source.topLeft())*ratio)
                item.setScale(ratio)
        self.root.show()
