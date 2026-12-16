"""Nghiệp vụ dự án và I/O. Không phụ thuộc Qt."""
from copy import deepcopy
from pathlib import Path
from uuid import uuid4
import hashlib
import io
from pathlib import PureWindowsPath
import json
import shutil
import subprocess
import sys

from PIL import Image
from dependencies import verify_gpu_snapshots, model_path
from paths import PathManager, SOURCE_ROOT
from story_engine.director import draft, parse_json, read, LIBRARY
from story_engine.jobs import writer_lock, RenderError, validate_png
from story_engine.model_cache import cpu_files, model_fingerprint
from story_engine.project import Project, prepare_assets, local, digest, write_json, scene_key
from story_engine.scenes import compile_board, direct_rigs, fingerprint
from story_engine.schema import POSES, PROPS, VIEWS, EMOTIONS


def parse_story(text, kind, title, repair=False, registry=None):
    if kind == "JSON":
        result = parse_json(text, repair)
        if isinstance(result, dict) and result.get("scenes"):
            return result
        if isinstance(result, dict) and "shots" in result:
            return adapt_legacy_shots(result, text, title)
        keys = ", ".join(sorted(result)) if isinstance(result, dict) else type(result).__name__
        raise ValueError("Không nhận diện được schema JSON. Hỗ trợ storyboard v1 có scenes hoặc legacy shots "
                         f"(cast, environments, props, shots). Trường nhận được: {keys}.")
    return draft(text, title, kind=="SRT", registry=registry)


