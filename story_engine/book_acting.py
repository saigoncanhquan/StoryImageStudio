"""Diễn xuất Storybook trong hệ 600 × 720 của premium.actor."""
from math import hypot
from PIL import Image

from .premium import Brush, BOOK, mix


def stance(state):
    pose = state["pose"]
    drop = {"sit": 82, "kneel": 83, "take": 75, "hide": 73, "fear": 23,
            "step": 7, "run": 21, "listen": 8, "hug": 13}.get(pose, 0)
    lean = {"run": 50, "step": 17, "listen": 21, "hide": 35, "fear": -26,
            "take": 47, "kneel": 23, "hug": 29, "reach": 18, "talk": 11,
            "surprise": -19, "point": 27, "sit": 10}.get(pose, 0)
    tilt = {"listen": -.12, "hide": .11, "fear": -.09, "take": .13,
            "hug": .15, "sit": .065, "talk": -.06}.get(pose, 0)
    tilt += {"sad": .08, "worried": .045, "surprised": -.065}.get(state["expression"], 0)
    return drop, lean, tilt


def legs(b, pose, hip, coat, human, shade):
    for s in (1, -1):
        x = 300 + 44*s
        toe = x+s*12
        knee = (x+s*7, 576)
        y = 632
        if pose == "sit":
            toe = 329+s*100
            knee = (x+s*32, hip-23)
        if pose in ("take", "kneel", "hide"):
            toe = 300+s*107
            knee = (411, 543) if s > 0 else (264, 626)
        if pose in ("step", "run"):
            fast = pose == "run"
            toe = 300+s*(155 if fast else 105)
            knee = (427, 508 if fast else 558) if s > 0 else (244, 583)
            if s < 0:
                y -= 91 if fast else 23
        color = shade if human else coat
        boot = "#563345" if human else mix(coat, "#672e36", .24)
        if s > 0:
            color = mix(color, "#3b2142", .21)
        b.limb((x, hip-42), knee, (toe, y), (34, 23), color)
        if pose == "sit":
            continue
        b.shape([(toe-27,y-23),(toe+22,y-25),(toe+31,y-4),(toe+58,y+11),
                 (toe+53,y+27),(toe+4,y+32),(toe-29,y+26)], boot)
        b.line([(toe-25,y+20),(toe+16,y+24),(toe+51,y+18)],mix(boot,"#ffc781",.63),5)
        if human:
            b.line([(toe-27,y-16),(toe,y-13),(toe+24,y-20)],"#f6ba65",6)


def costume(b, pose, hip, top, coat, human, shade, elf, bun, back):
    light = mix(coat,"#ffdea3",.31)
    if human:
        for x in (237, 266, 354, 377):
            s = 1 if x > 300 else -1
            b.shape([(x,hip-70),(x+s*16,hip+4),(x+s*3,hip-8)],shade,False)
            b.line([(x-4,hip-42),(x+s*6-4,hip-9)],light,3)
        if (elf or bun) and not back:
            b.shape([(224,top+66),(298,top+86),(375,top+62),(357,top+86),
                     (301,top+104),(232,top+90)],mix(coat,"#442544",.28))
            for x in (272,299,326):
                y = top+92-abs(x-299)*.2
                b.shape([(x-5,y),(x,y-8),(x+5,y),(x,y+7)],"#ffe190",False,False)
    if pose == "sit":
        for s in (-1,1):
            x = 324+s*94
            b.shape([(x-42,hip+13),(x-52,hip-32),(x-20,hip-60),(x+21,hip-46),
                     (x+33,hip+4)],shade)
            b.oval(x,hip+24,38,42,"#61384b" if human else coat,True)
            b.oval(x,hip+27,28,32,mix(coat,"#ffdbad",.52))
            for j in (-1,0,1):
                b.line([(x-14,hip+25+j*12),(x,hip+28+j*12),(x+14,hip+24+j*12)],shade,3)


