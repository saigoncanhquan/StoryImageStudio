"""Các ranh giới an toàn kiểm chứng độc lập trong 5.3A.1."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import os
import sys
import time
import zipfile

from PIL import Image

from paths import PathManager, SOURCE_ROOT
from python_runtime import select_runtime
from story_engine import layer_cache as layers, runtime_cache as runtime
from story_engine.director import read
from story_engine.jobs import RenderError, RenderJob
from story_engine.project import Project, scene_key, write_json
from story_engine.scenes import compile_board


class ClosureTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.paths = PathManager(self.root)
        self.paths.data = self.root/'data'
        self.exe = self.root / "python.exe"
        self.exe.touch()
        self.info = dict(is_venv=True, system_site_packages=False, prefix=str(self.root),
                         packages={"Pillow": dict(status="ok", location=str(self.root/"lib"))})
        self.enterContext(patch.dict(os.environ, STORYIMAGESTUDIO_PYTHON=str(self.exe),
                                     STORYIMAGESTUDIO_CACHE_DIR=str(self.root)))
        self.enterContext(patch.dict(runtime._cache, {}, clear=True))
        self.story = read(SOURCE_ROOT/"examples/stories/tower.json")

    def test_bad_timestamp_and_forged_probe_payload(self):
        for key, value in (("stamp", "bad"), ("info", {}), ("signature", None)):
            runtime.remember(self.paths, self.exe, "core", None, self.info)
            runtime._cache.clear()
            path = runtime._disk_path(self.paths)
            data = read(path)
            next(iter(data["entries"].values()))[key] = value
            write_json(path, data)
            self.assertIsNone(runtime.lookup(self.paths, self.exe, "core", None))

    def test_failed_fresh_probe_revokes_positive_across_backends(self):
        with patch("python_runtime.check_python", return_value=self.info) as probe:
            select_runtime(self.paths, "core", backend="test")
            probe.return_value = {"error": "timeout"}
            with self.assertRaises(ValueError):
                select_runtime(self.paths, "core", fresh=True)
            self.assertIsNone(runtime.lookup(self.paths, self.exe, "core", "test"))
            probe.return_value = self.info
            self.assertEqual(select_runtime(self.paths, "core")[0], self.exe)

    def test_gpu_visibility_timeout_registry_and_expiry(self):
        with patch.object(runtime.subprocess, "check_output", return_value=b"gpu,v1") as gpu:
            def put():
                runtime.remember(self.paths, self.exe, "cuda", "sdxs", self.info)

            def get():
                return runtime.lookup(self.paths, self.exe, "cuda", "sdxs")

            put()
            self.assertTrue(get())
            self.assertIsNone(runtime.lookup(self.paths, self.root/"other", "cuda", "sdxs"))
            gpu.side_effect = TimeoutExpired("nvidia-smi", 2)
            self.assertIsNone(get())
            gpu.side_effect = None
            put()
            gpu.return_value = b""
            self.assertIsNone(get())
            gpu.return_value = b"gpu,v2"
            put()
            with patch.object(runtime.time, "time", return_value=time.time()+3601):
                self.assertIsNone(get())
            put()
            reg = self.paths.data/"assets/registries.json"
            reg.parent.mkdir(exist_ok=True, parents=True)
            reg.write_text("{}")
            self.assertIsNone(get())

    def test_renderer_and_background_inputs(self):
        board = compile_board(self.story)
        shot = board["shots"][10]
        cfg = dict(engine="hybrid", engine_version=1, composer_version=1,
                   model_fingerprint="a", ai="sdxs-cuda", renderer="forward_plus")
        baseline = scene_key(board, shot, cfg)
        for k in cfg:
            self.assertNotEqual(baseline, scene_key(board, shot, dict(cfg, **{k:"changed"})), k)
        for key in ("seed", "prompt", "negative_prompt", "shadow", "light", "foreground"):
            job = deepcopy(board)
            job["environments"][shot["setting"]][key] = "changed"
            self.assertNotEqual(baseline, scene_key(job, shot, cfg), key)
        for key in ("identity", "style_version"):
            job = deepcopy(board)
            job["cast"][shot["actors"][0]][key] = "changed"
            self.assertNotEqual(baseline, scene_key(job, shot, cfg), key)

    def test_l0_rechecks_godot_identity(self):
        with patch("dependencies.godot_candidates", return_value=[self.exe]), \
                patch.object(layers, "device_key", return_value=["v1"]) as device:
            previous = layers.renderer_signature()
            self.assertTrue(previous)
            self.exe.write_bytes(b"changed")
            self.assertNotEqual(previous, layers.renderer_signature())
            previous = layers.renderer_signature()
            device.return_value = ["v2"]
            self.assertNotEqual(previous, layers.renderer_signature())

    def test_revision_changed_during_worker_is_preserved(self):
        p = Project.create(self.root/"project", self.story, engine="sprite", ai="offline")

        def replace_revision(*args):
            disk = read(p.root/"project.json")
            disk.update(revision=disk["revision"]+1, external=True)
            write_json(p.root/"project.json", disk)
            raise RenderError("cancelled", "cancel")

        with patch.object(RenderJob, "run", replace_revision), self.assertRaises(RenderError) as err:
            p.render(selected=["s11"])
        self.assertEqual(err.exception.details["code"], "conflict")
        self.assertTrue(Project.load(p.root).data["external"])

    def test_damaged_manifest_and_truncated_png(self):
        path = self.root/"cache.zip"
        frame = self.root/"001.png"
        im = Image.new("RGBA", (16, 16))
        im.putpixel((1, 2), (1, 2, 3, 255))
        im.save(frame)
        for failure in ("manifest", "png", "compressed"):
            layers.publish(path, "key", self.root, 1, im.size, "4", "rtx")
            with zipfile.ZipFile(path) as z:
                info = z.read("layers.json")
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("001.png", frame.read_bytes()[:20] if failure=="png" else frame.read_bytes())
                z.writestr("layers.json", b"{" if failure=="manifest" else info,
                           compress_type=zipfile.ZIP_DEFLATED if failure=="compressed" else zipfile.ZIP_STORED)
            with self.assertRaises(layers.CACHE_ERRORS):
                layers.restore(path, "key", 1, im.size)

    def test_concurrent_publish_and_restore_same_key(self):
        path = self.root/"cache.zip"
        for n in (1, 2):
            folder = self.root/str(n)
            folder.mkdir()
            im = Image.new("RGBA", (32, 32))
            im.putpixel((1, 1), (n, 0, 0, 255))
            im.save(folder/"001.png")

        def publish(n):
            try:
                layers.publish(path, "key", self.root/str(n), 1, (32, 32), "4", "rtx")
            except PermissionError:
                if sys.platform != "win32" or not path.exists():
                    raise

        def verify(n):
            if n % 3:
                publish(n % 2 + 1)
            layer = layers.restore(path, "key", 1, (32, 32))[0][1]
            self.assertIn(layer.getpixel((1, 1))[0], (1, 2))

        publish(1)
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(verify, range(24)))
        self.assertFalse(list(self.root.glob("*.tmp")))