def adapt_legacy_shots(data, source_text, title=""):
    """Đổi schema shots cũ sang storyboard v1, giữ nguyên JSON gốc trong source."""
    required = ("cast", "environments", "props", "shots")
    missing = [key for key in required[:3] if not isinstance(data.get(key), dict)]
    if not isinstance(data.get("shots"), list) or not data["shots"]:
        missing.append("shots")
    if missing:
        raise ValueError("Schema legacy shots cần object cast/environments/props và danh sách shots không rỗng. "
                         f"Thiếu hoặc sai kiểu: {', '.join(missing) or 'shots'}.")
    library = read(LIBRARY)
    prototypes = {profile["species"]: profile for profile in library.values()}
    characters = {}
    warnings = []
    for actor_id, legacy in data["cast"].items():
        if not isinstance(actor_id, str) or not isinstance(legacy, dict):
            raise ValueError("Schema legacy shots có cast không hợp lệ.")
        species = legacy.get("species")
        if species not in prototypes:
            raise ValueError(f"Cast {actor_id}: species {species!r} chưa có hồ sơ tương thích trong thư viện.")
        profile = deepcopy(prototypes[species])
        profile.update(name=actor_id.replace("_", " ").title(),
                       coat=legacy.get("coat", profile["coat"]),
                       scarf=legacy.get("scarf", profile["scarf"]))
        characters[actor_id] = profile

    locations = {}
    for location_id, legacy in data["environments"].items():
        if not isinstance(legacy, dict):
            raise ValueError(f"Địa điểm legacy {location_id} không phải object.")
        prompt_text = legacy.get("prompt")
        if not isinstance(prompt_text, str) or not prompt_text.strip():
            raise ValueError(f"Địa điểm legacy {location_id} thiếu prompt; không thể dựng nền.")
        locations[location_id] = dict(
            name=str(legacy.get("label") or location_id.replace("_", " ").title()),
            prompt=prompt_text,
            seed=legacy.get("seed", 1),
            ground="natural",
        )

    prop_profiles = {}
    unused_props = []
    for prop_id, legacy in data["props"].items():
        if not isinstance(legacy, dict):
            raise ValueError(f"Đạo cụ legacy {prop_id} không phải object.")
        kind = legacy.get("kind")
        if prop_id in PROPS["enum"]:
            mapped_kind = prop_id
        elif kind in PROPS["enum"]:
            mapped_kind = kind
        elif legacy.get("image"):
            mapped_kind = str(kind or "custom")
        else:
            unused_props.append(prop_id)
            continue
        prop_profiles[prop_id] = dict(name=str(legacy.get("name") or prop_id.replace("_", " ").title()),
                                      kind=mapped_kind)

    scenes = []
    aliases = {"overhead": "high_angle"}
    valid_cameras = set(VIEWS["enum"])
    valid_actions = set("look talk listen face chase give point hug walk sit run hide surprise fear celebrate take carry put kneel".split())
    valid_poses = set(POSES["enum"])
    valid_emotions = set(EMOTIONS["enum"])
    lighting_map = {"coast": ("day", "soft"), "dawn": ("dawn", "warm"),
                    "day": ("day", "soft"), "dusk": ("dusk", "warm"),
                    "night": ("night", "night"), "warm": ("day", "warm"),
                    "soft": ("day", "soft"), "cool": ("day", "cool")}
    legacy_state_fields = set()
    used_props = set()
    time_order = {name: index for index, name in enumerate(("dawn", "day", "dusk", "night"))}
    last_time = None
    inferred_transitions = []
    prop_places = {}
    prop_location_aliases = {}
    for index, shot in enumerate(data["shots"], 1):
        if not isinstance(shot, dict):
            raise ValueError(f"Shot {index}: cần object.")
        sid = shot.get("id")
        actors = shot.get("actors")
        location = shot.get("setting")
        if not isinstance(sid, str) or not isinstance(actors, list) or not actors:
            raise ValueError(f"Shot {index}: thiếu ID hoặc actors.")
        if location not in locations:
            raise ValueError(f"Shot {sid}: setting {location!r} không có trong environments.")
        missing_actors = [actor for actor in actors if actor not in characters]
        if missing_actors:
            raise ValueError(f"Shot {sid}: cast chưa khai báo {', '.join(missing_actors)}.")
        if len(actors) > 3:
            raise ValueError(f"Shot {sid}: có {len(actors)} nhân vật; giới hạn project là 3.")
        placements = shot.get("placement", {})
        state = {}
        for actor in actors:
            placement = placements.get(actor, {}) if isinstance(placements, dict) else {}
            if not isinstance(placement, dict):
                raise ValueError(f"Shot {sid}: placement của {actor} không hợp lệ.")
            converted = {}
            for key in ("yaw", "depth", "scale"):
                if key in placement:
                    converted[key] = placement[key]
            pose = placement.get("pose")
            if pose:
                converted["pose"] = pose if pose in valid_poses else "look"
                if pose not in valid_poses:
                    warnings.append(f"{sid} — {actor}: pose legacy {pose!r} chưa có trong v1; dùng look. JSON gốc được giữ trong source.")
            expression = placement.get("expression")
            if expression:
                if expression in valid_emotions:
                    converted["expression"] = expression
                else:
                    warnings.append(f"{sid} — {actor}: expression legacy {expression!r} không tương thích v1; giữ trong source.")
            for key in placement.keys() - {"yaw", "depth", "scale", "pose", "expression"}:
                legacy_state_fields.add(key)
            if converted:
                state[actor] = converted
        camera_source = shot.get("camera", "medium")
        camera = aliases.get(camera_source, camera_source)
        if camera not in valid_cameras:
            warnings.append(f"{sid} — camera legacy {camera_source!r} chưa có trong v1; dùng medium.")
            camera = "medium"
        pose_action = state.get(actors[0], {}).get("pose", "look")
        if pose_action == "carry" and "action" not in shot:
            # Carry is a valid character pose but a scene action with continuity
            # semantics. Legacy placement alone does not prove which prop is held.
            warnings.append(f"{sid} — pose carry được giữ, nhưng không suy diễn hành động mang/vật cầm; dùng action look.")
            pose_action = "look"
        action_source = shot.get("action", pose_action)
        action = action_source if action_source in valid_actions else "look"
        if action_source not in valid_actions:
            warnings.append(f"{sid} — action legacy {action_source!r} chưa có trong v1; dùng look.")
        scene = dict(id=sid, caption=shot.get("caption", ""), location=location, actors=actors,
                     duration=shot.get("duration", 2), action=action, camera=camera)
        if state:
            scene["state"] = state
        prop = shot.get("prop")
        if prop:
            if prop in prop_profiles:
                alias_key = (prop, location)
                if alias_key in prop_location_aliases:
                    scene_prop = prop_location_aliases[alias_key]
                elif prop not in prop_places or prop_places[prop] == location:
                    scene_prop = prop
                    prop_places[prop] = location
                    prop_location_aliases[alias_key] = prop
                else:
                    scene_prop = f"{prop[:42]}_{fingerprint([prop, location, sid])[:12]}"
                    prop_profiles[scene_prop] = deepcopy(prop_profiles[prop])
                    prop_location_aliases[alias_key] = scene_prop
                    warnings.append(f"{sid} — đạo cụ {prop!r} xuất hiện tại địa điểm khác mà không có sự kiện chuyển; "
                                    "tạo tham chiếu cảnh riêng giữ nguyên hình và tên, kiểm tra continuity. JSON gốc được giữ trong Source.")
                scene["prop"] = scene_prop
                used_props.add(scene_prop)
            else:
                warnings.append(f"{sid} — đạo cụ legacy {prop!r} không có hình v1; nội dung gốc được giữ trong source.")
        light_source = shot.get("lighting")
        if light_source:
            if light_source in lighting_map:
                scene["time"], scene["lighting"] = lighting_map[light_source]
                if last_time is not None and time_order[scene["time"]] < time_order[last_time]:
                    scene["transition"] = True
                    inferred_transitions.append(sid)
                last_time = scene["time"]
            else:
                warnings.append(f"{sid} — lighting legacy {light_source!r} chưa có trong v1; giữ prompt gốc trong source.")
        for key in shot.keys() - {"id", "caption", "setting", "actors", "placement", "camera", "lighting", "prop", "duration", "action"}:
            legacy_state_fields.add(key)
        scenes.append(scene)
    if unused_props:
        warnings.append("Đạo cụ chưa có hình tương ứng trong thư viện v1: " + ", ".join(unused_props) + ". Nội dung JSON gốc được giữ trong source.")
    if legacy_state_fields:
        warnings.append("Trường legacy không ánh xạ trực tiếp sang v1: " + ", ".join(sorted(legacy_state_fields)) + ". Xem JSON gốc trong Source.")
    if inferred_transitions:
        warnings.append("Đánh dấu transition tại các cảnh có thời gian lùi theo ánh sáng legacy: " +
                        ", ".join(inferred_transitions) + ". Kiểm tra lại timeline; JSON gốc được giữ trong Source.")
    board = dict(version=1, title=str(data.get("title") or title or "Truyện"), source=source_text,
                 style=data.get("style", "storybook"), characters=characters, locations=locations,
                 props={key: prop_profiles[key] for key in sorted(used_props)}, scenes=scenes)
    if warnings:
        board["warnings"] = warnings
    compile_board(board)
    return board


