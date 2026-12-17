"""Phân tích bản nháp bằng dữ liệu khai báo và bố cục của compiler v1."""
from copy import deepcopy
import re
import unicodedata

from .schema import EMOTIONS, POSES, VIEWS, check, DIRECTOR
from .story_validation import validate


def supported_poses(profile, engine):
    if engine=="sprite" or not profile.get("model"):
        if not profile.get("sprites"):
            return POSES["enum"]
        supported = {s.split(":")[0] for s in profile["sprites"]}
    else:
        supported = set(profile.get("asset",{}).get("capabilities",[]))
        supported.update(profile.get("adapter",{}).get("poses",{}))
    return sorted(supported.intersection(POSES["enum"]))


def bible(board):
    notes = board.get("director",{}).get("bible",{})
    result = {}
    for key,p in board["characters"].items():
        if isinstance(p,str):
            result[key] = dict(asset=p)
            continue
        rig = p.get("adapter",{})
        expressions = (list(rig.get("expressions",{})) if p.get("model") else
                       sorted({k.split(":")[1] for k in p["sprites"] if ":" in k})
                       if p.get("sprites") else EMOTIONS["enum"])
        result[key] = dict(name=p["name"], species=p["species"], appearance=p["appearance"],
                           outfit=p["outfit"], scale=p["scale"], asset=p.get("asset",{}).get("id"),
                           style=board["style"], poses=supported_poses(p,"auto"),
                           expressions=expressions, animations=list(p.get("animations",{})))
        result[key].update(notes.get(key,{}))
    return result


def finding(sid,code,level,message,cause,hint,side=None,**extra):
    return dict(scene=sid,code=code,level=level,message=message,cause=cause,hint=hint,side=side,**extra)


def identities(board):
    seen = {}
    for key,profile in bible(board).items():
        sid = next((s["id"] for s in board["scenes"] if key in s["actors"]),None)
        for label in [profile.get("name",key),*profile.get("aliases",[])]:
            normalized = " ".join(unicodedata.normalize("NFC",label).casefold().split())
            if normalized in seen:
                yield finding(sid,"identity","error",f"Tên hoặc bí danh trùng “{label}”",
                              f"{seen[normalized]} và {key}","Chọn một ID duy nhất cho mỗi tên.")
            seen[normalized] = key
    for key in board.get("director",{}).get("bible",{}).keys()-board["characters"].keys():
        yield finding(None,"identity","error","Hồ sơ không có vai",key,"Kiểm tra ID nhân vật.")


def continuity(board,jobs):
    for note in board.get("warnings",[]):
        key,_,message = note.partition(" — ")
        yield finding(key if message else None,"draft","NEEDS_REVIEW",message or note,
                      "Ghi chú lúc nhập","Đối chiếu với lời kể và xác nhận mapping.")
    previous = None
    last = {}
    repeats = {}
    for shot in jobs.get("wide",{}).get("shots",[]):
        sid = shot["id"]
        if previous:
            for field,label in (("location","địa điểm"),("time","thời điểm"),("lighting","ánh sáng")):
                old = previous.get(field,previous["world"].get(field))
                new = shot.get(field,shot["world"].get(field))
                if old!=new and not shot.get("transition"):
                    yield finding(sid,field,"suggestion",f"Đổi {label}",f"{old} → {new}",
                                  "Xác nhận nhịp chuyển cảnh theo lời kể.")
            if set(previous["actors"]).isdisjoint(shot["actors"]) and previous["location"]==shot["location"]:
                yield finding(sid,"presence","NEEDS_REVIEW","Đổi toàn bộ vai trong khung",
                              previous["id"],"Đối chiếu chủ thể và vai ngoài khung.")
        for field,label in (("camera","góc máy"),("setting","nền")):
            repeats[field] = repeats.get(field,0)+1 if previous and previous[field]==shot[field] else 1
            if repeats[field] in (3,6) or repeats[field]%9==0:
                yield finding(sid,field,"warning",f"Lặp {label}",f"{repeats[field]} cảnh liên tiếp",
                              "Đổi góc nếu cần tạo nhịp hoặc giữ cảnh liên tục.")
        for key,c in shot["placement"].items():
            p = board["characters"][key]
            variant = p.get("variants",{}).get(c["variant"],{})
            current = (c["variant"],variant.get("outfit",p["outfit"]),variant.get("coat",p["coat"]),c["scale"])
            if key in last and current!=last[key]:
                yield finding(sid,"appearance","warning",f"{key} đổi tạo hình, trang phục hoặc tỷ lệ",
                              f"{last[key]} → {current}","Kiểm tra biến thể và tỷ lệ so với hồ sơ.")
            last[key] = current
            if c["pose"] not in supported_poses(p,"auto") and "animation" not in c:
                yield finding(sid,"capability","warning",f"{key} chưa khai báo tư thế {c['pose']}",
                              p["species"]+" · "+p["rig"],"Xem lại hành động hoặc chọn rig phù hợp.")
        previous = shot


