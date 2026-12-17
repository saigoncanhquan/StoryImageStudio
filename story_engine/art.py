"""Các lớp minh họa, bố cục và kiểm tra khung hình Phase 4."""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance, ImageStat

import production

from .landmarks import scenery
from .lite import INK, sprite_actor
from . import premium


def token(prop,size,illustrated=False,book=False):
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
    if illustrated:
        premium.gild(d,kind)
    if book:
        from .book_light import finish
        finish(d,kind)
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


def key_light(actor,side,lighting):
    """Ánh sáng chính chuyển dần sang màu bóng đổ ở phía khuất."""
    temperature = {"warm":(1.07,1,.89),"night":(.76,.83,1.03),"cool":(.91,.98,1.06)}
    gains = temperature.get(lighting,(1,1,1))
    rgb = actor.convert("RGB")
    def grade(scale):
        return rgb.point([min(255,round(v*k*scale)) for k in gains for v in range(256)])
    ramp = Image.linear_gradient("L").rotate(90 if side==1 else -90).resize(actor.size)
    lit = Image.composite(grade(.87),grade(1.07),ramp)
    if lighting=="night":
        # Bù sáng vùng tối, giữ chi tiết vùng sáng và kênh alpha.
        lit = lit.point([round(255*(v/255)**.74) for v in range(256)]*3)
    lit.putalpha(actor.getchannel("A"))
    return lit


