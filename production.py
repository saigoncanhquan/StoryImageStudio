"""Bố cục storyboard mở rộng và bảng duyệt ảnh."""
from functools import lru_cache
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat
import sprite

CAMERAS = {"wide": .37, "medium": .48, "close_up": .67, "overhead": .40, "over_shoulder": .55}


def asset_file(path, extension):
    if path.suffix.lower() != extension or not path.is_file():
        raise ValueError(f"Thiếu tài nguyên {extension}: {path}")
    return str(path.resolve())


@lru_cache(maxsize=32)
def raster(path, size):
    with Image.open(path) as source:
        return ImageOps.contain(source.convert("RGBA"),size,Image.Resampling.LANCZOS)


@lru_cache(maxsize=16)
def environment_image(path, size):
    with Image.open(path) as source:
        return ImageOps.fit(source.convert("RGB"),size,method=Image.Resampling.LANCZOS)


@lru_cache(maxsize=16)
def scenery(setting, tone, size, seed):
    image = sprite.backdrop(tone, size).copy()
    w,h = size
    draw = ImageDraw.Draw(image)
    unit = min(size) / 350
    for i in range(8):
        x = w * ((i*151+seed*31)%997)/997
        y = h*(.66+.04*math.sin(i))
        if setting in {"marsh","orchard","return"}:
            for sway in (-8,0,9):
                draw.line((x,y,x+sway*unit,y-25*unit),fill="#394b48",width=max(1,int(unit)))
                draw.ellipse((x+(sway-3)*unit,y-30*unit,x+(sway+3)*unit,y-21*unit),fill="#788265")
        elif setting in {"wharf","bridge","market"}:
            draw.line((x,y-30*unit,x,y+12*unit),fill="#665354",width=int(4*unit))
            draw.line((x,y-25*unit,x+w/9,y-22*unit),fill="#9f8473",width=int(2*unit))
        else:
            draw.polygon([(x-12*unit,y),(x,y-28*unit),(x+18*unit,y)],fill="#566077")
    if setting in {"tower","lantern_room"}:
        x = .73*w
        draw.polygon([(x-21*unit,h*.7),(x-11*unit,h*.3),(x+11*unit,h*.3),(x+21*unit,h*.7)],fill="#d0a48e")
        draw.ellipse((x-16*unit,h*.24,x+16*unit,h*.34),fill="#fce39b")
    return image


@lru_cache(maxsize=192)
def pose_sprite(species, coat, scarf, height, flip, pose, expression):
    base = sprite.character(species,coat,scarf,height,False).copy()
    d = ImageDraw.Draw(base)
    x,y = base.width*.55,height*.46
    if expression in {"worried","surprised"}:
        radius = height * (.018 if expression == "surprised" else .01)
        d.ellipse((x-radius,y-radius,x+radius,y+radius),fill="#402c34")
    elif expression == "relieved":
        d.arc((x-height*.035,y-height*.025,x+height*.035,y+height*.025),0,180,fill="#402c34",width=2)
    angle = {"reach":-9,"kneel":5,"brace":12,"point":-6,"carry":3,"listen":8,"step":-4,"look":0}[pose]
    rotated = base.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
    return ImageOps.mirror(rotated) if flip else rotated


def apply_contact_shadow(image, x, y, width, height, capture=None):
    radius_x, radius_y = max(3, int(width*.38)), max(2, int(height*.027))
    padding = radius_y*3
    shadow = Image.new("L", (2*(radius_x+padding), 2*(radius_y+padding)))
    ImageDraw.Draw(shadow).ellipse((padding,padding,padding+2*radius_x,padding+2*radius_y),fill=78)
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius_y*.65))
    position = (int(x)-radius_x-padding,int(y)-radius_y-padding)
    image.paste((22,22,29), position, shadow)
    if capture is not None:
        layer = Image.new("RGBA",shadow.size,(22,22,29))
        layer.putalpha(shadow)
        capture(layer,position)


