"""Nhập truyện, bảo toàn nội dung nguồn và xuất yêu cầu cho LLM."""
from copy import deepcopy
import json
from pathlib import Path
import re
import unicodedata

from .schema import CHARACTER, SCHEMA, catalog, check

LIBRARY = Path(__file__).with_name("characters.json")


def parse_json(text, repair=False):
    def unique(pairs):
        data = {}
        for key,value in pairs:
            if key in data:
                raise ValueError(f"Khóa JSON lặp {key}. Hãy giữ đúng một giá trị.")
            data[key] = value
        return data

    if repair:
        text = text.lstrip("\ufeff").strip()
        wrapped = re.fullmatch(r'\x60{3}(?:json)?\s*(.*?)\s*\x60{3}',text,re.S|re.I)
        if wrapped:
            text = wrapped[1]
        text = re.sub(r'"(?:\\.|[^"\\])*"|,(?=\s*[\]}])',
                      lambda m:"" if m[0]=="," else m[0],text)
    try:
        return json.loads(text,object_pairs_hook=unique)
    except json.JSONDecodeError as err:
        raise ValueError(f"JSON sai ở dòng {err.lineno}, cột {err.colno}. Kiểm tra dấu nháy, ngoặc và dấu phẩy.") from err


def read(path,repair=False):
    return parse_json(Path(path).read_text(encoding="utf-8-sig"),repair)


def character_library(*collections):
    """Gộp các thư viện mà không ghi đè ID trùng có hồ sơ khác."""
    known = {}
    for data in collections:
        check(data,catalog(CHARACTER))
        for key,profile in data.items():
            if key in known and known[key]!=profile:
                raise ValueError(f"Hồ sơ {key} không khớp thư viện. Chọn ID khác hoặc khai báo variant.")
            known[key] = deepcopy(profile)
    return known


def prompt(text):
    return ("Chuyển nguyên văn truyện ở cuối thành một JSON đúng schema. Chỉ trả JSON. "
            "Không thêm sự kiện hay đổi lời. Giữ nguyên văn trong source. Dùng ID cố định, "
            "mô tả nền tiếng Anh, tách nhân vật khỏi nền. actors theo thứ tự chủ thể, đối tác. "
            "state chỉ ghi thay đổi theo ID. take nhặt prop, give trao prop đang giữ cho người thứ hai, "
            "put đặt xuống. Thời lượng tính bằng giây. Giữ mốc SRT nếu có. Không tự tạo đường dẫn tệp.\n"
            +json.dumps(SCHEMA,ensure_ascii=False)+"\n\n"+text)


def cues(text,srt):
    if not srt:
        for line in re.split(r"(?<=[.!?…])\s+|\r?\n+",text.strip()):
            if line.strip():
                yield dict(caption=line.strip(),duration=round(max(2,len(line.split())/3),3))
        return
    def stamp(value):
        match = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d)[,.](\d{3})",value)
        if not match:
            raise ValueError(f"Mốc SRT sai {value}.")
        h,m,s,ms = map(int,match.groups())
        return ((h*60+m)*60+s)*1000+ms
    last = -1
    for i,block in enumerate(re.split(r"\n[ \t]*\n+",text.replace("\r\n","\n").strip()),1):
        lines = block.splitlines()
        if lines and lines[0].strip().isdigit():
            lines.pop(0)
        if len(lines)<2 or lines[0].count("-->")!=1:
            raise ValueError(f"Khối SRT {i} thiếu thời gian hoặc lời.")
        start,end = map(stamp,re.split(r"\s*-->\s*",lines[0].strip()))
        if end<=start or start<last:
            raise ValueError(f"Khối SRT {i} đảo thời gian.")
        last = start
        yield dict(caption="\n".join(lines[1:]),start=start/1000,duration=(end-start)/1000)


def slug(text):
    raw = unicodedata.normalize("NFD",text.lower().replace("đ","d"))
    return re.sub("[^a-z0-9]+","_",raw.encode("ascii","ignore").decode()).strip("_")[:60]


ACTIONS = {"đuổi":"chase","trao":"give","đưa cho":"give","ôm":"hug","chỉ tay":"point","chạy":"run",
           "ngồi":"sit","núp":"hide","trốn":"hide","ngạc nhiên":"surprise","sợ":"fear",
           "reo":"celebrate","vui mừng":"celebrate","nhìn nhau":"face","đi":"walk","nói":"talk",
           "hỏi":"talk","nhặt":"take","cầm":"carry","đặt":"put","quỳ":"kneel","nghe":"listen"}
PLACES = {"bến cá":("deck","wooden fishing pier"),"đầm lau":("bank","reeds beside a marsh"),
          "sân trường":("stone","schoolyard"),"khu rừng":("grass","forest clearing"),
          "khu vườn":("grass","cottage garden"),"ngôi nhà":("wood","cottage"),
          "bờ sông":("bank","riverbank"),"cánh đồng":("grass","meadow")}
