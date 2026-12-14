"""Nghiệp vụ dự án và I/O. Không phụ thuộc Qt."""
from copy import deepcopy
from pathlib import Path
from uuid import uuid4
import io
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
from story_engine.schema import POSES


def parse_story(text, kind, title, repair=False, registry=None):
    if kind == "JSON":
        result = parse_json(text, repair)
        if not isinstance(result, dict) or not result.get("scenes"):
            raise ValueError("Cần storyboard v1 có danh sách scenes.")
        return result
    return draft(text, title, kind=="SRT", registry=registry)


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
                if dest.is_reserved():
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
            image = sprite_actor(data,dict(pose="look",expression="happy",yaw=0,gaze="front"))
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
