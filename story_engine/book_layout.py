"""Quy tắc khung hình Storybook. Không ghi vào scene hoặc profile."""


def free_stage(shot, env):
    return not (env.get("forbidden_zones") or env.get("obstacles") or
                any("distance" in t for t in shot.get("visual",{}).get("actors",{}).values()) or
                any("ground_y" in c or {"x", "depth", "scale"} & shot.get("state", {}).get(name, {}).keys()
                    for name, c in shot["placement"].items()))


def portrait(shot, name, w, h, x, y, target, limit):
    """Xếp vai chính ở trước, giữ vùng đầu của hai bạn bên trên."""
    names = shot["actors"]
    camera = shot["camera"]
    if len(names)==3 and camera in ("group", "wide", "establishing"):
        i = names.index(name)
        size = .94 if camera=="establishing" else 1
        x = round(w*(.5,.218,.782)[i])
        y = round(h*(.857,.667,.69)[i])
        limit = w*(.348,.33,.33)[i]*size
        target = min(h*(.325,.333,.333)[i]*size,target*1.14)
    elif len(names)==2 and camera!="over_shoulder":
        if shot["action"]=="hug":
            limit = w*.55
            y = round(.80*h)
        elif shot["action"]!="give":
            y = round(.778*h)
            if camera!="establishing":
                limit = min(.477*w,2*(min(x,w-x)-.052*w))
    return x,y,target,limit


def floor_x(shot, env, item, vertical):
    """Mốc màn hình theo thứ tự vật trên sàn, không giả định độ sâu thế giới."""
    if (item in env.get("anchors",{}) or env.get("forbidden_zones") or env.get("obstacles")
            or shot.get("water_target") or "image" in env):
        return None
    index = shot["ground_props"].index(item)
    slots = (.804,.573,.196,.415) if vertical else (.718,.577,.282,.423)
    return slots[index] if index<len(slots) else None


def eye_line(shot, name, cast):
    # Chỉ điều chỉnh trong hướng mặc định khi đích không mơ hồ.
    actors = shot["actors"]
    state = shot["placement"][name]
    if ({"yaw","gaze"} & shot.get("state",{}).get(name,{}).keys()
            or shot.get("visual",{}).get("actors") or shot.get("visual",{}).get("props")
            or abs(state["yaw"])!=29):
        return 0
    if len(actors)==2 and shot["action"] in ("talk","face","give"):
        other = actors[1-actors.index(name)]
        if (shot["placement"][other]["x"]-state["x"])*state["yaw"]<=0:
            return 0
        if shot["action"]=="give":
            return 6
        def level(role):
            profile = cast[role]
            return shot["placement"][role]["scale"]*(.82 if profile["species"]=="rabbit" else 1)
        return round(max(-6,min(6,22*(level(name)-level(other)))))
    if shot["prop"] and name==actors[0] and shot["action"] in ("take","put","kneel","carry"):
        return 4
    return 0