def arms(state, top, hip, lean):
    """Cổ tay và khuỷu riêng từng bên. Trả về cả thứ tự vẽ quanh thân."""
    pose = state["pose"]
    held = state.get("held")
    result = []
    for s in (1, -1):
        lead = s > 0
        x = 300+lean//2
        joint, wrist = (x+s*119,top+105), (300+s*133,hip-3)
        behind = lead and pose in ("look","step","run","hug","point")
        if pose in ("step","run"):
            joint = (x+s*120,top+95)
            wrist = (x+s*182,top+(20 if lead else 129))
        if pose in ("cheer","fear","surprise"):
            joint = (x+s*147,top+(13 if pose=="cheer" else 89))
            wrist = (x+s*{"cheer":178,"fear":100,"surprise":184}[pose],
                     top+{"cheer":-87,"fear":32,"surprise":24}[pose])
        if pose in ("sit","kneel","take","hide","carry"):
            joint = (x+s*109,top+114)
            wrist = (x+s*(77 if pose=="sit" else 40),top+(102 if pose=="sit" else 71))
        if lead and pose in ("point","reach","talk","listen","take","kneel","hug"):
            joint,wrist = {
                "point":((436,top+42),(507,top-4)),
                "reach":((443,top+93),(515,top+58)),
                "talk":((439,top+99),(480,top+38)),
                "listen":((466,top+69),(459,top-39)),
                "take":((467,top+108),(493,hip+23)),
                "kneel":((446,top+83),(452,hip-12)),
                "hug":((453,top+47),(496,top+10))
            }[pose]
        if pose=="hug" and lead and state.get("embraced"):
            # Cánh tay xa luồn sau lưng bạn, chỉ thấy phần vai và khuỷu.
            joint,wrist = (412,top+78),(362,top+81)
        if pose=="hug" and not lead:
            joint,wrist = (247,top+103),(316,top+110)
        if held and (lead == (pose not in ("point","hug"))):
            behind = False
            if pose not in ("cheer","reach","take","kneel","hide"):
                joint = (x+s*115,top+100)
                wrist = (x+s*(67 if pose=="carry" else 140),top+(57 if pose=="carry" else 79))
        result.append((behind,s,(x+s*76,top+59),joint,wrist))
    return result


def paw(b, wrist, s, skin, pointing=False):
    x,y = wrist
    b.shape([(x+s*u,y+v) for u,v in [(-23,14),(-26,-6),(-16,-17),(-8,-23),
                                     (15,-20),(25,-11),(24,6),(12,20),(-6,23)]],skin)
    crease = mix(skin,b.ink,.48)
    for v in (-7,2):
        b.line([(x+11*s,y+v),(x+21*s,y+v-2)],crease,2)
    b.line([(x-17*s,y-4),(x-7*s,y-14),(x+4*s,y-9)],crease,4)
    if pointing:
        b.line([(x+5,y-8),(x+50,y-19)],b.ink,19)
        b.line([(x+4,y-8),(x+49,y-19)],skin,13)


def sleeve(b, arm, coat, scarf, skin, human, point):
    behind,s,start,joint,wrist = arm
    color = mix(coat,"#34213f",.21) if behind else coat
    # Vòng khớp vai hòa với thân, tránh cạnh cắt ngang ở đầu ống tay.
    b.limb(start,joint,wrist,(29,20),color)
    b.oval(*start,30,30,color)
    if not behind:
        b.line([(start[0]-21,start[1]-12),(start[0]-12,start[1]-23),
                (start[0]+7,start[1]-25)],mix(color,"#ffdaa2",.3),3)
    x,y = wrist
    dx,dy = x-joint[0],y-joint[1]
    norm = max(1,hypot(dx,dy))
    dx,dy = dx/norm,dy/norm
    for gap,width,tint in [(30,10,scarf),(22,4,"#ffe1a2")] if human else [(27,3,mix(color,"#ffeda7",.31))]:
        b.line([(x-gap*dx-dy*i,y-gap*dy+dx*i) for i in (-21,21)],tint,width)
    paw(b,wrist,s,skin,point and s>0)