def open_project(path):
    p = Project.load(path)
    if not isinstance(p.data.get("outputs"),dict) or not isinstance(p.data.get("locked"),list):
        raise ValueError("Dự án thiếu danh mục đầu ra hoặc danh sách khóa.")
    config = p.data["settings"]
    if not all(isinstance(config.get(key),str) for key in ("engine","ai","renderer","profile")):
        raise ValueError("Thiếu cấu hình dựng.")
    for portrait in (False, True):
        job = compile_board(p.data["storyboard"], portrait)
        assets = prepare_assets(p.root, job)
        group = p.data["outputs"].get("portrait" if portrait else "wide", {})
        reports = {}
        for shot in job["shots"]:
            row = group.get(shot["id"], {})
            if row.get("status","pending") not in ("done","pending","failed","cancelled","stale"):
                raise ValueError("Trạng thái ảnh không hợp lệ.")
            for key in ("before","file","attempt"):
                if row.get(key):
                    local(p.root,row[key])
            if row.get("status") != "done":
                continue
            file = local(p.root, row["file"])
            if (not file.is_file() or digest(file) != row["sha256"]
                    or scene_key(job,shot,{},assets) != row["content"]):
                if shot["id"] in p.data["locked"]:
                    raise ValueError(f"Ảnh khóa {shot['id']} đã mất hoặc bị đổi.")
                row["status"] = "stale"
            if "warnings" not in row and "attempt" in row:
                batch = file.parent/"benchmark.json"
                if batch.is_file():
                    if batch not in reports:
                        reports[batch] = {r["scene"]:r["warnings"] for r in read(batch).get("layout",[])}
                    row["warnings"] = reports[batch].get(shot["id"],[])
    return p


