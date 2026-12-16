"""Các mảng cảnh ở giữa trời, đồi xa và mặt sàn Storybook."""
from math import sin, cos, pi
from random import Random
from PIL import Image, ImageDraw

from .premium import BOOK, Brush, mix, leaf

ALIASES = {"ben_ca":"wharf","dam_lau":"marsh","khu_rung":"wood",
           "khu_vuon":"bed","canh_dong":"hill"}
LAND = {"wood","gate","yard","bed","hill","post","grove","square","san_truong",
        "ngoi_nha","orchard"}
WATER = {"pier","wharf","marsh","tower","bo_song","bridge","tunnel","market",
         "cliff","lantern_room","return"}
LOCATIONS = LAND | WATER | ALIASES.keys()


def landmarks(image, place, time, seed, tree, floor, sky):
    w,h = image.size
    u = min(w,h)
    b = Brush(image,BOOK)
    draw = b.draw
    rng = Random(seed+47)
    night = time=="night"
    wall = "#56648a" if night else "#ebbb82"
    roof = "#39436a" if night else "#aa5651"
    shadow = mix(tree,"#282044",.44)
    edge = mix(wall,tree,.43)
    lit = "#ffd688" if night else "#fff4be"
    def shape(pts, color):
        b.shape([(x*w,y*h) for x,y in pts],color,False)

    def house(x,y,r,kind):
        def pts(a):
            return [(x+i*r,y+j*r) for i,j in a]
        def flat(a,c):
            draw.polygon(pts(a),c)
        def stroke(a,c,t):
            b.line(pts(a),c,r*t)
        def window(i,j,size,c):
            draw.rounded_rectangle(pts([(i-size,j-size*1.65),(i+size,j+size)]),size*r*.86,c)
            stroke([(i,j-1.55*size),(i,j+size)],edge,.015)
            stroke([(i-size,j-.42*size),(i+size,j-.42*size)],edge,.014)
        if kind in ("gate","tower"):
            flat([(-.39,0),(-.27,-1.77),(.27,-1.77),(.39,0)],wall)
            flat([(.11,0),(.09,-1.76),(.27,-1.76),(.39,0)],edge)
            for j in (-1.5,-1.41,-.16):
                stroke([(-.35,j),(0,j+.04),(.35,j)],roof,.054)
            if kind=="tower":
                flat([(-.31,-1.63),(-.31,-2),(.31,-2),(.31,-1.63)],lit)
                for i in (-.28,-.1,.09,.27):
                    stroke([(i,-1.63),(i,-2)],shadow,.028)
            else:
                for i in (-.16,0,.16):
                    window(i,-1.69,.051,lit)
            b.shape(pts([(-.46,-1.94),(-.2,-2.18),(0,-2.68),(.17,-2.23),
                         (.46,-1.94),(0,-1.89)]),roof,False)
            stroke([(-.47,-1.94),(0,-1.89),(.47,-1.94)],lit,.019)
            stroke([(0,-2.44),(0,-2.92)],shadow,.027)
            flat([(0,-2.92),(.39,-2.83),(0,-2.73)],"#e79b58")
            window(0,-1.08,.093,lit)
            window(0,-.25,.19,shadow)
            b.oval(x-.08*r,y-.23*r,.023*r,.023*r,lit)
            return
        flat([(-.62,-.02),(-.62,-.65),(0,-1.14),(.62,-.65),(.62,0)],wall)
        flat([(.62,0),(.62,-.66),(1,-.63),(1,0)],edge)
        flat([(.49,-.76),(.49,-1.22),(.66,-1.22),(.66,-.76)],roof)
        flat([(-.78,-.61),(-.03,-1.26),(.74,-1.22),(1.12,-.59),(.63,-.57),(-.03,-1.09),(-.64,-.56)],roof)
        stroke([(-.75,-.61),(-.04,-1.19),(.67,-.61)],lit,.038)
        window(0,-.18,.15,shadow)
        for i in (-.38,.38,.83):
            window(i,-.38,.105,lit)
        b.oval(x,y-.79*r,r*.119,r*.119,roof)
        if kind in ("post","san_truong"):
            b.oval(x,y-.79*r,r*.087,r*.087,lit)
            stroke([(0,-.86),(0,-.79),(.062,-.81)],shadow,.015)
            if kind=="post":
                draw.rectangle(pts([(-.26,-.63),(.26,-.44)]),roof)
                stroke([(-.22,-.61),(0,-.51),(.22,-.61)],lit,.025)

    if place in ("gate","tower"):
        if place=="gate":
            for x in (.07,.93):
                house(x*w,h*.566,.118*u,"gate")
            # Trụ đứng hai bên, vòm khuất dần sau hai vai.
            for x in (.196,.804):
                house(x*w,.687*h,.202*u,"gate")
            draw.rounded_rectangle((.249*w,.453*h,.751*w,.84*h),.132*u,edge)
            draw.rounded_rectangle((.293*w,.482*h,.707*w,.853*h),.12*u,shadow)
            for i in range(17):
                x = (.30+i*.025)*w
                b.line([(x,.62*h),(x,.752*h)],mix(edge,shadow,.79),.004*u)
            draw.line((w*.5,.49*h,w*.5,.75*h),tree,round(u*.009))
        else:
            shape([(-.1,.76),(.15,.51),(.39,.65),(.74,.73),(1.1,.52),(1,.89),(0,.95)],tree)
            house(.22*w,.664*h,.21*u,"tower")
            house(.82*w,.661*h,.134*u,"yard")
        for j in range(5):
            y = h*(.693+.052*j+.003*j*j)
            b.shape([(0,y),(w*.52,y-.009*h),(w,y),(w,1.16*h),(0,1.16*h)],
                    mix(shadow,wall,.34+j*.074),False)
            b.line([(0,y),(w*.5,y-.008*h),(w,y)],edge,u*.006)
            for i in range(6):
                x = (i+(j%2)*.5)*w/5
                b.line([(x,y),(x+(x-w*.5)*.08,y+.061*h)],mix(edge,shadow,.39),u*.004)
    if place in ("yard","ngoi_nha","post","san_truong","square","market","wharf","pier"):
        if place in ("wharf","pier"):
            for i in range(4 if place=="wharf" else 1):
                house((.07+.087*i)*w,.538*h,u*(.093-.007*i),"yard" if place=="wharf" else "tower")
        else:
            for i in range(5):
                house((.09+.20*i)*w,.605*h,u*rng.uniform(.086,.147),"yard")
            if place not in ("square","market"):
                house((.68 if place=="ngoi_nha" else .25)*w,.693*h,
                      (.288 if place=="san_truong" else .25)*u,place)
            if place in ("square","market","ngoi_nha"):
                floor = mix(roof,wall,.35)
            else:
                floor = mix(wall,tree,.44)
            draw.rectangle((0,.697*h,w,h),floor)
            for i in range(11):
                y = (.70+.012*i+.0021*i*i)*h
                draw.line((0,y,w,y),mix(floor,tree,.24),max(1,round(.004*u)))
            if place in ("square","market","san_truong"):
                for i in range(24):
                    x = w*i/23
                    y = h*(.139+.095*sin(pi*i/23))
                    b.line([(x,y),(x+w/22,y+.013*h*cos(i*pi/23))],tree,.003*u)
                    draw.polygon([(x,y),(x+w/27,y),(x+w/48,y+.052*u)],
                                 [lit,roof,"#df9e63","#6daba0"][i%4])
            if place=="market":
                for x in (0,w*.8):
                    draw.rectangle((x,.509*h,x+.181*w,.718*h),edge)
                    for i in range(7):
                        a=x+i*w*.03
                        draw.polygon([(a,.416*h),(a+.03*w,.416*h),(a+.044*w,.542*h),(a,.542*h)],
                                     lit if i%2 else roof)

    if place in ("grove","orchard","wood","bed","hill","yard","bo_song"):
        if place in ("hill","bed","bo_song"):
            shape([(-.2,.69),(.22,.55),(.64,.69),(1.1,.51),(1.1,.98),(-.1,.98)],mix(tree,floor,.66))
            shape([(-.2,.72),(.37,.73),(1.1,.63),(1.1,1.3),(-.1,1.3)],floor)
            if place=="bed":
                house(.78*w,.57*h,.13*u,"yard")
        if place in ("wood","grove","orchard","bo_song"):
            for i in range(9):
                x = (.032+i*.116)*w
                if place in ("wood","bo_song") and .19*w<x<.81*w:
                    continue
                r = u*(.13+.047*sin(i+4))
                y = h*.683
                b.limb((x,y),(x-.15*r,y-r),(x+.16*r,y-2*r),(.135*r,.072*r),tree)
                for k in range(17):
                    a = k*2.4
                    cx,cy=x+cos(a)*r*.72,y-2*r+sin(a)*r*.59
                    b.oval(cx,cy,r*.46,r*.39,mix(tree,floor,.25+sin(k)*.23))
                    if place in ("orchard","grove"):
                        b.oval(cx,cy+.21*r,r*.076,r*.083,"#993c59" if place=="orchard" else "#e67656")
        for i in range(200 if place=="bed" else 86):
            a = rng.random()
            x = (a*.38 if i%2 else 1-a*.38)*w
            y = h*rng.uniform(.723,.996)
            r = u*(y/h-.60)*rng.uniform(.016,.058)
            color = rng.choice((lit,"#ec925d","#ecaf9a","#ffeacf")) if not night else "#84a7b1"
            b.line([(x,y),(x+r,y-r*3)],tree,max(1,r*.26))
            for k in range(5):
                b.oval(x+r+r*cos(k*1.256),y-r*3+r*sin(k*1.256),r*.72,r*.72,color)
            b.oval(x+r,y-r*3,r*.59,r*.59,"#e79546")

    if place in ("bridge","cliff","tunnel","return","marsh"):
        if place=="bridge":
            for i in range(4):
                x = i*w*.25
                draw.arc((x,.46*h,x+w*.25,.83*h),180,360,edge,round(.032*u))
            draw.rectangle((0,.435*h,w,.497*h),wall)
        if place in ("cliff","tunnel"):
            shape([(-.2,-.3),(.173,-.07),(.23,.36),(.118,.59),(.32,.81),(-.3,.92)],tree)
            if place=="tunnel":
                shape([(-.1,-.2),(1.2,-.26),(1,.91),(.82,.79),(.69,.28),(.26,.22),(.02,.5)],shadow)
        if place=="return":
            shape([(-.2,.67),(.43,.74),(1.1,.62),(1.1,1.4),(-.2,1.4)],mix(wall,lit,.31))
            for i in range(32):
                x,y = rng.random()*w,rng.uniform(.78,.996)*h
                b.oval(x,y,u*.014,u*.006,lit)
        if place=="marsh":
            for i in range(85):
                x = (.0019*i if i%2 else 1-.0019*i)*w
                y = h*(.76-.067*sin(i))
                leaf(draw,x,y,-1.55+rng.uniform(-.4,.4),rng.uniform(.06,.22)*u,tree)
    if place=="lantern_room":
        for x in (0,.18,.8,.99):
            draw.rectangle((x*w,0,x*w+.045*w,h),shadow)
        for y in (.1,.61,.66):
            draw.rectangle((0,y*h,w,y*h+.022*h),roof)
        draw.rectangle((0,.68*h,w,h),mix(roof,wall,.26))
        for x in (.139,.882):
            b.line([(x*w,0),(x*w,.23*h)],shadow,.006*u)
            b.oval(x*w,.26*h,.039*u,.061*u,lit,True)
    # Vệt màu trong và phản sáng ở mép cảnh.
    glaze = ImageDraw.Draw(image,"RGBA")
    for i in range(95):
        x,y = rng.uniform(-.04,1.04)*w,rng.uniform(.72,1.03)*h
        r = u*rng.uniform(.007,.064)
        glaze.ellipse((x-r,y-r*.11,x+r,y+r*.11),(250,213,131,17))
    for i in range(45):
        x = rng.uniform(-.013,.16)*w
        if i%2:
            x = w-x
        leaf(draw,x,h*1.015,rng.uniform(-2.5,-.6),u*rng.uniform(.06,.16),mix(tree,floor,rng.random()*.6))


def atmosphere(image, time, weather, lighting, light):
    w,h = image.size
    strength = {"warm":42,"cool":29,"night":21}.get(lighting,18)
    wash = Image.linear_gradient("L").rotate(-90 if light=="left" else 90)
    mask = wash.point(lambda v: strength*v/255).resize(image.size)
    image.paste("#ffc178" if time!="night" and lighting!="cool" else "#6d91c4",(0,0,w,h),mask)
    if weather in ("fog","mist","foggy"):
        image.paste("#abbcca",(0,0,w,h),Image.new("L",(w,h),43))
    if weather in ("rain","rainy"):
        draw = ImageDraw.Draw(image,"RGBA")
        rng = Random(41)
        for _ in range(320):
            x,y = rng.random()*w,rng.random()*h
            draw.line((x,y,x-5,y+24),(211,239,255,62),2)
