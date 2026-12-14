"""Kiểm thử Qt không cần tương tác, có cả worker Windows thật."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch
from threading import Event

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QMessageBox, QInputDialog
from PySide6.QtTest import QTest
from story_engine.director import draft, read
from story_engine.project import Project
from story_engine.jobs import writer_lock, RenderError
from studio_gui.window import Window
from studio_gui.dialogs import StoryEditor
from studio_gui import services


class GuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base/"p"
        self.w = Window(QSettings(str(self.base/"prefs.ini"),QSettings.Format.IniFormat))
        self.w.resize(1366,704)
        self.w.show()
        self.addCleanup(self.cleanup_window)
        self.errors = []
        self.w.ctrl.error.connect(self.errors.append)
        warning = patch.object(QMessageBox,"warning",return_value=QMessageBox.StandardButton.Ok)
        self.warning = warning.start()
        self.addCleanup(warning.stop)
        self.board = draft("Mi đi đến bến cá. Mi chạy.")
        self.w.ctrl.create(self.root,self.board)
        self.wait()

    def cleanup_window(self):
        self.w.jobs.cancel()
        self.wait()
        self.w.pending = self.w.state.dirty = False
        self.w.close()
        self.app.processEvents()

    def wait(self,timeout=25):
        end = time.monotonic()+timeout
        while self.w.jobs.busy:
            QTest.qWait(15)
            self.assertLess(time.monotonic(),end)
        self.app.processEvents()

    def test_imports(self):
        editor = StoryEditor(self.w)
        import json
        for kind,text in [("TXT",self.board["source"]),("JSON",json.dumps(self.board)),
                          ("SRT","1\n00:00:00,000 --> 00:00:03,000\nMi đi đến bến cá.")]:
            editor.kind.setCurrentText(kind)
            editor.text.setPlainText(text)
            editor.build()
            self.assertTrue(editor.validate(),editor.notes.toPlainText())
        editor.kind.setCurrentText("TXT")
        editor.text.setPlainText("Mi, Bấc, Nâu, Bông đi đến bến cá.")
        editor.build()
        self.assertIsNone(editor.board)
        self.assertIn("3 vai",editor.notes.toPlainText())

    def test_edit_and_reopen(self):
        w = self.w
        self.assertEqual(w.list.count(),2)
        w.inspector.caption.setPlainText("Bến cá.")
        w.inspector.actor_fields["scale"].setText("1.05")
        self.assertTrue(w.pending)
        w.save()
        self.wait()
        w.ctrl.open(self.root)
        self.wait()
        self.assertEqual(w.by_id["s001"]["caption"],"Bến cá.")
        self.assertEqual(w.by_id["s001"]["state"]["mi"]["scale"],1.05)
        w.modify("duplicate")
        self.assertEqual(w.list.count(),3)
        w.modify("down")
        self.assertEqual(w.list.currentRow(),2)
        w.side.setCurrentIndex(1)
        w.preview()
        self.wait()
        self.assertTrue(w.quick)
        self.assertFalse(self.errors)
        self.assertFalse(self.warning.called, self.warning.call_args)

    def test_unknown_roles_and_places(self):
        dialog = StoryEditor(self.w)
        dialog.text.setPlainText("Nam đi ra sân ga.")
        dialog.build()
        with patch.object(QInputDialog,"getText",side_effect=[("Nam",True),("Sân ga",True),("train station",True)]), \
             patch.object(QInputDialog,"getItem",return_value=("An · human",True)):
            dialog.add_role()
            dialog.add_place()
        for index,name in [(2,"nam"),(5,"san_ga"),(8,"key")]:
            dialog.table.cellWidget(0,index).setCurrentText(name)
        self.assertTrue(dialog.validate(),dialog.notes.toPlainText())
        self.assertEqual(dialog.validated["characters"]["nam"]["species"],"human")
        self.assertEqual(dialog.validated["source"],"Nam đi ra sân ga.")
        self.assertEqual(dialog.validated["scenes"][0]["prop"],"key")

    def test_stale_and_cancelled_close(self):
        w = self.w
        w.produce("all")
        self.wait()
        w.inspector.caption.setPlainText("Cảnh đã sửa.")
        self.assertTrue(w.apply())
        self.assertIn("ẢNH CŨ",w.badge.text())
        self.assertEqual(w.state.rows["s002"]["status"],"done")
        with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Cancel):
            self.assertFalse(w.close())
        self.assertTrue(w.state.dirty)
        self.assertEqual(services.export_plan(w.state.project,"wide","all",[])[1],["s001"])

    def test_resume_after_early_cancel(self):
        w = self.w
        stopped = Event()
        stopped.set()
        with self.assertRaises(RenderError):
            w.state.project.render(selected=["s002"],cancel=stopped)
        w.ctrl.open(self.root)
        self.wait()
        w.produce("resume")
        self.wait()
        self.assertEqual(list(w.state.rows),["s002"])
        self.assertEqual(w.state.rows["s002"]["status"],"done")

    def test_slow_doctor_does_not_block_qt(self):
        from PySide6.QtCore import QTimer
        signal = Event()
        QTimer.singleShot(20,signal.set)
        with patch("studio_gui.window.report"):
            self.w.jobs.start("full",lambda:signal.wait(2))
            self.wait()
        self.assertTrue(signal.is_set())

    def test_conflict_and_lock(self):
        with writer_lock(self.root):
            self.w.ctrl.save()
            self.wait()
        self.assertEqual(self.errors[-1]["code"],"busy")
        Project.load(self.root).save()
        self.w.ctrl.save()
        self.wait()
        self.assertEqual(self.errors[-1]["code"],"conflict")

    def test_failure_and_cancel(self):
        w = self.w
        with patch.object(Project,"render",side_effect=RuntimeError("Kiểm thử")):
            w.produce("all")
            self.wait()
        self.assertEqual(self.errors[-1]["code"],"RuntimeError")
        self.assertTrue(w.rows.isEnabled())
        entered = Event()
        def slow(p,progress,cancel,**kwargs):
            entered.set()
            cancel.wait(5)
            raise RenderError("cancelled","Đã hủy")
        with patch.object(Project,"render",slow):
            w.produce("selected")
            self.assertTrue(entered.wait(1))
            w.jobs.cancel()
            self.wait()
            self.assertEqual(self.errors[-1]["code"],"cancelled")

    def test_fallback_reference(self):
        import pack41
        from benchmark42 import BINDINGS, STORIES
        board = read(STORIES/"lantern.json")
        for slot,key in BINDINGS["lantern"].items():
            profile = pack41.profile_for(key,key+".glb")
            profile["asset"] = dict(id=key,type="animal",version="1",source="test",license="CC0",
                fingerprint="a"*64,capabilities=["quadruped",*profile["adapter"]["poses"]],metadata={})
            board["characters"][slot.split(".")[1]] = profile
        self.w.ctrl.adopt(Project(self.base,dict(version=1,storyboard=board,settings=dict(
            engine="hybrid",ai="offline",profile="LITE",renderer="gl_compatibility"),outputs={},locked=[])))
        self.assertEqual(sum(map(len,self.w.messages.values())),18)
        self.w.filter.setCurrentIndex(self.w.filter.findData("warning"))
        self.assertIn("s20",self.w.messages)
        self.assertGreater(self.w.list.count(),0)

    @unittest.skipUnless(os.name=="nt","Smoke Windows")
    def test_real_windows_lifecycle(self):
        w = self.w
        w.produce("selected")
        self.wait()
        self.assertEqual(len(w.state.rows),1)
        w.review("rejected")
        self.wait()
        w.produce("regenerate")
        self.wait()
        w.produce("all")
        self.wait()
        self.assertEqual(len(w.state.rows),2)
        w.review("approved")
        self.wait()
        w.review("lock")
        self.wait()
        self.assertEqual(w.state.project.data["locked"],["s001"])
        with patch.object(QMessageBox,"information"):
            w.ctrl.export("wide","approved",[],self.base,False)
            self.wait()
        self.assertTrue(list(self.base.glob("Story-*/s001.png")))
        w.side.setCurrentIndex(1)
        w.produce("all")
        with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
            self.assertFalse(w.close())
            self.wait()
            QTest.qWait(100)
        self.assertFalse(w.isVisible())
        self.assertEqual(self.errors[-1]["code"],"cancelled")
        w.ctrl.adopt(None)
