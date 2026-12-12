"""Các lớp minh họa, bố cục và kiểm tra khung hình Phase 4."""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance, ImageStat

import production

INK = "#382839"


def sprite_actor(profile,c):
    from production import raster
    pose,mood = c["pose"],c["expression"]
    files = profile.get("sprites",{})
    path = files.get(f"{pose}:{mood}",files.get(pose))
    if path:
        im = raster(path,(660,800))
    else:
        im = Image.new("RGBA",(480,600))
        d = ImageDraw.Draw(im)
        coat,scarf = profile["coat"],profile["scarf"]
        y = 66 if pose in ("hide","sit","kneel") else 0
        def oval(x,h,w,r,color):
            d.ellipse((x-w,h+y-r,x+w,h+y+r),color)
        for s in (-1,1):
            x = 240+s*(87 if pose in ("run","sit","step") else 51)
            bottom = 562-(63 if pose=="run" and s<0 else 0)
            d.line((240+s*46,454+y,x,bottom),INK,45)
            d.ellipse((x-38,bottom-28,x+43,bottom+24),INK)
        oval(240,375,108,130,coat)
        oval(240,398,69,90,"#FFDEB5")
        for s in (-1,1):
            x = 240+s*88
            if profile["species"]=="fox":
                d.polygon([(x-47,170+y),(x+s*40,40+y),(x+47,170+y)],coat)
            else:
                r = 104 if profile["species"]=="rabbit" else 47
                oval(x,110,44,r,coat)
                oval(x,110,25,r*.78,"#DC9895")
        oval(240,212,143,116,coat)
        oval(265,257,84,53,"#FFE2BB")
        for s in (-1,1):
            x = 260+s*55
            oval(x,204,13,24 if mood in ("surprised","afraid") else 17,INK)
            oval(x-4,197,5,5,"white")
            if mood in ("afraid","worried","sad","determined"):
                rise = s*(14 if mood=="determined" else -14)
                d.line((x-21,168+y+rise,x+19,169+y-rise),INK,7)
            if mood=="happy":
                oval(x,242,20,10,"#F29383")
        oval(270,239,20,12,INK)
        if mood in ("afraid","surprised"):
            oval(270,276,14,17,INK)
        else:
            start = 180 if mood in ("sad","worried") else 0
            d.arc((234,252+y,306,290+y),start,start+180,INK,7)
        d.polygon([(267,332+y),(365,368+y),(341,416+y),(247,343+y)],scarf)
        d.rounded_rectangle((139,303+y,341,352+y),23,scarf)
        for s in (-1,1):
            target = (240+s*104,442)
            if pose=="hug" or (pose in ("point","reach") and s>0):
                target = (240+s*210,302 if pose=="point" else 350)
            elif pose=="cheer":
                target = (240+s*187,215)
            elif pose=="hide" or (pose=="listen" and s>0):
                target = (240+s*106,251)
            elif pose in ("run","step"):
                target = (240+s*170,383+s*48)
            elif pose=="carry":
                target = (240+s*50,417)
            d.line((240+s*84,365+y,target[0],target[1]+y),coat,57)
            oval(*target,33,33,coat)
        if c["yaw"]>100:
            oval(240,212,143,116,coat)
        im = im.resize((round(im.width*profile["build"]),im.height))
    return ImageOps.mirror(im) if c["yaw"]<0 else im


