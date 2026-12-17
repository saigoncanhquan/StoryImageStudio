"""Nét, mảng và lớp minh họa dùng chung cho Sprite và bản nháp."""
from functools import lru_cache
from math import sin, cos, pi, hypot
from random import Random

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageOps

BOOK = "storybook-premium"
TOON = "cartoon-premium"
CUT = "paper-cut-premium"
STYLES = (BOOK, TOON, CUT)


def mix(a, b, t):
    a, b = [ImageColor.getrgb(x) if isinstance(x, str) else x for x in (a, b)]
    return tuple(round(x + (y-x)*t) for x, y in zip(a, b))


@lru_cache(6)
def grain(size, strength):
    # Không phụ thuộc thứ tự lô hoặc trạng thái ngẫu nhiên toàn cục.
    noise = Image.frombytes("L", size, Random(927).randbytes(size[0]*size[1]))
    return noise.point(lambda x: 128+(x-128)*strength)


def texture(im, style):
    if style == TOON:
        return im
    mask = grain(im.size, .086 if style == CUT else .055)
    rgb = ImageChops.add(im.convert("RGB"), Image.merge("RGB", (mask,)*3), offset=-128)
    if im.mode == "RGBA":
        rgb.putalpha(im.getchannel("A"))
    return rgb


def curve(points, closed=False, steps=8):
    """Nội suy Catmull–Rom qua các điểm điều khiển."""
    seq = ([points[-1]] + points + points[:2] if closed
           else [points[0]] + points + [points[-1]])
    out = []
    for a, b, c, d in zip(seq, seq[1:], seq[2:], seq[3:]):
        for i in range(steps):
            t = i/steps
            out.append(tuple(q+.5*t*(r-p+t*(2*p-5*q+4*r-s+t*(3*(q-r)+s-p)))
                             for p, q, r, s in zip(a, b, c, d)))
    return out + [points[0] if closed else points[-1]]


class Brush:
    def __init__(self, image, style, scale=1):
        self.draw = ImageDraw.Draw(image)
        self.scale = scale
        self.style = style
        self.width = {BOOK: 3, TOON: 6, CUT: 2}[style]
        self.ink = "#322239" if style == TOON else "#573643"

    def xy(self, points):
        return [(round(x*self.scale), round(y*self.scale)) for x, y in points]

    def line(self, points, fill, width=3):
        self.draw.line(self.xy(curve(points)), fill, max(1, round(width*self.scale)), joint="curve")

    def shape(self, points, fill, edge=True, smooth=True):
        path = self.xy(curve(points, True, 5) if smooth else points)
        if self.style == CUT and edge:
            off = round(6*self.scale)
            self.draw.polygon([(x+off, y+off*2) for x, y in path], mix(fill, "#271c38", .54))
        self.draw.polygon(path, fill)
        if edge:
            color = {BOOK: mix(fill, self.ink, .57), TOON: self.ink,
                     CUT: mix(fill, "#fff5ce", .62)}[self.style]
            self.draw.line(path+[path[0]], color, max(1, round(self.width*self.scale)), joint="curve")

    def oval(self, x, y, rx, ry, fill, edge=False):
        self.draw.ellipse(self.xy([(x-rx,y-ry),(x+rx,y+ry)]), fill,
                          self.ink if edge else None, max(1,round(self.width*self.scale)))

    def limb(self, start, joint, end, radii, color):
        path = curve([start, joint, end])
        sides = [[], []]
        for i,(x,y) in enumerate(path):
            a,b = path[max(0,i-1)],path[min(len(path)-1,i+1)]
            dx,dy = b[0]-a[0],b[1]-a[1]
            r = (radii[0]+(radii[1]-radii[0])*i/(len(path)-1))/max(.1,hypot(dx,dy))
            for side,sign in zip(sides,(-1,1)):
                side.append((x+sign*dy*r,y-sign*dx*r))
        self.shape(sides[0]+sides[1][::-1],color,True,False)
        self.line(sides[0][2:-1],mix(color,"#ffefc3",.38),4)


