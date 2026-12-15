"""Diễn xuất phải cục bộ theo cảnh, hướng và phiên chỉnh."""
import os
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication

from story_engine.director import read
from story_engine.project import Project
from story_engine.scenes import compile_board
from studio_gui.character_preview import character_frame, thumbnail
from studio_gui.character_studio import CharacterStudio
from studio_gui.render_adapter import apply_draft
from studio_gui.visual_editor import VisualEditor


class ActingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.board = read(Path(__file__).resolve().parents[1]/"examples/stories/tower.json")
        self.scene = self.board["scenes"][10]
        self.layout = {"actors":{"an":{"pose":"carry","expression":"happy","gaze":"left"}},
                       "props":{"key":{"slot":"hand"}},"grass":.3}

    def preview(self,layout,role="an"):
        return character_frame(self.root,self.board,"wide","s11",(role,layout))

    def test_acting_does_not_propagate(self):
        original = deepcopy(self.board)
        apply_draft(self.scene,"wide",self.layout)
        self.assertEqual(compile_board(original,True),compile_board(self.board,True))
        before = compile_board(original)["shots"]
        after = compile_board(self.board)["shots"]
        self.assertEqual([s["id"] for s,t in zip(before,after) if s!=t],["s11"])
        actor = after[10]["placement"]["an"]
        self.assertEqual((actor["pose"],actor["expression"],actor["yaw"]),("carry","happy",-29))
        self.scene.pop("visual")
        self.assertEqual(self.board,original)

    def test_saved_and_locked(self):
        p = Project.create(self.root/"project",self.board)
        apply_draft(self.scene,"wide",self.layout)
        p.data["locked"] = ["s11"]
        with self.assertRaises(ValueError):
            p.stage_update(self.board)
        p.data["locked"] = []
        p.update(self.board)
        self.assertEqual(Project.load(p.root).data["storyboard"],self.board)

    def test_unique_cache_and_identity(self):
        thumbnail.cache_clear()
        first = self.preview({})
        warm = self.preview({})
        self.assertEqual(warm["metrics"]["misses"],0)
        self.assertEqual(first["choices"],warm["choices"])
        self.assertNotEqual(first["choices"]["pose","carry"],first["choices"]["pose","look"])
        self.assertNotEqual(first["choices"]["expression","happy"],first["choices"]["expression","afraid"])
        self.board["characters"]["an"]["coat"] = "#aa22bb"
        recolored = self.preview({})
        self.assertNotEqual(first["choices"]["pose","carry"],recolored["choices"]["pose","carry"])
        self.board["style"] = "paper-cut"
        self.assertGreater(self.preview({})["metrics"]["misses"],0)

    def test_acting_and_grass_change_pixels(self):
        frame = self.preview(self.layout)
        for field,value in [("expression","afraid"),("pose","point"),("gaze","right")]:
            data = deepcopy(self.layout)
            data["actors"]["an"][field] = value
            edited = self.preview(data)
            self.assertNotEqual(edited["scene"],frame["scene"])
            self.assertNotEqual(edited["solo"],frame["solo"])
        self.assertNotEqual(self.preview(self.layout|{"grass":0})["scene"],frame["scene"])

    def test_binding_and_pin(self):
        for slot in ["hand","head","belt"]:
            frame = self.preview({"props":{"key":{"slot":slot}}})
            x,y,w,h = frame["objects"]["props","key"]
            u,v = frame["sockets"][slot]
            self.assertAlmostEqual(x+w/2,u,delta=1)
            self.assertAlmostEqual(y+h/2,v,delta=1)
        pinned = {"props":{"key":{"pin":{"x":.43,"y":.76,"size":.09}}}}
        moved = {"actors":{"an":{"dx":.1,"scale":.8}}}
        def box(data):
            return self.preview(data)["objects"]["props","key"]
        self.assertEqual(box(pinned),box(pinned|moved))
        self.assertNotEqual(box({}),box(moved))

    def test_invalid_binding_rejected(self):
        for value in ({"slot":"jaw"},{"slot":"hand","pin":{"x":.1,"y":.8,"size":.1}}):
            with self.assertRaises(ValueError):
                self.preview({"props":{"key":value}})

    def wait(self,test):
        deadline = monotonic()+8
        while not test() and monotonic()<deadline:
            self.app.processEvents()
            sleep(.005)
        self.assertTrue(test())

    def test_nested_undo_and_cancel(self):
        worker = self.enterContext(ThreadPoolExecutor(1))
        v = VisualEditor(None,worker,self.root,self.board,"wide","s11")
        self.addCleanup(v.close)
        self.wait(lambda:v.view.available)
        def choose(dialog):
            self.wait(lambda:dialog.frame)
            dialog.cards["pose","carry"].click()
            self.wait(lambda:dialog.frame)
            dialog.bind("belt")
            self.wait(lambda:dialog.frame)
            dialog.stack.undo()
            self.wait(lambda:dialog.frame)
            self.assertNotIn("props",dialog.data)
            dialog.stack.redo()
            self.wait(lambda:dialog.frame)
            self.assertEqual(dialog.data["props"]["key"]["slot"],"belt")
            return dialog.DialogCode.Accepted
        with patch.object(CharacterStudio,"exec",choose):
            v.open_studio()
        self.wait(lambda:v.view.available)
        self.assertTrue(v.dirty)
        self.assertEqual(v.stack.count(),1)
        with patch.object(CharacterStudio,"exec",return_value=0):
            v.open_studio()
        self.assertEqual(v.stack.count(),1)
        v.stack.undo()
        self.wait(lambda:v.view.available)
        self.assertFalse(v.dirty)
        self.assertNotIn("visual",self.scene)
