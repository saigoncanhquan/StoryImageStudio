"""Kiểm thử Qt không cần tương tác, có cả worker Windows thật."""
import os
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
import time
import unittest
from unittest.mock import patch
from threading import Event

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QMessageBox, QInputDialog, QGroupBox
from PySide6.QtTest import QTest
from story_engine.director import draft, read
from story_engine.project import Project
from story_engine.jobs import writer_lock, RenderError
from studio_gui.window import Window
from studio_gui.dialogs import StoryEditor, BackgroundLibraryDialog, FallbackWarningDialog
from studio_gui import services


class GuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")

    def use_godot_runtime(self, runtime):
        from dependencies import godot_binary
        try:
            binary, _ = godot_binary()
        except ValueError as error:
            self.skipTest(str(error))
        # Giữ đường dẫn Godot khi cô lập dữ liệu của tiến trình con.
        self.enterContext(patch.dict(os.environ, GODOT_BIN=str(binary),
                                     STORYIMAGESTUDIO_DATA_DIR=str(runtime)))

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
        # Chỉ fixture chờ đọc thumbnail xong trước khi xóa TemporaryDirectory trên Windows.
        self.w.reader.shutdown(wait=True, cancel_futures=True)
        self.app.processEvents()

    def wait(self,timeout=25):
        end = time.monotonic()+timeout
        while self.w.jobs.busy:
            QTest.qWait(15)
            self.assertLess(time.monotonic(),end)
        self.app.processEvents()

    def save_event_evidence(self,records,name,events,project_root=None):
        folder=os.environ.get("STORYIMAGESTUDIO_EVIDENCE_DIR")
        if not folder:
            return
        selected=[row for row in records if row.get("event") in set(events)
                  and (project_root is None or row.get("project")==str(project_root))]
        if selected:
            target=Path(folder)
            target.mkdir(parents=True,exist_ok=True)
            (target/name).write_text("".join(json.dumps(row,ensure_ascii=False)+"\n" for row in selected),
                                     encoding="utf-8")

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
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText("Mi dán clipboard vào đây.")
        editor.paste()
        self.assertEqual(editor.text.toPlainText(),"Mi dán clipboard vào đây.")

    def test_background_dialog_import_and_ratio_warning(self):
        from PIL import Image
        source=self.base/"portrait.png"
        Image.new("RGB",(180,320),(40,80,120)).save(source)
        dialog=BackgroundLibraryDialog(self.w,self.board,self.root,self.board["scenes"][0],"wide")
        with patch("studio_gui.dialogs.QFileDialog.getOpenFileName",return_value=(str(source),"")):
            dialog.import_image()
        values=dialog.values()
        self.assertEqual(values["source"],source)
        self.assertIn("Tỷ lệ ảnh khác hướng",dialog.details.text())
        self.assertEqual(dialog.location.currentData(),self.board["scenes"][0]["location"])

    def test_background_import_runs_off_main_thread_and_updates_project(self):
        from PIL import Image
        from threading import get_ident
        source=self.base/"wide.png"
        Image.new("RGB",(320,180),(30,70,110)).save(source)
        location=self.w.by_id[self.w.sid]["location"]
        class AcceptedDialog:
            def __init__(self,parent,board,root,scene,side):
                self.values_data=dict(location=location,variant=None,source=source,existing=None)
            def exec(self):
                return 1
            def values(self):
                return self.values_data
        worker_threads=[]
        store=services.store_background
        def recorded_store(path,root):
            worker_threads.append(get_ident())
            return store(path,root)
        main_thread=get_ident()
        with patch("studio_gui.window.BackgroundLibraryDialog",AcceptedDialog), \
             patch("studio_gui.services.store_background",side_effect=recorded_store):
            self.w.background_library()
        self.assertTrue(self.w.jobs.busy)
        self.wait()
        imported=self.w.state.board["locations"][location]["image"]
        self.assertTrue((self.root/imported).is_file())
        self.assertTrue(self.w.state.dirty)
        self.assertNotEqual(worker_threads,[main_thread])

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

    def test_search_compact_inspector_and_safe_before_after(self):
        self.assertFalse({"style","engine","profile","ai","renderer"}.intersection(self.w.inspector.fields))
        self.assertGreaterEqual(len(self.w.inspector.findChildren(QGroupBox)),6)
        self.assertFalse(self.w.compare_button.isEnabled())
        self.w.search.setText("không có cảnh này")
        self.assertEqual(self.w.list.count(),0)
        self.w.search.setText("bến cá")
        self.assertGreater(self.w.list.count(),0)
        self.w.film_action.setChecked(False)
        self.assertFalse(self.w.film.isVisible())
        self.w.film_action.setChecked(True)
        self.assertTrue(self.w.film.isVisible())
        self.assertIn(self.w.sid,self.w.by_id)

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

    def test_stale_job_result_does_not_replace_current_project(self):
        entered=Event()
        release=Event()
        old_root=self.w.state.project.root
        current=Project.create(self.base/"other",draft("Mi đi đến bến cá."))
        self.w.ctrl.jobs.start("open",lambda:(entered.set(),release.wait(2),Project.load(old_root))[-1])
        self.assertTrue(entered.wait(1))
        self.w.ctrl.adopt(current)
        release.set()
        self.wait()
        self.assertEqual(self.w.state.project.root,current.root)
        self.assertIn("project đã đóng",self.w.status.text())

    def test_render_finishing_after_project_switch_is_not_adopted(self):
        old=self.w.state.project
        self.w.produce("all")
        current=Project.create(self.base/"active-project",draft("Bấc ngồi cạnh bến cá."))
        self.w.ctrl.adopt(current)
        self.wait()
        self.assertEqual(self.w.state.project.root,current.root)
        self.assertEqual(self.w.state.project.data["outputs"],{})
        self.assertTrue(self.w.canvas.scene().items()==[])
        self.assertEqual({row["status"] for row in Project.load(old.root).data["outputs"]["wide"].values()},
                         {"done"})

    def assert_godot_exit(self, record):
        import psutil
        audit = record["shutdown"]
        self.assertTrue(any(name.lower().startswith("godot") for name in audit["names"].values()),audit)
        self.assertEqual(audit["remaining"], [])
        self.assertFalse([pid for pid in record["process_tree"] if psutil.pid_exists(pid)])

    @unittest.skipUnless(os.name=="nt","Real Godot process tree requires Windows")
    def test_real_godot_render_cancellation_reaps_process_tree(self):
        import json
        from paths import PathManager
        self.use_godot_runtime(self.base/"runtime")
        self.board["scenes"]=[dict(self.board["scenes"][0],id=f"s{i:03}") for i in range(1,25)]
        project=Project.create(self.base/"hybrid",self.board,engine="hybrid",ai="offline",
                               profile="LITE",renderer="gl_compatibility")
        cancel=Event()
        events=[]
        def progress(event):
            events.append(event)
            if event["stage"]=="rendering_character":
                deadline=time.monotonic()+30
                while not any(project.root.glob("outputs/*/*/layers/*/001.png")):
                    self.assertLess(time.monotonic(),deadline)
                    time.sleep(.02)
                cancel.set()
        with self.assertRaises(RenderError) as raised:
            project.render(progress=progress,cancel=cancel,timeout=90)
        self.assertEqual(raised.exception.details["code"],"cancelled")
        path=PathManager().runtime_path("logs")/"gui-events.jsonl"
        records=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        workers=[row for row in records if row.get("event")=="engine_worker_stopped"
                 and row.get("project")==str(project.root)]
        self.assertTrue(workers)
        self.assertTrue(workers[-1]["process_tree_reaped"],workers[-1])
        self.assertGreater(workers[-1]["worker_pid"],0)
        self.assert_godot_exit(workers[-1])
        self.save_event_evidence(records,"p0-godot-cancel.jsonl",
                                 ("engine_worker_started","engine_worker_stopped"),project.root)
        reopened=Project.load(project.root)
        self.assertEqual(reopened.data["outputs"]["wide"]["s001"]["status"],"cancelled")
        self.assertEqual(reopened.render(selected=["s001"],timeout=90)["rendered"],["s001"])

    @unittest.skipUnless(os.name=="nt","Real Godot close lifecycle requires Windows")
    def test_close_window_during_real_godot_render_reaps_process_tree(self):
        import json
        from paths import PathManager
        self.use_godot_runtime(self.base/"close-runtime")
        board=deepcopy(self.board)
        board["scenes"]=[dict(board["scenes"][index%len(board["scenes"])] ,id=f"close{index:02}")
                         for index in range(24)]
        project=Project.create(self.base/"close-hybrid",board,engine="hybrid",ai="offline",
                               profile="LITE",renderer="gl_compatibility")
        self.w.ctrl.adopt(project)
        self.w.search.clear()
        self.w.produce("all")
        log=PathManager().runtime_path("logs")/"gui-events.jsonl"
        end=time.monotonic()+40
        started=[]
        while time.monotonic()<end:
            QTest.qWait(15)
            if log.is_file():
                try:
                    records=[json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
                    started=[row for row in records if row.get("event")=="engine_worker_started"]
                except (OSError,ValueError):
                    pass
            if started and any(project.root.glob("outputs/*/*/layers/*/001.png")):
                break
        self.assertTrue(any(project.root.glob("outputs/*/*/layers/*/001.png")))
        self.assertTrue(started,"Godot worker chưa khởi động trong thời hạn.")
        with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
            self.assertFalse(self.w.close())
            self.wait(40)
            QTest.qWait(150)
        self.assertFalse(self.w.isVisible())
        records=[json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        stopped=[row for row in records if row.get("event")=="engine_worker_stopped"
                 and row.get("project")==str(project.root)]
        self.assertTrue(stopped)
        self.assertTrue(stopped[-1]["process_tree_reaped"],stopped[-1])
        self.assert_godot_exit(stopped[-1])
        self.save_event_evidence(records,"p0-godot-window-close.jsonl",
            ("gui_shutdown_wait","job_cancel_requested","engine_worker_started","engine_worker_stopped",
             "job_failed","gui_shutdown_complete"),project.root)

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
        captured=[]
        class CaptureFallback(FallbackWarningDialog):
            def exec(self):
                captured.append((self.table.rowCount(),[self.table.item(row,8).text()
                    for row in range(self.table.rowCount())]))
                return 0
        with patch("studio_gui.window.FallbackWarningDialog",CaptureFallback):
            self.w.warnings()
            self.w.reference()
            self.w.side.setCurrentIndex(self.w.side.findData("portrait"))
            self.w.reference()
        self.assertEqual([count for count,_ in captured],[18,18,18])
        classifications=" ".join(text for _,rows in captured for text in rows)
        for category in ("Chấp nhận được","Cần chỉnh pose","Cần đổi asset","Có thể làm mất ý nghĩa cảnh"):
            self.assertIn(category,classifications)

    @unittest.skipUnless(os.name=="nt","Smoke Windows")
    def test_real_windows_lifecycle(self):
        w = self.w
        w.produce("selected")
        self.wait()
        self.assertEqual(len(w.state.rows),1)
        self.assertFalse(w.compare_button.isEnabled())
        w.review("rejected")
        self.wait()
        w.produce("regenerate")
        self.wait()
        self.assertTrue(w.compare_button.isEnabled())
        w.compare()
        self.assertTrue(w.before)
        self.assertIn("ẢNH TRƯỚC",w.badge.text())
        w.compare()
        self.assertFalse(w.before)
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
