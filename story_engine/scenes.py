"""Biên dịch toàn bộ timeline trước khi chọn cảnh để dựng."""
from copy import deepcopy
import hashlib
import json

from .schema import PROPS, check

ART = {"storybook":"watercolor children's picture book, warm gouache textures",
       "storybook-premium":"warm illustrated woodland, printed gouache",
       "cartoon-premium":"clean modern cel illustration",
       "paper-cut-premium":"hand-cut layered paper diorama",
       "cartoon":"cel animation, ink outlines, flat saturated colors",
       "paper-cut":"layered cut paper illustration, full-bleed scenery, crisp paper edges and soft shadows",
       "3d-cartoon":"rounded stylized 3D animation, soft global illumination",
       "low-poly":"faceted low poly illustration, full-bleed geometric trees and planar hills"}
# Chiều cao, độ phóng nền, cao độ đường chân trời biểu kiến
CAMERA = {"establishing":(.30,1,.47),"wide":(.42,1.04,.47),"medium":(.60,1.23,.49),
          "close_up":(.82,1.62,.52),"over_shoulder":(.63,1.37,.50),"low_angle":(.68,1.19,.59),
          "high_angle":(.47,1.11,.33),"two_shot":(.57,1.16,.48),"group":(.46,1.07,.45),
          "action":(.51,1.13,.43)}
POSE = {"walk":"step","chase":"run","give":"reach","celebrate":"cheer","put":"take","face":"look"}
MOOD = {"fear":"afraid","surprise":"surprised","celebrate":"happy","hug":"happy","chase":"determined"}
PAIR = {"chase","give","hug","face"}
TIMES = ("dawn","day","dusk","night")


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def background(board,place,world,variant=None):
    loc = board["locations"][place]
    view = world["view"]
    if view!="main" and view not in loc.get("views",{}):
        raise ValueError(f"{place} thiếu góc nhìn {view}.")
    angle = loc.get("views",{}).get(view,"front view")
    prompt = (f"{ART[board['style']]}, {loc['prompt']}, {angle}, {world['time']}, "
              f"{world['lighting']} light from {loc.get('light','left')}, {world['weather']}, "
              "empty scenery, clear dry level ground in lower third, distant horizon, no people, no text")
    env = dict(deepcopy(loc),prompt=prompt,tone={"day":"coast","night":"night"}.get(world["time"],"dawn"),
               location=place,**world)
    ref = loc.get("references",{}).get(view,loc.get("image"))
    alternatives = env.pop("backgrounds",{})
    if variant:
        if variant not in alternatives:
            raise ValueError(f"{place} thiếu nền {variant}.")
        ref = alternatives[variant]
    if ref:
        env["image"] = ref
    return env


def layout(scene,portrait):
    ids,action,cam = scene["actors"],scene["action"],scene["camera"]
    n = len(ids)
    height,zoom,horizon = CAMERA[cam]
    moving = action in ("walk","run","chase")
    # Giữ khoảng nhìn phía trước hành động, quay cận hơn trên khung ngang.
    height = min(.84,height*(1.05 if portrait else 1.28))
    if action in ("talk","give","fear","surprise","hug"):
        height = min(.84,height*1.09)
    direction = scene.get("state",{}).get(ids[0],{}).get("motion","right")
    if n==1:
        offset = .14 if moving or action=="point" else (.09 if scene.get("prop") else .045)
        xs = [.5+offset*(1 if direction=="left" else -1)*(.5 if portrait else 1)]
    elif n==2:
        spread = {"hug":.123,"give":.19,"talk":.221,"chase":.29}.get(action,.24)
        if not portrait:
            spread = {"give":.14,"hug":.084,"chase":.23}.get(action,.17)
        xs = [.50-spread,.50+spread]
        if cam=="over_shoulder":
            xs = [.23,.69]
    else:
        xs = [.5,.17,.83] if portrait else [.50,.231,.769]
    result = {}
    for j,name in enumerate(ids):
        gaze = "right" if n==1 or xs[j]<.5 else "left"
        if n==1 and cam=="close_up" and not moving:
            gaze = "front"
        if cam=="over_shoulder" and j==0:
            gaze = "right"
        depth = (-.3 if j==0 else .43) if cam=="over_shoulder" else (.22 if j and n==3 else .0)
        if action=="chase" and j:
            depth = .28
        active = j==0 or action in ("chase","walk","run","celebrate") or (j==1 and action in ("give","hug","face"))
        pose = POSE.get(action,action)
        result[name] = dict(x=xs[j],depth=depth,gaze=gaze,motion=direction if moving and active else "still",
                            pose=pose if active else "listen")
    return result,height,zoom,horizon


