import json
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from story_engine.art import compose
from story_engine.director import character_library,draft,parse_json,prompt,read
from story_engine.project import Project,local
from story_engine.schema import SCHEMA, check
from story_engine.scenes import compile_board,CAMERA

ROOT = Path(__file__).resolve().parents[1]
TEXT = "Mi và Bấc đi đến bến cá. Mi nhặt đèn. Mi trao đèn cho Bấc."


class DirectorTest(unittest.TestCase):
    def test_unicode_srt_and_prompt(self):
        source = "1\r\n00:00:01,145 --> 00:00:03,220\r\nMi đi đến bến cá.\r\nBấc chạy."
        board = draft(source,srt=True)
        shot = compile_board(board)["shots"][0]
        self.assertEqual(shot["start"],1.145)
        self.assertEqual(shot["duration"],2.075)
        self.assertEqual(shot["caption"],"Mi đi đến bến cá.\nBấc chạy.")
        self.assertTrue(prompt(source).endswith(source))
        with self.assertRaisesRegex(ValueError,"đảo"):
            draft(source.replace("03,220","01,000"),srt=True)

    def test_repair_preserves_caption(self):
        raw = '{"caption":"giữ ,} và ,] cùng \\"dấu nháy\\"",}'
        with self.assertRaises(ValueError):
            parse_json(raw)
        self.assertEqual(parse_json('\x60\x60\x60json\n'+raw+'\n\x60\x60\x60',True)["caption"],'giữ ,} và ,] cùng "dấu nháy"')
        with self.assertRaisesRegex(ValueError,"lặp"):
            parse_json('{"x":1,"x":2}',True)

    def test_schema_and_samples(self):
        self.assertEqual(read(ROOT/"story_engine/storyboard.schema.json"),SCHEMA)
        ids,shots = set(),set()
        for path in (ROOT/"examples/stories").glob("*.json"):
            board = read(path)
            self.assertFalse(ids.intersection(board["characters"]))
            ids.update(board["characters"])
            wide,portrait = (compile_board(board,p) for p in (False,True))
            self.assertEqual(len(wide["shots"]),30)
            shots.update(s["camera"] for s in wide["shots"])
            self.assertEqual([s["id"] for s in wide["shots"]],[s["id"] for s in portrait["shots"]])
        self.assertEqual(set(CAMERA),shots)

    def test_dialogue_transfer_and_lock(self):
        data = draft(TEXT)
        shots = compile_board(data)["shots"]
        self.assertEqual(shots[1]["placement"]["mi"]["held"],"lantern")
        self.assertEqual(shots[2]["placement"]["bac"]["held"],"lantern")
        self.assertEqual(shots[2]["placement"]["mi"]["held"],"")
        data["locks"] = ["mi.held"]
        with self.assertRaisesRegex(ValueError,"mi.held"):
            compile_board(data)
        data["locks"] = []
        data["scenes"].pop(1)
        with self.assertRaisesRegex(ValueError,"chưa cầm"):
            compile_board(data)

    def test_variants_time_unknown_and_reference(self):
        data = draft(TEXT)
        data["scenes"][0].update(time="night",state={"mi":{"variant":"festival"}})
        data["scenes"][1]["time"]="day"
        with self.assertRaisesRegex(ValueError,"đi lùi"):
            compile_board(data)
        data["scenes"][1].update(transition=True,view="side")
        data["locations"]["ben_ca"].update(views={"side":"side gate"},references={"side":"pier.png"})
        job = compile_board(data)
        self.assertEqual(job["shots"][-1]["placement"]["mi"]["variant"],"festival")
        self.assertEqual(job["environments"][job["shots"][-1]["setting"]]["image"],"pier.png")
        data["scenes"][1]["state"]={"mi":{"coat":"#000000"}}
        with self.assertRaisesRegex(ValueError,"coat"):
            check(data)
        with self.assertRaises(ValueError):
            check(draft("Một người đi tới."))

    def test_invalid_layout_and_obstacle(self):
        data = draft(TEXT)
        data["locations"]["ben_ca"]["obstacles"]=[[.1,.4,.9,.95]]
        job = compile_board(data)
        job["size_px"]=(640,360)
        _,audit = compose(job,job["shots"][0],{}, {})
        self.assertIn("vật cản"," ".join(audit["warnings"]))
        data["scenes"][0]["state"]={"mi":{"x":1.3}}
        with self.assertRaisesRegex(ValueError,"giới hạn"):
            compile_board(data)

    def test_growth_and_plate_identity(self):
        board = read(ROOT/"examples/stories/garden.json")
        job = compile_board(board)
        self.assertEqual(len(job["environments"]),3)
        s = job["shots"]
        self.assertEqual(s[0]["setting"],s[13]["setting"])
        self.assertNotEqual(s[0]["world"]["time"],s[13]["world"]["time"])
        self.assertIn("seed",s[19]["ground_props"])
        self.assertNotIn("seed",s[20]["ground_props"])
        self.assertIn("flower",s[20]["ground_props"])
        board["scenes"][21]["prop"]="seed"
        with self.assertRaisesRegex(ValueError,"chuyển trạng thái"):
            compile_board(board)

    def test_named_animals_and_library_conflict(self):
        board = draft("Thỏ Kem đi đến bến cá. Cáo Mận nhìn Kem.")
        self.assertEqual(set(board["characters"]),{"kem","man"})
        second = deepcopy(board["characters"])
        second["kem"]["scarf"]="#ABCDEF"
        with self.assertRaisesRegex(ValueError,"không khớp"):
            character_library(board["characters"],second)


