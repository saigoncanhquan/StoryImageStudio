"""Ảnh mẫu Sprite trên worker, cache RAM dùng chung giữa các cửa sổ."""
from functools import lru_cache
from io import BytesIO
import json
from time import perf_counter

from PIL import Image, ImageOps

from story_engine.art import art_finish
from story_engine.lite import sprite_actor
from story_engine.schema import POSES, EMOTIONS
from .render_adapter import render_draft


def png(image):
    data = BytesIO()
    image.save(data,format="PNG",compress_level=1)
    return data.getvalue()


@lru_cache(maxsize=512)
def thumbnail(profile_key, pose, expression, gaze, yaw, mirror, style):
    # Chuỗi JSON chuẩn hóa chứa cả màu, dáng người, biến thể và loài.
    actor = sprite_actor(json.loads(profile_key),dict(
        pose=pose,expression=expression,gaze=gaze,yaw=yaw),style,thumbnail=True)
    actor = actor.crop(actor.getchannel("A").getbbox())
    actor.thumbnail((132,146),Image.Resampling.LANCZOS)
    actor = art_finish(actor,style)
    if mirror:
        actor = ImageOps.mirror(actor)
    return png(actor)


def gallery(profile,placement,mirror,style):
    key = json.dumps(profile,sort_keys=True,separators=(",",":"))
    values = {k:placement[k] for k in ("pose","expression","gaze","yaw")}
    output = {}
    for field,options in (("pose",POSES["enum"]),("expression",EMOTIONS["enum"])):
        if field=="expression" and style=="storybook-premium" and abs(values["yaw"])>100:
            continue
        seen = set()
        for value in dict.fromkeys([values[field],*options]):
            config = values | {field:value}
            image = thumbnail(key,**config,mirror=mirror,style=style)
            if image not in seen:
                output[field,value] = image
                seen.add(image)
    return output


def character_frame(root,board,side,sid,request):
    name,layout = request
    data,objects,warnings,layers,cast,shot,audit = render_draft(
        root,board,side,sid,layout,live=True,inspect_actor=True)
    placement = shot["placement"][name]
    profile = cast[name]
    profile = profile | profile.get("variants",{}).get(placement["variant"],{})
    if profile.get("sprites"):
        raise ValueError("Vai dùng ảnh sprite nhập ngoài. Chưa xác minh bộ tư thế này.")
    transform = layout.get("actors",{}).get(name,{})
    mirror = transform.get("mirror",False)
    before = thumbnail.cache_info()
    start = perf_counter()
    choices = gallery(profile,placement,mirror,board["style"])
    elapsed = perf_counter()-start
    after = thumbnail.cache_info()
    key = ("actors",name)
    parts = []
    for layer,owner,pixels,(w,h),(x,y) in layers:
        if owner==key and objects.get(layer)==(x,y,w,h):
            parts.append((Image.frombytes("RGBA",(w,h),pixels),x,y))
    left = min(x for _,x,_ in parts)
    top = min(y for _,_,y in parts)
    right = max(x+im.width for im,x,_ in parts)
    bottom = max(y+im.height for im,_,y in parts)
    neutral = Image.new("RGBA",(right-left+16,bottom-top+16),"#e8e8e8")
    for im,x,y in parts:
        neutral.alpha_composite(im,(x-left+8,y-top+8))
    neutral.thumbnail((500,500),Image.Resampling.LANCZOS)
    width,height = (540,960) if side=="portrait" else (960,540)
    for (group,item),(x,y,w,h) in objects.items():
        if group=="actors" and (x<width*.05 or y<height*.05 or
                                x+w>width*.95 or y+h>height*.95):
            warnings.append(f"{item} vượt vùng an toàn 5%")
        if group=="props":
            for role,points in audit["sockets"].items():
                if "eyes" in points:
                    u,v = points["eyes"]
                    if x-w*.45<=u<=x+w*1.45 and y-h*.45<=v<=y+h*1.45:
                        warnings.append(f"{item} gần mắt {role}")
    return dict(scene=data,solo=png(neutral),choices=choices,placement=placement,
                sockets=audit["sockets"][name],warnings=warnings,objects=objects,
                mirror=mirror,metrics=dict(seconds=elapsed,hits=after.hits-before.hits,
                                           misses=after.misses-before.misses))