def expression(b, dot, mark, mood, pose, front, side, off, skin, human, species, eye_line=0):
    ink = "#492a39"
    for s in ([-1] if side else [-1,1]):
        ex = off+s*(24 if side else 46 if species=="rabbit" else 51)
        rx = (20 if species=="rabbit" else 17)-(3 if s==1 and not front else 0)
        ry = {"afraid":29,"surprised":31,"worried":21,"sad":17,"determined":17}.get(mood,23)
        dot(ex+s*14,38,22,10,mix(skin,"#de5257",.44))
        for j in range(3):
            dot(ex+s*(9+6*j),35+j%2*4,1.7,2,mix(skin,"#bd4242",.65))
        if mood=="happy":
            mark([(ex-rx,11),(ex-2,-2),(ex+rx,7)],ink,7)
            mark([(ex-10,17),(ex,15),(ex+10,17)],mix(skin,ink,.37),3)
        else:
            dot(ex,7,rx+4,ry+1,"#fffcf1")
            px = ex+(0 if front else 5)
            py = 7+eye_line+({"sad":5,"worried":2}.get(mood,0))+(5 if not eye_line and pose in ("take","sit","kneel") else 0)
            iris = "#366970" if species in ("fantasy","fox") else "#8d4735"
            r = rx-(6 if mood in ("surprised","afraid") else 2)
            eye = min(ry-1,r+6)
            dot(px,py,r,eye,ink)
            dot(px,py+eye*.44,r*.77,eye*.48,iris)
            dot(px-4,py-7,5,6,"#fffef6")
            dot(px+5,py+7,2.7,3,"#ffdfb4")
            slant = 6*s if mood=="determined" else -4*s if mood=="sad" else 0
            mark([(ex-rx-5,1+slant),(ex-3,7-ry),(ex+rx+5,-2-slant)],ink,5)
        slope = {"worried":13,"sad":15,"afraid":9,"determined":-14}.get(mood,1)
        by = -32-(11 if mood in ("surprised","afraid") else 0)
        mark([(ex-17,by-s*slope),(ex,by-6),(ex+16,by+s*slope)],ink,6)
        if mood=="sad":
            dot(ex+s*8,31,5,9,"#a1e5ed")
    nx = off+(54 if side else 5)
    if human:
        mark([(nx,20),(nx+6,26),(nx-3,28)],"#be644f",4)
    else:
        dot(nx,32,15,10,ink)
        dot(nx-4,28,5,2,"#fbd9b1")
    x = off+(19 if side else 0)
    if mood in ("afraid","surprised","happy") or pose=="talk":
        r = 12 if mood=="surprised" else 26 if mood=="happy" else 18
        dot(x,59,r,18 if mood!="afraid" else 10,ink)
        dot(x,66,r*.66,6,"#ec7f70")
        if mood=="happy":
            mark([(x-18,48),(x,50),(x+18,48)],"#fff4d6",6)
    else:
        bend = -10 if mood in ("sad","worried") else -2 if pose=="hide" else 1 if mood=="determined" else 8
        mark([(x-18,56),(x,56+bend),(x+18,55)],ink,5)

def pair_mode(shot, env, cast):
    """Chỉ giải cặp có hướng đối diện và điểm đặt tự động."""
    mode = shot["action"]
    names = shot["actors"]
    if mode not in ("hug","give") or len(names)!=2 or env.get("forbidden_zones"):
        return None
    for i,name in enumerate(names):
        state = shot["placement"][name]
        if (cast[name].get("sprites") or "ground_y" in state
                or {"x","depth"} & shot.get("state",{}).get(name,{}).keys()
                or state["pose"] != ("hug" if mode=="hug" else "reach")
                or not 0 < state["yaw"]*(1-2*i) < 90):
            return None
    return mode


