from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest

from story_engine.jobs import RenderService, RenderError, writer_lock
from story_engine.registry import Registry
from studio_gui.services import (open_project, parse_story, save_as, art_status,
                                 export_images, quick_preview, read)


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