def save_as(project, target):
    """Sao chép dự án và chứng cứ render, bỏ cache và tệp khóa."""
    root, target = project.root, Path(target).resolve()
    if target.is_relative_to(root) or target.exists() or target.is_symlink():
        raise ValueError("Chọn tên mới bên ngoài thư mục dự án gốc.")
    stage = target.with_name(".copy-"+uuid4().hex)
    with writer_lock(root):
        if Project.load(root).data["revision"] != project.data["revision"]:
            raise RenderError("conflict","Phiên bản trên đĩa đã đổi.")
        try:
            stage.mkdir()
            clone = Project(stage, deepcopy(project.data))
            refs = set()
            for group in clone.data["outputs"].values():
                for row in group.values():
                    for key in ("attempt","file","before"):
                        if row.get(key):
                            path = local(root,row[key])
                            if path.is_relative_to(root/"outputs") and len(path.relative_to(root).parts)>1:
                                refs.add(root/"outputs"/path.relative_to(root).parts[1])
                            elif path.is_file():
                                refs.add(path)
            for part in prepare_assets(root,compile_board(clone.data["storyboard"])):
                path = Path(part)
                if path.is_relative_to(root):
                    refs.add(path)
                    if path.suffix.lower()==".gltf":
                        model = read(path)
                        for resource in model.get("buffers",[])+model.get("images",[]):
                            uri = resource.get("uri","")
                            if uri and not uri.startswith("data:"):
                                refs.add(local(path.parent,uri))
            # Giữ cả nền hoặc sprite chưa xuất hiện trong các cảnh hiện tại.
            from story_engine.project import asset_fields
            for group in ("characters","locations","props"):
                for profile in clone.data["storyboard"][group].values():
                    for parent,key in asset_fields(profile):
                        asset = local(root,parent[key])
                        if asset.is_file():
                            refs.add(asset)
            for path in refs:
                dest = stage/path.relative_to(root)
                dest.parent.mkdir(parents=True,exist_ok=True)
                if path.is_dir():
                    for item in path.rglob("*"):
                        if item.is_symlink() or not item.resolve().is_relative_to(root):
                            raise ValueError("Không sao chép liên kết ngoài.")
                    shutil.copytree(path,dest,ignore=shutil.ignore_patterns("godot-userdata",".background-cache"))
                elif path.exists():
                    shutil.copy2(path,dest)
            clone.save()
            open_project(stage)
            stage.rename(target)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
    return open_project(target)


def art_status(p, side, sid):
    if sid in p.data.get("review",{}):
        return "issue"
    row = p.data["outputs"].get(side,{}).get(sid,{})
    if row.get("status")!="done":
        return "pending"
    return row.get("art",{}).get("status","pending")


def poses(profile, engine):
    if engine=="sprite" or not profile.get("model"):
        if not profile.get("sprites"):
            return POSES["enum"]
        supported = {s.split(":")[0] for s in profile["sprites"]}
    else:
        supported = set(profile.get("asset",{}).get("capabilities",[]))
        supported.update(profile.get("adapter",{}).get("poses",{}))
    return sorted(supported.intersection(POSES["enum"]))


def directions(board, side, settings, rows=None):
    job = compile_board(board, side=="portrait")
    result = {}
    for shot in job["shots"]:
        requested = deepcopy(shot["placement"])
        row = (rows or {}).get(shot["id"],{})
        engine = row.get("settings",settings)["engine"] if row.get("status")=="done" else settings["engine"]
        if engine in ("hybrid","godot"):
            direct_rigs(shot,job["cast"])
        shot["preview_engine"] = engine
        result[shot["id"]] = requested,shot
    return result


def quick_preview(p, side, sid):
    from story_engine.art import compose
    job = compile_board(p.data["storyboard"], side=="portrait")
    prepare_assets(p.root, job)
    job["size_px"] = (450,800) if side=="portrait" else (800,450)
    shot = next(s for s in job["shots"] if s["id"]==sid)
    image, _ = compose(job,shot,{}, {})
    buffer = io.BytesIO()
    image.save(buffer,format="PNG")
    return buffer.getvalue()


