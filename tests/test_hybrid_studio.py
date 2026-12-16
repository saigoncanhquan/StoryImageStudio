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
    def test_glb_batch_order_does_not_change_lighting(self):
        """Cùng cảnh s11 phải có cùng RGB cả khi đứng sau s07."""
        from PIL import Image
        from dependencies import godot_binary
        from story_engine.registry import Registry

        manifest = Path(__file__).resolve().parents[1]/"runtime-data/library41/manifest.json"
        if not manifest.is_file():
            self.skipTest("Cần library41 để kiểm tra ánh sáng trên GLB thật.")
        try:
            godot_binary()
        except ValueError as error:
            self.skipTest(str(error))
        board = read(manifest.parents[2]/"examples/stories/tower.json")
        bindings = {"characters.an":"knight", "characters.linh":"rogue",
                    "characters.tien_may":"mage", "props.key":"key1"}
        with TemporaryDirectory() as root:
            project = Registry(manifest).create(Path(root)/"story", board, bindings,
                                                engine="hybrid", ai="offline",
                                                renderer="gl_compatibility", profile="LITE")
            def pixels(selected):
                result = project.render(selected=selected, regenerate=True)
                self.assertEqual(result["rendered"], selected)
                row = project.data["outputs"]["wide"]["s11"]
                with Image.open(project.root/row["file"]) as image:
                    return image.convert("RGB").tobytes()

            self.assertTrue(pixels(["s11"]) == pixels(["s07", "s11"]))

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