def compose(job,shot,plates,layers,objects=None,capture=None):
    w,h = size = tuple(job["size_px"])
    env = job["environments"][shot["setting"]]
    style = shot["direction"]["style"]
    plate = plates.get(shot["setting"])
    illustrated = style in premium.STYLES and not layers
    book = illustrated and style==premium.BOOK
    if book:
        from . import book_acting, book_light, book_places, book_layout
        free_stage = book_layout.free_stage(shot,env)
        floor_layers = []
        pair = book_acting.pair_mode(shot,env,job["cast"])
        lights = []
    places = book_places.LOCATIONS if book else ("pier","wharf","marsh","wood")
    painted = illustrated and plate is None and "image" not in env and env["location"] in places
    if painted:
        extra = (shot["world"]["weather"],shot["lighting"],env.get("light","left")) if book else ()
        plate = premium.landscape(env["location"],shot["world"]["time"],size,env["seed"],style,*extra)
    if plate is None:
        plate = (production.environment_image(env["image"],size) if "image" in env else
                 scenery(env["location"],env["tone"],size,env["seed"]))
    horizon = env.get("horizon",.47)+shot["direction"]["horizon"]-.47
    zoom = shot["zoom"]
    pan = shot["pan"]
    if book and painted and free_stage and not env.get("pin_view"):
        # Gần hơn ở tương tác, giữ mốc kiến trúc trong góc toàn.
        if shot["action"] in ("hug","give","talk","hide") and shot["camera"] in ("two_shot","medium"):
            zoom *= 1.088 if h>w else 1.052
            pan = max(-.83,min(.83,pan*1.55))
        elif h>w and len(shot["actors"])==3 and shot["camera"]!="establishing":
            zoom *= 1.13
    left = (w-w/zoom)*(1+pan)/2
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
    if not painted:
        ground(image,env,horizon)
    if not painted and shot["world"]["time"]=="night":
        image = Image.blend(ImageEnhance.Color(image).enhance(.48),Image.new("RGB",size,"#162557"),.48)
    elif env.get("pin_view") and shot["lighting"]=="warm":
        image = Image.blend(image,Image.new("RGB",size,"#FFBD76"),.13)
    if "palette" in env:
        image = Image.blend(image,Image.new("RGB",size,env["palette"]),.09)
    reference = image.copy()
    # Chỉ xuất lớp khi trình chỉnh yêu cầu, không lưu vào báo cáo hoặc cache.
    if capture is not None:
        capture(None, None, reference, (0,0))

    owner = None
    def shadow(key,*args):
        callback = None if capture is None else lambda layer,pos: capture(key,owner,layer,pos)
        production.apply_contact_shadow(image,*args,capture=callback)

    def effect_layer(key):
        layer = Image.new("RGBA",size)
        capture(key,owner,layer,(0,0))
        return layer
    warnings,boxes,feet,sockets,items = [],{},{},{},{}
    warnings.extend(shot.get("rig_warnings",[]))
    actors = shot["actors"]
    placement = shot["placement"]
    light = 1 if env.get("light","left")=="left" else -1
    visual = shot.get("visual",{})
    transforms = visual.get("actors",{})
    def prop_position(item,x,y,length):
        change = visual.get("props",{}).get(item,{})
        return x+w*change.get("dx",0),y+h*change.get("dy",0),length*change.get("scale",1)

    def draw_item(item,x,y,length,tilt=0,positioned=False):
        if not positioned:
            x,y,length = prop_position(item,x,y,length)
        display = token(job["props"][item],max(1,round(length)),illustrated,book)
        items[item] = (round(x),round(y))
        if book and job["props"][item]["kind"] in ("lantern","star"):
            lights.append((item,items[item],length,owner))
        tilt += visual.get("props",{}).get(item,{}).get("rotation",0)
        if tilt:
            display = display.rotate(tilt,Image.Resampling.BICUBIC,expand=True)
        px,py = round(x-display.width/2),round(y-display.height/2)
        if px<0 or py<0 or px+display.width>w or py+display.height>h:
            warnings.append(f"{item} vượt khung")
        if objects is not None:
            objects["props",item] = (px,py,display.width,display.height)
        if capture is not None:
            pinned = "pin" in visual.get("props",{}).get(item,{})
            capture(("props",item),None if pinned else owner,display,(px,py))
        image.paste(display,(px,py),display)

    occupied = [c["x"] for c in placement.values()]
    anchors = {}
    putting = shot["prop"] if shot["action"]=="put" and shot["prop"] not in env.get("anchors",{}) else ""
    landing = (book_layout.floor_x(shot,env,putting,h>w)
               if book and putting and free_stage and placement[actors[0]]["yaw"]>=0 else None)
    kneel_item = shot["prop"] if placement[actors[0]].get("kneeling") else ""
    for i,item in enumerate(shot["ground_props"]):
        if item==kneel_item and item not in env.get("anchors",{}):
            putting = item
            continue
        if item==putting:
            continue
        free = max((.82,.18,.5,.32,.68),key=lambda a:min(abs(a-b) for b in occupied))
        free = env.get("anchors",{}).get(item,free)
        if (illustrated and len(actors)==1 and not i and not env.get("forbidden_zones")
                and item not in env.get("anchors",{}) and "ground_y" not in placement[actors[0]]):
            gap = .348 if h>w else .21
            free = min(.86,occupied[0]+gap) if occupied[0]<.5 else max(.14,occupied[0]-gap)
        if (book and putting and item!=putting and item not in env.get("anchors",{})
                and not env.get("forbidden_zones") and len(actors)==1):
            # Chừa khoảng cho vật vừa hạ ở bên tay thuận.
            free = .19 if placement[actors[0]]["yaw"]>=0 else .81
        slot_x = book_layout.floor_x(shot,env,item,h>w) if book else None
        if slot_x is not None:
            free = slot_x
        occupied.append(free)
        x,y = w*free, h*(.938+.033*(i//2))
        radius = min(w,h)*(.081 if book and len(actors)==1 and not i else .062)
        if slot_x is not None:
            radius = min(w,h)*(.081 if h>w else .075)
        x,center,length = prop_position(item,x,y-radius,2*radius)
        anchors[item] = (x,center)
        if item in visual.get("props",{}):
            y = center+length/2
        if slot_x is not None:
            floor_layers.append((item,x,center,length,y))
            continue
        shadow(("props",item),x,y,length,length)
        draw_item(item,x,center,length,positioned=True)
    for name in sorted(actors,key=lambda k:(transforms.get(k,{}).get("order",0),-placement[k]["depth"])):
        owner = ("actors",name)
        c = placement[name]
        profile = job["cast"][name]
        variant = profile.get("variants",{}).get(c["variant"],{})
        actor = layers.get(name)
        if actor is None:
            tucked = book and pair=="hug" and name==actors[1] and not transforms
            drawing = c
            if book:
                drawing = dict(c,embraced=tucked,eye_line=book_layout.eye_line(shot,name,job["cast"]))
            actor = sprite_actor(profile|variant,drawing,style)
        bounds = actor.getchannel("A").getbbox()
        if not bounds:
            raise ValueError(f"{shot['id']} — lớp {name} trống.")
        if name in layers and (0 in bounds[:2] or bounds[2]==actor.width or bounds[3]==actor.height):
            warnings.append(f"{name} chạm biên lớp 3D")
        points = actor.info.get("anchors",{})
        actor = actor.crop(bounds)
        x,y = round(w*c["x"]),round(h*c.get("ground_y",.886-.135*c["depth"]))
        ratio = (y/h-horizon)/(.886-horizon)
        target = min(y-.035*h,h*shot["direction"]["height"]*c["scale"]*ratio)
        if c.get("kneeling") or c["pose"] in ("sit","kneel","hide","take"):
            target *= .85
        if book and c["pose"]=="sit" and len(actors)==1 and "ground_y" not in c:
            target *= 1.12
        if (illustrated and len(actors)==1 and shot["camera"]=="establishing"
                and "ground_y" not in c and "x" not in shot.get("state",{}).get(name,{})
                and not env.get("forbidden_zones")):
            target = min(y-.05*h,target*1.52)
        if shot["camera"]=="over_shoulder" and name==actors[0]:
            target = min(y-.035*h,target*1.22)
        limit = min(x,w-x)*1.85
        automatic = "ground_y" not in c and "x" not in shot.get("state",{}).get(name,{})
        if illustrated and automatic:
            target = min(target,y-(.079 if style==premium.CUT else .065)*h)
        if len(actors)==3:
            limit = min(limit,w*.29)
        elif len(actors)==2:
            limit = min(limit,w*(.42 if shot["action"]=="hug" else .37))
            if illustrated and w<h and automatic and not env.get("forbidden_zones"):
                limit = min(min(x,w-x)*1.72,w*(.54 if shot["action"]=="hug" else .456))
                y -= round(h*.07)
                if profile["species"]=="rabbit":
                    target = min(target, w*.67*c["scale"]*ratio)
        if book and h>w and free_stage:
            x,y,target,limit = book_layout.portrait(shot,name,w,h,x,y,target,limit)
        if landing is not None and name==actors[0]:
            if h>w:
                limit = min(limit,w*(.56 if landing<.65 else .815))
            y = round(h*.861)
        if illustrated and automatic:
            # Chừa cả phần bóng giấy trong lề 5%. Transform thủ công vẫn áp dụng sau.
            usable = 2*(min(x,w-x)-.052*w)
            padding = .054*actor.height/actor.width if style==premium.CUT else 0
            limit = min(limit,usable/(1+padding))
        close = (shot["camera"]=="close_up" and len(actors)==1 and "ground_y" not in c
                 and not shot["ground_props"] and c["pose"] not in ("take","sit","kneel"))
        anchor = points.get("eyes",points.get("head"))
        if close:
            target = h*(1.12 if c["held"] else 1.37)
            if anchor and c.get("anatomy")=="quadruped":
                target = h*1.64
        nuzzle = c.get("nuzzle") and anchor and len(actors)==2
        if nuzzle:
            # Tỷ lệ từ chân đến đầu chung cho hai con vật, kể cả khung dọc.
            target = min(h*.53,w*.32)/max(.45,1-(anchor[1]-bounds[1])/actor.height)
            limit = w*.49
        if book and close and automatic and h>w:
            target = min(target,y-.055*h)
        actor = ImageOps.contain(actor,(max(1,round(limit)),max(1,round(target))),Image.Resampling.LANCZOS)
        rw,rh = actor.size
        if not illustrated:
            actor = production.match_plate_light(actor,reference,(x,y))
        actor = key_light(actor,light,shot["lighting"])
        if book and shot["world"]["time"]=="night" and shot["lighting"]=="warm":
            actor = Image.blend(actor,key_light(actor,light,"night"),.48)
        if illustrated:
            actor = premium.relief(actor,style,light,shot["lighting"]=="night",
                                   not book and job["props"].get(c["held"],{}).get("kind")=="lantern")
        actor = art_finish(actor,style)
        aw,ah = actor.size
        if close and ah>.95*h:
            y = ah+round(h*.045)
        auto = automatic
        if (auto and not env.get("forbidden_zones") and len(actors)==2
                and shot["action"] in ("give","hug") and shot["camera"]!="over_shoulder"):
            reach = .38 if shot["action"]=="give" else (.30 if name in layers else .225)
            if illustrated:
                reach = .405 if shot["action"]=="give" else .222
            x = round(w*.5+(-1 if name==actors[0] else 1)*aw*reach)
        if anchor and auto and (close or nuzzle) and not env.get("forbidden_zones"):
            dx = (anchor[0]-bounds[0])*rw/(bounds[2]-bounds[0])-rw/2
            dy = (anchor[1]-bounds[1])*rh/(bounds[3]-bounds[1])+(ah-rh)/2
            if nuzzle:
                gap = min(w,h)*.045
                x = round(w*.5+(-gap if name==actors[0] else gap)-dx)
            else:
                x = round(w*.5-dx)
                if ah>h*.95:
                    y = round(ah+max(.035*h,.345*h-dy))
            x = max(aw//2,min(w-(aw+1)//2,x))
        if book and close and automatic and not env.get("forbidden_zones"):
            margin = round(.052*w)
            x = max(aw//2+margin,min(w-(aw+1)//2-margin,x))
            y = max(y,ah+round(.052*h))
        if book and pair:
            x,y = book_acting.align(pair,actors.index(name),w,h,x,y,aw,ah,points,bounds)
        if landing is not None and name==actors[0] and "grip" in points:
            wrist = (points["grip"][0]-bounds[0])*aw/(bounds[2]-bounds[0])
            x = round(max(aw/2+.052*w,min(w*.948-aw/2,landing*w+aw/2-wrist)))
        change = transforms.get(name,{})
        if illustrated and style==premium.CUT:
            y += (ah-rh)//2
        factor = change.get("scale",1)
        if factor != 1:
            width,height = max(1,round(aw*factor)),max(1,round(ah*factor))
            actor = actor.resize((width,height),Image.Resampling.LANCZOS)
            rw,rh = rw*width/aw,rh*height/ah
            aw,ah = width,height
        if change.get("mirror"):
            actor = ImageOps.mirror(actor)
        x += round(w*change.get("dx",0))
        y += round(h*change.get("dy",0))
        px,py = x-aw//2,y-ah
        if objects is not None:
            objects["actors",name] = (px,py,aw,ah)
        box = (px,py,px+aw,min(y,h))
        sockets[name] = {key:(round(px+(aw-rw)/2+(u-bounds[0])*rw/(bounds[2]-bounds[0])),
                              round(py+(ah-rh)/2+(v-bounds[1])*rh/(bounds[3]-bounds[1])))
                         for key,(u,v) in points.items()}
        if change.get("mirror"):
            sockets[name] = {k:(2*x-u,v) for k,(u,v) in sockets[name].items()}
        if px<0 or py<0 or px+aw>w or (y>h and not close) or y<h*.665:
            warnings.append(f"{name} vượt khung hoặc lệch sàn")
        def overlap(b):
            return max(0,min(box[2],b[2])-max(px,b[0]))*max(0,min(y,b[3])-max(py,b[1]))
        for other,b in boxes.items():
            if overlap(b)>.18*min(aw*ah,(b[2]-b[0])*(b[3]-b[1])) and shot["action"] not in ("hug","give"):
                warnings.append(f"{name} chồng {other}")
        for obstacle in env.get("obstacles",[]):
            ox,oy,ex,ey = obstacle
            if overlap(((ox*w-left)*zoom,(oy*h-top)*zoom,(ex*w-left)*zoom,(ey*h-top)*zoom)):
                warnings.append(f"{name} chạm vật cản")
        boxes[name],feet[name] = box,(x,y)
        if y<=h:
            shadow(owner,x+light*aw*.23,y,aw*1.34,ah*1.32)
            shadow(owner,x,y,aw,ah)
            outsole = actor.getchannel("A").crop((0,max(0,ah-max(5,ah//18)),aw,ah)).getbbox()
            if outsole:
                shadow(owner,px+(outsole[0]+outsole[2])//2,y,
                                                (outsole[2]-outsole[0])*1.12,ah*.44)
        back_view = abs(c["yaw"])>100
        def render_held_prop():
            direction = 1 if c["gaze"]=="right" else -1
            if change.get("mirror"):
                direction *= -1
            prop_x = x+direction*aw*(.36 if back_view else .24)
            prop_y = y-ah*(.40 if back_view else (.49 if c["pose"] in ("reach","cheer") else .34))
            length = min(aw*.52,ah*.245)
            if book and h>w and len(actors)==3 and free_stage:
                length = min(aw*.48,max(length,w*.132))
            if not back_view:
                prop_x,prop_y = sockets[name].get("hand",(prop_x,prop_y))
                if "hand" not in sockets[name] and "head" in sockets[name] and profile.get("asset",{}).get("type")=="animal":
                    # Thú bốn chân mang đồ bằng mõm. Điểm gốc xương đầu nằm sát cổ.
                    hx,hy = sockets[name]["head"]
                    length = min(length,ah*.19)
                    prop_x = hx+(0 if c["gaze"]=="front" else direction*aw*.105)
                    prop_y = hy+length*.94
                if not book and shot["action"]=="give" and name==actors[1] and actors[0] in sockets:
                    other = sockets[actors[0]].get("hand")
                    if other:
                        prop_x,prop_y = (prop_x+other[0])/2,(prop_y+other[1])/2
                focus = sockets[name].get("eyes",sockets[name].get("head"))
                if focus and abs(prop_x-focus[0])<length*.85 and abs(prop_y-focus[1])<length*.85:
                    prop_y = focus[1]+length*.9
                prop_x = min(w-length/2,max(length/2,prop_x))
                prop_y = min(h-length/2,max(length/2,prop_y))
            water = shot.get("water_target") if name==actors[0] else None
            binding = visual.get("props",{}).get(c["held"],{})
            grasps = []
            if book and not back_view and "grip" in sockets[name] and not binding and not water:
                kind = job["props"][c["held"]]["kind"]
                grip = sockets[name]["grip"]
                partner = None
                if pair=="give" and name==actors[1] and not transforms and actors[0] in sockets:
                    partner = sockets[actors[0]]["grip"]
                    if math.dist(grip,partner)<=length*1.12:
                        grasps.append((actors[0],partner,1))
                direction = (-1 if c["yaw"]<0 else 1)*(-1 if change.get("mirror") else 1)
                if c["pose"] in ("point","hug"):
                    direction *= -1
                grasps.append((name,grip,direction))
                prop_x,prop_y = book_acting.grasp(kind,grip,length,direction,partner)
                prop_x = min(w-length/2,max(length/2,prop_x))
                prop_y = min(h-length/2,max(length/2,prop_y))
                sockets[name]["hand"] = round(prop_x),round(prop_y)
            if "pin" in binding:
                pin = binding["pin"]
                prop_x,prop_y,length = w*pin["x"],h*pin["y"],min(w,h)*pin["size"]
            elif "slot" in binding or "bone" in binding:
                slot = binding.get("bone") or binding["slot"]
                if slot not in sockets[name]:
                    raise ValueError(f"{name} thiếu điểm neo {slot}.")
                prop_x,prop_y = sockets[name][slot]
            prop_x,prop_y,length = prop_position(c["held"],prop_x,prop_y,length)
            draw_item(c["held"],prop_x,prop_y,length,-38 if water else 0,True)
            for role,point,sign in grasps:
                who = job["cast"][role]
                who = who | who.get("variants",{}).get(placement[role]["variant"],{})
                skin = "#ffcea1" if who["species"] in ("human","fantasy") else who["coat"]
                fingers = book_acting.fingers(skin,length,sign)
                pos = (point[0]-fingers.width//2,point[1]-fingers.height//2)
                if capture is not None:
                    capture(("actors",role),("actors",role),fingers,pos)
                image.paste(fingers,pos,fingers)
            if water:
                tx,ty = anchors[water]
                spout = prop_x+length*.54
                drops = effect_layer(("props",c["held"])) if capture is not None else image
                draw = ImageDraw.Draw(drops)
                for k in range(1,13):
                    t = k/13
                    dx = spout+(tx-spout)*t
                    dy = prop_y+(ty-prop_y)*t*t
                    draw.ellipse((dx-6,dy-7,dx+6,dy+7),"#85E9FF","#367FBA",2)

                if capture is not None:
                    image.paste(drops,(0,0),drops)

        if back_view:
            if c["held"]:
                render_held_prop()
            for item,slot in profile.get("attachments",{}).items():
                if slot=="belt":
                    draw_item(item,x,y-ah*.27,ah*.14)
        if capture is not None:
            capture(owner,owner,actor,(px,py))
        image.paste(actor,(px,py),actor)
        if name==actors[0] and putting:
            u,v = sockets[name].get("hand",(x+aw*.32,y-ah*.15))
            length = min(aw*.48,ah*.26)
            u = max(length/2,min(w-length/2,u))
            if c.get("kneeling"):
                u = min(w-length/2,x+aw*.58)
                v = y-length*.32
            else:
                v = min(y-length/2,max(v,y-length*.66))
            if landing is not None:
                length = min(w,h)*(.162 if h>w else .15)*factor
                v = y-length*.32
            u,v,length = prop_position(putting,u,v,length)
            shadow(("props",putting),u,v+length/2 if putting in visual.get("props",{}) else y,length,length)
            draw_item(putting,u,v,length,positioned=True)
        if not back_view and c["held"]:
            render_held_prop()
        for item,slot in profile.get("attachments",{}).items():
            if not back_view or slot!="belt":
                point = sockets[name].get(slot)
                if point is None:
                    if slot not in ("head","belt","hand"):
                        raise ValueError(f"{name} thiếu xương {slot} cho {item}.")
                    point = (x+aw*.26,y-ah*.37) if slot=="hand" else (x,y-ah*(.81 if slot=="head" else .27))
                draw_item(item,*point,ah*.14)
        if shot["action"]=="hide" and name==actors[0]:
            grass = effect_layer(owner) if capture is not None else image
            d = ImageDraw.Draw(grass)
            baseline = min(h,y)
            height_factor = visual.get("grass",1)
            if book and height_factor:
                if c["held"] and "grass" not in visual:
                    height_factor *= .65
                book_acting.thicket(d,px,baseline,aw,min(ah,(baseline-py)*.86 if close else ah)*height_factor,shot["world"]["time"]=="night")
            elif illustrated and height_factor:
                premium.bushes(d,px,baseline,aw,ah*height_factor)
            for j in range(20 if height_factor and not illustrated else 0):
                bx = px+j*aw/20
                blade = aw/15
                d.polygon([(bx-blade,baseline),(bx-blade,baseline-ah*(.12+.11*math.sin(j)**2)*height_factor),
                           (bx+blade,baseline)],("#324939","#53744A","#3D633F")[j%3])
            if capture is not None:
                image.paste(grass,(0,0),grass)
    if book:
        owner = None
        for item,x,center,length,baseline in floor_layers:
            shadow(("props",item),x,baseline,length,length)
            draw_item(item,x,center,length,positioned=True)
        # Không tự nối lại tay khi người dùng tách hai vai hoặc đổi thứ tự.
        if pair=="hug" and not transforms and not placement[actors[0]]["held"]:
            wrap = book_acting.embrace(shot,job["cast"],boxes,sockets)
            if wrap:
                layer,pos = wrap
                layer = key_light(layer,light,shot["lighting"])
                key = ("actors",actors[0])
                if capture is not None:
                    capture(key,key,layer,pos)
                image.paste(layer,pos,layer)
        for item,xy,length,role in lights:
            effect = book_light.source(size,xy,length,job["props"][item]["kind"],shot["world"]["time"]=="night")
            if effect:
                layer,pos = effect
                if capture is not None:
                    pinned = "pin" in visual.get("props",{}).get(item,{})
                    capture(("props",item),None if pinned else role,layer,pos)
                image.paste(layer,pos,layer)
    if "foreground" in env:
        front = production.foreground_image(env["foreground"],size).resize(size,Image.Resampling.BICUBIC,box=crop)
        if capture is not None:
            capture(None,None,front,(0,0))
        image.paste(front,(0,0),front)
    return image,dict(scene=shot["id"],boxes=boxes,feet=feet,sockets=sockets,items=items,warnings=warnings)
