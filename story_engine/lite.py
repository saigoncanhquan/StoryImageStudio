"""Nhân vật LITE. Tọa độ điểm gắn được trả cùng lớp RGBA."""
from PIL import Image, ImageDraw, ImageOps, ImageColor

INK = "#382839"


def tint(color, factor):
    return tuple(min(255, int(v*factor)) for v in ImageColor.getrgb(color))


def sprite_actor(profile,c,style=None,*,thumbnail=False):
    from production import raster
    pose,mood = c["pose"],c["expression"]
    files = profile.get("sprites",{})
    if style and style.endswith("-premium") and not files:
        from .premium import actor
        return actor(profile,c,style,thumbnail)
    fallback = {"fear":"hide","surprise":"listen","talk":"reach","take":"kneel"}.get(pose,pose)
    for key in (f"{pose}:{mood}",pose,f"{fallback}:{mood}",fallback):
        if key in files:
            im = raster(files[key],(660,800))
            return ImageOps.mirror(im) if c["yaw"]<0 else im

    im = Image.new("RGBA",(520,620))
    d = ImageDraw.Draw(im)
    coat,scarf = profile["coat"],profile["scarf"]
    species = profile["species"]
    human = species in ("human","fantasy") or profile.get("asset",{}).get("type") in ("human","fantasy")
    elf = species=="fantasy" or profile.get("asset",{}).get("type")=="fantasy"
    face = "#F3BA8A" if human else coat
    shadow = tint(coat,.72)
    shift = {"sit":98,"kneel":73,"take":76,"hide":72,"fear":28,"run":14}.get(pose,0)
    head = 260+{"run":27,"step":9,"take":37,"listen":18,"fear":-20,"reach":14}.get(pose,0)
    eyes = head+(0 if c["gaze"]=="front" else 21)
    def oval(x,y,w,h,color,outline=None):
        d.ellipse((x-w,y-h,x+w,y+h),color,outline,4)
    def limb(points,width,color):
        d.line(points,color,width,joint="curve")
        for x,y in points:
            oval(x,y,width//2,width//2,color)
    for s in (-1,1):
        toe = 260+s*49
        knee = (toe,508)
        foot = 567
        if pose in ("step","run"):
            toe += s*(68 if pose=="run" else 39)
            knee = (260+s*79,478 if s>0 else 505)
            if pose=="run" and s<0:
                foot -= 83
        elif pose=="sit":
            toe += s*64
            knee = (260+s*50,558)
        elif pose in ("kneel","take"):
            toe += 57*s
            knee = (260+s*86,490 if s>0 else 568)
            if s<0:
                toe -= 31
        limb([(260+s*48,435+shift),knee,(toe,foot)],62,shadow if s<0 else coat)
        oval(toe+7,foot,48,30,INK)
        oval(toe+18,foot-9,28,13,"#624553")
    y = shift
    oval(260,382+y,108,132,shadow)
    oval(265,372+y,101,128,coat)
    if human:
        for level in (396,436,476):
            oval(261,level+y,9,9,"#FFD675",INK)
    else:
        oval(267,411+y,67,85,"#FFE1B5")
    for s in (-1,1):
        x = head+s*88
        if human:
            oval(head+s*132,233+y,23,31,face,INK)
            if elf:
                d.polygon([(head+s*117,196+y),(head+s*190,168+y),(head+s*127,247+y)],face,INK,4)
        elif species=="fox":
            for a,b,top,color in ((52,45,55,coat),(28,37,88,"#F2947B")):
                d.polygon([(x-a,180+y),(x+s*b,top+y),(x+a,180+y)],color,INK,3)
        else:
            r = 104 if species=="rabbit" else 49
            oval(x,118+y,44,r,coat,shadow)
            oval(x,118+y,25,r*.78,"#DC9895")
    oval(head,221+y,143,118,face,INK)
    if human:
        hair = tint(coat,.41) if not elf else "#F5D067"
        d.chord((head-145,91+y,head+145,295+y),171,354,hair)
        for j in (-1,0,1):
            oval(head+67*j,156+y+13*j,45,34,hair)
        if not elf:
            for j in (-1,0,1):
                d.arc((head-108+j*42,118+y,head+4+j*42,191+y),200,265,tint(coat,.67),7)
        if elf:
            d.polygon([(head-138,147+y),(head-79,32+y),(head+124,114+y),(head+123,154+y)],coat,INK,4)
            limb([(head-123,132+y),(head+122,143+y)],25,scarf)
    else:
        oval(eyes,265+y,83,53,"#FFE2BB")
        oval(eyes,248+y,19,12,INK)
    for s in (-1,1):
        x = eyes+s*53
        if mood=="happy":
            d.arc((x-19,204+y,x+19,242+y),185,350,INK,9)
        else:
            r = 24 if mood in ("afraid","surprised") else 17
            oval(x,221+y,16,r+3,"white")
            oval(x+3,222+y,12,r,INK)
            oval(x,215+y,5,5,"white")
        if mood in ("afraid","worried","sad","determined","surprised"):
            rise = s*{"determined":-12,"surprised":0}.get(mood,9)
            limb([(x-18,189+y-rise),(x+16,189+y+rise)],7,INK)
        oval(x+s*11,259+y,17,8,"#EA8D79")
    if mood in ("afraid","surprised") or pose=="talk":
        oval(eyes,283+y,23 if pose=="talk" else 13,18,INK)
        oval(eyes,293+y,9,6,"#F79E9D")
    else:
        start = 180 if mood in ("sad","worried") else 0
        d.arc((eyes-34,261+y,eyes+34,300+y),start,start+180,INK,7)
    d.polygon([(267,342+y),(394,371+y),(371,428+y),(247,353+y)],scarf,INK,4)
    d.rounded_rectangle((156,324+y,365,371+y),23,scarf,INK,4)
    limb([(180,340+y),(300,340+y)],7,tint(scarf,1.32))
    for s in (-1,1):
        reach = s>0
        hand = (260+s*109,452+y)
        elbow = (260+s*100,415+y)
        if pose=="hug":
            hand = (460,383) if reach else (288,415)
            elbow = (414,404) if reach else (167,453)
        elif reach and pose in ("reach","point","talk"):
            hand = (260+s*204,{"point":294,"talk":327}.get(pose,376))
            elbow = (260+s*140,399 if pose=="talk" else 363)
        elif pose in ("cheer","surprise"):
            hand = (260+s*183,199 if pose=="cheer" else 298)
            elbow = (260+s*159,311 if pose=="cheer" else 384)
        elif pose=="hide" or (pose=="listen" and reach) or pose=="fear":
            hand = (head+s*{"hide":45,"listen":134,"fear":56}[pose],(230 if pose!="fear" else 305)+y)
            elbow = (260+s*139,335+y)
        elif pose in ("run","step"):
            hand = (260+s*169,376-s*(68 if pose=="run" else 42))
            elbow = (260+s*148,401)
        elif pose=="carry":
            hand = (260+s*54,437)
        elif pose=="take" and reach:
            hand = (422,525)
            elbow = (391,484)
        limb([(260+s*77,383+y),elbow,hand],57,shadow)
        limb([(260+s*77,380+y),elbow,hand],46,coat)
        oval(*hand,30,30,face,INK)
        if pose=="point" and reach:
            limb([(hand[0],hand[1]-10),(hand[0]+41,hand[1]-24)],18,face)
    if abs(c["yaw"])>100:
        oval(head,219+y,143,118,hair if human else coat)
        oval(260,421+y,99,83,coat)
    im = im.resize((round(im.width*profile["build"]),im.height),Image.Resampling.LANCZOS)
    flip = c["yaw"]<0
    if flip:
        im = ImageOps.mirror(im)
    points = dict(eyes=(eyes,217+y),head=(head,119+y),hand=(260,437) if pose=="carry" else hand,belt=(260,465+y))
    im.info["anchors"] = {k:((520-x if flip else x)*im.width/520,v) for k,(x,v) in points.items()}
    return im
