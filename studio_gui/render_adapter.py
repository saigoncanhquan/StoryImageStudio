"""Dùng chung bước ghép Sprite với bản dựng sản xuất."""
from copy import deepcopy
from io import BytesIO

from story_engine.art import compose
from story_engine.project import prepare_assets
from story_engine.scenes import compile_board


def supports_visual(settings, board=None, sid=None):
    if settings["engine"]=="hybrid" and board and sid:
        scene = next((s for s in board["scenes"] if s["id"]==sid),None)
        return bool(scene and all(board["characters"][k].get("model","").lower().endswith(".glb")
                                  for k in scene["actors"]))
    # Auto trên FAST/QUALITY có thể chọn Hybrid khi khởi chạy.
    return settings["engine"] == "sprite" or (
        settings["engine"] == "auto" and settings["profile"] == "LITE")


def read_layout(scene, side):
    # Migration lười. Cảnh cũ luôn có bố cục rỗng, không ghi khi chỉ mở.
    return deepcopy(scene.get("visual", {}).get(side, {}))


def write_layout(scene, side, layout):
    visual = scene.setdefault("visual", {"version": 1})
    if layout:
        visual[side] = deepcopy(layout)
    else:
        visual.pop(side, None)
        if len(visual) == 1:
            del scene["visual"]


def apply_draft(scene, side, layout):
    changes = layout.copy()
    scene["camera"] = changes.pop("camera",scene["camera"])
    write_layout(scene,side,changes)


def render_draft(root, board, side, sid, layout, *, live=False, inspect_actor=False, session=None):
    source = deepcopy(board)
    apply_draft(next(s for s in source["scenes"] if s["id"] == sid), side, layout)
    job = compile_board(source, side == "portrait")
    assets = prepare_assets(root, job)
    job["size_px"] = (540, 960) if side == "portrait" else (960, 540)
    shot = next(s for s in job["shots"] if s["id"] == sid)
    objects = {}
    layers = []
    def capture(key, owner, layer, pos):
        layers.append((key,owner,layer,pos))

    models = session.layers(job,shot,assets) if session else {}
    image, audit = compose(job, shot, {}, models, objects,capture if live else None)
    buffer = BytesIO()
    image.save(buffer, "PNG", compress_level=1)
    result = buffer.getvalue(), objects, audit["warnings"]
    if not live:
        return result
    # Dữ liệu RGBA được tạo trên worker. Qt chỉ nhận byte và tọa độ.
    pixels = []
    for key,owner,layer,(x,y) in layers:
        layer = layer.convert("RGBA")
        bounds = layer.getbbox()
        if bounds and bounds != (0,0,*layer.size) and layer.size == image.size and key:
            layer = layer.crop(bounds)
            x,y = x+bounds[0],y+bounds[1]
        pixels.append((key,owner,layer.tobytes(),layer.size,(x,y)))
    if inspect_actor:
        return (*result,pixels,job["cast"],shot,audit)
    return (*result,pixels)
