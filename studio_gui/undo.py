from PySide6.QtGui import QUndoCommand


class LayoutCommand(QUndoCommand):
    def __init__(self, apply, before, after, key):
        super().__init__("Bố cục · " + key[1])
        self.apply, self.before, self.after, self.key = apply, before, after, key

    def undo(self):
        self.apply(self.before, self.key)

    def redo(self):
        self.apply(self.after, self.key)
