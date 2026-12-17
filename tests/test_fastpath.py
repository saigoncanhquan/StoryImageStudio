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
from story_engine import layer_cache, project as project_mod, runtime_cache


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

    def test_persistent_disk_cache_and_registry_invalidation(self):
        with TemporaryDirectory() as folder,patch.dict(runtime_cache._cache,{},clear=True):
            root = Path(folder)
            cache_dir = root/"cache"
            cache_dir.mkdir()
            exe = root/"python.exe"
            exe.touch()
            module = root/"module.py"
            module.touch()
            info = dict(is_venv=True,system_site_packages=False,prefix=folder,
                        packages={"Pillow":dict(status="ok",module_file=str(module),location=folder)})
            with patch.dict(os.environ,STORYIMAGESTUDIO_PYTHON=str(exe),STORYIMAGESTUDIO_CACHE_DIR=str(cache_dir)), \
                    patch.object(python_runtime,"check_python",return_value=info) as probe:
                paths = PathManager(folder)
                python_runtime.select_runtime(paths,"core")
                self.assertEqual(probe.call_count,2)
                self.assertTrue((cache_dir/"runtime-capability-v1.json").is_file())
                # Mô phỏng tiến trình mới bằng cách xóa cache RAM.
                runtime_cache._cache.clear()
                python_runtime.select_runtime(paths,"core")
                self.assertEqual(probe.call_count,2)
                python_runtime.select_runtime(paths,"core",fresh=True)
                self.assertEqual(probe.call_count,4)
                module.write_bytes(b"modified")
                runtime_cache._cache.clear()
                python_runtime.select_runtime(paths,"core")
                self.assertEqual(probe.call_count,6)

    def test_review_sha_thumbnail_cache_identical_and_invalidates(self):
        with TemporaryDirectory() as folder,patch.dict(project_mod._REVIEW_THUMBS,{},clear=True):
            root = Path(folder)
            p1,p2 = root/"a.png",root/"b.png"
            Image.new("RGB",(320,180),"#336699").save(p1)
            Image.new("RGB",(320,180),"#cc8844").save(p2)
            shas = {"s01":"sha1","s02":"sha2"}
            base_sheet,cached_sheet,hit_sheet = root/"base.jpg",root/"cached.jpg",root/"hit.jpg"
            near_base = project_mod.review({"s01":p1,"s02":p2},base_sheet,False)
            near_cached = project_mod.review({"s01":p1,"s02":p2},cached_sheet,False,shas=shas)
            self.assertEqual(near_base,near_cached)
            self.assertEqual(base_sheet.read_bytes(),cached_sheet.read_bytes())
            with patch.object(Image,"open",wraps=Image.open) as opener:
                near_hit = project_mod.review({"s01":p1,"s02":p2},hit_sheet,False,shas=shas)
                self.assertEqual(opener.call_count,0)
            self.assertEqual(near_hit,near_base)
            self.assertEqual(hit_sheet.read_bytes(),base_sheet.read_bytes())
            Image.new("RGB",(320,180),"#112233").save(p2)
            updated_sheet = root/"updated.jpg"
            project_mod.review({"s01":p1,"s02":p2},updated_sheet,False,shas={"s01":"sha1","s02":"sha2-v2"})
            self.assertNotEqual(updated_sheet.read_bytes(),base_sheet.read_bytes())

    def test_gui_window_fastpath_status_labels(self):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        from studio_gui.window import Window

        with TemporaryDirectory() as folder:
            root = Path(folder)
            settings_ini = root/"gui.ini"
            with patch.dict(os.environ,QT_QPA_PLATFORM="offscreen"):
                app = QApplication.instance() or QApplication([])
                with patch("studio_gui.window.QSettings",lambda *a,**k:QSettings(str(settings_ini),QSettings.Format.IniFormat)):
                    win = Window()
                    proj = project_mod.Project.create(root/"proj", {
                        "version":1,"title":"T","source":"Mi nhìn.","style":"storybook",
                        "characters":{"mi":{"name":"Mi","species":"rabbit","appearance":"Thỏ","coat":"#FFEDD4","scarf":"#DC4544","outfit":"Khăn","scale":0.9,"build":0.9,"rig":"r"}},
                        "locations":{"p":{"name":"P","prompt":"park","seed":1,"ground":"grass"}},
                        "props":{},
                        "scenes":[{"id":"s01","caption":"Mi nhìn.","location":"p","actors":["mi"],"duration":2,"action":"look","camera":"wide"}]
                    })
                    win.ctrl.adopt(proj)
                    for mode,expected in [
                        ("exact","Reused output"),
                        ("composition","Composition only"),
                        ("reused_background","Reused background"),
                        ("layers","Rebuilt character layer"),
                        ("full","Full render"),
                    ]:
                        win.jobs.start_time = 0.0
                        win.finished("render",dict(job_id="123456789abc",rendered=[] if mode=="exact" else ["s01"],
                                                   ready=["s01"],settings={},execution=mode,report={"execution":mode,"background_cache_hits":0}))
                        self.assertIn(expected,win.job_line.text())
                    win.close()
                    app.processEvents()