def match_plate_light(display, plate, position):
    x,y = position
    radius = max(12, display.width//3)
    width,height = plate.size
    def limits(coordinate, axis):
        return max(0,min(axis-1,coordinate-radius)), max(1,min(axis,coordinate+radius))
    left,right = limits(x,width)
    top,bottom = limits(y,height)
    rgb = ImageStat.Stat(plate.crop((left,top,right,bottom))).mean
    luminance = sum(rgb)/3
    channels = [max(.78,min(1.1,.89+luminance/1800+(value-luminance)/720)) for value in rgb]
    rgb = display.convert("RGB").point([min(255, round(value*scale))
                                       for scale in channels for value in range(256)])
    rgb.putalpha(display.getchannel("A"))
    return rgb


@lru_cache(maxsize=16)
def foreground_image(path, size):
    with Image.open(path) as source:
        image = source.convert("RGBA")
    if image.getchannel("A").getextrema()[0] == 255:
        raise ValueError(f"Lớp tiền cảnh cần vùng trong suốt: {path}")
    return ImageOps.fit(image,size,Image.Resampling.LANCZOS)


def compose(job, shot, backgrounds, overlay=None):
    size = w,h = tuple(job["size_px"])
    environment = job["environments"][shot["setting"]]
    plate = backgrounds.get(shot["setting"])
    if plate is None and "image" in environment:
        plate = environment_image(environment["image"],size)
    image = (plate or scenery(shot["setting"],environment["tone"],size,environment["seed"])).copy()
    foreground = foreground_image(environment["foreground"], size) if "foreground" in environment else None
    pan = shot.get("pan",0)
    zoom = max(1, shot.get("zoom",1))
    if zoom > 1:
        crop_w,crop_h = w/zoom,h/zoom
        left = (w-crop_w)*(1+max(-1,min(1,pan)))/2
        top = (h-crop_h)/2
        image = image.resize(size,Image.Resampling.BICUBIC,box=(left,top,left+crop_w,top+crop_h))
        if foreground is not None:
            foreground = foreground.resize(size,Image.Resampling.BICUBIC,box=(left,top,left+crop_w,top+crop_h))
    reference = image.copy() if job.get("match_light") else None
    actors = shot["actors"]
    order = sorted(enumerate(actors),key=lambda item:-shot["placement"][item[1]]["depth"])
    for slot,name in order:
        conf = shot["placement"][name]
        x = w*conf.get("x",(slot+.5)/len(actors))
        y = min(h*conf.get("y",.79 if w<h else .91),h*(.80 if w<h else .96))-conf["depth"]*h*.14
        height = int(min(h*CAMERAS[shot["camera"]],w*.45)*conf["scale"])
        if reference is not None:
            height = max(1,round(height/(1+.23*max(-.6,min(1.0,conf["depth"])))))
        if conf["pose"] == "kneel":
            height = int(height*.83)
        if overlay is not None and name == actors[0]:
            bounds = overlay.getchannel("A").getbbox()
            if bounds is None:
                raise ValueError("Lớp nhân vật Godot trống.")
            display = overlay.crop(bounds)
            display.thumbnail((int(w*.34), height), Image.Resampling.LANCZOS)
        else:
            actor = job["cast"][name]
            sprites = actor.get("sprites",{})
            filename = sprites.get(f"{conf['pose']}:{conf['expression']}",sprites.get(conf["pose"]))
            if filename:
                display = raster(filename,(int(w*.34),height))
                if conf["yaw"] < 0:
                    display = ImageOps.mirror(display)
            else:
                display = pose_sprite(actor["species"],actor["coat"],actor["scarf"],height=height,
                                      flip=conf["yaw"]<0,pose=conf["pose"],expression=conf["expression"])
        if reference is not None:
            bounds = display.getchannel("A").getbbox()
            if bounds:
                display = display.crop(bounds)
            display = match_plate_light(display, reference, (int(x),int(y)))
            apply_contact_shadow(image, x, y, display.width, display.height)
        image.paste(display,(int(x-display.width/2),int(y-display.height)),display)
        if name == actors[0]:
            d = ImageDraw.Draw(image)
            radius = height*.065
            px,py = x+height*.17,y-height*.34
            prop = job["props"][shot["prop"]]
            kind = prop["kind"]
            if "image" in prop:
                item = raster(prop["image"],(int(radius*3),int(radius*3)))
                image.paste(item,(int(px-item.width/2),int(py-item.height/2)),item)
            elif kind == "light":
                d.ellipse((px-radius,py-radius,px+radius,py+radius),fill="#ffdda0",outline="#705046",width=3)
            elif kind == "paper":
                d.polygon([(px-radius,py-radius),(px+radius,py-radius*.7),(px+radius,py+radius),(px-radius,py+radius*.6)],fill="#fce2a3",outline="#705046")
            else:
                d.line((px-radius,py+radius,px+radius,py-radius),fill="#c29570",width=max(2,int(radius*.36)))
    if foreground is not None:
        image.paste(foreground,(0,0),foreground)
    return image


def contact_sheet(output, frames, destination="contact-sheet.jpg"):
    width,height = 250,196
    with Image.open(output/"001.png") as first_image:
        columns = min(len(frames),10 if first_image.width > first_image.height else 5)
    sheet = Image.new("RGB",(width*columns,height*math.ceil(len(frames)/columns)),"#181f28")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("DejaVuSans.ttf",14) if Path("DejaVuSans.ttf").is_file() else ImageFont.load_default(size=14)
    if Path("C:/Windows/Fonts/segoeui.ttf").is_file():
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",14)
    for index,shot in enumerate(frames):
        x,y = (index%columns)*width,(index//columns)*height
        with Image.open(output/f"{index+1:03}.png") as image:
            thumb = ImageOps.contain(image.convert("RGB"),(width-12,138))
        sheet.paste(thumb,(x+(width-thumb.width)//2,y+5))
        text = f"{index+1:02d}  {shot['caption']}"
        lines = [""]
        for word in text.split():
            line = (lines[-1]+" "+word).strip()
            if draw.textlength(line,font=font)>width-16:
                lines.append(word)
            else:
                lines[-1] = line
        draw.multiline_text((x+8,y+146),"\n".join(lines),font=font,fill="#f2e9d7",spacing=2)
    sheet.save(output/destination,quality=90)


def sprite_sheet(layers, output, frames):
    """Xuất một atlas minh họa theo thứ tự shot, mỗi ô 256 px."""
    tile, columns = 256, 8
    atlas = Image.new("RGBA",(tile*columns,tile*math.ceil(len(frames)/columns)))
    for index in range(len(frames)):
        with Image.open(layers/f"{index+1:03}.png") as layer:
            bounds = layer.getchannel("A").getbbox()
            if bounds is None:
                raise ValueError(f"Lớp {index+1} trống.")
            image = ImageOps.contain(layer.crop(bounds),(tile-8,tile-8))
        x,y = index%columns*tile,index//columns*tile
        atlas.paste(image,(x+(tile-image.width)//2,y+tile-image.height-4))
    atlas.save(output/"sprite-sheet.png")