def align(mode, index, width, height, x, y, aw, ah, points, bounds):
    if not mode:
        return x,y
    l,t,r,b = bounds
    u,v = points["grip" if mode=="give" else "eyes"]
    side = 2*index-1
    gap = min(aw*.08, min(width,height)*.034) if mode=="give" else aw*.204
    x = round(width*.5+side*gap+aw*(.5-(u-l)/(r-l)))
    x = max(round(aw*.5+.05*width),min(round(width*.95-aw*.5),x))
    if mode=="give":
        hand_y = height*(.653 if height>width else .559)
        y = round(max(ah+.052*height,min(height*.92,hand_y+ah*(1-(v-t)/(b-t)))))
    return x,y


def embrace(shot, cast, boxes, sockets):
    a,b = shot["actors"]
    x,y = sockets[a]["chest"]
    u,v = sockets[b]["chest"]
    v = max(v,y-0.045*(boxes[a][3]-boxes[a][1]))
    width = boxes[a][2]-boxes[a][0]
    if not .1*width < u-x < .91*width or abs(v-y) > width*.42:
        return None
    profile = cast[a]
    profile = profile | profile.get("variants",{}).get(shot["placement"][a]["variant"],{})
    human = profile["species"] in ("human","fantasy")
    scale = width/490
    px,py = round(x-width*.13),round(min(y,v)-width*.14)
    layer = Image.new("RGBA",(round(u-px+width*.16),round(max(v,y)-py+width*.32)))
    brush = Brush(layer,BOOK,scale)
    start = ((x-px)/scale-20,(y-py)/scale+36)
    # Giới hạn tầm với ở phần ngực gần, không kéo giãn bàn tay.
    end = (min(start[0]+184,(u-px)/scale-43),(v-py)/scale-9)
    elbow = (start[0]+(end[0]-start[0])*.47,max(start[1],end[1])+18)
    sleeve(brush,(False,1,start,elbow,end),profile["coat"],profile["scarf"],
           "#ffcea1" if human else profile["coat"],human,False)
    return layer,(px,py)


def grasp(kind, grip, length, direction, partner=None):
    x,y = grip
    if partner and hypot(partner[0]-x,partner[1]-y)<length*1.12:
        x,y = (partner[0]+x)/2,(partner[1]+y)/2
    else:
        x += direction*length*{"key":.18,"star":.21,"lantern":.09}.get(kind,.08)
    return x,y+length*{"key":.23,"lantern":.423,"bell":.37,"star":.04,"basket":.38}.get(kind,.1)


def fingers(color, length, direction):
    r = max(3,round(length*.073))
    im = Image.new("RGBA",(4*r,4*r))
    b = Brush(im,BOOK,r/12)
    for j in range(3):
        x,y = 24+direction*(3-j),16+j*7
        b.oval(x,y,10-j,5,mix(color,"#773736",.6))
        b.oval(x,y-1,9-j,4,mix(color,"#fff0a6",.1))
    return im


def thicket(draw,x,y,w,h,night):
    from .premium import leaf
    import math
    colors = ("#153553","#1d535a","#437674","#689477") if night else (
        "#133e43","#1f604d","#56904f","#a5ba52")
    for i in range(21):
        u = x+w*(i/20*1.03-.016)
        r = w*(.089+.026*math.sin(i*2.1))
        v = y-h*(.075+.033*abs(i/10-1)+.017*math.sin(i*2))
        draw.ellipse((u-r,v-r,u+r,v+r),colors[0])
    for i in range(49):
        t = i/48
        u = x+w*(t*1.1-.05)
        height = h*(.12+.14*abs(2*t-1)+.04*math.sin(i*.8))
        r = w*.077

        for j in range(4):
            leaf(draw,u,y-height*(.24+.53*(i%3)/2),-2.65+j*.69+.17*math.sin(i),h*(.135+.052*math.cos(i)),colors[(i+j)%4])
        if i%4==0:
            draw.ellipse((u-r*.18,y-height*.8,u+r*.18,y-height*.8+r*.36),"#f39b62")
