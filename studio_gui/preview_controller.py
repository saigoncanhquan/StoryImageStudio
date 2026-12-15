"""Chỉ nhận bản nháp mới nhất, không xếp hàng từng lần rê chuột."""
from PySide6.QtCore import QObject, QTimer, Signal


class PreviewController(QObject):
    ready = Signal(object)
    failed = Signal(str)

    def __init__(self, parent, worker, render):
        super().__init__(parent)
        self.worker, self.render = worker, render
        self.pending = self.future = None
        self.timer = QTimer(self, interval=25)
        self.timer.timeout.connect(self.poll)

    def request(self, layout):
        self.pending = layout
        self.timer.start()
        self.poll()

    def poll(self):
        if self.future is not None:
            if not self.future.done():
                return
            future, self.future = self.future, None
            if self.pending is None:
                self.timer.stop()
                try:
                    result = future.result()
                except Exception as error:
                    self.failed.emit(str(error))
                else:
                    self.ready.emit(result)
                return
        if self.pending is not None:
            self.future = self.worker.submit(self.render, self.pending)
            self.pending = None

    def stop(self):
        self.timer.stop()
        self.pending = None
        if self.future is not None:
            self.future.cancel()