ITEMS = {"diều":"kite","đèn":"lantern","giỏ":"basket","hạt":"seed","hoa":"flower","chìa khóa":"key",
         "bản đồ":"map","táo":"apple","lá thư":"letter","bình tưới":"watering_can","chuông":"bell","ngôi sao":"star"}


def draft(text,title="Truyện",srt=False,library=None,registry=None):
    """Bản nháp quy tắc. Đòi hỏi biên tập nếu chưa gán được nhân vật hoặc địa điểm."""
    library = character_library(library if library is not None else read(LIBRARY))
    prototypes = {p["species"]:p for p in read(LIBRARY).values()}
    items = {word:(kind,dict(name=word,kind=kind)) for word,kind in ITEMS.items()}
    places = {word:(slug(word),dict(name=word,prompt=desc,ground=ground))
              for word,(ground,desc) in PLACES.items()}
    external = set()
    if registry:
        for key,(group,profile,_,_) in registry.entries.items():
            word = profile["name"].casefold()
            if group=="characters":
                library = character_library(library,{key:profile})
            else:
                (items if group=="props" else places)[word] = key,profile
            external.add((group,key))
    species = {"thỏ":"rabbit","cáo":"fox","gấu":"bear"}
    for match in re.finditer(r"\b(thỏ|cáo|gấu)\s+(\w+)",text,re.I):
        name = match[2]
        if not name.istitle() or any(p["name"].casefold()==name.casefold() for p in library.values()):
            continue
        kind = species[match[1].casefold()]
        key = slug(name)
        if key and key not in library:
            library[key] = dict(deepcopy(prototypes[kind]),name=name)
    board = dict(version=1,title=title,source=text,style="storybook",characters={},locations={},props={},scenes=[])
    previous,place = [],None
    warnings = []
    for i,cue in enumerate(cues(text,srt),1):
        line = cue["caption"].casefold()
        def mentions(word):
            return re.search(r"\b"+re.escape(word.casefold())+r"\b",line)
        names = sorted((mentions(c["name"]).start(),key) for key,c in library.items() if mentions(c["name"]))
        mentioned = [key for _,key in names]
        for key in mentioned:
            board["characters"][key] = deepcopy(library[key])
        actors = mentioned or previous
        def warn(message):
            warnings.append(f"s{i:03} — {message}")
        if not mentioned:
            warn("Không nhận diện được nhân vật" + (", dùng vai cảnh trước." if previous else "."))
        if len(actors)>3:
            warn("Vượt giới hạn 3 nhân vật. Cần chia cảnh.")
        previous = actors
        for word in sorted(places,key=len,reverse=True):
            if mentions(word):
                place,location = places[word]
                board["locations"].setdefault(place,{"seed":i*401,**location})
                break
        else:
            warn("Không nhận diện được địa điểm" + (", dùng địa điểm trước." if place else "."))
        actions = list(dict.fromkeys(a for word,a in ACTIONS.items() if mentions(word)))
        if len(actions)>1:
            warn("Có thể xung đột hành động " + ", ".join(actions))
        unsupported = [word for word in ("bơi","bay","leo","nhảy","múa","hát","chèo","lặn","ngủ") if mentions(word)]
        if unsupported or not actions:
            warn("Hành động chưa hỗ trợ hoặc chưa nhận diện " + ", ".join(unsupported or [line]))
        action = actions[0] if actions else "look"
        camera = ("establishing" if i==1 else "action" if action in ("chase","run")
                  else "group" if len(actors)>2 else "two_shot" if len(actors)==2
                  else "close_up" if action in ("fear","surprise") else "medium")
        scene = dict(cue,id=f"s{i:03}",location=place,actors=actors,action=action,camera=camera)
        for word in sorted(items,key=len,reverse=True):
            if mentions(word):
                kind,item = items[word]
                board["props"][kind] = deepcopy(item)
                scene["prop"] = kind
                break
        for item in dict.fromkeys(re.findall(r"\b(?:chiếc|cái|nhặt|cầm|trao|mang)\s+(?!(?:chiếc|cái)\b)(\w+)",line)):
            if not any(k.split()[0]==item for k in items):
                warn(f"Chưa có asset cho đạo cụ nghi vấn ‘{item}’.")
        if action in ("take","put","give","carry") and "prop" not in scene:
            warn("Thiếu đạo cụ cho hành động.")
        for word,time,light in [("sáng","dawn","warm"),("trưa","day","soft"),("chiều","dusk","warm"),("đêm","night","night")]:
            if mentions(word):
                scene.update(time=time,lighting=light)
                break
        board["scenes"].append(scene)
    if not board["scenes"]:
        raise ValueError("Truyện trống.")
    if warnings:
        board["warnings"] = warnings
    # ID trong bản nháp được phân giải lúc create để đường dẫn luôn theo manifest.
    for group,key in external:
        if key in board[group] and "asset" in board[group][key]:
            board[group][key] = key
    return board


def import_board(path,repair=False,library=None):
    path = Path(path)
    if path.suffix.lower()==".json":
        result = read(path,repair)
        check(result)
        return result
    return draft(path.read_text(encoding="utf-8-sig"),path.stem,path.suffix.lower()==".srt",library)
