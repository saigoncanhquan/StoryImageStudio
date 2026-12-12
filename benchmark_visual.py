"""Nghiệm thu hai truyện và tạo bảng kiểm duyệt không chữ."""
import argparse
from pathlib import Path
from PIL import Image, ImageOps

from story_engine.director import read
from story_engine.project import Project, write_json, local
from story_engine.registry import Registry
from story_engine.scenes import fingerprint

STORIES = Path(__file__).parent/"examples"/"stories"


def sheet(files, dest, columns, portrait=False):
    size = (180,320) if portrait else (352,198)
    w,h = size[0]+4,size[1]+4
    page = Image.new("RGB",(w*columns,h*((len(files)+columns-1)//columns)),"#242532")
    for i,path in enumerate(files):
        with Image.open(path) as im:
            page.paste(ImageOps.fit(im.convert("RGB"),size,Image.Resampling.LANCZOS),
                       (i%columns*w+2,i//columns*h+2))
    page.save(dest,quality=94)


def frame(project,orientation,sid):
    return local(project.root,project.data["outputs"][orientation][sid]["file"])


def stories(root,before,settings,registry):
    metrics = {}
    for name in ("lantern","tower"):
        board = read(STORIES/(name+".json"))
        if registry:
            ids = ({"mi":"deer","bac":"husky","nau":"fox"} if name=="lantern" else
                   {"an":"knight","linh":"rogue","tien_may":"mage"})
            bindings = {"characters."+role:key for role,key in ids.items()}
            if name=="tower":
                bindings["props.key"]="key1"
            project = registry.create(root/name,board,bindings,**settings)
        else:
            project = Project.create(root/name,board,**settings)
        for portrait in (False,True):
            run = project.render(portrait,timeout=1800)
            side = run["orientation"]
            assert run["ready"]==[s["id"] for s in board["scenes"]]
            metrics[name+"-"+side] = dict(seconds=run["seconds"],settings=run["settings"],
                sheet=run["sheet"],frames=len(run["ready"]),near=run["near"],
                warnings={a["scene"]:a["warnings"] for a in run["report"]["layout"] if a["warnings"]})
            write_json(root/"results.json",metrics)
            print(name,side,run["seconds"],flush=True)
            if before and name=="lantern":
                old = Project.load(before)
                if fingerprint(old.data["storyboard"])!=fingerprint(project.data["storyboard"]):
                    raise ValueError("Storyboard đối chứng không trùng.")
                files = [frame(p,side,sid) for sid in run["ready"] for p in (old,project)]
                sheet(files,root/f"compare-{side}.jpg",10 if portrait else 6,portrait)


def studio(root,registry):
    board = read(STORIES/"tower.json")
    board["scenes"] = []
    board["locations"] = {"pier":board["locations"]["pier"]}
    groups = {}
    def add(group,lead="an",action="look",camera="medium",partner=None,prop=None,light="soft",**state):
        actors = [lead,partner] if partner else [lead]
        sid = f"s{len(board['scenes'])+1:03}"
        scene = dict(id=sid,caption=group,location="pier",actors=actors,action=action,
                     duration=2,camera=camera,lighting=light,state={lead:state})
        if prop:
            scene["prop"]=prop
        board["scenes"].append(scene)
        groups.setdefault(group,[]).append(sid)
    if registry:
        keys = [key for key,(group,*_) in registry.entries.items() if group=="characters"]
        board["characters"] = {key:key for key in keys}
        if not keys:
            raise ValueError("Manifest không có nhân vật.")
        for key in keys:
            for angle in (0,45,90,135,180,225,270,315):
                add("turnaround",key,yaw=angle,gaze="front")
        project = registry.create(root/"studio",board,engine="hybrid",ai="offline")
    else:
        board["characters"]["mi"] = read(STORIES/"lantern.json")["characters"]["mi"]
        for key in board["characters"]:
            add("characters",key,gaze="front")
        for key in ("mi","linh"):
            for mood in ("neutral","happy","worried","afraid","surprised","sad","determined"):
                add("expressions",key,camera="close_up",expression=mood)
            for action in ("walk","run","sit","kneel","talk","listen","point","hide","fear","surprise","celebrate","look"):
                add("poses",key,action,expression={"fear":"afraid","surprise":"surprised","celebrate":"happy"}.get(action,"neutral"))
        for light in ("soft","warm","cool","night"):
            add("lighting","linh",light=light,gaze="front",expression="neutral")
        for act in ("take","carry","give","face","talk","hug"):
            add("interactions","an",act,"two_shot","linh","key" if act in ("take","carry","give") else None)
        board["source"]="\n".join(s["caption"] for s in board["scenes"])
        project = Project.create(root/"studio",board,engine="sprite",ai="offline")
    run = project.render(timeout=900)
    for group,ids in groups.items():
        sheet([frame(project,"wide",sid) for sid in ids],root/(group+".jpg"),
              {"turnaround":4,"poses":4,"expressions":7,"interactions":3}.get(group,2))
    write_json(root/"sheets.json",dict(groups=groups,seconds=run["seconds"],layout=run["report"]["layout"]))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--before",type=Path)
    parser.add_argument("--manifest",type=Path)
    parser.add_argument("--sheets",action="store_true")
    parser.add_argument("--ai",default="offline",choices=["offline","sdxs","sdxs-cuda","lightning4"])
    args=parser.parse_args()
    args.out.mkdir(parents=True)
    pack = Registry(args.manifest) if args.manifest else None
    if args.sheets:
        studio(args.out,pack)
    else:
        stories(args.out,args.before,dict(engine="hybrid" if pack else "sprite",ai=args.ai),pack)