def actor(profile, state, style, thumbnail=False):
    scale = .6 if thumbnail else 2
    im = Image.new("RGBA", (int(600*scale),int(720*scale)))
    brush = Brush(im,style,scale)
    shape,oval,line = brush.shape,brush.oval,brush.line
    ink = brush.ink
    pose,mood = state["pose"],state["expression"]
    coat,scarf = profile["coat"],profile["scarf"]
    species = profile["species"]
    elf = species == "fantasy"
    human = species in ("human","fantasy")
    fox,rabbit = species=="fox",species=="rabbit"
    back = abs(state["yaw"])>100
    side = 65<=abs(state["yaw"])<=100
    front = state["gaze"]=="front" and not side
    skin = "#ffcea1" if human else coat
    hair = "#ffcd63" if elf else mix(coat,"#291930",.71)
    cream = "#ffefcd"
    shade = mix(coat,"#30203e",.34)
    dark = mix(scarf,"#421936",.37)
    gold = "#ffda73"
    crouch = {"sit":91,"kneel":62,"take":67,"hide":48,"fear":15}.get(pose,0)
    cx = 300+{"run":32,"step":13,"listen":12,"hide":-14,"fear":-19,"take":29,"hug":7}.get(pose,0)
    book = style == BOOK
    if book:
        from . import book_acting as acting
        crouch, lean, tilt = acting.stance(state)
        cx = 300+lean
        bun = human and not elf and profile["name"].casefold()=="linh"
    cy = (297 if rabbit else 267)+crouch
    if style==TOON:
        cy += 8
    chin = cy+99
    hip = 519+crouch
    sleeve = 24 if human else 26
    if fox:
        shape([(254,534),(175,450),(133,390),(69,354),(79,450),(128,519),(229,565)],coat)
        shape([(70,355),(133,391),(146,435),(112,422),(111,450),(82,447)],cream,False,False)
    if elf:
        for s in (-1,1):
            shape([(300,hip-60),(300+s*128,hip-204),(300+s*215,hip-236),
                   (300+s*166,hip-120),(300+s*204,hip-92),(300+s*101,hip-26)],"#97dbc9")
            line([(300+s*77,hip-65),(300+s*118,hip-123),(300+s*194,hip-215)],cream,4)
    if human and not elf:
        shape([(232,chin),(370,chin),(419,hip-45),(449,hip+40),(307,hip+53),
               (154,hip+34),(195,hip-58)],shade)
    if book:
        acting.legs(brush,pose,hip,coat,human,shade)
        arms = acting.arms(state,chin-21,hip,lean)
        for arm in arms:
            if arm[0]:
                acting.sleeve(brush,arm,coat,scarf,skin,human,pose=="point")
    else:
        for s in (-1,1):
            x = 300+s*47
            toe = x+s*{"step":48,"run":85,"sit":54,"kneel":38,"take":46}.get(pose,7)
            y = 635-(58 if pose=="run" and s<0 else 0)
            knee = (x+s*(51 if crouch>55 else 10),min(594,hip+58))
            shoe = "#503147" if human else shade
            brush.limb((x,hip-34),knee,(toe,y),(36,25),shade if human else coat)
            shape([(toe-29,y-18),(toe+22,y-19),(toe+29,y-1),(toe+53,y+10),
                   (toe+48,y+30),(toe-27,y+31),(toe-33,y+13)],shoe)
            line([(toe-23,y+22),(toe+12,y+24),(toe+43,y+20)],mix(shoe,cream,.44),4)
            if human:
                line([(toe-25,y-11),(toe,y-7),(toe+21,y-11)],gold,5)

    # Gấu áo choàng, lớp lót và viền áo.
    top = chin-21
    shape([(218,top+28),(263,top-9),(344,top-8),(384,top+31),
           (397,hip-45),(416,hip+12),(343,hip+33),(243,hip+29),(187,hip+11),(205,hip-44)],coat)
    shape([(366,top+43),(385,hip-58),(410,hip+10),(327,hip+29),
           (351,hip-15)],shade,False)
    if human:
        line([(204,hip+6),(278,hip+19),(354,hip+18),(402,hip+6)],gold,5)
        if not back:
            line([(313,top+47),(316,hip-47),(314,hip+13)],shade,4)
            for y in range(top+66,hip,29):
                oval(326,y,6,6,gold,True)
    elif not back:
        shape([(255,top+66),(319,top+37),(370,top+77),(374,hip-8),
               (309,hip+19),(247,hip-6)],mix(cream,coat,.13),False)
    if book:
        acting.costume(brush,pose,hip,top,coat,human,shade,elf,bun,back)
        if bun:
            shape([(cx-112,cy-22),(cx-157,cy+81),(cx-142,cy+146),
                   (cx-175,cy+157),(cx-97,cy+154),(cx-71,cy+52)],hair)
    shape([(265,top+4),(206,top+41),(154,top+67),(118,top+63),
           (142,top+88),(132,top+108),(214,top+94),(268,top+58)],dark)
    shape([(207,top+2),(304,top-14),(394,top+1),(382,top+45),
           (307,top+61),(224,top+40)],scarf)
    line([(228,top+28),(291,top+44),(364,top+38)],mix(scarf,cream,.52),5)
    if not back:
        oval(244,top+42,14,15,gold,True)
        oval(241,top+39,5,5,cream)
    # Đầu, tai và tóc được vẽ trong hệ tọa độ cục bộ.
    def local(x,y):
        return (cx+x-tilt*y,cy+y+tilt*x) if book else (cx+x,cy+y)

    def face(points, color, edge=True, smooth=True):
        shape([local(x,y) for x,y in points],color,edge,smooth)

    def mark(points,color=ink,width=4):
        line([local(x,y) for x,y in points],color,width)

    def dot(x,y,rx,ry,color,edge=False):
        oval(*local(x,y),rx,ry,color,edge)

    for s in (-1,1):
        if rabbit or fox or elf:
            length = 252 if rabbit else (175 if fox else 22)
            width = 107 if rabbit else (132 if fox else 162)
            face([(s*42,-66),(s*53,-length+42),(s*width,-length),
                  (s*119,-length+64),(s*99,-22)],skin)
            if not back:
                face([(s*62,-73),(s*width*.92,-length+21),(s*101,-67)],
                     "#ed9182",False,False)
        elif not human:
            dot(s*91,-79,45,44,coat,True)
            dot(s*91,-79,28,27,mix(coat,"#572235",.52))
        else:
            dot(s*112,18,24,32,skin,True)
            dot(s*115,20,10,15,"#ec946d")
    head = [(-117,-43),(-79,-100),(6,-119),(91,-92),(120,-31),
            (125,32),(95,78),(31,103),(-53,95),(-112,59),(-129,17)]
    if book:
        if fox:
            head = [(-117,-54),(-79,-101),(3,-120),(101,-87),(123,-27),
                    (136,30),(98,62),(27,104),(-48,87),(-124,51),(-140,28)]
        elif rabbit:
            head = [(-104,-23),(-72,-97),(0,-124),(83,-87),(108,-23),
                    (120,35),(93,80),(25,104),(-58,96),(-115,62),(-121,21)]
        elif bun or elf:
            head = [(x*.94,y) for x,y in head]
        elif species=="bear":
            head = [(x*1.07,y) for x,y in head]
    if style==CUT:
        head = [(-124,-38),(-87,-98),(3,-119),(86,-97),(122,-41),(128,38),
                (90,82),(20,105),(-66,89),(-122,52)]
    if side:
        if book:
            head[5:7] = [(119,-4),(137,19),(128,32),(118,37),(112,63),(85,85)]
        else:
            head[5:6]=[(124,1),(149,25),(122,46)]
    face(head,hair if back and human else skin,True,style!=CUT)
    if back and human:
        for x in (-65,-20,25,62):
            mark([(x,-65),(x-11,6),(x+6,62)],mix(hair,cream,.13),5)
    if not back:
        face([(-118,23),(-74,77),(8,92),(86,71),(52,94),(-29,98),(-94,73)],
             mix(skin,"#b04453",.22),False)
    if human:
        if (bun if book else not elf and ImageColor.getrgb(coat)[0]>ImageColor.getrgb(coat)[2]):
            dot(-106,-94,51,52,hair,True)
            mark([(-126,-71),(-98,-63),(-78,-76)],scarf,10)
        face([(-117,21),(-142,-43),(-119,-105),(-78,-124),(-97,-147),
              (-18,-137),(33,-155),(89,-127),(127,-82),(118,-23),
              (80,-53),(57,-76),(27,-48),(-28,-29),(-14,-64),(-83,-25)],hair)
        mark([(-107,-68),(-69,-99),(-13,-112)],mix(hair,cream,.32),9)
        mark([(9,-117),(38,-126),(61,-119)],mix(hair,cream,.25),5)
        if book and bun:
            face([(-108,52),(-139,-54),(-98,-130),(-13,-151),(87,-121),
                  (115,-28),(53,-81),(-12,-39),(-84,-19)],hair)
            mark([(-122,-57),(-61,-118),(21,-127),(94,-93)],scarf,15)
            for i in range(5):
                dot(-111+14*cos(i*1.257),-70+14*sin(i*1.257),11,10,cream)
            dot(-111,-70,9,9,gold)
        elif book and not elf:
            face([(-109,-48),(-53,-135),(33,-173),(15,-139),(86,-144),
                  (53,-116)],hair,False)
            for i in range(3):
                mark([(-115+i*12,-62),(-85+i*12,-95),(-45+i*12,-111)],mix(hair,cream,.21),3)
        if elf:
            face([(-111,-90),(-73,-167),(-14,-215),(73,-217),(40,-173),
                  (103,-86),(13,-73)],coat)
            mark([(-98,-107),(4,-93),(88,-103)],scarf,13)
            dot(72,-216,15,15,gold,True)
    if not back:
        off = 0 if front else (69 if side else 32 if book else 22)
        if not human:
            if fox:
                face([(-116,6),(-48,23),(off,48),(107,8),(85,68),(11,96),(-76,73)],cream,False)
            else:
                dot(off+4,52,54,39,cream)
    if book and not back:
        acting.expression(brush,dot,mark,mood,pose,front,side,off,skin,human,species,state.get("eye_line",0))
    elif not back:
        eye_y = 6
        for s in ([-1] if side else [-1,1]):
            ex = off+s*(49 if not side else 24)
            rx = (21 if style==TOON else 16) - (3 if s==1 and not front else 0)
            ry = (28 if style==TOON else 23)+(6 if mood in ("afraid","surprised") else 0)
            dot(ex+s*16,36,19,9,mix(skin,"#e75554",.46))
            if mood=="happy":
                mark([(ex-rx,9),(ex,0),(ex+rx,9)],ink,7)
            else:
                dot(ex,eye_y,rx+3,ry+2,"#fffcf0")
                pupil = ex+(0 if front else 5)
                dot(pupil,eye_y,rx-2,ry,ink)
                dot(pupil,eye_y+8,rx-6,ry-13,"#925139")
                dot(pupil-4,eye_y-10,6,7,"#fffefa")
                dot(pupil+6,eye_y+6,3,3,"#fffefa")
                mark([(ex-rx-4,0),(ex-4,-ry+4),(ex+rx+2,-6)],ink,4)
            slope = {"worried":12,"sad":14,"afraid":10,"determined":-14}.get(mood,0)
            by = -32-(9 if mood in ("surprised","afraid") else 0)
            mark([(ex-16,by-s*slope),(ex,by-5),(ex+15,by+s*slope)],ink,6)
            if mood=="sad":
                dot(ex+5,33,5,9,"#99dbe7")
        nx = off+(55 if side else 4)
        if human:
            mark([(nx,20),(nx+6,27),(nx-2,29)],"#c76b56",4)
        else:
            dot(nx,32,14,10,ink)
            dot(nx-4,28,5,2,"#fbd9b1")
        mx = off+(33 if side else 0)
        if mood in ("afraid","surprised","happy") or pose=="talk":
            mw = 25 if mood=="happy" else (11 if mood=="surprised" else 18)
            dot(mx,60,mw,16 if mood!="afraid" else 11,ink)
            dot(mx,68,mw*.64,6,"#f68279")
        else:
            bend = -8 if mood in ("sad","worried") else (0 if mood=="determined" else 7)
            mark([(mx-17,56),(mx,56+bend),(mx+17,56)],ink,4)

    if book:
        for arm in arms:
            if not arm[0]:
                acting.sleeve(brush,arm,coat,scarf,skin,human,pose=="point")
        hand = arms[int(pose in ("hug","point") and bool(state.get("held")))][-1]
    else:
        if pose=="sit":
            for s in (-1,1):
                foot = 300+s*81
                oval(foot,hip+5,40,43,shade,True)
                oval(foot,hip+18,31,31,mix(coat,cream,.35),True)
                line([(foot-15,hip+20),(foot,hip+25),(foot+17,hip+19)],cream,4)
        hand = (300,top+101)
        for s in (-1,1):
            lead = s==1
            wrist = (300+s*127,hip-9)
            joint = (300+s*123,hip-73)
            if pose in ("step","run"):
                wrist = (300+s*159,top+98-s*55)
                joint = (300+s*127,top+107)
            if pose in ("cheer","surprise","fear","hug"):
                wrist = (300+s*181,top+{"cheer":-102,"surprise":-18,"fear":12,"hug":73}[pose])
                joint = (300+s*148,top+(96 if pose=="hug" else 47))
            if pose in ("sit","kneel","carry","hide"):
                wrist = (300+s*41,top+(106 if pose!="hide" else 61))
                joint = (300+s*107,top+105)
            if pose=="hug":
                wrist = (512,top+72) if lead else (323,top+98)
                joint = (437,top+90) if lead else (214,top+106)
            if lead and pose in ("reach","talk","point","listen","take"):
                wrist = {"reach":(502,top+68),"point":(503,top+10),"listen":(444,top-37),
                         "talk":(475,top+29),"take":(459,hip+26)}[pose]
                joint = (432,top+(117 if pose=="take" else 78))
            if pose=="hug" and not lead:
                hand = (269,top+137)
            if lead and pose not in ("carry","hug"):
                hand = wrist
            arm = coat if lead else mix(coat,shade,.35)
            brush.limb((300+s*81,top+47),joint,wrist,(sleeve+6,sleeve-3),arm)
            wx,wy = wrist
            if human:
                dx,dy = wx-joint[0],wy-joint[1]
                norm = max(hypot(dx,dy),1)
                dx,dy = dx/norm,dy/norm
                line([(wx-dx*22-dy*21,wy-dy*22+dx*21),(wx-dx*22+dy*21,wy-dy*22-dx*21)],scarf,10)
            shape([(wx+s*x,wy+y) for x,y in [(-20,13),(-23,-7),(-26,-19),(-18,-24),
                                               (-10,-16),(5,-24),(21,-16),(24,3),(11,20),(-6,22)]],skin)
            line([(wx+13*s,wy-11),(wx+18*s,wy-7)],mix(skin,ink,.34),3)
            if lead and pose=="point":
                line([(wx+10,wy-6),(wx+50,wy-17)],ink,21)
                line([(wx+9,wy-6),(wx+48,wy-17)],skin,14)
            else:
                line([(wx+5*s,wy+11),(wx+14*s,wy+5)],mix(skin,ink,.37),3)
    im = texture(im,style)
    flip = state["yaw"]<0
    if flip:
        im = ImageOps.mirror(im)
    if profile["build"]!=1:
        im = im.resize((round(im.width*profile["build"]),im.height),Image.Resampling.BICUBIC)
    points = dict(eyes=(cx+(0 if front else 22),cy+6),head=(cx,cy-116),hand=hand,belt=(300,hip-25))
    if book:
        points.update(eyes=local(0 if front else 69 if side else 32,6),
                      shoulder=arms[1][2], chest=(300+lean//2,top+79), grip=hand)
    im.info["anchors"] = {k:((600-x if flip else x)*im.width/600,scale*y) for k,(x,y) in points.items()}
    return im


def leaf(draw,x,y,angle,length,color):
    dx,dy = length*cos(angle),length*sin(angle)
    draw.polygon([(x,y),(x+dx*.32-dy*.16,y+dy*.32+dx*.16),
                  (x+dx*.68-dy*.13,y+dy*.68+dx*.13),(x+dx,y+dy),
                  (x+dx*.55+dy*.18,y+dy*.55-dx*.18)],color)


@lru_cache(5)
def landscape(location, time, size, seed, style, weather="clear", lighting="soft", light="left"):
    if style==BOOK:
        from . import book_places
        location = book_places.ALIASES.get(location,location)
    w,h = size
    u = min(w,h)
    rng = Random(seed)
    night = time=="night"
    sea = location in ("pier","wharf")
    forest = location=="wood"
    land = location in book_places.LAND if style==BOOK else forest
    cut = style==CUT
    sun = "#fff5bc"
    if night:
        sky,low,hill,tree,water,floor = "#14204c","#67a7ac","#3f5982","#142e4f","#357292","#266264"
    elif style==BOOK:
        sky,low,hill,tree,water,floor = "#95caca","#ffdfa5","#c88379","#235258","#548c9a","#a5ad68"
    elif cut:
        sky,low,hill,tree,water,floor = "#76b5bf","#ffe6ab","#bd7570","#17424a","#398696","#7f984e"
    else:
        sky,low,hill,tree,water,floor = "#64c4e7","#ffe593","#dc7389","#224769","#2399b4","#8fc85a"
    if time=="day":
        low,hill = "#fffbce","#82b5a3"
    elif time=="dawn":
        sky,low = "#a4abbf","#ffc8a0"
    gradient = Image.linear_gradient("L").resize((1,h)).point(lambda i:min(255,i*2))
    im = ImageOps.colorize(gradient,sky,low).resize(size)
    b = Brush(im,style)
    draw = b.draw

    def band(points,color):
        path = points if cut else curve(points)
        poly = path+[(w,h),(0,h)]
        if cut:
            draw.polygon([(x,y-8) for x,y in poly],mix(color,tree,.5))
        draw.polygon(poly,color)
        if cut:
            draw.line(path,mix(color,low,.5),3)

    def disc(x,y,r,color):
        b.oval(x,y,r,r,color)

    sx,sy = w*(.76 if forest or night else .5),h*(.27 if forest else .21)
    if style==BOOK:
        sx = w*(.24 if light=="left" else .76)
        if location in ("tower","gate","pier"):
            sx = w*(.38 if light=="left" else .62)
    if night:
        for _ in range(78):
            x,y=rng.random()*w,rng.random()*h*.45
            r=rng.choice([1.3,1.8,2.7,4])*u/1080
            disc(x,y,r,"#fceabe")
            if r>3:
                draw.line((x,y-r*3,x,y+r*3),sun,2)
        sun="#fff4d5"
    for i in range(4,0,-1):
        r=u*(.075+i*.016)
        x,y=round(sx),round(sy)
        tint=ImageDraw.Draw(im,"RGBA")
        tint.ellipse((x-r,y-r,x+r,y+r), (255,238,158,13 if night else 24))
    disc(sx,sy,.074*u,sun)
    for j in range(6):
        x,y = rng.random()*w,(.12+rng.random()*.26)*h
        c = mix(sky,low,min(.96,y/h*2+.12)) if night else mix(low,"#fffcee",.68)
        v = u*rng.uniform(.07,.135)
        b.shape([(x-v,y),(x-.4*v,y-.09*v),(x-.15*v,y-.34*v),(x+.21*v,y-.32*v),
                 (x+.4*v,y-.14*v),(x+.93*v,y),(x+.19*v,y+.028*v)],c,False)
    for j in range(4):
        color=mix(hill,tree,j*.21)
        if j==0:
            color=mix(hill,low,.45)
        pts=[(i*w/14,h*(.395+j*.058+rng.uniform(-.061,.045)-.16*abs(i/14-.5))) for i in range(15)]
        band(pts,color)
    if not land:
        band([(0,.535*h),(.5*w,.534*h),(w,.535*h)],water)
        for _ in range(130):
            y=rng.uniform(.54,.78)*h
            x=rng.random()*w
            c=mix(water,sun,.54 if abs(x-sx)<u*.075 else rng.uniform(.045,.21))
            b.oval(x,y,rng.uniform(5,.045*u),rng.uniform(1,3),c)
    if sea:
        for x,y,r in [(.12*w,.58*h,.098*u),(.84*w,.553*h,.066*u),(.55*w,.582*h,.043*u)]:
            draw.polygon([(x-r*.65,y),(x+r*.7,y),(x+r*.4,y+r*.16),(x-r*.4,y+r*.16)],tree)
            draw.line((x,y,x,y-r*1.24),tree,3)
            draw.polygon([(x-5,y-r*1.2),(x-r*.63,y-7),(x-5,y-7)],"#fff1c4")
            draw.polygon([(x+4,y-r*.85),(x+r*.52,y-7),(x+4,y-7)],"#ef8869")
        for i in range(5):
            x,y=(.17+i*.08)*w,(.24+.03*sin(i*3))*h
            b.line([(x-14,y-5),(x,y+3),(x+14,y-4)],mix(hill,tree,.55),3)
        if not night:
            floor="#cb9068"
        band([(0,h*.688),(w,h*.688)],floor)
        y=h*.69
        step=.024*h
        while y<h:
            draw.line((0,y,w,y),mix(floor,tree,.42),5)
            draw.line((0,y+5,w,y+5),mix(floor,sun,.32),3)
            for i in range(10):
                x=rng.random()*w
                b.oval(x,y+step*rng.uniform(.2,.85),rng.uniform(10,.07*u),2,mix(floor,tree,.14))
            y+=step
            step*=1.38
        for x in (.075*w,.925*w):
            draw.rounded_rectangle((x-.03*u,.57*h,x+.03*u,.728*h),9,mix(floor,tree,.55))
            b.oval(x,.57*h,.03*u,.012*u,mix(floor,sun,.36))
            for y in (.61,.619,.628):
                draw.line((x-.035*u,h*y,x+.035*u,h*y),mix(floor,sun,.42),6)
    else:
        if forest:
            for j in range(2):
                for i in range(18):
                    x=(i+rng.random())*w/18
                    y=h*(.65+j*.03)
                    r=h*(.096+rng.random()*.12+.29*abs(.5-x/w))
                    color=mix(tree,low,.28-.13*j+rng.uniform(-.08,.08))
                    draw.rectangle((x-r*.026,y-r*.68,x+r*.026,y),color)
                    for k in range(3):
                        v=r*(.12+.043*k)
                        z=y-r*(.98-k*.19)
                        b.shape([(x,z),(x+v,z+.39*r),(x,z+.43*r),(x-v,z+.39*r)],color,False,not cut)
        for i in range(3):
            y=.67+i*.068
            band([(j*w/12,h*(y+sin(j+i*2)*.025-.13*abs(j/12-.5))) for j in range(13)],
                 mix(floor,tree,.44-.20*i))
        if forest:
            b.shape([(.53*w,h*.739),(.61*w,h*.802),(.82*w,h),(.25*w,h),(.52*w,h*.819)],
                    mix(floor,low,.25),False)
        for i in range(155):
            x,y=rng.random()*w,rng.uniform(.73,1)*h
            b.oval(x,y,u*rng.uniform(.003,.018),2,mix(floor,low,rng.random()*.28))
    for s in (-1,1):
        x=0 if s==1 else w
        if forest:
            b.shape([(x,-10),(x+s*.13*w,-10),(x+s*.08*w,h*.32),(x+s*.108*w,h*.69),
                     (x+s*.17*w,h*.78),(x,h*.8)],tree,False)
            for i in range(34):
                xx=x+s*rng.random()*.43*w
                yy=h*(.16-.47*abs(xx-x)/w+rng.uniform(-.07,.07))
                disc(xx,yy,u*rng.uniform(.05,.13),mix(tree,floor,rng.uniform(.03,.63)))
        for i in range(52 if not sea else 14):
            x0=x+s*rng.random()*w*(.23 if not sea else .11)
            y=h*(1.02-.17*(1-abs(x0-x)/(.23*w))**2) if not sea else h*1.02
            length=rng.uniform(.04,.15)*u
            angle=rng.uniform(-2.65,-.51)
            color=mix(tree,floor,rng.uniform(0,.55))
            leaf(draw,x0,y,angle,length,color)
            if not sea and i%5==0:
                xx,yy=x0+cos(angle)*length,y+sin(angle)*length
                disc(xx,yy,.007*u,"#ffbf69" if night else "#ffae64")
        if night:
            for i in range(18):
                xx=x+s*rng.uniform(.03,.36)*w
                yy=rng.uniform(.4,.9)*h
                disc(xx,yy,rng.uniform(1.7,4.1),sun)
    if style==BOOK:
        book_places.landmarks(im,location,time,seed,tree,floor,sky)
        book_places.atmosphere(im,time,weather,lighting,light)
    details(im,style,location,seed,night)
    return texture(im,style)


def bushes(draw,x,y,w,h):
    for j in range(24):
        a=j/23
        length=h*(.08+.09*abs(2*a-1)**2+.026*sin(j*4))
        leaf(draw,x+a*w,y,-pi/2+.72*sin(j*3.8),length,
             ("#256056","#41805b","#81aa54","#32705c")[j%4])


def relief(actor, style, light, night, held):
    """Tạo cạnh đón sáng trong alpha và bóng giấy ngay dưới phần cắt."""
    alpha = actor.getchannel("A")
    w,h = actor.size
    rim = Image.new("L",actor.size)
    width = max(2,round(h*.009))
    rim.paste(alpha,(width*light,width))
    rim = ImageChops.subtract(alpha,rim)
    rgb = actor.convert("RGB")
    if style==BOOK or night:
        # Ánh sáng cục bộ có sắc ấm, không phủ mờ chi tiết mặt.
        field = Image.radial_gradient("L").resize((w*2,h*2))
        x = .5 if held else (.16 if light==1 else .84)
        y = .64 if held else .22
        dx,dy = int(w*(1-x)),int(h*(1-y))
        mask = field.crop((dx,dy,dx+w,dy+h)).point(
            lambda v:max(0,(105 if held else 32)-v*(1.15 if held else .27)))
        rgb = Image.composite(Image.new("RGB",actor.size,"#ffbd64" if held else "#ffebb7"),rgb,mask)
    rim = rim.point(lambda v:v*(.67 if style==CUT else .43))
    rgb = Image.composite(Image.new("RGB",actor.size,"#fff4be"),rgb,rim)
    rgb.putalpha(alpha)
    if style==CUT:
        pad = width*3
        layer = Image.new("RGBA",(w+2*pad,h+2*pad))
        mask = Image.new("L",layer.size)
        mask.paste(alpha,(pad+width*light,pad+width))
        layer.paste("#251735",(0,0,*layer.size),mask.filter(ImageFilter.GaussianBlur(width)).point(lambda v:v*.56))
        layer.alpha_composite(rgb,(pad,pad))
        return layer
    return rgb


def details(im, style, location, seed, night):
    """Chùm lá, bờ lau và điểm nhấn tiền cảnh ở mép khung."""
    w,h=im.size
    u=min(w,h)
    rng=Random(seed+65)
    draw=ImageDraw.Draw(im)
    b=Brush(im,style)
    deep="#102948" if night else "#184852"
    for side in (-1,1):
        for j in range(15):
            x=(.018+j*.012)*w
            if side<0:
                x=w-x
            y=h*(1.04-.1*(1-j/15))
            t=rng.uniform(.04,.16)*u
            if location=="marsh":
                t*=1.9
                tip=(x+side*t*.17,y-t)
                b.line([(x,y),(x+side*t*.13,y-t*.54),tip],deep,4)
                if j%3==0:
                    b.line([tip,(tip[0]+side*t*.045,tip[1]-.04*u)],"#bb784f",u*.012)
                leaf(draw,x,y,-1.57+rng.uniform(-.74,.74),t*.88,mix(deep,"#70c29a",rng.random()*.51))
            elif location=="wood":
                color=mix(deep,"#8db25d",rng.random()*.7)
                leaf(draw,x,y,-1.57+rng.uniform(-1.1,1.1),t,color)
                if j%3==0:
                    cy=y-t*.54
                    for k in range(5):
                        a=2*pi*k/5
                        b.oval(x+cos(a)*.011*u,cy+sin(a)*.011*u,u*.009,u*.009,"#ffe6bb")
                    b.oval(x,cy,u*.007,u*.007,"#ff9349")
        if location=="wood":
            for j in range(7):
                x=w*rng.uniform(.05,.34)
                if side<0:
                    x=w-x
                start=h*.01
                length=rng.uniform(.05,.28)*h*(1-abs(x/w-.5)*.55)
                b.line([(x,start),(x-9,length*.5),(x,length)],deep,3)
                for k in range(6):
                    leaf(draw,x-5,length*(.23+.14*k),.88 if k%2 else 2.23,u*.038,
                         mix(deep,"#e5ce56",rng.uniform(.25,.66)))
    if location in ("pier","wharf"):
        for i in range(2):
            x=(.04+.92*i)*w
            b.line([(x-60,.621*h),(x,.641*h),(x+60,.621*h)],"#f8d69b",6)
    if style==BOOK:
        for i in range(60):
            x,y=rng.random()*w,rng.uniform(.18,.82)*h
            b.oval(x,y,rng.uniform(1,3),2,"#fff3bc")


def gild(draw, kind):
    if kind=="key":
        draw.ellipse((57,23,100,65),fill=(0,0,0,0),outline="#a7632f",width=5)
        draw.arc((43,11,114,77),184,304,"#fff4a1",7)
        draw.line((75,88,75,141),"#fff599",5)
    if kind=="bell":
        draw.arc((42,34,121,129),196,262,"#fff9ac",10)
        draw.polygon([(80,54),(93,73),(80,90),(67,73)],"#dd762f")
        draw.line((23,112,137,112),"#ffed8c",6)
    if kind=="star":
        for i in range(5):
            a=i*2*pi/5
            draw.polygon([(80,80),(80+68*sin(a),80-68*cos(a)),
                          (80+30*sin(a+.62),80-30*cos(a+.62))],"#fff2a2")
    if kind=="lantern":
        draw.line((44,41,115,41),"#ffd55c",5)
        draw.line((42,139,116,139),"#ffd55c",5)
        draw.polygon([(80,67),(91,94),(80,114),(68,94)],"#fffde5")
