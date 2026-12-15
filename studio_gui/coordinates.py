"""Qt dùng pixel logic. Không nhân devicePixelRatio lần thứ hai."""
from PySide6.QtCore import QPointF


def normalized_delta(view, start, end):
    inverse, valid = view.viewportTransform().inverted()
    if not valid:
        raise ValueError("Không thể đổi tọa độ.")
    delta = inverse.map(QPointF(end)) - inverse.map(QPointF(start))
    size = view.sceneRect()
    return delta.x()/size.width(), delta.y()/size.height()


def resize_ratio(rect, point, actor):
    origin = QPointF(rect.center().x(), rect.bottom()) if actor else rect.center()
    axis = rect.topRight() - origin
    return QPointF.dotProduct(point-origin, axis) / max(1, QPointF.dotProduct(axis, axis))
