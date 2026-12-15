import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import patch

from PIL import Image

from doctor import document_type
from story_engine import model_cache
from story_engine.director import draft, read
from story_engine.jobs import RenderError, RenderJob, RenderService, STAGES
from story_engine.project import Project, write_json
from story_engine.registry import Registry
from story_engine.scenes import direct_rigs


class CoreTest(unittest.TestCase):
    def test_slow_child_release_and_timeout(self):
        from story_engine.jobs import wait_for_tree
        with patch("story_engine.jobs.process_alive", side_effect=[True, True, False]), \
             patch("story_engine.jobs.time.monotonic", side_effect=[0, 1, 6]), \
             patch("story_engine.jobs.time.sleep"):
            self.assertTrue(wait_for_tree({101}))
        with patch("story_engine.jobs.process_alive", return_value=True):
            self.assertFalse(wait_for_tree({101}, timeout=0))
        self.assertIsNone(wait_for_tree(None))

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.target = self.root/"project"
        self.file = self.root/"lantern.png"
        Image.new("RGB",(12,12),"gold").save(self.file)
        self.board = draft("Mi nhặt đèn ở bến cá.")
        self.board["props"]["lantern"] = "light"
        manifest = self.root/"manifest.json"
        entry = dict(id="light",type="prop",version="1",metadata={},capabilities=["image"],
                     license="CC0",source="local",profile=dict(name="Đèn",kind="light",image=self.file.name))
        write_json(manifest,dict(version=1,assets=[entry]))
        self.registry = Registry(manifest)

    def tearDown(self):
        self.assertEqual(list(self.root.glob(".*.partial")),[])

    def test_documents(self):
        examples = Path(__file__).resolve().parents[1]/"examples"
        for path,kind in [("pack41.json","download_manifest"),("asset-manifest.json","asset_manifest"),
                          ("beacon.json","storyboard"),("stories/tower.json","storyboard")]:
            self.assertEqual(document_type(read(examples/path)),kind)
        self.assertEqual(document_type(read(self.root/"manifest.json")),"registry")

    def test_missing_source(self):
        self.file.unlink()
        with self.assertRaises(FileNotFoundError):
            self.registry.create(self.target,self.board)
        self.assertFalse(self.target.exists())

    def test_changed_source(self):
        original = model_cache.hash_file
        def mutate(path,check):
            if path!=self.file:
                self.file.write_bytes(b"changed")
            return original(path,check)
        with patch("story_engine.registry.digest",side_effect=mutate):
            with self.assertRaisesRegex(ValueError,"thay đổi"):
                self.registry.create(self.target,self.board)
        self.assertFalse(self.target.exists())

    def test_write_failure(self):
        with patch("story_engine.project.write_json",side_effect=OSError("hết chỗ")):
            with self.assertRaises(OSError):
                self.registry.create(self.target,self.board)
        self.assertFalse(self.target.exists())

    def test_cancel_import(self):
        cancel = Event()
        def interrupted(path,check):
            cancel.set()
            check()
        with patch("story_engine.registry.digest",side_effect=interrupted):
            with self.assertRaises(RenderError):
                self.registry.create(self.target,self.board,cancel=cancel)
        self.assertFalse(self.target.exists())

    def test_existing_project(self):
        self.target.mkdir()
        marker = self.target/"project.json"
        marker.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            self.registry.create(self.target,self.board)
        self.assertEqual(marker.read_bytes(),b"original")

    def calculate(self,**options):
        return model_cache.model_fingerprint(self.root,[self.file],cache=self.root/"hashes",**options)

    def test_cache_hit_changed_and_invalid_json(self):
        initial = self.calculate()
        with patch.object(model_cache,"hash_file",side_effect=AssertionError):
            self.assertEqual(initial,self.calculate())
        self.file.write_bytes(b"new data")
        changed = self.calculate()
        self.assertNotEqual(changed,initial)
        next((self.root/"hashes").glob("*.json")).write_bytes(b"bad")
        self.assertEqual(changed,self.calculate())

    def test_full_corruption_same_metadata(self):
        previous = model_cache.metadata(self.file)
        self.calculate()
        self.file.write_bytes(b"x"*self.file.stat().st_size)
        with patch.object(model_cache,"metadata",return_value=previous):
            with self.assertRaisesRegex(ValueError,"SHA-256"):
                self.calculate(full=True)

    def test_hash_cancel(self):
        job = RenderJob("wide",None,Event(),None)
        def stop():
            if job.cancel.is_set():
                job.check()
            job.cancel.set()
        with self.assertRaises(RenderError):
            self.calculate(check=stop)
        self.assertFalse(list((self.root/"hashes").iterdir()))

    def test_gui_queue(self):
        project = self.registry.create(self.target,self.board)
        service = RenderService()
        self.addCleanup(service.close)
        future,_ = service.submit(project,timeout=60)
        self.assertEqual(future.result(timeout=65)["ready"],["s001"])
        stages = []
        while not service.events.empty():
            stages.append(service.events.get()["stage"])
        self.assertTrue(set(stages)<=STAGES)
        self.assertEqual(stages[0],"preparing")
        self.assertIn("composing",stages)
        self.assertEqual(stages[-1],"done")
        self.assertTrue(Project.load(self.target).technical()["passed"])

    @unittest.skipUnless(os.name=="nt","Windows")
    def test_windows_cancel_process_tree(self):
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32",use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE,wintypes.DWORD]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        child_file = self.root/"pids.json"
        cancel = Event()
        handles = []
        def on_progress(event):
            for pid in read(child_file):
                handle = kernel.OpenProcess(0x100000,False,pid)
                self.assertTrue(handle)
                handles.append(handle)
                self.assertEqual(kernel.WaitForSingleObject(handle,0),258)
            cancel.set()
        code = """
import os,sys,subprocess,time,json
from pathlib import Path
child = subprocess.Popen([sys.executable,"-c","import time; time.sleep(25)"])
Path(sys.argv[1]).write_text(json.dumps([os.getpid(),child.pid]))
Path(os.environ["STORYIMAGESTUDIO_PROGRESS"]).write_text("rendering_character 0\\n")
time.sleep(25)
"""
        task = RenderJob("wide",on_progress,cancel,10)
        try:
            with self.assertRaises(RenderError) as exc:
                task.run([sys.executable,"-c",code,str(child_file)],self.root)
            self.assertEqual(exc.exception.details["code"],"cancelled")
            self.assertEqual(len(handles),2)
            for handle in handles:
                self.assertEqual(kernel.WaitForSingleObject(handle,3000),0)
        finally:
            for handle in handles:
                kernel.CloseHandle(handle)

    def test_quadruped(self):
        profile = dict(rig="quaternius-v1",model="animal.glb",asset=dict(capabilities=["look"]),
                       adapter=dict(bones=dict(head="Head")))
        shot = dict(action="hug",actors=["a","b"],camera="two_shot",
                    placement={"a":dict(pose="hug",gaze="right"),"b":dict(pose="hug",gaze="left")})
        direct_rigs(shot,{"a":profile,"b":profile})
        self.assertEqual(shot["action"],"hug")
        self.assertTrue(all(row["nuzzle"] for row in shot["placement"].values()))
        self.assertEqual(len(shot["rig_warnings"]),2)
