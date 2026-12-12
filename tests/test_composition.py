import unittest
from PIL import Image

from story_engine.art import compose, key_light, sprite_actor
from story_engine.director import draft
from story_engine.scenes import compile_board


class CompositionTest(unittest.TestCase):
    def setUp(self):
        self.board = draft("Mi nhặt đèn ở bến cá. Mi đưa đèn cho Bấc.")
        self.board["scenes"][1].update(actors=["mi","bac"],action="give",camera="two_shot",prop="lantern")
        self.location = self.board["locations"]["ben_ca"]

    def test_ground_and_forbidden(self):
        self.location.update(ground_anchors={"mi":[.32,.82]},forbidden_zones=[[.2,.6,.4,.9]])
        with self.assertRaisesRegex(ValueError,"vùng cấm"):
            compile_board(self.board)
        self.location["forbidden_zones"] = [[.8,.6,.91,.9]]
        job = compile_board(self.board)
        job["size_px"] = (640,360)
        _,audit = compose(job,job["shots"][0],{}, {})
        self.assertEqual(audit["feet"]["mi"],(205,295))

    def test_plate_variant_separate_from_pin(self):
        self.location.update(pin_view=True,backgrounds={"fog":"mist.png"},image="base.png")
        self.board["scenes"][1].update(background_variant="fog")
        for portrait in (True,False):
            job = compile_board(self.board,portrait)
            self.assertEqual([env["image"] for env in job["environments"].values()],["base.png","mist.png"])
        self.board["scenes"][1].update(background_variant="bad")
        with self.assertRaisesRegex(ValueError,"thiếu nền"):
            compile_board(self.board)

    def test_reach_and_grip(self):
        for size in ((360,640),(640,360)):
            job = compile_board(self.board,size[0]<size[1])
            job["size_px"] = size
            _,audit = compose(job,job["shots"][1],{}, {})
            for name in ("mi","bac"):
                hand = audit["sockets"][name]["hand"]
                item = audit["items"]["lantern"]
                self.assertLess(max(abs(a-b) for a,b in zip(hand,item)),20)
            self.assertEqual(audit["warnings"],[])

    def test_project_bone_after_crop(self):
        layer = Image.new("RGBA",(160,200))
        layer.paste("#A57138",(30,25,130,175))
        layer.info["anchors"] = {"hand":(80,100)}
        job = compile_board(self.board)
        job["size_px"] = (640,360)
        _,audit = compose(job,job["shots"][0],{}, {"mi":layer})
        x,y,right,bottom = audit["boxes"]["mi"]
        u,v = audit["items"]["lantern"]
        self.assertLessEqual(abs(u*2-x-right),1)
        self.assertLessEqual(abs(v*2-y-bottom),1)

    def test_lighting_gradient(self):
        actor = Image.new("RGBA",(128,90),(170,170,170,224))
        for side in (-1,1):
            lit = key_light(actor,side,"warm")
            r,g,b,a = lit.getpixel((0,20))
            self.assertEqual(a,224)
            self.assertGreater(r,b)
            self.assertGreater((r-lit.getpixel((127,20))[0])*side,0)

    def test_poses_and_fallback_faces(self):
        job = compile_board(self.board)
        placement = job["shots"][0]["placement"]["mi"]
        for species in ("rabbit","human","fantasy"):
            profile = dict(job["cast"]["mi"],species=species)
            hands = set()
            for pose in ("listen","talk","take","reach","carry","point","hide","surprise","fear","cheer"):
                image = sprite_actor(profile,dict(placement,pose=pose))
                hands.add(image.info["anchors"]["hand"])
            self.assertEqual(len(hands),10)
