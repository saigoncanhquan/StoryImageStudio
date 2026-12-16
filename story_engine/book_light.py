"""Lớp sáng ấm di động. Giữ đúng alpha trong LiveLayers."""
from functools import lru_cache
from PIL import Image, ImageChops


@lru_cache(12)
def falloff(size, peak):
    mask = Image.radial_gradient("L").point(lambda p: peak*max(0,1-p/176)**2)
    return mask.resize(size,Image.Resampling.BILINEAR)


def source(size, xy, length, kind, night):
    x,y = xy
    w,h = size
    radius = round(min(min(w,h)*.83,length*(4.1 if kind=="lantern" else 2.2)))
    radius = max(4,radius)
    l,t = max(0,x-radius),max(0,y-radius)
    r,b = min(w,x+radius),min(h,y+radius)
    if r<=l or b<=t:
        return None
    peak = (114 if night else 76) if kind=="lantern" else 67
    side = 2*radius
    mask = falloff((side,side),peak).crop((l-x+radius,t-y+radius,r-x+radius,b-y+radius))
    floor = Image.new("L",mask.size)
    a = max(2,round(radius*.65))
    v = max(y,round(h*.879))
    floor.paste(falloff((2*a,max(1,a//2)),round(peak*.57*max(0,1-(v-y)/radius))),
                (x-l-a,v-t-a//4))
    mask = ImageChops.screen(mask,floor)
    layer = Image.new("RGBA",mask.size,"#ffb650" if kind=="lantern" else "#ffdc78")
    layer.putalpha(mask)
    return layer,(l,t)


def finish(draw, kind):
    if kind=="lantern":
        for x in (39,113):
            draw.line((x,52,x,128),"#7b3640",7)
            draw.line((x+2,52,x+2,128),"#ffd077",2)
        draw.polygon([(79,62),(89,89),(85,105),(74,105),(69,91)],"#fffbd9")
        draw.line((54,25,62,12,77,7,91,10),"#ffda81",3)
    elif kind=="key":
        draw.line((81,86,81,148),"#a45534",5)
        draw.ellipse((65,67,92,79),"#a6593c")
        draw.ellipse((68,68,89,73),"#ffe097")
    elif kind=="bell":
        draw.arc((32,28,127,139),290,360,"#bd673c",9)
        draw.line((32,103,127,103),"#ec8739",5)
        draw.line((37,92,123,92),"#fff1a6",3)