def token(prop,size):
    kind = prop["kind"]
    if "image" in prop:
        return production.raster(prop["image"],(size,size))
    im = Image.new("RGBA",(160,160))
    d = ImageDraw.Draw(im)
    gold,red,leaf = "#FFC73D","#E14340","#367A50"
    def box(bounds,color):
        d.rounded_rectangle(bounds,9,color,INK,5)
    def ellipse(bounds,color):
        d.ellipse(bounds,color,INK,4)
    if kind=="lantern":
        d.arc((52,3,108,62),180,360,INK,7)
        box((35,48,125,135),"#FFB635")
        ellipse((53,56,107,125),"#FFF5A6")
        for y in (32,129):
            box((23,y,137,y+19),"#AA4530")
    elif kind in ("map","letter"):
        box((7,32,153,128),"#FFE9B6")
        d.line((8,36,80,93,152,36),INK,5)
        ellipse((63,72,98,107),red)
    elif kind=="flower":
        d.line((80,75,80,156),leaf,11)
        ellipse((80,114,136,139),leaf)
        for i in range(8):
            x,y = 80+42*math.cos(i*.7854),64+42*math.sin(i*.7854)
            ellipse((x-21,y-21,x+21,y+21),gold)
        ellipse((48,32,112,96),"#864426")
    elif kind=="watering_can":
        ellipse((5,44,70,118),"#3286AD")
        d.polygon([(92,83),(148,42),(157,56),(107,121)],"#51ACCB",INK,5)
        box((35,49,114,142),"#43B2CC")
        box((127,29,158,61),"#A8DFED")
    elif kind=="basket":
        d.arc((26,9,134,135),180,360,INK,10)
        box((12,66,148,149),"#C67F39")
        for i in range(25,140,23):
            d.line((i,75,i,140),gold,7)
    elif kind=="bell":
        ellipse((59,8,101,48),gold)
        ellipse((63,117,97,151),INK)
        ellipse((30,26,130,142),gold)
        box((12,99,148,132),gold)
    elif kind in ("seed","apple"):
        ellipse((24,45,136,151),red if kind=="apple" else "#B7783F")
        ellipse((75,12,135,55),leaf)
        ellipse((44,64,60,82),"#FFCC90")
    elif kind=="key":
        box((65,64,92,151),gold)
        box((74,117,123,138),gold)
        ellipse((36,4,121,84),gold)
    elif kind=="star":
        d.polygon([(80+(76 if i%2==0 else 34)*math.sin(i*math.pi/5),
                    80-(76 if i%2==0 else 34)*math.cos(i*math.pi/5)) for i in range(10)],gold,INK,5)
    elif kind=="kite":
        d.polygon([(80,4),(150,51),(80,152),(10,51)],red,INK,5)
        d.line((10,51,150,51),gold,7)
        d.line((80,4,80,152),gold,7)
    return im.resize((size,size),Image.Resampling.LANCZOS)


