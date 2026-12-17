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


def prompt(text, *, board=None, target=None, orientation="wide", registry=None):
    from .planning import bible
    board = board or dict(characters=read(LIBRARY), style="storybook",
                          locations={slug(k):dict(name=k,ground=g,prompt=p,seed=401)
                                     for k,(g,p) in PLACES.items()})
    context = dict(target=target, orientation=orientation, style=board["style"],
                   characters=bible(board), locations=list(board["locations"]),
                   props=list(board.get("props",{})),
                   assets={k:v[0] for k,v in registry.entries.items()} if registry else {})
    context["profiles"] = {k:{f:p[f] for f in CHARACTER["required"]}
                           for k,p in board["characters"].items() if isinstance(p,dict)}
    context["places"] = {k:{f:p[f] for f in ("name","prompt","seed","ground") if f in p}
                         for k,p in board["locations"].items() if isinstance(p,dict)}
    return ("Chuyển nguyên văn truyện ở cuối thành một JSON đúng schema. Chỉ trả JSON. "
            "Không thêm sự kiện hay đổi lời. Giữ nguyên văn trong source. Dùng ID cố định, "
            "mô tả nền tiếng Anh, tách nhân vật khỏi nền. actors theo thứ tự chủ thể, đối tác. "
            "state chỉ ghi thay đổi theo ID. take nhặt prop, give trao prop đang giữ cho người thứ hai, "
            "put đặt xuống. Thời lượng tính bằng giây. Giữ mốc SRT nếu có. Không tự tạo đường dẫn tệp.\n"
            "Số cảnh chỉ là gợi ý. Tối đa ba vai mỗi cảnh. Không đổi ID, trang phục hoặc "
            "chủ đạo cụ khi chưa có sự kiện. Giữ thứ tự, ngày đêm và thời gian. "
            "Không bịa ngoại hình, quan hệ hay asset. Ghi điểm thiếu vào warnings. "
            "Dùng hồ sơ nội tuyến đúng schema, không chèn tệp. Ghi gợi ý gán asset vào warnings. "
            "Dùng profiles cho characters, places cho locations. Ghi target (nếu có), orientation "
            "và bí danh, quan hệ, phong cách trong director.bible theo schema. "
            "Ưu tiên khổ đã chọn, giữ khoảng trống quanh nhân vật.\n"
            +json.dumps(context,ensure_ascii=False)+"\n"+json.dumps(SCHEMA,ensure_ascii=False)+"\n\n"+text)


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


def segment(text, srt=False, target=None):
    """Giữ nguyên cue SRT. Chỉ tách thêm mệnh đề độc lập có tín hiệu hành động."""
    parts = list(cues(text,srt))
    if target is None or srt or len(parts)>=target:
        return parts
    result = []
    budget = target-len(parts)
    for part in parts:
        chunks = re.split(r"(?<=;)\s+(?=[A-ZÀ-Ỹ])",part["caption"])
        if (1<len(chunks)<=budget+1 and all(any(re.search(r"\b"+w+r"\b",c,re.I)
                                                for w in ACTIONS) for c in chunks)):
            budget -= len(chunks)-1
            result.extend(next(cues(c,False)) for c in chunks)
        else:
            result.append(part)
    return result


def draft(text,title="Truyện",srt=False,library=None,registry=None,*,target=None,bible=None,parts=None):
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
    provisional = set()
    for match in re.finditer(r"\b(thỏ|cáo|gấu)\s+(\w+)",text,re.I):
        name = match[2]
        if not name.istitle() or any(p["name"].casefold()==name.casefold() for p in library.values()):
            continue
        kind = species[match[1].casefold()]
        key = slug(name)
        if key and key not in library:
            library[key] = dict(deepcopy(prototypes[kind]),name=name)
            provisional.add(key)
    board = dict(version=1,title=title,source=text,style="storybook",characters={},locations={},props={},scenes=[])
    previous,place = [],None
    warnings = []
    for i,cue in enumerate(segment(text,srt,target) if parts is None else parts,1):
        line = cue["caption"].casefold()
        def mentions(word):
            return re.search(r"\b"+re.escape(word.casefold())+r"\b",line)
        names = []
        for key,c in library.items():
            labels = [c["name"],*(bible or {}).get(key,{}).get("aliases",[])]
            positions = [m.start() for label in labels if (m:=mentions(label))]
            if positions:
                names.append((min(positions),key))
        names.sort()
        mentioned = [key for _,key in names]
        for key in mentioned:
            board["characters"][key] = deepcopy(library[key])
        actors = mentioned or previous
        def warn(message):
            warnings.append(f"s{i:03} — {message}")
        for key in sorted(provisional.intersection(mentioned)):
            warn(f"{key} dùng tạo hình mẫu. Xác nhận ngoại hình và trang phục.")
            provisional.remove(key)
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
        transfer = re.search(r"\b(?:trao|đưa)\b.*?\bcho\b",line,re.S)
        ambiguous = action in ("give","take","put","carry") and (not mentioned or len(actions)>1
                or (action!="give" and len(mentioned)!=1)
                or (action=="give" and (len(names)!=2 or not transfer
                    or names[0][0]>=transfer.start() or names[1][0]<transfer.end()))
                or re.search(r"\b(không|chưa|đừng|định|muốn|sẽ|nếu|có thể)\b",line) or "?" in line
                or len({kind for word,(kind,_) in items.items() if mentions(word)})!=1)
        if ambiguous:
            warn("Chưa rõ thao tác hoặc chủ đạo cụ. Xác nhận người cầm và người nhận.")
            action = "look"
        camera = ("establishing" if i==1 else "action" if action in ("chase","run")
                  else "group" if len(actors)>2 else "two_shot" if len(actors)==2
                  else "close_up" if action in ("fear","surprise") else "medium")
        scene = dict(cue,id=f"s{i:03}",location=place,actors=actors,action=action,camera=camera)
        for word in sorted(items,key=len,reverse=True):
            if mentions(word) and not ambiguous:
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
    if target or bible:
        board["director"] = dict(bible={k:deepcopy(v) for k,v in (bible or {}).items()
                                       if k in board["characters"]})
        if target:
            board["director"]["target"] = target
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