def inspect_background(source):
    """Validate a user background without changing project files."""
    path = Path(source)
    size = path.stat().st_size
    if size <= 0 or size > 100 * 1024 * 1024:
        raise ValueError("Ảnh nền phải lớn hơn 0 và không quá 100 MiB.")
    with Image.open(path) as image:
        image.verify()
    with Image.open(path) as image:
        fmt = image.format
        width, height = image.size
    extensions = {"PNG":"png", "JPEG":"jpg", "WEBP":"webp"}
    if fmt not in extensions:
        raise ValueError("Chỉ nhận ảnh nền PNG, JPEG hoặc WebP.")
    if width < 64 or height < 64 or width * height > 80_000_000:
        raise ValueError("Kích thước ảnh nền cần ít nhất 64×64 và tối đa 80 megapixel.")
    digest_value = hashlib.sha256(path.read_bytes()).hexdigest()
    return dict(path=path, format=fmt, extension=extensions[fmt], width=width, height=height,
                bytes=size, sha256=digest_value, orientation="portrait" if height > width else "landscape")


def store_background(source, project_root):
    info = inspect_background(source)
    root = Path(project_root).resolve()
    relative = Path("assets") / "backgrounds" / f'{info["sha256"]}.{info["extension"]}'
    destination = root / relative
    with writer_lock(root):
        folder = root / "assets" / "backgrounds"
        folder.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            if hashlib.sha256(destination.read_bytes()).hexdigest() != info["sha256"]:
                raise ValueError("Tệp nền cùng SHA-256 đã tồn tại nhưng nội dung không khớp.")
            return relative.as_posix(), False, info
        temporary = destination.with_name(destination.name + "." + uuid4().hex + ".tmp")
        try:
            shutil.copyfile(info["path"], temporary)
            if hashlib.sha256(temporary.read_bytes()).hexdigest() != info["sha256"]:
                raise ValueError("Ảnh nền thay đổi trong lúc sao chép; không nhập tệp.")
            with Image.open(temporary) as image:
                image.verify()
            temporary.replace(destination)
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    return relative.as_posix(), True, info


def export_plan(p, side, mode, ids):
    group = p.data["outputs"].get(side,{})
    ready, missing, pending = [],[],[]
    for scene in p.data["storyboard"]["scenes"]:
        sid = scene["id"]
        approved = art_status(p,side,sid)=="approved"
        if mode=="selected" and sid not in ids or mode=="approved" and not approved:
            continue
        if group.get(sid,{}).get("status")!="done":
            missing.append(sid)
        else:
            ready.append(sid)
            if not approved:
                pending.append(sid)
    return ready,missing,pending


def reserved_filename(name):
    # Tên xuất cần mở được trên Windows kể cả khi kiểm thử trên hệ khác.
    import ntpath
    if hasattr(ntpath, "isreserved"):
        return ntpath.isreserved(name)
    return PureWindowsPath(name).is_reserved()


def export_images(p, side, mode, ids, folder, numbered, allow_partial=False):
    ready,missing,pending = export_plan(p,side,mode,ids)
    if not ready or ((missing or pending) and not allow_partial):
        raise ValueError(f"Thiếu {missing}, chưa duyệt {pending}. Hãy kiểm tra lựa chọn.")
    target = Path(folder)/("Story-"+side+"-"+uuid4().hex[:10])
    stage = target.with_suffix(".partial")
    stage.mkdir()
    try:
        with writer_lock(p.root):
            if Project.load(p.root).data["revision"]!=p.data["revision"]:
                raise RenderError("conflict","Dự án đã đổi, hãy mở lại trước khi xuất.")
            board = p.data["storyboard"]
            job = compile_board(board,side=="portrait")
            assets = prepare_assets(p.root,job)
            shots = {s["id"]:s for s in job["shots"]}
            images = []
            for i,sid in enumerate(ready,1):
                row = p.data["outputs"][side][sid]
                dest = stage/(f"{i:03}.png" if numbered else sid+".png")
                if reserved_filename(dest.name):
                    raise ValueError("Tên tệp dành riêng cho Windows. Hãy chọn đánh số.")
                with local(p.root,row["file"]).open("rb") as src, dest.open("xb") as dst:
                    shutil.copyfileobj(src,dst)
                validate_png(dest,side=="portrait")
                if digest(dest)!=row["sha256"] or scene_key(job,shots[sid],{},assets)!=row["content"]:
                    raise ValueError(f"{sid} đã thay đổi.")
                images.append(dict(scene=sid,caption=shots[sid]["caption"],image=dest.name,
                                   sha256=row["sha256"],art=art_status(p,side,sid)))
            write_json(stage/"manifest.json",dict(title=board["title"],orientation=side,
                       revision=p.data["revision"],missing=missing,images=images))
            stage.rename(target)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return target