def protected(scene,locked):
    return (scene["id"] in locked or bool(scene.get("visual")) or
            any(set(c)&{"x","depth","scale","yaw"} for c in scene.get("state",{}).values()))


def proposals(board,locked=(),orientation="wide"):
    previous = None
    for scene in board["scenes"]:
        sid = scene["id"]
        n = len(scene["actors"])
        if not previous or scene["location"]!=previous["location"]:
            camera,reason = "establishing","Giới thiệu địa điểm"
        elif n==3:
            camera,reason = ("wide" if orientation=="portrait" else "group"),"Giữ đủ ba vai"
        elif scene["action"] in ("fear","surprise") and n==1:
            camera,reason = "close_up","Phản ứng của nhân vật"
        elif scene.get("prop") and n==1:
            camera,reason = "medium","Nhấn chi tiết, giữ tay và đạo cụ"
        elif previous["camera"]==scene["camera"]:
            camera,reason = ("wide" if scene["camera"]=="medium" else "medium"),"Thay đổi nhịp góc máy"
        else:
            camera = None
        previous = scene
        if camera and scene["camera"]!=camera and not protected(scene,locked):
            yield finding(sid,"shot","suggestion",reason,scene["camera"],
                          f"Đổi sang {camera} cho cả hai khổ.",camera=camera,old=scene["camera"])


def apply_cameras(board,selected,locked=()):
    result = deepcopy(board)
    scenes = {s["id"]:s for s in result["scenes"]}
    for row in selected:
        scene = scenes[row["scene"]]
        if (protected(scene,locked) or scene["camera"]!=row["old"]
                or row["camera"] not in VIEWS["enum"]):
            raise ValueError("Cảnh đã đổi, đã khóa hoặc có bố cục riêng. Hãy kiểm tra lại.")
        scene["camera"] = row["camera"]
    return result


def framing(job,side):
    for shot in job["shots"]:
        sid = shot["id"]
        boxes = []
        visual = shot.get("visual",{})
        for key,c in shot["placement"].items():
            change = visual.get("actors",{}).get(key,{})
            x = c["x"]+change.get("dx",0)
            y = c.get("ground_y",.886-.135*c["depth"])+change.get("dy",0)
            height = shot["direction"]["height"]*c["scale"]*change.get("scale",1)
            radius = height*.21*(16/9 if side=="portrait" else 9/16)
            if (x-radius<.05 or x+radius>.95 or y-height<.05 or y>.95 or
                    (not boxes and abs(x-.5)>.32)):
                yield finding(sid,"safe","warning",f"Kiểm tra khoảng trống quanh {key}",
                              f"Tâm x={x:.2f}, đỉnh dự kiến {y-height:.2f}",
                              "Xem điểm nhấn, khoảng trên đầu và vùng an toàn trong Bố cục.",side)
            for other,cx,r in boxes:
                if abs(x-cx)<.8*(radius+r):
                    yield finding(sid,"overlap","warning",f"{key} có thể che {other}",
                                  "Khoảng ngang nhỏ so với chiều cao dự kiến",
                                  "Kiểm tra tương tác và thứ tự lớp.",side)
            boxes.append((key,x,radius))
        for key,change in visual.get("props",{}).items():
            pin = change.get("pin")
            if pin and any(not .05<=pin[k]<=.95 for k in ("x","y")):
                yield finding(sid,"prop_edge","warning",f"{key} gần biên","Đã ghim đạo cụ",
                              "Kiểm tra độ hiển thị trong khung.",side)