def compile_board(board,portrait=False):
    check(board)
    cast,props = board["characters"],board["props"]
    for key,item in props.items():
        if item["kind"] not in PROPS["enum"] and not item.get("image"):
            raise ValueError(f"Đạo cụ tùy chỉnh {key} thiếu image.")
    for key,loc in board["locations"].items():
        for name,(x,y) in loc.get("ground_anchors",{}).items():
            if name not in cast or not .08<=x<=.92 or not .72<=y<=.97:
                raise ValueError(f"{key} có điểm neo chân không hợp lệ cho {name}.")
        for x,y,right,bottom in loc.get("forbidden_zones",[]):
            if x>=right or y>=bottom:
                raise ValueError(f"{key} có vùng cấm không hợp lệ.")
    scenes,environments,seen,locked = [],{},{},{}
    for name,identity in cast.items():
        if "base" in identity.get("variants",{}):
            raise ValueError(f"{name} dùng tên biến thể dành riêng base.")
        for item in identity.get("attachments",{}):
            if item not in props:
                raise ValueError(f"{name} thiếu phụ kiện {item}.")
    states = {name:dict(held="",variant="base",expression="neutral") for name in cast}
    world = dict(time="day",lighting="soft",weather="clear",view="main")
    views = {}
    ground_items = {}
    consumed = set()
    for scene in board["scenes"]:
        if "visual" in scene:
            scene = scene.copy()
            visual = scene.pop("visual").get("portrait" if portrait else "wide")
            if visual:
                scene["visual"] = visual
        sid,names,place = scene["id"],scene["actors"],scene["location"]
        action,prop = scene["action"],scene.get("prop")
        def require(condition,message):
            if not condition:
                raise ValueError(f"Cảnh {sid} — {message}")
        require(sid not in seen,"ID bị lặp.")
        seen[sid] = True
        require(place in board["locations"],f"Chưa khai báo địa điểm {place}.")
        require(set(names)<=cast.keys(),"Nhân vật chưa khai báo.")
        require(set(scene.get("state",{}))<=set(names),"Trạng thái gán cho nhân vật ngoài cảnh.")
        visual = scene.get("visual",{})
        require(set(visual.get("actors",{})) <= set(names),"Bố cục chứa nhân vật ngoài cảnh. Hãy đặt lại trước khi đổi vai.")
        require(set(visual.get("props",{})) <= props.keys(),"Đạo cụ bố cục chưa khai báo.")
        require(not prop or prop in props,"Đạo cụ chưa khai báo.")
        require(prop not in consumed,"Đạo cụ đã chuyển trạng thái.")
        require(len(names)>1 or action not in PAIR and scene["camera"] not in ("two_shot","over_shoulder"),
                "Tương tác hoặc góc máy cần hai nhân vật.")
        require(scene["camera"]!="group" or len(names)>=3,"Cảnh nhóm cần ba nhân vật.")
        if "time" in scene and not scene.get("transition"):
            require(TIMES.index(scene["time"])>=TIMES.index(world["time"]) or not scenes,
                    "Thời gian đi lùi. Cần transition cho hồi tưởng hoặc ngày mới.")
        for key in ("time","lighting","weather"):
            if key in scene:
                world[key] = scene[key]
        world["view"] = views[place] = scene.get("view",views.get(place,"main"))
        variant = scene.get("background_variant")
        env = background(board,place,world,variant)
        plate_state = world["view"] if env.get("pin_view") else world
        if variant:
            plate_state = (plate_state,variant)
        setting = place+"_"+fingerprint(plate_state)[:12]
        environments.setdefault(setting,env)
        require(set(env.get("anchors",{}))<=props.keys(),"Điểm neo cho đạo cụ chưa khai báo.")
        conf,height,zoom,horizon = layout(scene,portrait)
        lead = names[0]
        if "replaces" in scene:
            old = scene["replaces"]
            require(prop and old!=prop and ground_items.get(old)==place and prop not in ground_items
                    and not any(v["held"]==prop for v in states.values()) and action not in ("give","put","take"),
                    "Cần vật cũ tại địa điểm và vật mới chưa sử dụng.")
            consumed.add(old)
            del ground_items[old]
        if "water_target" in scene:
            require(ground_items.get(scene["water_target"])==place
                    and props.get(states[lead]["held"],{}).get("kind")=="watering_can",
                    "Cần cầm bình tưới và có vật được tưới tại đây.")
        if action in ("take","give","put"):
            require(prop,"Hành động thiếu prop.")
            if action=="take":
                require(not states[lead]["held"] and not any(v["held"]==prop for v in states.values()),
                        "Tay đã bận hoặc đạo cụ đang thuộc nhân vật khác.")
                require(ground_items.get(prop,place)==place,"Đạo cụ nằm tại địa điểm khác.")
                ground_items.pop(prop,None)
                states[lead]["held"] = prop
            else:
                require(states[lead]["held"]==prop,"Không thể trao hoặc đặt đạo cụ chưa cầm.")
                states[lead]["held"] = ""
                if action=="give":
                    require(not states[names[1]]["held"],"Người nhận đang cầm đạo cụ khác.")
                    states[names[1]]["held"] = prop
                else:
                    ground_items[prop] = place
        for j,name in enumerate(names):
            c = conf[name]
            identity = cast[name]
            changes = scene.get("state",{}).get(name,{})
            state = states[name]
            if "held" in changes:
                require(changes["held"]==state["held"] or not scenes and action not in ("take","put","give"),
                        "Thay đổi vật cầm cần take, give hoặc put.")
                state["held"] = changes["held"]
            if "variant" in changes:
                state["variant"] = changes["variant"]
            require(state["variant"]=="base" or state["variant"] in identity.get("variants",{}),
                    f"{name} thiếu biến thể {state['variant']}.")
            state["expression"] = changes.get("expression",MOOD.get(action,state["expression"])
                                               if not j or action in ("hug","celebrate") else state["expression"])
            c.update(state)
            c.update(changes)
            if name in env.get("ground_anchors",{}):
                x,y = env["ground_anchors"][name]
                require("x" not in changes and "depth" not in changes,"Điểm neo chân xung đột với x hoặc depth.")
                c.update(x=x,ground_y=y,depth=(.886-y)/.135)
            y = c.get("ground_y",.886-.135*c["depth"])
            for left,top,right,bottom in env.get("forbidden_zones",[]):
                require(not (left<=c["x"]<=right and top<=y<=bottom),f"Chân {name} nằm trong vùng cấm.")
            if "animation" in c:
                require(c["animation"] in identity.get("animations",{}),"Clip chưa khai báo.")
                c["animation"] = identity["animations"][c["animation"]]
            if action=="carry" and not j:
                require(state["held"] and (not prop or prop==state["held"]),"Vật mang không khớp.")
            if "animation_frame" in c:
                require("animation" in c,"Cần chọn clip để đặt khung animation.")
            if c["motion"]!="still" and "gaze" not in changes:
                c["gaze"] = c["motion"]
            c.update(yaw=changes.get("yaw",{"left":-29,"right":29,"front":0}[c["gaze"]]),
                     scale=changes.get("scale",identity["scale"]))
            pose_map = identity.get("adapter",{}).get("poses",{}).get(c["pose"],{})
            if "turn" in pose_map and "yaw" not in changes and "animation" not in changes:
                c["yaw"] = pose_map["turn"]*(-1 if c["gaze"]=="left" else 1)
            if scene["camera"]=="over_shoulder" and not j:
                c["yaw"] = 142
            # Áp dụng sau khi tính continuity, không ghi ngược vào states.
            acting = visual.get("actors",{}).get(name,{})
            if "clip" in acting or "seconds" in acting:
                require("clip" in acting and "seconds" in acting and "model" in identity,"Clip GLB cần thời điểm và model.")
                require(f"{name}.pose" not in board.get("locks",[]),"Tư thế đang khóa.")
                c.update(animation=acting["clip"],seek_seconds=acting["seconds"])
            if "turn" in acting:
                c["yaw"] = acting["turn"]
            if "distance" in acting:
                require("ground_y" not in c,"Đã cố định neo chân, không thể đổi độ sâu.")
                c["depth"] = acting["distance"]
            for field in ("pose","expression","gaze"):
                if field in acting:
                    require(f"{name}.{field}" not in board.get("locks",[]),f"{name}.{field} đang khóa.")
                    c[field] = acting[field]
            if "gaze" in acting:
                c["yaw"] = {"left":-29,"right":29,"front":0}[c["gaze"]]
        for item,change in visual.get("props",{}).items():
            if "bone" in change:
                require(not ({"slot","pin"} & change.keys()) and any(
                    c["held"]==item and change["bone"] in board["characters"][role].get("adapter",{}).get("bones",{})
                    for role,c in conf.items()),"Vật không có neo GLB tương ứng.")
            if "slot" in change or "pin" in change:
                require(not ("slot" in change and "pin" in change),"Chỉ chọn một cách gắn.")
                require(any(c["held"]==item for c in conf.values()),"Chỉ đổi neo cho vật đang cầm.")
        held = [v["held"] for v in states.values() if v["held"]]
        require(len(held)==len(set(held)) and set(held)<=props.keys(),"Đạo cụ bị trùng hoặc thiếu.")
        if prop and prop not in held:
            require(ground_items.get(prop,place)==place,"Đạo cụ không ở địa điểm này.")
            ground_items[prop] = place
        for key in board.get("locks",[]):
            if "." in key:
                name,field = key.split(".",1)
                require(name in cast and field in ("variant","expression","held","gaze","motion","x","depth","pose"),
                        f"Khóa không hợp lệ {key}.")
                if name not in conf:
                    continue
                value = conf[name][field]
            else:
                require(key in world or key=="location",f"Khóa không hợp lệ {key}.")
                value = place if key=="location" else world[key]
            require(locked.setdefault(key,value)==value,f"Vi phạm khóa {key}.")
        # Dịch nhẹ điểm nhìn giữa các lần trở lại cùng nền mà không sinh lại ảnh AI.
        drift = (int(fingerprint(sid)[:4],16)/65535-.5)*.48
        scenes.append(dict(scene,setting=setting,placement=conf,lighting=world["lighting"],world=world.copy(),
                           ground_props=[k for k,v in ground_items.items() if v==place],
                           prop=prop or "",zoom=zoom,pan=(conf[lead]["x"]-.5)*.8+drift,
                           direction=dict(style=board["style"],height=height,horizon=horizon)))
    return dict(story_version=1,cast=deepcopy(cast),environments=environments,shots=scenes,
                props={"":dict(kind="none"),**deepcopy(props)})


