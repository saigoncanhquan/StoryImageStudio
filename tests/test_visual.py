import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from unittest.mock import patch
from pathlib import Path
from time import monotonic, sleep

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from story_engine.director import draft
from story_engine.scenes import compile_board
from story_engine.project import Project
from studio_gui.coordinates import normalized_delta
from studio_gui.render_adapter import apply_draft, read_layout, write_layout, render_draft, supports_visual
from studio_gui.visual_editor import VisualEditor


class VisualTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.board = draft("Mi nhặt đèn ở bến cá. Mi đưa đèn cho Bấc.")
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.scene = self.board["scenes"][1]
        self.scene.update(actors=["mi","bac"],camera="two_shot",action="look")
        self.move = {"actors":{"mi":{"dx":.1,"scale":1.2,"mirror":True}}}

    def test_legacy_and_orientation(self):
        original = deepcopy(self.board)
        old = compile_board(original,True)
        self.assertEqual(read_layout(self.scene,"wide"),{})
        write_layout(self.scene,"wide",self.move)
        self.assertEqual(compile_board(self.board,True),old)
        self.assertEqual(compile_board(self.board)["shots"][1]["visual"],self.move)
        write_layout(self.scene,"wide",{})
        self.assertEqual(self.board,original)

    def test_lock_and_invalid(self):
        project = Project.create(self.root/"locked",self.board)
        project.data["locked"] = ["s002"]
        write_layout(self.scene,"portrait",self.move)
        with self.assertRaises(ValueError):
            project.stage_update(self.board)
        for field,value in [("version",2),("wide",{"actors":{"mi":{"scale":-1}}})]:
            self.scene["visual"][field] = value
            with self.assertRaises(ValueError):
                compile_board(self.board)
            self.scene["visual"].pop(field,None)
            self.scene["visual"]["version"] = 1

    def test_render_adapter(self):
        args = self.root,self.board,"wide","s002"
        original,objects,_ = render_draft(*args,{})
        prop = ("props","lantern")
        updated,moved,_ = render_draft(*args,{"props":{"lantern":{"dx":.05}}})
        self.assertNotEqual(original,updated)
        self.assertAlmostEqual(moved[prop][0]-objects[prop][0],48,delta=1)
        changed,_,_ = render_draft(*args,self.move)
        self.assertNotEqual(original,changed)

    def wait(self,editor):
        end = monotonic()+8
        while not editor.view.available and monotonic()<end:
            self.app.processEvents()
            sleep(.01)
        self.assertTrue(editor.view.available,editor.status.text())

    def test_order_and_fresh_preview(self):
        args = self.root,self.board,"wide","s002"
        _,objects,_ = render_draft(*args,{"actors":{"mi":{"order":1}}})
        self.assertEqual([k for group,k in objects if group=="actors"],["bac","mi"])
        editor = VisualEditor(None,self.enterContext(ThreadPoolExecutor(1)),*args)
        self.addCleanup(editor.close)
        editor.request(self.move,("actors","mi"))
        self.wait(editor)
        self.assertTrue(editor.view.values["mirror"])
        self.assertEqual(editor.png,render_draft(*args,self.move)[0])
        editor.listing.setCurrentRow(editor.keys.index(("props","lantern")))
        self.assertEqual(editor.key,("props","lantern"))
        self.assertTrue(editor.flip.isHidden())

    def test_capabilities(self):
        for engine,profile,enabled in [("godot","LITE",False),("hybrid","LITE",False),
                ("auto","FAST",False),("auto","LITE",True),("sprite","QUALITY",True)]:
            self.assertEqual(supports_visual(dict(engine=engine,profile=profile)),enabled)

    def test_camera_history_and_save(self):
        project = Project.create(self.root/"copy",self.board,engine="sprite")
        editor = VisualEditor(None,self.enterContext(ThreadPoolExecutor(1)),project.root,
                              self.board,"wide","s002")
        self.addCleanup(editor.close)
        self.wait(editor)
        first = editor.png
        self.assertEqual(editor.camera.findData("group"),-1)
        editor.camera.setCurrentIndex(editor.camera.findData("close_up"))
        self.wait(editor)
        self.assertNotEqual(first,editor.png)
        self.assertTrue(editor.dirty)
        editor.stack.undo()
        self.wait(editor)
        self.assertFalse(editor.dirty)
        self.assertFalse(editor.save.isEnabled())
        editor.stack.redo()
        self.wait(editor)
        board = deepcopy(self.board)
        apply_draft(board["scenes"][1],"wide",editor.layout_data)
        self.assertNotIn("visual",board["scenes"][1])
        project.update(board)
        self.assertEqual(Project.load(project.root).data["storyboard"],board)
        self.assertEqual(self.scene["camera"],"two_shot")

    def test_live_transparent_layers_and_single_command(self):
        worker = self.enterContext(ThreadPoolExecutor(1))
        editor = VisualEditor(None,worker,self.root,self.board,"wide","s002")
        self.addCleanup(editor.close)
        editor.show()
        self.wait(editor)
        v = editor.view
        actor = ("actors","mi")
        item = next(item for key,_,item,_ in v.live.items if key==actor
                    and item.pixmap().size().width()==v.objects[key][2])
        self.assertTrue(item.pixmap().hasAlphaChannel())
        self.assertEqual(item.pixmap().toImage().pixelColor(0,0).alpha(),0)
        point = v.mapFromScene(QRectF(*v.objects[actor]).center())
        start = item.pos()
        left = Qt.MouseButton.LeftButton
        QTest.mousePress(v.viewport(),left,pos=point)
        with patch.object(worker,"submit",side_effect=AssertionError("worker")), \
                patch("subprocess.Popen",side_effect=AssertionError("process")):
            for i in range(1,11):
                QTest.mouseMove(v.viewport(),point+QPoint(i*4,0))
            self.assertTrue(v.live.root.isVisible())
            self.assertFalse(v.picture.isVisible())
            self.assertGreater(item.pos().x(),start.x())
            self.assertAlmostEqual(item.sceneBoundingRect().left(),v.ghost.left())
            self.assertEqual(editor.stack.count(),0)
        QTest.mouseRelease(v.viewport(),left,pos=point+QPoint(40,0))
        self.wait(editor)
        self.assertEqual(editor.stack.count(),1)
        self.assertTrue(editor.dirty)
        editor.stack.undo()
        self.wait(editor)
        self.assertFalse(editor.dirty)

    def test_flip_prop_order_reset_history(self):
        editor = VisualEditor(None,self.enterContext(ThreadPoolExecutor(1)),self.root,
                              self.board,"wide","s002")
        self.addCleanup(editor.close)
        self.wait(editor)
        for key,action in [(("actors","mi"),editor.flip.click),
                (("actors","mi"),lambda:editor.reorder(1)),
                (("props","lantern"),lambda:editor.change(dict(dx=.05))),
                (("props","lantern"),lambda:editor.change(None))]:
            editor.select(key)
            old = editor.layout_data
            action()
            self.wait(editor)
            new = editor.layout_data
            self.assertNotEqual(old,new)
            editor.stack.undo()
            self.wait(editor)
            self.assertEqual(editor.layout_data,old)
            editor.stack.redo()
            self.wait(editor)
            self.assertEqual(editor.layout_data,new)

    def test_drag_resize_undo(self):
        worker = self.enterContext(ThreadPoolExecutor(1))
        for side in ("wide","portrait"):
            editor = VisualEditor(None,worker,self.root,self.board,side,"s002")
            self.addCleanup(editor.close)
            editor.show()
            self.wait(editor)
            view = editor.view
            view.zoom(1.5)
            view.horizontalScrollBar().setValue(30)
            start = view.mapFromScene(QRectF(*view.objects["actors","mi"]).center())
            end = start + QPoint(27,-11)
            dx,dy = normalized_delta(view,start,end)
            left = Qt.MouseButton.LeftButton
            def drag(a,b):
                QTest.mousePress(view.viewport(),left,pos=a)
                QTest.mouseMove(view.viewport(),b)
                QTest.mouseRelease(view.viewport(),left,pos=b)
                self.wait(editor)
            drag(start,end)
            self.assertAlmostEqual(view.values["dx"],dx,places=5)
            self.assertAlmostEqual(view.values["dy"],dy,places=5)
            handle = view.mapFromScene(view.handle().center())
            drag(handle,handle+QPoint(8,-18))
            self.assertGreater(view.values["scale"],1)
            editor.stack.undo()
            self.wait(editor)
            self.assertEqual(view.values["scale"],1)
            editor.stack.redo()
            self.wait(editor)
            self.assertGreater(view.values["scale"],1)
            editor.flip.click()
            self.wait(editor)
            self.assertTrue(view.values["mirror"])
            editor.change(None)
            self.wait(editor)
            self.assertEqual(editor.layout_data,{})
            editor.reject()
            self.assertNotIn("visual",self.scene)
