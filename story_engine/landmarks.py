"""Cảnh nền LITE cho các địa điểm mẫu khi chưa có ảnh tham chiếu."""
from functools import lru_cache
from random import Random
from PIL import ImageDraw
import production


@lru_cache(maxsize=6)
def scenery(location,tone,size,seed):
    image = production.scenery(location,tone,size,seed)
    if location not in ("wood","gate","pier","wharf","tower","marsh"):
        return image
    image = image.copy()
    w,h = size
    d = ImageDraw.Draw(image,"RGBA")
    rng = Random(seed)
    unit = min(w,h)
    if location=="wood":
        for layer,color,shade in [(0,"#688985","#527675"),(1,"#386463","#295051")]:
            for i in range(22):
                x = (i+rng.random())*w/21
                y = h*(.52+layer*.135+rng.random()*.07)
                height = h*(.13+abs(x/w-.5)*.48+rng.random()*.18)
                width = height*.2
                d.rectangle((x-width*.14,y-height*.5,x+width*.14,y),"#5F4742")
                for j in range(3):
                    r = width*(.6+j*.2)
                    top = y-height*(1-j*.2)
                    bottom = top+height*.46
                    d.polygon([(x,top),(x-r,bottom),(x,bottom-r*.26),(x+r,bottom)],color)
                    d.polygon([(x,top),(x,bottom-r*.26),(x+r,bottom)],shade)
        for i in range(42):
            x,y = rng.random()*w,h*rng.uniform(.38,.68)
            r = unit*.0027
            d.ellipse((x-r,y-r,x+r,y+r),(255,231,136,185))
    if location in ("pier","wharf","marsh"):
        d.rectangle((0,h*.56,w,h*.8),"#528591" if tone!="night" else "#345272")
        for i in range(220):
            x,y = rng.random()*w,h*rng.uniform(.56,.76)
            d.line((x,y,x+rng.random()*.058*w,y),(252,222,168,96),max(1,h//640))
        if location=="marsh":
            for i in range(126):
                x = w*(rng.random()**2*.31)
                if i%2:
                    x=w-x
                y = h*rng.uniform(.6,.74)
                tip = y-unit*rng.uniform(.045,.29)
                dx = unit*rng.uniform(-.035,.035)
                d.line((x,y,x+dx,tip),"#859468",max(1,int(unit*.004)))
                d.line((x+dx,tip,x+dx*1.2,tip-unit*.045),"#D59D60",max(2,int(unit*.009)))
        else:
            for x,y,k in [(.22*w,.615*h,.09*unit),(.81*w,.58*h,.065*unit)]:
                d.polygon([(x-k,y-k*.28),(x+k,y-k*.28),(x+k*.68,y),(x-k*.75,y)],"#874643")
                d.line((x,y,x,y-k*1.74),"#694138",max(2,int(k*.036)))
                d.polygon([(x-k*.07,y-k*1.71),(x-k*.07,y-k*.38),(x-k*.86,y-k*.38)],"#FFF0C1")
                d.polygon([(x+k*.06,y-k*1.45),(x+k*.06,y-k*.38),(x+k*.64,y-k*.38)],"#E28B5A")
    if location in ("gate","tower"):
        x,y,r = w*.73,h*.69,unit*.112
        d.rectangle((x-r,y-3*r,x+r,y),"#E9C89A")
        d.rectangle((x+.42*r,y-3*r,x+r,y),"#AD7163")
        d.rounded_rectangle((x-.52*r,y-r*1.36,x+.22*r,y+.4*r),r*.34,"#285260")
        d.rectangle((x-r*1.1,y-3.13*r,x+r*1.1,y-2.9*r),"#613C46")
        d.rectangle((x-r*.82,y-4.2*r,x+r*.82,y-3.13*r),"#FBB556")
        for i in (-.8,0,.8):
            d.line((x+i*r,y-4.2*r,x+i*r,y-3.1*r),"#6D4450",max(3,int(r*.12)))
        d.polygon([(x-1.2*r,y-r*4.1),(x,y-r*5.1),(x+1.2*r,y-r*4.1)],"#AB464A")
    return image
