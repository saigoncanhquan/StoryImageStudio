"""Cache sản xuất và cách ly tác vụ 5.3A."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import os
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

import gpu_ai
import python_runtime
from paths import PathManager
from story_engine import layer_cache, runtime_cache


class LayerTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.glb = self.root/"actor.glb"
        self.glb.write_bytes(b"geometry")
        self.binary = self.root/"godot"
        self.binary.write_bytes(b"godot")
        self.job = dict(size_px=[16,9],match_light=True,frames=[dict(id="s1",actors=["a"],
            setting="park",placement={"a":{"pose":"look","expression":"happy","yaw":29}},
            camera="wide",lighting="soft",direction=dict(style="storybook"))],
            cast={"a":dict(model=str(self.glb))},props={},environments={"park":{"light":"left"}})
        self.file = self.root/"layers.zip"
        img = Image.new("RGBA",(16,9))
        img.putpixel((5,5),(1,2,3,255))
        img.save(self.root/"001.png")
        (self.root/"001.anchors.json").write_text('{"hand":[5,5]}')
        device = patch.object(layer_cache,"device_key",return_value=["test"])
        device.start()
        self.addCleanup(device.stop)

    def key(self, job=None, renderer="gl_compatibility", msaa=2):
        return layer_cache.dependency_key(job or self.job,renderer,self.binary,msaa,self.root)

    def publish(self):
        layer_cache.publish(self.file,"abc",self.root,1,(16,9),"4","test")

    def test_dependency_boundary(self):
        key = self.key()
        self.assertTrue(key)
        job = deepcopy(self.job)
        shot = job["frames"][0]
        shot["visual"] = dict(actors={"a":dict(dx=.1,dy=.1,scale=1.2,order=2)})
        self.assertEqual(key,self.key(job))
        for field,value in [("id","s2"),("lighting","night"),("camera","medium"),
                            ("visual",dict(orbit=dict(yaw=5,pitch=3))),
                            ("visual",dict(props=dict(key=dict(bone="left")))),
                            ("direction",dict(style="low-poly"))]:
            self.assertNotEqual(key,self.key(dict(job,frames=[dict(shot,**{field:value})])))
        for k,v in [("pose","talk"),("yaw",0),("expression","sad"),("animation","Walk"),
                    ("scale",1.12),("depth",.1),("animation_frame",2)]:
            updated = dict(shot["placement"]["a"],**{k:v})
            self.assertNotEqual(key,self.key(dict(job,frames=[dict(shot,placement={"a":updated})])))
        self.assertNotEqual(key,self.key(dict(job,size_px=[9,16])))
        self.assertNotEqual(key,self.key(renderer="forward_plus"))
        self.assertNotEqual(key,self.key(msaa=4))
        self.glb.write_bytes(b"gEometry")
        self.assertNotEqual(key,self.key())

    def test_alpha_anchor_and_corruption(self):
        self.publish()
        restored = layer_cache.restore(self.file,"abc",1,(16,9))[0][1]
        self.assertEqual(restored.info["anchors"],{"hand":[5,5]})
        self.assertEqual(restored.getpixel((5,5)),(1,2,3,255))
        for k,n,size in [("xyz",1,(16,9)),("abc",2,(16,9)),("abc",1,(9,16))]:
            with self.assertRaises(ValueError):
                layer_cache.restore(self.file,k,n,size)
        self.file.write_bytes(self.file.read_bytes()[:25])
        with self.assertRaises(layer_cache.CACHE_ERRORS):
            layer_cache.restore(self.file,"abc",1,(16,9))

    def test_failed_publish_retains_previous_generation(self):
        self.publish()
        original = self.file.read_bytes()
        for error in (PermissionError("locked"),OSError(28,"full")):
            with patch.object(Path,"replace",side_effect=error),self.assertRaises(OSError):
                self.publish()
            self.assertEqual(original,self.file.read_bytes())
            self.assertFalse(list(self.root.glob("*.tmp")))
        for mode in ["RGBA","RGB"]:
            Image.new(mode,(16,9)).save(self.root/"001.png")
            with self.assertRaises(ValueError):
                self.publish()
            self.assertEqual(original,self.file.read_bytes())

    def test_background_seal_and_corruption(self):
        path = self.root/"old.png"
        Image.new("RGB",(8,8),"blue").save(path)
        gpu_ai.read_plate(path,(8,8))
        Image.new("RGB",(8,8),"red").save(path)
        with self.assertRaises(ValueError):
            gpu_ai.read_plate(path,(8,8))
        path.write_bytes(b"partial")
        with self.assertRaises(layer_cache.CACHE_ERRORS):
            gpu_ai.read_plate(path,(8,8))


class RuntimeTests(TestCase):
    def test_cache_changes_and_bypass(self):
        with TemporaryDirectory() as folder,patch.dict(runtime_cache._cache,{},clear=True):
            paths = PathManager(folder)
            exe = Path(folder)/"python.exe"
            exe.touch()
            module = Path(folder)/"module.py"
            module.touch()
            info = dict(is_venv=True,system_site_packages=False,prefix=folder,
                        packages={"Pillow":dict(status="ok",module_file=str(module),location=folder)})
            with patch.dict(os.environ,STORYIMAGESTUDIO_PYTHON=str(exe)),patch.object(
                    python_runtime,"check_python",return_value=info) as probe:
                def discover(**opts):
                    python_runtime.select_runtime(paths,"core",**opts)
                discover()
                discover()
                self.assertEqual(probe.call_count,2)
                discover(fresh=True)
                self.assertEqual(probe.call_count,4)
                for path in (module,paths.config,exe):
                    before = probe.call_count
                    path.write_bytes(b"changed")
                    discover()
                    self.assertGreater(probe.call_count,before)
                with patch.dict(os.environ,CUDA_VISIBLE_DEVICES="7"):
                    before = probe.call_count
                    discover()
                    self.assertGreater(probe.call_count,before)
                before = probe.call_count
                discover(backend="another")
                self.assertGreater(probe.call_count,before)

    def test_transient_failure_not_remembered(self):
        with TemporaryDirectory() as folder,patch.dict(runtime_cache._cache,{},clear=True):
            dummy = Path(folder)/"python.exe"
            dummy.touch()
            with patch.dict(os.environ,STORYIMAGESTUDIO_PYTHON=str(dummy)),patch.object(
                    python_runtime,"check_python",return_value={"error":"temporary"}) as probe:
                for _ in range(2):
                    with self.assertRaises(ValueError):
                        python_runtime.select_runtime(PathManager(folder),"core")
                self.assertEqual(probe.call_count,2)
