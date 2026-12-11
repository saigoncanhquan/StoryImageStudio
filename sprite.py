"""Dựng phong cảnh giấy cắt và sprite nhân vật bằng Pillow."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw, ImageOps

PALETTES = {
    "dawn": ("#f9dcb4", "#fff2b9", "#cba299", "#99869a", "#476e72", "#274c51"),
    "coast": ("#bedde0", "#fff2ce", "#90b6ba", "#639a9b", "#458381", "#255e64"),
    "night": ("#303953", "#ffe5ad", "#4b5374", "#465976", "#305861", "#233f4a"),
}


@lru_cache(maxsize=32)
def backdrop(setting, size):
    w, h = size
    sky, sun, far, mid, water, land = PALETTES[setting]
    im = Image.new("RGB", size, sky)
    d = ImageDraw.Draw(im)
    x, y, r = int(w*.73), int(h*.24), int(min(size)*.09)
    d.ellipse((x-r, y-r, x+r, y+r), fill=sun)
    for layer, color in enumerate((far, mid, water, land)):
        points = [(w*i/80, h*(.43+.132*layer+.073*math.sin(i*.10+layer*2)
                              +.025*math.cos(i*.23-layer))) for i in range(81)]
        d.polygon([(0,h), *points, (w,h)], fill=color)
    for i in range(18):
        x, y = (i*137 % 997)*w/997, (.75+.03*math.sin(i))*h
        d.line((x,y,x+w*.022,y), fill=mid, width=max(1,h//500))
    return im


@lru_cache(maxsize=64)
def character(species, coat, scarf, height, flip):
    im = Image.new("RGBA", (240, 360))
    d = ImageDraw.Draw(im)
    ink, cream = "#302f38", "#ffddb5"
    d.ellipse((40,327,209,351), fill=(31,37,40,95))
    for x in (76,136):
        d.rounded_rectangle((x,277,x+30,335), 12, fill=ink)
    d.ellipse((60,163,186,305), fill=coat)
    for x in (64,143):
        if species == "fox":
            d.polygon([(x,116),(x+4,37),(x+45,94)], fill=coat)
        elif species == "rabbit":
            d.ellipse((x+4,3,x+34,120), fill=coat)
            d.ellipse((x+12,18,x+26,94), fill="#dcac9c")
        else:
            d.ellipse((x-11,65,x+41,122), fill=coat)
    d.ellipse((47,75,196,203), fill=coat)
    d.ellipse((87,143,179,193), fill=cream)
    for x in (94,156):
        d.ellipse((x,122,x+11,136),fill=ink)
        d.ellipse((x+2,123,x+5,126),fill="white")
    d.polygon([(122,150),(140,150),(131,160)], fill=ink)
    d.arc((130,152,147,174), 45,175,fill=ink,width=3)
    d.polygon([(135,192),(169,197),(188,246),(162,238)],fill=scarf)
    d.rounded_rectangle((66,187,180,211),10,fill=scarf)
    d.ellipse((55,213,87,263),fill=coat)
    im = im.resize((round(height*2/3),height),Image.Resampling.LANCZOS)
    return ImageOps.mirror(im) if flip else im


def render(job, shot, index, backgrounds):
    w,h = job["size"]
    setting = shot["setting"]
    plate = backgrounds.get(setting)
    im = (plate if plate is not None else backdrop(setting,(w,h))).copy()
    d = ImageDraw.Draw(im)
    x, y = int(w*.82),int(h*.69)
    unit = min(w,h)/400
    if shot["prop"] == "tower":
        d.polygon([(x-13*unit,y),(x+13*unit,y),(x+8*unit,y-75*unit),(x-8*unit,y-75*unit)],fill="#f3d7b8")
        d.rectangle((x-8*unit,y-86*unit,x+8*unit,y-74*unit),fill="#ffe095")
        d.polygon([(x-13*unit,y-86*unit),(x,y-98*unit),(x+13*unit,y-86*unit)],fill="#924b41")
    actors = shot["actors"]
    for j,name in enumerate(actors):
        actor = job["cast"][name]
        height = int(min(h*.49,w/(len(actors)+.4)*1.42)*(1-.07*(j%2)))
        sprite = character(**actor,height=height,flip=j==len(actors)-1)
        cx = w*((j+.5)/len(actors)+.022*math.sin(index*.59+j))
        bottom = h*(.9+.018*math.cos(index*.4+j))
        im.paste(sprite,(int(cx-sprite.width/2),int(bottom-height)),sprite)
        if j==0 and shot["prop"] != "tower":
            px,py = cx+height*.10,bottom-height*.30
            if shot["prop"]=="map":
                d.polygon([(px,py),(px+height*.15,py-6),(px+height*.13,py+height*.08),(px-3,py+height*.09)], fill="#ffe4ad",outline="#725e49")
            else:
                r=height*.042
                d.ellipse((px-r,py-r,px+r,py+r),fill="#ffdd86",outline="#4e4342",width=2)
    return im