def doctor(full):
    command = [sys.executable,"-B","-X","utf8",str(SOURCE_ROOT/"studio.py"),"doctor",
               "--full" if full else "--quick","--json","--probe-timeout","45"]
    proc = subprocess.run(command,capture_output=True,encoding="utf-8")
    if proc.returncode:
        raise ValueError(proc.stderr or proc.stdout)
    return json.loads(proc.stdout)


def verify_models():
    paths = PathManager()
    results = {"gpu":verify_gpu_snapshots(paths)}
    for name in ("sdxs","lcm"):
        try:
            root = model_path(name,check_runtime=False)
            results[name] = model_fingerprint(root,cpu_files(root),full=True)
        except ValueError as error:
            results[name] = str(error)
    return results


def cache_info(project):
    folders = [PathManager().runtime_path("cache")]
    if project:
        folders.append(project.root/"cache")
    return {str(folder):sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
            for folder in folders}


def archive_cache(project):
    with writer_lock(project.root):
        cache = local(project.root,"cache")
        if not cache.is_dir() or cache!=project.root/"cache":
            raise ValueError("Không có cache dự án để lưu trữ.")
        dest = project.root/("cache-backup-"+uuid4().hex[:10])
        cache.rename(dest)
        return str(dest)


def asset_rows(registry,project):
    from story_engine.lite import sprite_actor
    roots = [(k,"characters",p,None) for k,p in read(LIBRARY).items()]
    roots.extend((k,g,p,r) for k,(g,p,r,_) in registry.entries.items())
    if project:
        for g in ("characters","props","locations"):
            roots.extend(("Dự án · "+k,g,p,project.root)
                         for k,p in project.data["storyboard"][g].items())
    result = []
    for k,group,profile,root in roots:
        meta = profile.get("asset",{})
        supported = poses(profile,"hybrid") if group=="characters" else []
        clips = list(profile.get("animations",{}))
        caps = set(meta.get("capabilities",[])) | set(supported) | set(clips)
        thumb = io.BytesIO()
        image = None
        if root and profile.get("image"):
            with Image.open(local(root,profile["image"])) as source:
                image = source.copy()
        elif root and (root/"job.json").is_file() and profile.get("model"):
            frames = read(root/"job.json").get("frames",[])
            for i,frame in enumerate(frames,1):
                path = root/f"{i:03}.png"
                if k in frame["actors"] and path.is_file():
                    with Image.open(path) as source:
                        image = source.copy()
                    break
        elif group=="characters" and not profile.get("model"):
            data = deepcopy(profile)
            if root:
                data["sprites"] = {n:str(local(root,f)) for n,f in data.get("sprites",{}).items()}
            style = project.data["storyboard"]["style"] if project and root == project.root else None
            image = sprite_actor(data,dict(pose="look",expression="happy",yaw=0,gaze="front"),
                                 style,thumbnail=True)
        if image:
            image.thumbnail((96,96))
            image.save(thumb,format="PNG")
        result.append(dict(id=k,name=profile["name"],type=meta.get("type",group),
                           license=meta.get("license","Nội bộ" if not root else "Chưa khai báo"),
                           poses=", ".join(supported),animations=", ".join(clips),caps=caps,
                           source=meta.get("source","Hồ sơ"),thumb=thumb.getvalue(),
                           fingerprint=meta.get("fingerprint",fingerprint(profile))))
    return result


def thumbnails(p,side):
    result = {}
    for k,row in p.data["outputs"].get(side,{}).items():
        if row.get("file"):
            try:
                with Image.open(local(p.root,row["file"])) as image:
                    image.thumbnail((136,80))
                    data = io.BytesIO()
                    image.save(data,format="PNG")
                    result[k] = (row["sha256"],data.getvalue())
            except (ValueError,OSError,KeyError):
                continue
    return result