class ProjectTest(unittest.TestCase):
    def test_incremental_full_hd_and_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)/"demo"
            board = draft(TEXT)
            project = Project.create(root,board)
            self.assertEqual(project.render(selected=["s002"])["rendered"],["s002"])
            p = Project.load(root)
            self.assertEqual(p.render()["rendered"],["s001","s003"])
            self.assertEqual(p.render()["rendered"],[])
            p.approve(["s002"])
            changed = deepcopy(board)
            changed["scenes"][0]["caption"] = "Mi và Bấc bước tới bến."
            p.update(changed)
            self.assertEqual(p.render()["rendered"],["s001"])
            self.assertEqual(p.render(selected=["s002"],regenerate=True)["rendered"],[])
            changed = deepcopy(changed)
            changed["characters"]["mi"]["coat"] = "#123456"
            with self.assertRaisesRegex(ValueError,"duyệt"):
                p.update(changed)
            p.approve(["s002"],False)
            self.assertEqual(p.render(selected=["s002"],regenerate=True)["rendered"],["s002"])
            p.data["outputs"]["wide"]["s002"]["status"]="pending"
            p.save()
            p = Project.load(root)
            self.assertEqual(p.render()["rendered"],[])
            self.assertTrue(p.data["outputs"]["wide"]["s002"]["recovered"])
            path = local(root,p.data["outputs"]["wide"]["s002"]["file"])
            with Image.open(path) as image:
                self.assertEqual(image.size,(1920,1080))
            self.assertNotIn(str(root).replace("\\","/"),json.dumps(p.data))
            path.write_bytes(b"bad")
            self.assertEqual(p.render()["rendered"],["s002"])

    def test_reference_is_hashed_and_local(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)/"ref"
            board = draft(TEXT)
            board["scenes"] = board["scenes"][:1]
            board["locations"]["ben_ca"]["image"] = "pier.png"
            p = Project.create(root,board)
            for color in ("red","blue"):
                Image.new("RGB",(90,160),color).save(root/"pier.png")
                result = p.render(True)
                self.assertEqual(result["rendered"],["s001"])
                self.assertEqual(result["report"]["size"],[1080,1920])
            with self.assertRaises(ValueError):
                local(root,"../secret.png")
            with self.assertRaises(ValueError):
                local(root,"D:/private.png")

    def test_over_shoulder_occludes_held_prop(self):
        board = draft("Mi nhặt đèn ở bến cá. Mi quay lại nhìn Bấc.")
        board["scenes"][1].update(actors=["mi","bac"],action="face",camera="over_shoulder")
        job = compile_board(board)
        job["size_px"] = (640,360)
        image,audit = compose(job,job["shots"][1],{},{})
        x,y = audit["feet"]["mi"]
        box = audit["boxes"]["mi"]
        aw,ah = box[2]-box[0],box[3]-box[1]
        center_rgb = image.getpixel((x,round(y-ah*.40)))
        coat_rgb = (255,237,212)
        self.assertLess(sum(abs(a-b) for a,b in zip(center_rgb,coat_rgb)),90)
        self.assertEqual(audit["warnings"],[])

    def test_draft_preserves_cast_and_reports_limit(self):
        board = draft("Mi, Bấc, Nâu và Bông đi đến bến cá.")
        self.assertEqual(set(board["characters"]),{"mi","bac","nau","bong"})
        self.assertEqual(board["scenes"][0]["actors"],["mi","bac","nau","bong"])
        with self.assertRaisesRegex(ValueError,"Tối đa 3"):
            compile_board(board)

    def test_interrupted_batch_recovery_and_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)/"interrupted"
            board = draft(TEXT)
            p = Project.create(root,board)
            p.render()
            attempt = root/"outputs/interrupted/sprite-partial"
            attempt.mkdir(parents=True)
            first_png = Path(local(root,p.data["outputs"]["wide"]["s001"]["file"]))
            (attempt/"001.png").write_bytes(first_png.read_bytes())
            (attempt/"002.png").write_bytes(b"corrupt")
            shot1 = compile_board(board)["shots"][0]
            key1 = p.data["outputs"]["wide"]["s001"]["key"]
            p.data["outputs"]["wide"] = {
                "s001": dict(status="pending",key=key1,frame=1,content=p.data["outputs"]["wide"]["s001"]["content"],
                             settings=p.data["outputs"]["wide"]["s001"]["settings"],
                             attempt="outputs/interrupted"),
                "s002": dict(status="failed",key="stale-or-interrupted",frame=2,content="x",
                             settings=p.data["outputs"]["wide"]["s002"]["settings"],
                             attempt="outputs/interrupted"),
            }
            p.save()
            p = Project.load(root)
            resumed = p.render()
            self.assertEqual(resumed["rendered"],["s002","s003"])
            self.assertTrue(p.data["outputs"]["wide"]["s001"]["recovered"])
            self.assertEqual(resumed["ready"],["s001","s002","s003"])
