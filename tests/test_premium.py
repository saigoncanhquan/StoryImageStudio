"""Hợp đồng Sprite Premium với project, lớp RGBA và Character Studio."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from story_engine.director import read
from story_engine.lite import sprite_actor
from story_engine.premium import STYLES
from story_engine.project import Project
from story_engine.scenes import compile_board
from story_engine.schema import check
from studio_gui.character_preview import thumbnail
from studio_gui.render_adapter import apply_draft, render_draft


class PremiumTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.board = read(Path(__file__).resolve().parents[1]/"examples/stories/tower.json")

    def test_thumbnail_identity_cache(self):
        profile = self.board["characters"]["an"]
        def thumb(style, who=profile, mood="happy"):
            return thumbnail(json.dumps(who,sort_keys=True),"reach",mood,"right",29,False,style)
        for style in STYLES:
            data = thumb(style)
            hits = thumbnail.cache_info().hits
            self.assertEqual(data,thumb(style))
            self.assertEqual(thumbnail.cache_info().hits,hits+1)
            self.assertNotEqual(data,thumb(style,mood="sad"))
            self.assertNotEqual(data,thumb(style,self.board["characters"]["linh"]))
        self.assertEqual(len({thumb(s) for s in STYLES}),3)

    def test_pose_and_mirror(self):
        state = dict(pose="point",expression="neutral",gaze="right",yaw=29)
        for style in STYLES:
            profile = self.board["characters"]["an"]
            right = sprite_actor(profile,state,style,thumbnail=True)
            left = sprite_actor(profile,state|dict(yaw=-29),style,thumbnail=True)
            self.assertEqual(right.mode,"RGBA")
            self.assertAlmostEqual(right.info["anchors"]["hand"][0]+left.info["anchors"]["hand"][0],right.width)
            self.assertNotEqual(left.tobytes(),right.tobytes())

    def test_project_isolation_and_lock(self):
        for style in STYLES:
            board = deepcopy(self.board)
            board["style"] = style
            check(board)
            project = Project.create(self.root/style,board,engine="sprite",ai="offline")
            self.assertEqual(Project.load(project.root).data["storyboard"],board)
            edited = deepcopy(board)
            apply_draft(edited["scenes"][10],"wide",{"actors":{"an":{"dx":.03,"pose":"carry"}}})
            self.assertEqual(compile_board(board,True),compile_board(edited,True))
            a,b = compile_board(board),compile_board(edited)
            self.assertEqual([s["id"] for s,t in zip(a["shots"],b["shots"]) if s!=t],["s11"])
            project.data["locked"]=["s11"]
            with self.assertRaises(ValueError):
                project.stage_update(edited)
            with self.assertRaises(ValueError):
                project.stage_update(self.board)
            project.data["locked"]=[]
            project.update(edited)
            self.assertEqual(Project.load(project.root).data["storyboard"],edited)

    def test_live_draft_and_neutral_style(self):
        for style in STYLES:
            board = dict(self.board,style=style)
            draft,objects,_,layers,_,_,audit = render_draft(
                self.root,board,"wide","s11",{},live=True,inspect_actor=True)
            self.assertNotEqual(draft,render_draft(self.root,self.board,"wide","s11",{})[0])
            self.assertEqual(audit["sockets"]["an"]["hand"],audit["items"]["key"])
            self.assertIn(("actors","an"),objects)
            self.assertTrue(any(k==("props","key") and owner==("actors","an")
                                for k,owner,*_ in layers))
