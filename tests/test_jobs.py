"""Kiểm thử job và duyệt ảnh bằng worker Sprite thật."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest

from story_engine.director import draft, read
from story_engine.jobs import RenderError, writer_lock
from story_engine.project import Project, write_json


class JobTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)/"story"
        self.project = Project.create(self.root,draft("Mi đi đến bến cá. Mi nhặt đèn."))

    def test_writer_and_revision(self):
        other = Project.load(self.root)
        with writer_lock(self.root):
            with self.assertRaises(RenderError) as raised:
                other.save()
            self.assertEqual(raised.exception.details["code"],"busy")
        self.project.mark(["s001"],"Xem lại góc máy.")
        with self.assertRaises(RenderError) as raised:
            other.save()
        self.assertEqual(raised.exception.details["code"],"conflict")
        self.assertIn("s001",Project.load(self.root).data["review"])

    def test_cancel_timeout_and_resume(self):
        events = []
        cancel = Event()
        def progress(event):
            events.append(event)
            if event["stage"]=="rendering_character":
                cancel.set()
        with self.assertRaises(RenderError) as raised:
            self.project.render(progress=progress,cancel=cancel)
        self.assertEqual(raised.exception.details["code"],"cancelled")
        self.assertEqual(events[-1]["stage"],"cancelled")
        self.assertEqual(len({e["job_id"] for e in events}),1)
        project = Project.load(self.root)
        self.assertEqual(project.data["outputs"]["wide"]["s001"]["status"],"cancelled")
        with self.assertRaises(RenderError) as raised:
            project.render(timeout=.001)
        self.assertEqual(raised.exception.details["code"],"timeout")
        result = project.render(progress=events.append)
        self.assertEqual(result["rendered"],["s001","s002"])
        self.assertEqual(events[-1]["stage"],"done")
        self.assertNotEqual(result["job_id"],events[0]["job_id"])
        self.assertEqual(result["settings"]["model_fingerprint"],"offline")
        self.assertIn("composer_version",result["settings"])
        self.assertIn("engine_version",result["settings"])
        self.assertTrue(project.technical()["passed"])
        project.mark(["s002"],"Kiểm tra tay cầm đèn.")
        self.assertTrue(project.technical()["passed"])
        with self.assertRaisesRegex(ValueError,"mỹ thuật"):
            project.approve(["s002"])
        project.mark(["s002"],None)
        project.approve(["s002"])
        self.assertEqual(project.data["locked"],["s002"])

    def test_bad_manifest_cannot_mark_any_frame_done(self):
        def damage(event):
            if event["stage"]=="verifying":
                run = self.root/"outputs"/event["job_id"]
                manifest = next(run.glob("*/output-manifest.json"))
                rows = read(manifest)
                rows[-1]["image"] = rows[0]["image"]
                write_json(manifest,rows)
        with self.assertRaises(RenderError) as raised:
            self.project.render(progress=damage)
        self.assertEqual(raised.exception.details["code"],"manifest")
        project = Project.load(self.root)
        self.assertEqual({r["status"] for r in project.data["outputs"]["wide"].values()},{"failed"})
        self.assertFalse(project.technical()["passed"])

    def test_locked_image_is_not_regenerated_or_overwritten(self):
        self.project.render(selected=["s001"])
        self.project.approve(["s001"])
        row=self.project.data["outputs"]["wide"]["s001"]
        image=self.root/row["file"]
        original=image.read_bytes()
        result=self.project.render(selected=["s001"],regenerate=True)
        self.assertEqual(result["rendered"],[])
        self.assertEqual(image.read_bytes(),original)
        self.assertEqual(row["sha256"],__import__("hashlib").sha256(original).hexdigest())
        self.assertEqual(self.project.render()["rendered"],["s002"])
        row = self.project.data["outputs"]["wide"]["s001"]
        (self.root/row["file"]).write_bytes(b"broken")
        self.assertFalse(self.project.technical()["passed"])
