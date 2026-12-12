import tempfile
import unittest
from pathlib import Path

from PIL import Image

from story_engine.director import draft
from story_engine.project import write_json
from story_engine.registry import Registry
from story_engine.scenes import compile_board


class RegistryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root/"manifest.json"
        board = draft("Mi nhặt đèn ở bến cá.")
        self.board = board
        Image.new("RGBA",(32,24),"blue").save(self.root/"shell.png")
        def entry(key, category, profile):
            return dict(id=key, type=category, profile=profile, version="1.1",
                        source="local", license="CC0-1.0", capabilities=["sprite"],
                        metadata={"author":"Thử nghiệm"})
        self.pack = dict(version=1, assets=[
            entry("shell","prop",dict(name="Vỏ sò",kind="shell",image="shell.png")),
            entry("pier","environment",board["locations"]["ben_ca"]),
            entry("guest","character",dict(board["characters"]["mi"],species="otter"))])
        write_json(self.path,self.pack)

    def test_import_and_render(self):
        reg = Registry(self.path)
        self.board["characters"]["mi"]="guest"
        project = reg.create(self.root/"story",self.board,
                             {"props.lantern":"shell","locations.ben_ca":"pier"})
        Image.new("RGBA",(32,24),"green").save(self.root/"shell.png")
        item = project.data["storyboard"]["props"]["lantern"]
        self.assertNotEqual(item["asset"]["fingerprint"],Registry(self.path).entries["shell"][1]["asset"]["fingerprint"])
        with Image.open(project.root/item["image"]) as im:
            self.assertEqual(im.getpixel((0,0)),(0,0,255,255))
        self.assertEqual(project.render()["ready"],["s001"])

    def test_reject_changes_and_escape(self):
        with self.assertRaisesRegex(ValueError,"lặp"):
            Registry(self.path,self.path)
        with self.assertRaisesRegex(ValueError,"đúng loại"):
            Registry(self.path).create(self.root/"story",self.board,{"props.lantern":"guest"})
        asset = self.pack["assets"][0]
        asset["fingerprint"]="0"*64
        write_json(self.path,self.pack)
        with self.assertRaisesRegex(ValueError,"fingerprint"):
            Registry(self.path)
        asset["profile"]["image"]="../shell.png"
        write_json(self.path,self.pack)
        with self.assertRaisesRegex(ValueError,"tương đối"):
            Registry(self.path)

    def test_rule_warnings(self):
        board = draft("Ai đó bơi rồi chạy và ngồi với chiếc rương.")
        for token in ("nhân vật","địa điểm","xung đột","đạo cụ","bơi"):
            self.assertIn(token," ".join(board["warnings"]))
        self.board["props"]["lantern"]["kind"]="shell"
        with self.assertRaisesRegex(ValueError,"image"):
            compile_board(self.board)

    def test_manifest_draft_and_turn(self):
        actor = self.pack["assets"][-1]["profile"]
        actor.update(name="Rái",adapter={"poses":{"take":{"clip":"PickUp","turn":47}}})
        write_json(self.path,self.pack)
        reg = Registry(self.path)
        board = draft("Rái nhặt vỏ sò ở bến cá.",registry=reg)
        self.assertEqual(board["props"],{"shell":"shell"})
        self.assertEqual(board["locations"],{"pier":"pier"})
        resolved,_ = reg.resolve(board)
        self.assertEqual(compile_board(resolved)["shots"][0]["placement"]["guest"]["yaw"],47)
