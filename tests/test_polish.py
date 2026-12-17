"""Các ràng buộc đọc cảnh 5.2A.1."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

from story_engine import book_layout, premium
from story_engine.art import compose
from story_engine.director import read
from story_engine.scenes import compile_board
from story_engine.story_validation import validate


def story(name):
    source = Path(__file__).resolve().parents[1]/"examples"/"stories"/(name+".json")
    return dict(read(source), style=premium.BOOK)


def layout(board, number, portrait=True):
    job = compile_board(board,portrait)
    job["size_px"] = (360,640) if portrait else (640,360)
    return compose(job,job["shots"][number-1],{},{})[1]


class PolishTest(TestCase):
    def test_three_roles_clear(self):
        for name,num in (("tower",19),("tower",30),("lantern",21),("lantern",23)):
            board = story(name)
            result = layout(board,num)
            self.assertFalse(result["warnings"])
            lead = board["scenes"][num-1]["actors"][0]
            boxes = result["boxes"]
            self.assertGreater(boxes[lead][2]-boxes[lead][0],104)
            self.assertTrue(all(boxes[lead][3]>b[3] for n,b in boxes.items() if n!=lead))

    def test_visual_offset(self):
        b = story("lantern")
        old = layout(b,26)
        wide = layout(b,26,False)
        b["scenes"][25]["visual"] = dict(version=1,portrait=dict(props={"bell":dict(dx=-.1)}))
        self.assertEqual(layout(b,26)["items"]["bell"][0],old["items"]["bell"][0]-36)
        self.assertEqual(wide,layout(b,26,False))

    def test_anchor_and_explicit_gaze(self):
        b = story("tower")
        b["scenes"][6].setdefault("state",{}).setdefault("an",{})["gaze"]="left"
        s = compile_board(b)["shots"][6]
        self.assertEqual(book_layout.eye_line(s,"an",b["characters"]),0)
        b["locations"]["gate"]["anchors"] = {"key":.22}
        self.assertAlmostEqual(layout(b,28)["items"]["key"][0],79,delta=1)
        self.assertFalse(any(i["code"]=="anchor" and i["scene"]=="s22" for i in validate(b)["issues"]))

    def test_ground_continuity(self):
        for story_id,start,keys in (("tower",25,("key","star")),("lantern",26,("lantern","bell"))):
            for portrait in (True,False):
                b = story(story_id)
                positions = [layout(b,i,portrait)["items"] for i in range(start,31)]
                for key in keys:
                    xs = [p[key][0] for p in positions]
                    self.assertLessEqual(max(xs)-min(xs),2)
                self.assertTrue(all(p[keys[0]][0]-p[keys[1]][0]>60 for p in positions))

    def test_transfer_and_visibility(self):
        b = story("tower")
        b["scenes"][6]["visual"] = dict(version=1,portrait=dict(
            props={"key":dict(pin=dict(x=.2,y=.4,size=.1))}))
        before = deepcopy(b)
        r = validate(b)
        self.assertEqual(b,before)
        self.assertFalse([i for i in r["issues"] if i["level"]=="error"])
        self.assertEqual(r["frames"][6]["props"]["key"]["status"],"Transferred")
        self.assertEqual(r["frames"][36]["props"]["key"]["status"],"Pinned")
        self.assertEqual(r["frames"][36]["props"]["key"]["owner"],"an")
        self.assertEqual(r["frames"][11]["props"]["key"]["status"],"Hidden")
        self.assertEqual(r["frames"][11]["props"]["key"]["owner"],"an")

    def test_invalid_board(self):
        for change,code in [(dict(actors=["ghost"]),"actor"),(dict(prop="ghost"),"prop"),
                            (dict(actors=["linh"]),"partner"),(dict(prop="star"),"continuity"),
                            (dict(state={"an":dict(pose="jump")}),"schema"),
                            (dict(state={"an":dict(gaze="mi")}),"schema"),
                            (dict(state={"an":dict(yaw=700)}),"schema")]:
            b = story("tower")
            b["scenes"][6].update(change)
            self.assertIn(code,{i["code"] for i in validate(b)["issues"]})
