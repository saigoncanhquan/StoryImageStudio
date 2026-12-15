from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import json
import unittest
from unittest.mock import patch

from story_engine.jobs import RenderService, RenderError, writer_lock
from story_engine.registry import Registry
from studio_gui.services import (open_project, parse_story, save_as, art_status,
                                 export_images, quick_preview, read)
from story_engine.project import write_json


class FilenameTest(unittest.TestCase):
    def test_reserved_windows_exports(self):
        import warnings
        from studio_gui.services import reserved_filename
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            for name in ("CON.png", "lpt1.png", "Aux.png"):
                self.assertTrue(reserved_filename(name))
            self.assertFalse(reserved_filename("s001.png"))
from story_engine.eventlog import log_event
from studio_gui.services import inspect_background, store_background
from PIL import Image


class ServiceTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.board = parse_story("Mi đi đến bến cá. Mi chạy.","TXT","Truyện")
        self.p = Registry().create(self.root/"project",self.board)

    def test_staging_and_formats(self):
        srt = parse_story("1\n00:00:01,000 --> 00:00:03,000\nMi đi đến bến cá.","SRT","SRT")
        self.assertEqual(srt["scenes"][0]["start"],1)
        import json
        wrapped = "```json\n"+json.dumps(self.board)+"\n```"
        with self.assertRaises(ValueError):
            parse_story(wrapped,"JSON","")
        self.assertEqual(parse_story(wrapped,"JSON","",True),self.board)
        self.board["characters"]["mi"]["model"] = "missing.glb"
        with self.assertRaises(ValueError):
            Registry().create(self.root/"bad",self.board)
        self.assertFalse((self.root/"bad").exists())

    def test_import_storyboard_and_legacy_shots_without_losing_source(self):
        for path, expected in ((Path("examples/stories/garden.json"),30),
                               (Path("examples/production.json"),50)):
            source=path.read_text(encoding="utf-8-sig")
            source_data=json.loads(source)
            board=parse_story(source,"JSON",path.stem)
            self.assertEqual(len(board["scenes"]),expected)
            self.assertEqual(board["source"],source if "shots" in source_data else source_data["source"])
            self.assertTrue(board["title"])
        legacy=parse_story(Path("examples/production.json").read_text(encoding="utf-8-sig"),
                           "JSON","production")
        self.assertEqual(legacy["scenes"][0]["caption"],"Mai nhặt mảnh hải đồ mắc dưới cầu")
        self.assertTrue(any("legacy" in warning for warning in legacy.get("warnings",[])))

    def test_unknown_json_schema_reports_supported_shapes(self):
        with self.assertRaisesRegex(ValueError,"storyboard v1.*legacy shots"):
            parse_story('{"episodes": []}',"JSON","")

    def test_atomic_json_write_cleans_temp_after_replace_error(self):
        target=self.root/"atomic.json"
        target.write_text('{"old": true}\n',encoding="utf-8")
        with patch.object(Path,"replace",side_effect=OSError("denied")):
            with self.assertRaises(OSError):
                write_json(target,{"new":True})
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")),{"old":True})
        self.assertEqual(list(self.root.glob("*.tmp")),[])

    def test_event_log_is_utf8_jsonl_and_best_effort(self):
        self.assertTrue(log_event("validation_failure",root=self.root,message="Lỗi tiếng Việt: thiếu ảnh",code="asset_missing"))
        record=json.loads((self.root/"gui-events.jsonl").read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(record["event"],"validation_failure")
        self.assertEqual(record["message"],"Lỗi tiếng Việt: thiếu ảnh")
        self.assertGreater(record["pid"],0)

    def test_background_import_validates_hash_and_copies_project_relative(self):
        source=self.root/"wall.png"
        Image.new("RGB",(320,180),(32,64,96)).save(source)
        info=inspect_background(source)
        self.assertEqual((info["width"],info["height"]),(320,180))
        with writer_lock(self.p.root), self.assertRaises(RenderError):
            store_background(source,self.p.root)
        relative,created,copied=store_background(source,self.p.root)
        self.assertTrue(created)
        self.assertEqual(relative.replace("\\","/").split("/")[:2],["assets","backgrounds"])
        target=self.p.root/relative
        self.assertEqual(inspect_background(target)["sha256"],info["sha256"])
        self.assertFalse(store_background(source,self.p.root)[1])
        board=json.loads(json.dumps(self.board))
        board["locations"][board["scenes"][0]["location"]]["image"]=relative
        self.p.stage_update(board)
        self.p.save()
        copy=save_as(self.p,self.root/"background-copy")
        self.assertEqual(inspect_background(copy.root/relative)["sha256"],info["sha256"])
        broken=self.root/"bad.webp"
        broken.write_bytes(b"not an image")
        with self.assertRaises((OSError,ValueError)):
            inspect_background(broken)
        self.assertFalse(list((self.p.root/"assets"/"backgrounds").glob("*.tmp")))

    def test_staged_edit_and_conflict(self):
        p = self.p
        self.board["scenes"][0]["state"] = {"mi":{"scale":.9}}
        p.stage_update(self.board)
        self.assertNotEqual(open_project(p.root).data,p.data)
        with writer_lock(p.root), self.assertRaises(RenderError):
            p.save()
        p.save()
        copy = save_as(p,self.root/"copy")
        self.assertEqual(copy.data["storyboard"],self.board)
        open_project(p.root).save()
        with self.assertRaises(RenderError):
            p.save()

    def test_review_and_export(self):
        p = self.p
        self.assertTrue(quick_preview(p,"wide","s001").startswith(b"\x89PNG"))
        p.render()
        ids = ["s001"]
        p.review_images(ids,"wide","rejected")
        with self.assertRaises(ValueError):
            p.approve(ids)
        p.render(selected=ids,regenerate=True)
        self.assertIn("before",p.data["outputs"]["wide"]["s001"])
        self.assertEqual(art_status(p,"wide","s001"),"pending")
        p.review_images(ids,"wide","approved")
        p.approve(ids)
        copy = save_as(p,self.root/"copy")
        for _ in range(2):
            dest = export_images(copy,"wide","approved",[],self.root,True)
            self.assertEqual([r["scene"] for r in read(dest/"manifest.json")["images"]],ids)
        with self.assertRaises(ValueError):
            export_images(copy,"wide","all",[],self.root,False)
        self.board["scenes"][0]["caption"] = "Thay đổi"
        with self.assertRaises(ValueError):
            p.stage_update(self.board)

    def test_close_signals_running_and_queued(self):
        entered = Event()
        class Slow:
            def render(self,progress,cancel):
                entered.set()
                return cancel.wait(3)
        service = RenderService()
        first,_ = service.submit(Slow())
        self.assertTrue(entered.wait(2))
        last,stop = service.submit(Slow())
        service.close()
        self.assertTrue(first.result(3) and stop.is_set())
        self.assertTrue(last.cancelled() or last.result(3))
        with self.assertRaises(RuntimeError):
            service.submit(Slow())

    def test_export_order_and_media_integrity(self):
        p = self.p
        p.render()
        ids = ["s002","s001"]
        folder = export_images(p,"wide","selected",ids,self.root,False,True)
        self.assertEqual([x["image"] for x in read(folder/"manifest.json")["images"]],["s001.png","s002.png"])
        path = p.root/p.data["outputs"]["wide"]["s002"]["file"]
        path.write_bytes(b"broken")
        self.assertEqual(open_project(p.root).data["outputs"]["wide"]["s002"]["status"],"stale")
        with self.assertRaises((OSError,ValueError)):
            export_images(p,"wide","selected",ids,self.root,True,True)
        self.assertEqual(list(self.root.glob("Story-*")),[folder])
