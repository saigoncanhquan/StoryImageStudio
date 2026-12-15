from PySide6.QtCore import QRectF


def hit_test(objects, point):
    for key, bounds in reversed(list(objects.items())):
        if QRectF(*bounds).contains(point):
            return key
    return None
