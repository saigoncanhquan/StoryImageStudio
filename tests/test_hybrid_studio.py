import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from pack41 import profile_for
from story_engine.director import read
from story_engine.project import Project
from story_engine.scenes import compile_board, direct_rigs
from studio_gui.render_adapter import apply_draft, supports_visual
from studio_gui.services import save_as


class HybridTest(unittest.TestCase):
    def setUp(self):
        self.board = read(Path(__file__).resolve().parents[1]/"examples/stories/tower.json")
        for name,key in zip(("an","linh","tien_may"),("knight","rogue","mage")):
            self.board["characters"][name] = profile_for(key,key+".glb")
        self.edit = dict(actors=dict(an=dict(clip="Walking_A",seconds=.23,turn=32,distance=.1)),
                         orbit=dict(yaw=18,pitch=10),props=dict(key=dict(bone="left",rotation=20)))
        self.scene = self.board["scenes"][10]

    def test_isolation_and_reset(self):
        original = deepcopy(self.board)
        apply_draft(self.scene,"wide",self.edit)
        self.assertEqual(compile_board(original,True),compile_board(self.board,True))
        a,b = compile_board(original),compile_board(self.board)
        self.assertEqual([s["id"] for s,t in zip(a["shots"],b["shots"]) if s!=t],["s11"])
        shot = b["shots"][10]
        direct_rigs(shot,b["cast"])
        actor = shot["placement"]["an"]
        self.assertEqual((actor["animation"],actor["seek_seconds"],actor["yaw"]),("Walking_A",.23,32))
        apply_draft(self.scene,"wide",{})
        self.assertEqual(original,self.board)

    def test_unavailable_bone(self):
        del self.board["characters"]["an"]["adapter"]["bones"]["left"]
        apply_draft(self.scene,"wide",self.edit)
        with self.assertRaises(ValueError):
            compile_board(self.board)

    def test_capability(self):
        settings = dict(engine="hybrid")
        self.assertTrue(supports_visual(settings,self.board,"s11"))
        del self.board["characters"]["linh"]["model"]
        self.assertFalse(supports_visual(settings,self.board,"s11"))

    def test_legacy_lock_and_save_as(self):
        with TemporaryDirectory() as root:
            p = Project.create(Path(root)/"story",self.board,engine="hybrid")
            apply_draft(self.scene,"wide",self.edit)
            p.data["locked"]=["s11"]
            with self.assertRaises(ValueError):
                p.stage_update(self.board)
            p.data["locked"]=[]
            p.update(self.board)
            self.assertEqual(Project.load(p.root).data["storyboard"],self.board)
            manifest = Path(__file__).resolve().parents[1]/"runtime-data/library41"
            if manifest.is_dir():
                from shutil import copyfile
                for name in ("Knight","Mage","Rogue"):
                    copyfile(manifest/(name+".glb"),p.root/(name.lower()+".glb"))
                dest = Path(root)/"copy"
                save_as(p,dest)
                self.assertEqual(Project.load(dest).data["storyboard"],self.board)
