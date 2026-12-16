"""Kiểm chứng GLB CC0 đã tải theo examples/pack41.json và xuất registry độc lập."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import shutil

from PIL import Image, ImageFilter, ImageOps
from dependencies import godot_binary
from paths import PathManager, SOURCE_ROOT

HUMAN = dict(look=("Idle", 0), step=("Walking_A", 4), run=("Running_A", 5),
             sit=("Sit_Floor_Idle", 0), kneel=("PickUp", 11), point=("Interact", 9),
             hug=("Cheer", 8), talk=("Interact", 5), listen=("Idle", 14), take=("PickUp", 15),
             reach=("Interact", 12), carry=("Use_Item", 8), cheer=("Cheer", 13),
             fear=("Dodge_Backward", 5), surprise=("Hit_A", 4), hide=("Sit_Floor_Down", 15))
ANIMAL = dict(look=("Idle", 0), step=("Walk", 4), run=("Gallop", 6), listen=("Idle_2", 14),
              surprise=("Idle_HitReact_Right", 4), fear=("Idle_HitReact_Left", 5),
              hide=("Idle_2_HeadLow", 6), cheer=("Gallop_Jump", 9))
# Loại, tên, màu nhận diện LITE, tỷ lệ mô hình, góc xoay.
CATALOG = {
    "knight": ("human", "Hiệp sĩ", "#687794", 1.05, 0),
    "rogue": ("human", "Lữ khách", "#523744", 1.1, 0),
    "mage": ("fantasy", "Pháp sư", "#6864b4", .94, 0),
    "fox": ("animal", "Cáo đỏ", "#de6824", .65, 0),
    "deer": ("animal", "Hươu", "#bc8256", .49, 0),
    "husky": ("animal", "Chó tuyết", "#697083", .67, 0),
    "crown": ("prop", "Vương miện", "", 2.3, 30),
    "key1": ("prop", "Chìa khóa", "", 2.2, 60),
    "chest_closed": ("prop", "Rương", "", 2, 34),
    "book1_closed": ("prop", "Sách", "", 2.2, 55),
}


def profile_for(key, file):
    kind, name, coat, scale, yaw = CATALOG[key]
    if kind == "prop":
        return dict(name=name, image=key+".png", kind=key)
    beast = kind == "animal"
    prefix = "AnimalArmature|" if beast else ""
    actions = ANIMAL if beast else HUMAN
    bones = {"head":"Head"} if beast else {"head":"head","hand":"handslot.r","left":"handslot.l"}
    poses = {k:dict(clip=prefix+clip, frame=f) for k,(clip,f) in actions.items()}
    if key=="deer":
        poses["hide"]["clip"] = prefix+"Idle_Headlow"
    poses["hide" if beast else "hug"]["turn"] = 38 if beast else 65
    return dict(name=name, species=key if beast else kind, appearance=name, coat=coat, scarf="#e6b347",
                outfit="Nguyên bản", scale=1, build=1, rig="quaternius-v1" if beast else "kaykit-v1",
                model=file, model_scale=scale, model_yaw=yaw, adapter=dict(poses=poses, bones=bones),
                animations={clip:poses[action]["clip"] for action,(clip,_) in actions.items()})


def build(source, dest):
    binary, _ = godot_binary()
    dest.mkdir(parents=True, exist_ok=False)
    entries, cast, frames = [], {}, []
    for item in json.loads((SOURCE_ROOT/"examples/pack41.json").read_text(encoding="utf8")):
        file = item["file"]
        key = Path(file).stem.lower()
        kind, _, _, scale, yaw = CATALOG[key]
        data = (source/file).read_bytes()
        blob = hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        if len(data)!=item["size"] or blob!=item["git_blob"]:
            raise ValueError(f"Sai nội dung {file}")
        shutil.copyfile(source/file, dest/file)
        profile = profile_for(key, file)
        caps = ["image"] if kind=="prop" else ["model","animation",*profile["adapter"]["poses"]]
        if kind!="prop":
            caps.append("quadruped" if kind=="animal" else "humanoid")
        entries.append(dict(id=key,type=kind,version="1.1",license=item["license"],source=item["url"],
                            capabilities=caps,metadata={"sha256":hashlib.sha256(data).hexdigest()},profile=profile))
        cast[key] = dict(profile, model=str(dest/file), model_scale=scale, model_yaw=yaw)
        frames.append(dict(setting="day",actors=[key],placement={key:dict(pose="look",variant="base",yaw=24 if kind!="prop" else 0)},
                           prop="",direction=dict(style="storybook")))
        if key in ("key1","book1_closed"):
            frames[-1]["placement"][key].update(preview_offset=[0,1.12,0],preview_tilt=70 if key=="key1" else 0)
    job = dict(cast=cast,frames=frames,environments=dict(day={}),size_px=[512,512],output=str(dest),
               match_light=True,transparent=True,msaa=4)
    path = dest/"job.json"
    path.write_text(json.dumps(job), encoding="utf8")
    subprocess.run([str(binary),"--path",str(SOURCE_ROOT/"godot"),"--rendering-method","gl_compatibility",
                    "--log-file",str(dest/"render.log"),"--",str(path)],timeout=120,check=True,
                   env=PathManager().godot_environment(dest))
    sheet = Image.new("RGB",(1200,480),"#a7bdcb")
    for i, entry in enumerate(entries):
        with Image.open(dest/f"{i+1:03}.png") as frame:
            box = frame.getbbox()
            print(entry["id"],box)
            if not box or min(box[:2])<=0 or max(box[2:])>=512:
                raise ValueError(f"Lớp trống hoặc chạm mép {entry['id']}")
            if entry["type"] == "prop":
                prop = frame.crop(box)
                if entry["id"]=="key1":
                    # Viền sáng để chìa khóa đồng không chìm trên nền gỗ hoặc đá tối.
                    prop = ImageOps.expand(prop,5)
                    rim = Image.new("RGBA",prop.size,"#FFD373")
                    rim.putalpha(prop.getchannel("A").filter(ImageFilter.MaxFilter(11)))
                    prop = Image.alpha_composite(rim,prop)
                prop.save(dest/entry["profile"]["image"])
            thumb = frame.resize((240,240),Image.Resampling.LANCZOS)
            sheet.paste(thumb,(i%5*240,i//5*240),thumb)
    sheet.save(dest/"preview.jpg", quality=94)
    manifest = dest/"manifest.json"
    manifest.write_text(json.dumps(dict(version=1,assets=entries),ensure_ascii=False,indent=2),encoding="utf8")
    from story_engine.registry import Registry
    Registry(manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    build(args.source.resolve(),args.dest.resolve())