def inspect_board(board,locked=(),orientation="wide",registry=None,bindings=None):
    jobs = {}
    issues = []
    try:
        if registry is not None:
            for group,field in (("characters","actors"),("props","prop"),("locations","location")):
                for key,profile in board[group].items():
                    original = profile if isinstance(profile,str) else profile.get("asset",{}).get("id")
                    asset = (bindings or {}).get(group+"."+key,original)
                    if asset and (asset not in registry.entries or registry.entries[asset][0]!=group):
                        sid = next((s["id"] for s in board["scenes"]
                                    if (key in s[field] if field=="actors" else s.get(field)==key)),None)
                        issues.append(finding(sid,"asset","error",f"Thiếu tài nguyên {asset}",
                                              f"{group}.{key} → {asset}","Nạp thư viện hoặc chọn lại hồ sơ."))
            if issues:
                return dict(issues=issues,frames=[])
            board,_ = registry.resolve(board,bindings,validate=False)
        check(board.get("director",{}),DIRECTOR)
        result = validate(board,jobs=jobs)
    except (TypeError,ValueError,KeyError,AttributeError,IndexError,OSError) as exc:
        return dict(issues=[finding(None,"mapping","error","Không đọc được hồ sơ",str(exc),
                                    "Kiểm tra thư viện và dữ liệu nhập.")],frames=[])
    for item in result["issues"]:
        msg = item["message"]
        sid = item["scene"]
        if match:=re.search(r"^Cảnh ([\w-]+) —",msg):
            sid = match[1]
        if match:=re.search(r"\.scenes\[(\d+)\]",msg):
            s = board["scenes"][int(match[1])]
            sid = s.get("id") if isinstance(s,dict) else None
        issues.append(finding(sid,item["code"],item["level"],msg,
                              "Kiểm tra cấu trúc và trạng thái khi biên dịch",
                              "Kiểm tra vai, hành động, thời gian và đạo cụ ở cảnh này và cảnh trước.",
                              item["side"]))
    if not any(i["code"]=="schema" for i in issues):
        issues.extend(identities(board))
        issues.extend(continuity(board,jobs))
        for side,job in jobs.items():
            issues.extend(framing(job,side))
            for frame,shot in zip((f for f in result["frames"] if f["side"]==side),job["shots"]):
                if shot["prop"] and frame["props"][shot["prop"]]["status"]=="Hidden":
                    issues.append(finding(shot["id"],"hidden","warning","Đạo cụ ngoài khung",
                                          shot["prop"],"Kiểm tra người cầm và vị trí.",side))
        if len(jobs)==2:
            issues.extend(proposals(board,locked,orientation))
    else:
        for scene in board.get("scenes",[]) if isinstance(board.get("scenes"),list) else []:
            if isinstance(scene,dict) and (not scene.get("actors") or not scene.get("location")):
                issues.append(finding(scene.get("id"),"missing","NEEDS_REVIEW","Thiếu vai hoặc địa điểm",
                                      "Chưa nhận diện được từ nguồn","Gán vai và địa điểm trong bảng."))
    issues.sort(key=lambda i: (i["level"]!="error",i["side"] not in (None,orientation)))
    return dict(issues=issues,frames=result["frames"])
