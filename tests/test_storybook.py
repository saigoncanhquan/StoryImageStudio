"""Hợp đồng 5.2A giữa storyboard, Sprite CPU và các lớp của Qt."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from story_engine import book_acting, book_light, book_places, premium
from story_engine.art import compose
from story_engine.director import PLACES, read, slug
from story_engine.lite import sprite_actor
from story_engine.project import Project, scene_key
from story_engine.scenes import compile_board, fingerprint
from story_engine.schema import EMOTIONS, POSES
from studio_gui.character_preview import gallery
from studio_gui.render_adapter import apply_draft

EXAMPLES = Path(__file__).resolve().parents[1]/"examples"


def board(name):
    return dict(read(EXAMPLES/"stories"/(name+".json")),style=premium.BOOK)


def job_for(name, portrait=False):
    job = compile_board(board(name),portrait)
    job["size_px"] = (360,640) if portrait else (640,360)
    return job


class StorybookTest(TestCase):
    def test_identity_pose_expression(self):
        profiles = board("tower")["characters"]
        def render(profile, pose="look", mood="neutral", yaw=29):
            state = dict(pose=pose,expression=mood,gaze="front" if yaw==0 else "right",yaw=yaw)
            return sprite_actor(profile,state,premium.BOOK,thumbnail=True).tobytes()
        a = profiles["an"]
        self.assertNotEqual(render(a),render(dict(a,name="Linh")))
        self.assertEqual(render(a),render(deepcopy(a)))
        for yaw in (0,29,82):
            self.assertEqual(len({render(a,mood=m,yaw=yaw) for m in EMOTIONS["enum"]}),7)
        self.assertEqual(len({render(a,pose=p) for p in POSES["enum"]}),16)
        choices = gallery(a,dict(pose="look",expression="neutral",yaw=145,gaze="right"),False,premium.BOOK)
        self.assertFalse(any(k=="expression" for k,_ in choices))

    def test_exchange_and_reach_limit(self):
        for story,prop,owner in (("tower","key","an"),("lantern","lantern","mi")):
            for vertical in (False,True):
                j = job_for(story,vertical)
                shot = j["shots"][6]
                before = deepcopy(shot)
                _,audit = compose(j,shot,{},{})
                self.assertEqual(shot,before)
                self.assertEqual(shot["placement"][owner]["held"],prop)
                x,y = audit["items"][prop]
                a,b = [audit["sockets"][role]["grip"] for role in shot["actors"]]
                self.assertTrue(a[0]<=x<=b[0])
                self.assertGreater(y,min(a[1],b[1]))
        self.assertEqual(book_acting.grasp("key",(10,20),100,1,(450,0)),
                         book_acting.grasp("key",(10,20),100,1))

    def test_hug_order_manual_priority(self):
        j = job_for("lantern")
        shot = j["shots"][19]
        emitted = []
        def capture(key,owner,im,pos):
            emitted.append((key,owner))
        _,audit = compose(j,shot,{},{},capture=capture)
        self.assertGreater(max(i for i,(key,_) in enumerate(emitted) if key==("actors","nau")),
                           max(i for i,(key,_) in enumerate(emitted) if key==("actors","mi")))
        self.assertEqual(emitted[-1],(("props","lantern"),("actors","mi")))
        shot["visual"] = {"actors":{"nau":{"dx":-.13}},
                          "props":{"lantern":{"pin":{"x":.8,"y":.7,"size":.09}}}}
        _,moved = compose(j,shot,{},{})
        self.assertEqual(moved["items"]["lantern"],(512,252))
        self.assertEqual(moved["feet"]["nau"][0]-audit["feet"]["nau"][0],round(-.13*640))
        shot["state"] = {"mi":{"x":.52}}
        self.assertIsNone(book_acting.pair_mode(shot,{},j["cast"]))

    def test_second_hug_arm_below_face(self):
        for portrait in (False,True):
            j = job_for("lantern",portrait)
            _,audit = compose(j,j["shots"][27],{},{})
            self.assertGreater(audit["sockets"]["bac"]["grip"][1], audit["sockets"]["nau"]["eyes"][1])

    def test_local_light(self):
        layer,pos = book_light.source((400,400),(200,200),32,"lantern",True)
        alpha = layer.getchannel("A")
        def strength(x):
            return alpha.getpixel((x-pos[0],200-pos[1]))
        self.assertGreater(strength(200),strength(238))
        self.assertGreater(strength(238),strength(300))
        self.assertIsNone(book_light.source((400,400),(-200,0),10,"star",True))

    def test_location_inventory(self):
        places = {slug(name) for name in PLACES}
        for src in (EXAMPLES/"stories").glob("*.json"):
            places.update(read(src)["locations"])
        places.update(read(EXAMPLES/"production.json")["environments"])
        self.assertEqual(places,book_places.LOCATIONS)
        for loc in sorted(places):
            for size in ((192,108),(108,192)):
                day = premium.landscape(loc,"day",size,51,premium.BOOK)
                night = premium.landscape(loc,"night",size,51,premium.BOOK)
                self.assertEqual(day.size,size)
                self.assertNotEqual(day.tobytes(),night.tobytes())
                self.assertIs(day,premium.landscape(loc,"day",size,51,premium.BOOK))

    def test_prototype_lock_key_and_other_styles(self):
        b = board("tower")
        for style in premium.STYLES:
            job = compile_board(dict(b,style=style))
            shot = job["shots"][2]
            snapshot = [{n:job["cast"][n] for n in shot["actors"]},{},job["environments"][shot["setting"]]]
            for settings in ({},{"engine":"sprite"}):
                old = fingerprint([1,shot,snapshot,settings])
                self.assertEqual(old==scene_key(job,shot,settings),not settings or style!=premium.BOOK)

    def test_old_project_edit_lock_reopen(self):
        root = Path(self.enterContext(TemporaryDirectory()))/"copy"
        old = read(EXAMPLES/"stories"/"lantern.json")
        project = Project.create(root,old,engine="sprite",profile="LITE",ai="offline")
        self.assertEqual(Project.load(root).data["storyboard"],old)
        b = board("lantern")
        project.update(b)
        edited = deepcopy(b)
        apply_draft(edited["scenes"][19],"portrait",{"actors":{"mi":{"pose":"step","dx":.02}}})
        self.assertEqual(compile_board(b),compile_board(edited))
        a,c = compile_board(b,True),compile_board(edited,True)
        self.assertEqual([i for i,(x,y) in enumerate(zip(a["shots"],c["shots"])) if x!=y],[19])
        project.data["locked"] = ["s20"]
        with self.assertRaises(ValueError):
            project.stage_update(edited)
        project.data["locked"] = []
        project.update(edited)
        self.assertEqual(Project.load(root).data["storyboard"],edited)

    def test_portrait_and_evening(self):
        j = job_for("lantern",True)
        _,audit = compose(j,j["shots"][3],{},{})
        self.assertGreater(audit["boxes"]["mi"][1],.05*640)
        _,audit = compose(j,j["shots"][25],{},{})
        self.assertGreater(abs(audit["items"]["lantern"][0]-audit["items"]["bell"][0]),60)