def direct_rigs(shot, cast):
    """Chọn cử chỉ cho lớp GLB sau khi đã giải quyết continuity."""
    for name in shot["actors"]:
        profile = cast[name]
        asset = profile.get("asset",{})
        capabilities = asset.get("capabilities",[])
        state = shot["placement"][name]
        if not profile.get("model") or not capabilities or "animation" in state:
            continue
        pose = state["pose"]
        poses = profile.get("adapter",{}).get("poses",{})
        natural = "quadruped" in capabilities or profile.get("rig")=="quaternius-v1"
        state["anatomy"] = "quadruped" if natural else "humanoid"
        explicit = shot.get("state",{}).get(name,{})
        if "turn" in shot.get("visual",{}).get("actors",{}).get(name,{}):
            explicit = dict(explicit,yaw=state["yaw"])
        side = -1 if state["gaze"]=="left" else 1
        if natural and pose=="hug" and "hug" not in capabilities and "head" in profile["adapter"]["bones"]:
            state.update(pose="look",nuzzle=True)
            if "yaw" not in explicit:
                state["yaw"] = side*42
            shot.setdefault("rig_warnings",[]).append(f"{name} dùng cử chỉ áp đầu thay ôm vì rig bốn chân thiếu hug.")
        elif pose not in capabilities and pose not in poses:
            state["pose"] = "look"
            shot.setdefault("rig_warnings",[]).append(f"{name} thiếu dáng {pose}, dùng look.")
        if natural and shot["camera"]=="close_up" and pose in ("fear","surprise") and "yaw" not in explicit:
            state.update(yaw=side*20,pose="listen" if "listen" in capabilities else "look")
        if profile.get("rig")=="kaykit-v1" and pose in capabilities:
            if pose=="kneel" and "reach" in poses:
                state.update(pose="reach",kneeling=True)
                if "yaw" not in explicit:
                    state["yaw"] = side*69
            elif pose=="hug":
                state["animation_frame"] = 5