def ground(image,env,horizon):
    w,h = image.size
    kind = env["ground"]
    if kind=="natural":
        return
    level = int(h*max(horizon+.045,.705))
    tone = {"grass":"#86AE60","deck":"#B8784E","bank":"#D8B67E","wood":"#B5815A","stone":"#BFA992"}[kind]
    floor = Image.new("RGB",(w,h-level),tone)
    d = ImageDraw.Draw(floor,"RGBA")
    rows = h-level
    if kind in ("deck","wood","stone"):
        for i in range(-9,10):
            x = w*(.5+i*.17)
            vanishing = w*.5
            d.line((vanishing+(x-vanishing)*(level/h-horizon)/(1-horizon),0,x,rows),(58,31,19,94),max(2,w//480))
        for i in range(8):
            y = int(rows*(i/8)**1.7)
            d.line((0,y,w,y),(48,27,32,115),4)
            d.line((0,y+4,w,y+4),(255,239,192,113),3)
    else:
        for i in range(220):
            x,y = (i*277+i*i*5)%w,(i*103+i*i*7)%rows
            d.ellipse((x,y,x+w*.022,y+3+i%6),(248,227,171,99))
    fade = Image.linear_gradient("L").resize(floor.size).point(lambda a: round((255-a)*.25))
    floor.paste("#462C22",(0,0,*floor.size),fade)
    avg = ImageStat.Stat(image.crop((0,max(0,level-80),w,level))).mean
    floor = Image.blend(floor,Image.new("RGB",floor.size,tuple(map(round,avg))),.31)
    if env["tone"]=="night":
        floor = ImageEnhance.Brightness(floor).enhance(.62)
    image.paste(floor,(0,level))
    d = ImageDraw.Draw(image)
    if kind in ("bank","grass"):
        for i in range(79):
            x = (i*373)%w
            y = level+i%11
            d.polygon([(x-14,y),(x-4,y-12-i%21),(x+14,y)],"#6A894C")
        for side in (-1,1):
            for i in range(38):
                x = w*((i*17%90)/1000)
                if side==1:
                    x=w-x
                y=level+rows*((i*19)%37)/37
                d.polygon([(x-14,y),(x+side*34,y-h*(.06+.03*(i%4))),(x+12,y)],("#536739","#758448","#A59852")[i%3])
    if kind=="deck":
        for x in (w*.05,w*.95):
            d.rounded_rectangle((x-26,level-105,x+26,level+16),10,"#603F30")
            d.ellipse((x-26,level-114,x+26,level-95),"#DEAD83")


def art_finish(actor,style):
    if style not in ("cartoon","paper-cut","storybook","low-poly"):
        return actor
    alpha = actor.getchannel("A")
    if style in ("cartoon","low-poly"):
        rgb = ImageOps.posterize(actor.convert("RGB"),4 if style=="cartoon" else 3)
    else:
        rgb = ImageEnhance.Color(actor.convert("RGB")).enhance(.84)
    rgb.putalpha(alpha)
    if style=="low-poly":
        return rgb
    pad = max(3,actor.height//90)
    layer = Image.new("RGBA",(actor.width+pad*2,actor.height+pad*2))
    mask = Image.new("L",layer.size)
    mask.paste(alpha,(pad,pad))
    if style=="paper-cut":
        layer.paste("#2D19258C",(pad*2,pad*2,actor.width+pad*2,actor.height+pad*2),alpha)
    layer.paste({"cartoon":INK,"paper-cut":"#FFF2D3","storybook":"#733B28"}[style],
                (0,0,*layer.size),mask.filter(ImageFilter.MaxFilter(2*pad+1 if style=="paper-cut" else 5)))
    layer.alpha_composite(rgb,(pad,pad))
    return layer


def compose(job,shot,plates,layers):
    w,h = size = tuple(job["size_px"])
    env = job["environments"][shot["setting"]]
    style = shot["direction"]["style"]
    plate = plates.get(shot["setting"])
    if plate is None:
        plate = (production.environment_image(env["image"],size) if "image" in env else
                 production.scenery(env["location"],env["tone"],size,env["seed"]))
    horizon = env.get("horizon",.47)+shot["direction"]["horizon"]-.47
    zoom = shot["zoom"]
    left = (w-w/zoom)*(1+shot["pan"])/2
    top = max(0,min(h-h/zoom,h*.47-h*horizon/zoom))
    crop = (left,top,left+w/zoom,top+h/zoom)
    image = plate.resize(size,Image.Resampling.BICUBIC,box=crop)
    if style=="cartoon":
        image = ImageOps.posterize(ImageEnhance.Color(image).enhance(1.23),5)
    elif style=="storybook":
        image = Image.blend(image,Image.new("RGB",size,"#FFEAC7"),.09)
    elif style=="paper-cut":
        image = image.quantize(48,dither=Image.Dither.NONE).convert("RGB")
    elif style=="low-poly":
        image = ImageOps.posterize(ImageEnhance.Color(image).enhance(1.08),4)
    ground(image,env,horizon)
    if shot["world"]["time"]=="night":
        image = Image.blend(ImageEnhance.Color(image).enhance(.48),Image.new("RGB",size,"#162557"),.48)
    elif env.get("pin_view") and shot["lighting"]=="warm":
        image = Image.blend(image,Image.new("RGB",size,"#FFBD76"),.13)
    reference = image.copy()
    warnings,boxes,feet = [],{},{}
    actors = shot["actors"]
    placement = shot["placement"]
    light = 1 if env.get("light","left")=="left" else -1
    def draw_item(item,x,y,length,tilt=0):
        display = token(job["props"][item],round(length))
        if tilt:
            display = display.rotate(tilt,Image.Resampling.BICUBIC,expand=True)
        px,py = round(x-display.width/2),round(y-display.height/2)
        if px<0 or py<0 or px+display.width>w or py+display.height>h:
            warnings.append(f"{item} vượt khung")
        image.paste(display,(px,py),display)

    occupied = [c["x"] for c in placement.values()]
    anchors = {}
    for i,item in enumerate(shot["ground_props"]):
        free = max((.82,.18,.5,.32,.68),key=lambda a:min(abs(a-b) for b in occupied))
        free = env.get("anchors",{}).get(item,free)
        occupied.append(free)
        x,y = w*free, h*(.938+.033*(i//2))
        radius = min(w,h)*.062
        anchors[item] = (x,y-radius)
        production.apply_contact_shadow(image,x,y,radius*2,radius*2)
        draw_item(item,x,y-radius,2*radius)
    for name in sorted(actors,key=lambda k:-placement[k]["depth"]):
        c = placement[name]
        profile = job["cast"][name]
        variant = profile.get("variants",{}).get(c["variant"],{})
        actor = layers.get(name)
        if actor is None:
            actor = sprite_actor(profile|variant,c)
        bounds = actor.getchannel("A").getbbox()
        if not bounds:
            raise ValueError(f"{shot['id']} — lớp {name} trống.")
        if name in layers and (0 in bounds[:2] or bounds[2]==actor.width or bounds[3]==actor.height):
            warnings.append(f"{name} chạm biên lớp 3D")
        actor = actor.crop(bounds)
        x,y = round(w*c["x"]),round(h*(.886-.135*c["depth"]))
        ratio = (y/h-horizon)/(.886-horizon)
        target = min(y-.035*h,h*shot["direction"]["height"]*c["scale"]*ratio)
        if c["pose"] in ("sit","kneel","hide"):
            target *= .85
        if shot["camera"]=="over_shoulder" and name==actors[0]:
            target = min(y-.035*h,target*1.22)
        limit = min(x,w-x)*1.85
        if len(actors)==3:
            limit = min(limit,w*.29)
        elif len(actors)==2 and shot["action"]!="hug":
            limit = min(limit,w*(.37 if shot["action"]=="give" else .41))
        actor = ImageOps.contain(actor,(round(limit),round(target)),Image.Resampling.LANCZOS)
        actor = production.match_plate_light(actor,reference,(x,y))
        actor = art_finish(actor,style)
        aw,ah = actor.size
        px,py = x-aw//2,y-ah
        box = (px,py,px+aw,y)
        if px<0 or py<0 or px+aw>w or y>h or y<h*.665:
            warnings.append(f"{name} vượt khung hoặc lệch sàn")
        def overlap(b):
            return max(0,min(box[2],b[2])-max(px,b[0]))*max(0,min(y,b[3])-max(py,b[1]))
        for other,b in boxes.items():
            if overlap(b)>.18*min(aw*ah,(b[2]-b[0])*(b[3]-b[1])) and shot["action"]!="hug":
                warnings.append(f"{name} chồng {other}")
        for obstacle in env.get("obstacles",[]):
            ox,oy,ex,ey = obstacle
            if overlap(((ox*w-left)*zoom,(oy*h-top)*zoom,(ex*w-left)*zoom,(ey*h-top)*zoom)):
                warnings.append(f"{name} chạm vật cản")
        boxes[name],feet[name] = box,(x,y)
        production.apply_contact_shadow(image,x+light*aw*.23,y,aw*1.34,ah*1.32)
        production.apply_contact_shadow(image,x,y,aw,ah)
        back_view = c["yaw"]>100
        def render_held_prop():
            direction = 1 if c["gaze"]=="right" else -1
            prop_x = x+direction*aw*(.36 if back_view else .24)
            if not back_view and shot["action"]=="give" and name==actors[1]:
                prop_x = w*(c["x"]+placement[actors[0]]["x"])/2
            prop_y = y-ah*(.40 if back_view else (.49 if c["pose"] in ("reach","cheer") else .34))
            length = min(aw*.65,ah*.27)
            water = shot.get("water_target") if name==actors[0] else None
            draw_item(c["held"],prop_x,prop_y,length,-38 if water else 0)
            if water:
                tx,ty = anchors[water]
                spout = prop_x+length*.54
                draw = ImageDraw.Draw(image)
                for k in range(1,13):
                    t = k/13
                    dx = spout+(tx-spout)*t
                    dy = prop_y+(ty-prop_y)*t*t
                    draw.ellipse((dx-6,dy-7,dx+6,dy+7),"#85E9FF","#367FBA",2)

        if back_view:
            if c["held"]:
                render_held_prop()
            for item,slot in profile.get("attachments",{}).items():
                if slot=="belt":
                    draw_item(item,x,y-ah*.27,ah*.14)
        image.paste(actor,(px,py),actor)
        if not back_view and c["held"]:
            render_held_prop()
        for item,slot in profile.get("attachments",{}).items():
            if not back_view or slot!="belt":
                draw_item(item,x,y-ah*(.81 if slot=="head" else .27),ah*.14)
        if shot["action"]=="hide" and name==actors[0]:
            d = ImageDraw.Draw(image)
            for j in range(20):
                bx = px+j*aw/20
                d.polygon([(bx-12,y),(bx-20,y-ah*(.18+.15*math.sin(j)**2)),(bx+19,y)],"#497446")
    if "foreground" in env:
        front = production.foreground_image(env["foreground"],size).resize(size,Image.Resampling.BICUBIC,box=crop)
        image.paste(front,(0,0),front)
    return image,dict(scene=shot["id"],boxes=boxes,feet=feet,warnings=warnings)
