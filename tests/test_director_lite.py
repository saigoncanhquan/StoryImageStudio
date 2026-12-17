"""Nghiệm thu Story Director Lite, không cần backend AI."""
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from story_engine.director import draft, segment, prompt, read
from story_engine.planning import inspect_board, proposals, apply_cameras, bible
from story_engine.project import Project
from story_engine.registry import Registry
from story_engine.scenes import compile_board
from studio_gui.dialogs import StoryEditor
from studio_gui.services import parse_story

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT/"tests/fixtures/tieng_chuong.txt").read_bytes().decode("utf8")


def problems(board,**options):
    return inspect_board(board,**options)["issues"]


class PlanningTest(unittest.TestCase):
    def test_tower_lantern_and_old_fingerprint_inputs(self):
        for name in ("tower","lantern"):
            old = read(ROOT/f"examples/stories/{name}.json")
            before = deepcopy(old)
            report = inspect_board(old)
            self.assertEqual(old,before)
            self.assertEqual(len(report["frames"]),60)
            self.assertFalse([i for i in report["issues"] if i["level"]=="error"])
            for portrait in (False,True):
                noted = dict(old,director=dict(target=50,orientation="portrait"))
                self.assertEqual(compile_board(old,portrait),compile_board(noted,portrait))

    def test_vietnamese_and_segmentation(self):
        b = draft(SOURCE,target=50)
        self.assertEqual(len(b["scenes"]),32)
        self.assertEqual([s["caption"] for s in b["scenes"]],SOURCE.splitlines())
        self.assertEqual(b["scenes"],draft(SOURCE,target=20)["scenes"])
        text = "Mi đi ra bến cá; Bấc ngồi ở bến cá."
        self.assertEqual(len(segment(text,target=1)),1)
        self.assertEqual(len(segment(text,target=2)),2)
        self.assertEqual(len(segment("Mi đi; trời xanh.",target=30)),1)

    def test_cues(self):
        text = "1\r\n00:00:01,100 --> 00:00:03,200\r\nMi đi;\r\nBấc ngồi ở bến cá."
        board = parse_story(text,"SRT","Đêm",target=40)
        self.assertEqual(board["source"],text)
        self.assertEqual(len(board["scenes"]),1)
        s, = board["scenes"]
        self.assertEqual((s["start"],s["duration"],s["id"]),(1.1,2.1,"s001"))
        self.assertIn(";\n",s["caption"])

    def test_names_and_missing_asset(self):
        b = draft("Bé Thỏ đi ở bến cá. Bấc ngồi ở bến cá.",bible={"mi":{"aliases":["Bé Thỏ"]}})
        self.assertEqual(b["scenes"][0]["actors"],["mi"])
        b["director"]["bible"]["mi"]["aliases"] = ["BẤC"]
        self.assertIn("identity",{i["code"] for i in problems(b)})
        b["characters"]["mi"] = "missing"
        self.assertTrue(any(i["level"]=="error" and "missing" in i["cause"]
                            for i in problems(b,registry=Registry())))

    def test_incomplete_and_uncertain_ownership(self):
        self.assertIn("NEEDS_REVIEW",{i["level"] for i in problems(draft("Có một hôm."))})
        b = draft("Mi nhặt chuông ở bến cá. Mi chưa trao chuông cho Bấc ở bến cá.")
        self.assertNotEqual(b["scenes"][1]["action"],"give")
        self.assertEqual(inspect_board(b)["frames"][1]["props"]["bell"]["owner"],"mi")
        self.assertTrue(any(i["level"]=="NEEDS_REVIEW" for i in problems(b)))

    def test_ownership_and_timeline(self):
        b = draft(SOURCE)
        report = inspect_board(b)
        self.assertFalse([i for i in report["issues"] if i["level"]=="error"])
        for k in (0,32):
            props = [frame["props"]["bell"] for frame in report["frames"][k:k+32]]
            self.assertEqual(props[3]["owner"],"mi")
            self.assertEqual(props[13]["event"],"Transferred")
            self.assertEqual(props[13]["owner"],"bac")
            self.assertEqual(props[26]["status"],"Placed")
        b["scenes"][13]["actors"].reverse()
        self.assertTrue(any(i["scene"]=="s014" and i["level"]=="error" for i in problems(b)))

    def test_no_assumed_transfer_or_placement(self):
        for caption in ("Mi và Bấc trao chuông cho nhau ở bến cá.",
                        "Mi trao chuông cho Bấc ở bến cá?",
                        "Mi không nhặt chuông ở bến cá."):
            board = draft(caption)
            self.assertNotIn("prop",board["scenes"][0])
            self.assertTrue(any(i["level"]=="NEEDS_REVIEW" for i in problems(board)))

    def test_unsupported_action_on_rig(self):
        b = draft("Mi chạy ở bến cá.")
        b["characters"]["mi"].update(model="local.glb",rig="quaternius-v1")
        self.assertTrue(any(i["code"]=="capability" for i in problems(b)))

    def test_identity_scale_day_and_repetition(self):
        b = draft("Mi đi ở bến cá. "*4)
        b["scenes"][1]["state"] = {"mi":dict(variant="festival",scale=1.12)}
        b["scenes"][2]["time"] = "night"
        codes = {i["code"] for i in problems(b)}
        self.assertTrue({"appearance","time","camera"}<=codes)
        b["scenes"][3]["time"] = "day"
        self.assertTrue(any(i["level"]=="error" for i in problems(b)))
        b["scenes"][3]["transition"] = True
        self.assertFalse(any(i["level"]=="error" for i in problems(b)))

    def test_invalid_scene(self):
        for field in ("action","location"):
            b = draft(SOURCE)
            b["scenes"][4][field] = "invalid"
            self.assertTrue(any(i["level"]=="error" and i["scene"]=="s005" for i in problems(b)),field)

    def test_guards_and_portrait(self):
        b = draft(SOURCE)
        row = next(proposals(b))
        sid = row["scene"]
        self.assertNotIn(sid,{v["scene"] for v in proposals(b,[sid])})
        with self.assertRaises(ValueError):
            apply_cameras(b,[row],[sid])
        scene = next(s for s in b["scenes"] if s["id"]==sid)
        scene["visual"] = dict(version=1,portrait={"actors":{"mi":{"dx":.55}}})
        self.assertTrue(any(i["scene"]==sid and i["code"]=="safe" and i["side"]=="portrait"
                            for i in problems(b)))
        with self.assertRaises(ValueError):
            apply_cameras(b,[row])
        scene.pop("visual")
        scene["state"] = {"mi":{"x":.52}}
        self.assertNotIn(sid,{i["scene"] for i in proposals(b)})

    def test_prompt_and_json(self):
        b = draft(SOURCE,target=30)
        content = prompt(SOURCE,board=b,target=30,orientation="portrait")
        for word in (SOURCE,"portrait","bo_song","aliases","animations","expressions","poses","$schema"):
            self.assertIn(word,content)
        self.assertEqual(parse_story(json.dumps(b),"JSON",""),b)
        with self.assertRaises(ValueError):
            parse_story('{"scenes": [',"JSON","")
        self.assertEqual(bible(b)["mi"]["species"],"rabbit")

    def test_no_child_process(self):
        with patch("subprocess.Popen",side_effect=AssertionError("Không được chạy worker")):
            self.assertEqual(len(inspect_board(draft(SOURCE),registry=Registry())["frames"]),64)


class EditorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.d = StoryEditor(None)
        self.addCleanup(self.d.deleteLater)

    def test_paste_json_and_old_board(self):
        d = self.d
        d.kind.setCurrentText("JSON")
        board = read(ROOT/"examples/stories/tower.json")
        self.app.clipboard().setText(json.dumps(board,ensure_ascii=False))
        d.paste()
        d.build()
        self.assertTrue(d.validate(),d.notes.toPlainText())
        self.assertEqual(d.validated,board)
        d.text.setPlainText("{broken")
        d.build()
        self.assertIsNone(d.board)

    def test_alias_review_undo(self):
        d = self.d
        d.text.setPlainText("Tí đi ra bến cá. Mi đi ra bến cá.")
        d.build()
        d.roles.item(0,2).setText("Tí")
        d.match_button.click()
        self.assertTrue(d.validate(),d.notes.toPlainText())
        self.assertEqual(d.validated["scenes"][0]["actors"],["mi"])
        d.history.undo()
        self.assertFalse(d.validate())
        d.history.redo()
        self.assertTrue(d.validate())

    def test_batch_review_and_reopen(self):
        d = self.d
        d.text.setPlainText(SOURCE)
        d.build()
        original = deepcopy(d.validated)
        d.validate(only_changes=True)
        d.findings.selectAll()
        self.assertGreater(len(d.selected_items()),1)
        d.apply_selected()
        self.assertEqual(d.history.count(),1,d.notes.toPlainText())
        updated = d.validated
        self.assertNotEqual(updated,original)
        d.history.undo()
        self.assertEqual(d.validated,original)
        d.history.redo()
        self.assertEqual(d.validated,updated)
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            p = Project.create(Path(root)/"proof",updated)
            loaded = Project.load(p.root)
            loaded.data["locked"] = ["s003"]
            edit = StoryEditor(None,project=loaded)
            self.addCleanup(edit.deleteLater)
            self.assertEqual(edit.validated,updated)
            self.assertNotIn("s003",{i["scene"] for i in edit.report["issues"] if "camera" in i})
