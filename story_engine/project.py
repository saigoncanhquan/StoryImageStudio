"""Thao tác project cục bộ và điều phối worker hiện có."""
from copy import deepcopy
from pathlib import Path, PureWindowsPath
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from uuid import uuid4
from threading import Lock

from PIL import Image, ImageChops, ImageStat

from dependencies import godot_binary, gpu_model, model_path
from doctor import godot_probe, hardware_profile
from paths import PathManager, SOURCE_ROOT
from python_runtime import select_runtime
from .director import read
from .jobs import RenderError, RenderJob, exclusive, validate_png, verify_batch
from .model_cache import cpu_files, model_fingerprint
from .scenes import compile_board, fingerprint

DEFAULTS = dict(profile="LITE",engine="auto",ai="auto",renderer="gl_compatibility")
ENGINES = ("auto","sprite","hybrid","godot")
BACKENDS = ("auto","offline","sdxs-cuda","lightning4","sdxs")
PROFILES = ("LITE","FAST","QUALITY")


def choose(settings):
    paths = PathManager()
    profile,engine,ai = (settings[k] for k in ("profile","engine","ai"))
    if profile not in PROFILES or engine not in ENGINES or ai not in BACKENDS:
        raise ValueError("Cấu hình sản xuất không hợp lệ.")
    if engine=="auto":
        engine = "sprite"
        if profile!="LITE":
            try:
                if godot_probe(godot_binary(None,paths)[0],paths):
                    engine = "hybrid"
            except (ValueError,OSError,subprocess.SubprocessError):
                pass
    if ai=="auto":
        ai = "offline"
        options = {"FAST":["sdxs-cuda"],"QUALITY":["lightning4","sdxs-cuda"],"LITE":[]}
        runtime = None
        for candidate in options[profile] if engine!="godot" else []:
            try:
                model = gpu_model(candidate,paths=paths)
                if runtime is None:
                    _,info = select_runtime(paths,"cuda",backend=(candidate,str(model.path)))
                    runtime = hardware_profile(info["packages"]["torch"]["details"])
                if candidate!="lightning4" or runtime=="NVIDIA_RTX_12GB":
                    ai = candidate
                    break
            except ValueError:
                continue
    if engine=="godot" and ai!="offline":
        raise ValueError("Nền AI dùng với Sprite hoặc Hybrid.")
    if settings["renderer"] not in ("gl_compatibility","forward_plus","auto"):
        raise ValueError("Renderer không hợp lệ.")
    return dict(engine=engine,ai=ai,renderer=settings["renderer"])


def write_json(path,data):
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp = path.with_name(uuid4().hex+".tmp")
    try:
        with temp.open("x",encoding="utf-8",newline="\n") as stream:
            json.dump(data,stream,indent=2,ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        temp.replace(path)
    except BaseException:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def digest(path,check=None):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024**2),b""):
            if check:
                check()
            h.update(block)
    return h.hexdigest()


ENGINE_VERSION = "4.2"
COMPOSER_VERSION = "4.2"


def render_settings(job, settings, check=None, full=False):
    config = choose(settings)
    backend = config["ai"]
    model_hash = "offline"
    if backend != "offline" and any("image" not in e for e in job["environments"].values()):
        if backend == "sdxs":
            root = model_path(backend, check_runtime=False)
            files = cpu_files(root)
        else:
            model = gpu_model(backend)
            root, files = model.path, model.files
        model_hash = model_fingerprint(root,files,check,full=full)
    return dict(config,engine_version=ENGINE_VERSION,composer_version=COMPOSER_VERSION,
                model_fingerprint=model_hash)


def local(root,name):
    if PureWindowsPath(name).anchor or ":" in str(name):
        raise ValueError(f"Cần đường dẫn tương đối bên trong project cho {name}.")
    path = (root/name).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Cần đường dẫn tương đối bên trong project cho {name}.")
    return path


def asset_fields(obj):
    for key in ("model","image","foreground"):
        if key in obj:
            yield obj,key
    for item in obj.get("adapter",{}).get("attachments",[]):
        yield item,"model"
    for key in ("sprites","references","backgrounds"):
        for item in obj.get(key,{}):
            yield obj[key],item
    for item in obj.get("variants",{}).values():
        yield from asset_fields(item)


def prepare_assets(root,compiled):
    paths = PathManager()
    assets = {}
    for group in ("cast","environments","props"):
        for obj in compiled[group].values():
            for parent,key in asset_fields(obj):
                ref = parent[key]
                path = local(root,ref)
                if not path.is_file():
                    category = ("characters" if key=="model" else "sprites") if group=="cast" else group
                    path = local((paths.data/"assets"/category).resolve(),ref)
                if not path.is_file():
                    raise ValueError(f"Thiếu tài nguyên {ref}.")
                if path not in assets:
                    assets[path] = [digest(path)]
                    if path.suffix.lower()==".gltf":
                        model = read(path)
                        for resource in model.get("buffers",[])+model.get("images",[]):
                            uri = resource.get("uri","")
                            if uri and not uri.startswith("data:"):
                                assets[path].append(digest(local(path.parent,uri)))
                parent[key] = str(path)
    return {str(p):v for p,v in assets.items()}


def scene_key(job,shot,settings,assets=None):
    people = {k:job["cast"][k] for k in shot["actors"]}
    items = set(shot["ground_props"])
    for name,actor in people.items():
        items.update(actor.get("attachments",{}))
        items.add(shot["placement"][name]["held"])
    props = {k:job["props"][k] for k in items if k}
    env = job["environments"][shot["setting"]]
    # Đường dẫn cục bộ chỉ xuất hiện trong job tạm. Khóa dùng nội dung asset.
    snapshot = deepcopy([people,props,env])
    if assets:
        for obj in [*snapshot[0].values(),*snapshot[1].values(),snapshot[2]]:
            for parent,key in asset_fields(obj):
                parent[key] = assets[parent[key]]
    # Phiên bản nét vẽ chỉ đổi khóa render. Khóa nội dung ảnh đã duyệt vẫn ổn định.
    if settings and shot["direction"]["style"]=="storybook-premium":
        settings = dict(settings, storybook_revision=4)
    return fingerprint([1,shot,snapshot,settings])


_REVIEW_THUMBS = {}
_REVIEW_LOCK = Lock()


def review(paths,destination,portrait,shas=None):
    tw,th,cols = (162,288,6) if portrait else (320,180,5)
    sheet = Image.new("RGB",((tw+4)*cols,(th+4)*((len(paths)+cols-1)//cols)),"#202330")
    thumbnails,near = {},[]
    for i,(sid,path) in enumerate(paths.items()):
        sha = (shas or {}).get(sid)
        cache_key = (sha,tw,th) if sha else None
        with _REVIEW_LOCK:
            cached = _REVIEW_THUMBS.get(cache_key) if cache_key else None
        if cached is not None:
            thumb,small = cached
        else:
            with Image.open(path) as im:
                thumb = im.convert("RGB").resize((tw,th),Image.Resampling.LANCZOS)
            small = thumb.resize((48,48))
            if cache_key:
                with _REVIEW_LOCK:
                    if len(_REVIEW_THUMBS)>=128:
                        _REVIEW_THUMBS.pop(next(iter(_REVIEW_THUMBS)))
                    _REVIEW_THUMBS[cache_key] = (thumb.copy(),small.copy())
        sheet.paste(thumb,((i%cols)*(tw+4)+2,(i//cols)*(th+4)+2))
        for prev,prior in thumbnails.items():
            score = sum(ImageStat.Stat(ImageChops.difference(small,prior)).mean)/3
            if score<3:
                near.append(dict(scenes=[prev,sid],rgb_mae=round(score,4)))
        thumbnails[sid] = small
    sheet.save(destination,quality=94)
    return near


def recover_frame(root,row,portrait,sid,batches):
    """Chỉ nhận PNG hoàn chỉnh của đúng lượt đang dở, bỏ qua mọi layer tạm."""
    if row.get("status") not in ("pending","failed") or "attempt" not in row:
        return
    run = local(root,row["attempt"])
    try:
        if "job_id" in row:
            if run.name != row["job_id"] or row.get("status")=="failed":
                return
            if run not in batches:
                batches[run] = None
                checksum = digest(run/"input.json")
                shots = read(run/"input.json")["shots"]
                settings = row["settings"]
                report,files = verify_batch(run,shots,settings["engine"],portrait)
                if (row.get("expected_model") and
                        report.get("model_fingerprint") != row["expected_model"]):
                    return
                if settings["engine"] in ("hybrid", "godot") and report.get("renderer") != settings["renderer"]:
                    return
                batches[run] = checksum,shots,files
            if batches[run] is None:
                return
            checksum,shots,files = batches[run]
            if checksum!=row["input_sha256"] or shots[row["frame"]-1]["id"] != sid:
                return
            path = files[sid]
        else:
            # Project Phase 4 chưa có job_id và có thể thiếu manifest khi mất điện.
            candidates = list(run.glob(f"*/{row['frame']:03}.png"))
            if len(candidates)!=1:
                return
            path = local(root,candidates[0].relative_to(root))
            validate_png(path,portrait)
    except (OSError,SyntaxError,ValueError,KeyError,TypeError,IndexError):
        return
    sha = digest(path)
    if row.get("sha256",sha)==sha:
        row.update(status="done",file=path.relative_to(root).as_posix(),sha256=sha,recovered=True)


class Project:
    def __init__(self,root,data):
        self.root = Path(root).resolve()
        self.data = data
        self._revision = data.get("revision",0)
        self._persisted = (self.root/"project.json").is_file()
        if data.get("version")!=1:
            raise ValueError("Phiên bản project chưa hỗ trợ.")

    @classmethod
    def create(cls,root,board,**settings):
        compile_board(board)
        obj = cls(root,dict(version=1,storyboard=deepcopy(board),settings=DEFAULTS|settings,outputs={},locked=[]))
        obj.root.mkdir(parents=True)
        obj.save()
        return obj

    @classmethod
    def load(cls,root):
        return cls(root,read(Path(root)/"project.json"))

    @exclusive
    def save(self):
        self._save()

    def _save(self):
        # writer_lock bảo vệ các writer hợp tác. Kiểm tra lại sau cả job dài.
        # Save As sao chép revision sang thư mục tạm chưa có project.json.
        path = self.root/"project.json"
        if self._persisted and (not path.is_file() or read(path).get("revision", 0) != self._revision):
            raise RenderError("conflict", "Project đã thay đổi trong lúc xử lý. Hãy nạp lại.")
        for group in ("characters","locations","props"):
            for item in self.data["storyboard"][group].values():
                for parent,key in asset_fields(item):
                    local(self.root,parent[key])
        revision = self._revision+1
        write_json(self.root/"project.json",dict(self.data,revision=revision))
        self.data["revision"] = self._revision = revision
        self._persisted = True

    @exclusive
    def update(self,board):
        self.stage_update(board)
        self._save()

    def stage_update(self,board,settings=None):
        """Kiểm tra trên bản làm việc. save() vẫn kiểm tra writer và revision."""
        old = self.data["storyboard"]
        config = self.data["settings"] if settings is None else settings
        if (config["profile"] not in PROFILES or config["ai"] not in BACKENDS
                or config["engine"] not in ENGINES
                or config["renderer"] not in ("gl_compatibility","forward_plus","auto")
                or config["engine"]=="godot" and config["ai"] not in ("offline","auto")):
            raise ValueError("Cấu hình sản xuất không hợp lệ.")
        outputs = deepcopy(self.data["outputs"])
        for portrait in (False,True):
            def content(source):
                job = compile_board(source,portrait)
                return {s["id"]:scene_key(job,s,{}) for s in job["shots"]}
            before,after = content(old),content(board)
            if any(before.get(sid)!=after.get(sid) for sid in self.data["locked"]):
                raise ValueError("Thay đổi ảnh hưởng cảnh đã duyệt. Hãy mở khóa trước.")
            group = outputs.get("portrait" if portrait else "wide",{})
            for sid in list(group):
                if sid not in after:
                    del group[sid]
                elif before.get(sid)!=after[sid] or (config != self.data["settings"] and sid not in self.data["locked"]):
                    group[sid]["status"]="stale"
        if "review" in self.data:
            self.data["review"] = {k:v for k,v in self.data["review"].items() if k in after}
        self.data.update(storyboard=deepcopy(board),outputs=outputs,settings=deepcopy(config))

    @exclusive
    def review_images(self, ids, orientation, decision, issue=""):
        """Quyết định cho đúng phiên bản PNG, độc lập khóa toàn cảnh."""
        if decision not in ("approved","rejected","issue") or not ids:
            raise ValueError("Cần chọn ảnh và trạng thái duyệt.")
        group = self.data["outputs"].get(orientation,{})
        job = compile_board(self.data["storyboard"], orientation=="portrait")
        assets = prepare_assets(self.root, job)
        shots = {s["id"]:s for s in job["shots"]}
        notes = self.data.get("review",{})
        for sid in ids:
            row = group.get(sid,{})
            if sid in self.data["locked"]:
                raise ValueError(f"Hãy mở khóa {sid} trước.")
            if (row.get("status")!="done" or digest(local(self.root,row["file"]))!=row["sha256"]
                    or scene_key(job,shots[sid],{},assets)!=row["content"]):
                raise ValueError(f"{sid} chưa có ảnh hiện hành hợp lệ.")
            if decision=="approved" and sid in notes:
                raise ValueError(f"{sid} còn lỗi chung cần giải quyết.")
        for sid in ids:
            group[sid]["art"] = dict(status=decision,issue=issue)
        self._save()

    @exclusive
    def approve(self,ids,locked=True):
        approved = set(self.data["locked"])
        valid = {s["id"] for s in self.data["storyboard"]["scenes"]}
        for sid in ids:
            if sid not in valid:
                raise ValueError(f"Không có cảnh {sid}.")
            if locked:
                if sid in self.data.get("review",{}):
                    raise ValueError(f"{sid} còn lỗi mỹ thuật chưa xử lý.")
                eligible = False
                for orientation,group in self.data["outputs"].items():
                    row = group.get(sid,{})
                    if row.get("status")!="done":
                        continue
                    if row.get("art",{}).get("status") in ("issue","rejected"):
                        raise ValueError(f"{sid} còn lỗi mỹ thuật ở {orientation}.")
                    path = local(self.root,row["file"])
                    job = compile_board(self.data["storyboard"],orientation=="portrait")
                    assets = prepare_assets(self.root,job)
                    shot = next(s for s in job["shots"] if s["id"]==sid)
                    if (not path.is_file() or digest(path)!=row["sha256"]
                            or scene_key(job,shot,{},assets)!=row["content"]):
                        raise ValueError(f"{sid} không khớp ảnh đã dựng.")
                    eligible = True
                if not eligible:
                    raise ValueError(f"{sid} chưa có ảnh để duyệt.")
            if locked:
                approved.add(sid)
            else:
                approved.discard(sid)
        self.data["locked"] = sorted(approved)
        self._save()

    @exclusive
    def mark(self,ids,issue):
        """Ghi lỗi mỹ thuật hoặc xóa đánh dấu sau khi duyệt lại."""
        valid = {s["id"] for s in self.data["storyboard"]["scenes"]}
        if not ids or set(ids)-valid:
            raise ValueError("Cần chỉ định cảnh hợp lệ.")
        if issue and set(ids).intersection(self.data["locked"]):
            raise ValueError("Hãy mở khóa cảnh trước khi yêu cầu sửa.")
        notes = self.data.setdefault("review",{})
        for sid in ids:
            if issue:
                notes[sid] = dict(status="needs_revision",issue=issue)
            else:
                notes.pop(sid,None)
        self._save()

    def technical(self,portrait=False):
        """Đối chiếu timeline, nội dung, cache và bằng chứng worker, không chấm mỹ thuật."""
        orientation = "portrait" if portrait else "wide"
        rows = self.data["outputs"].get(orientation,{})
        errors,warnings = [],[]
        try:
            job = compile_board(self.data["storyboard"],portrait)
            assets = prepare_assets(self.root,job)
            configs = {}
            reports = {}
            for shot in job["shots"]:
                sid = shot["id"]
                row = rows.get(sid,{})
                if row.get("status") != "done":
                    errors.append(dict(scene=sid,code=row.get("status","missing")))
                    continue
                try:
                    path = local(self.root,row["file"])
                    validate_png(path,portrait)
                    if digest(path)!=row["sha256"] or scene_key(job,shot,{},assets)!=row["content"]:
                        raise ValueError("Ảnh hoặc tài nguyên đã thay đổi.")
                    stored = row["settings"]
                    name = fingerprint(stored)
                    if name not in configs:
                        configs[name] = render_settings(job,DEFAULTS|stored)
                    if scene_key(job,shot,configs[name],assets)!=row["key"]:
                        raise ValueError("Khóa cache đã cũ.")
                    if "job_id" in row:
                        run = local(self.root,row["attempt"])
                        if run not in reports:
                            if digest(run/"input.json") != row["input_sha256"]:
                                raise ValueError("Đầu vào worker đã thay đổi.")
                            shots = read(run/"input.json")["shots"]
                            reports[run] = verify_batch(run,shots,stored["engine"],portrait,validate_images=False)
                        report,files = reports[run]
                        if files[sid]!=path or run.name!=row["job_id"]:
                            raise ValueError("Ảnh không khớp lượt dựng.")
                        if "layout" in report:
                            for warning in report["layout"][row["frame"]-1]["warnings"]:
                                warnings.append(dict(scene=sid,message=warning))
                        else:
                            warnings.append(dict(scene=sid,message="Godot thuần chưa đo bố cục."))
                    else:
                        warnings.append(dict(scene=sid,message="Lượt cũ chưa có job ID."))
                except (ValueError,OSError,SyntaxError,TypeError,KeyError,IndexError) as error:
                    errors.append(dict(scene=sid,code="invalid",message=str(error)))
        except (ValueError,OSError,KeyError,TypeError) as error:
            errors.append(dict(code="timeline_or_assets",message=str(error)))
        return dict(orientation=orientation,passed=not errors,errors=errors,warnings=warnings)

    @exclusive
    def render(self,portrait=False,selected=None,regenerate=False,*,progress=None,cancel=None,
               timeout=None,**override):
        task = RenderJob("portrait" if portrait else "wide",progress,cancel,timeout)
        task.gpu = override.pop("gpu_session", None)
        if selected is not None:
            selected = list(selected)
        task.emit("preparing")
        try:
            result = self._render(task,portrait,selected,regenerate,override)
        except (Exception,KeyboardInterrupt) as exc:
            if isinstance(exc,KeyboardInterrupt):
                exc = RenderError("cancelled","Đã hủy bằng bàn phím.")
            error = exc if isinstance(exc,RenderError) else RenderError("invalid",str(exc))
            error.details.update(job_id=task.id,orientation=task.orientation)
            state = "cancelled" if error.details["code"]=="cancelled" else "failed"
            for row in self.data["outputs"].get(task.orientation,{}).values():
                if row.get("job_id")==task.id and row["status"]=="pending":
                    row.update(status=state,error=error.details)
            self.data["last_job"] = dict(status=state,**error.details)
            if state=="cancelled" and not task.total:
                self.data["last_job"]["retry"] = dict(selected=selected,regenerate=regenerate)
            self._save()
            task.emit(state,error=error.details)
            if error is exc:
                raise
            raise error from exc
        task.emit("done",task.total)
        return result

    def _render(self,task,portrait,selected,regenerate,override):
        started = time.perf_counter()
        job = compile_board(self.data["storyboard"],portrait)
        task.check()
        task.emit("validating")
        full = override.pop("full_verify",False)
        task.emit("loading_runtime")
        tick = time.perf_counter()
        settings = render_settings(job,self.data["settings"]|override,task.check,full)
        settings_s = time.perf_counter()-tick
        if settings["engine"]!="hybrid":
            for shot in job["shots"]:
                if selected is not None and shot["id"] not in selected:
                    continue
                layout = shot.get("visual",{})
                if ("orbit" in layout or any({"turn","clip","distance"} & a.keys() for a in layout.get("actors",{}).values())
                        or any("bone" in p for p in layout.get("props",{}).values())):
                    raise ValueError("Chỉnh sửa GLB cần Hybrid.")
        if settings["engine"]!="sprite":
            if any(s["direction"]["style"].endswith("-premium") for s in job["shots"]):
                raise ValueError("Phong cách Premium thử nghiệm cần chọn Sprite.")
            for shot in job["shots"]:
                if selected is not None and shot["id"] not in selected:
                    continue
                visual = shot.get("visual",{})
                if ("grass" in visual or any({"pose","expression","gaze"} & a.keys()
                        for a in visual.get("actors",{}).values()) or any({"slot","pin"} & p.keys()
                        for p in visual.get("props",{}).values())):
                    raise ValueError("Cảnh có chỉnh sửa diễn xuất 2D. Hãy chọn Sprite.")
        if settings["engine"]=="godot" and any(s.get("visual") for s in job["shots"] if selected is None or s["id"] in selected):
            raise ValueError("Bố cục trực quan cần Sprite hoặc Hybrid.")
        tick = time.perf_counter()
        assets = prepare_assets(self.root,job)
        assets_s = time.perf_counter()-tick
        from .layer_cache import renderer_signature
        uses_godot = settings["engine"] in ("hybrid", "godot")
        signature = renderer_signature() if uses_godot else None
        orientation = "portrait" if portrait else "wide"
        group = self.data["outputs"].setdefault(orientation,{})
        all_ids = [s["id"] for s in job["shots"]]
        requested = set(all_ids if selected is None else selected)
        if not requested or requested-set(all_ids):
            raise ValueError("Danh sách cảnh trống hoặc chứa ID lạ.")
        todo,keys,ready,batches,verified_shas = [],{},{},{},{}
        for shot in job["shots"]:
            task.check()
            sid = shot["id"]
            key = keys[sid] = scene_key(job,shot,settings,assets)
            row = group.get(sid,{})
            compatible = not uses_godot or (
                signature and row.get("renderer_signature") == signature
                and settings["renderer"] != "auto")
            if compatible and row.get("key")==key:
                recover_frame(self.root,row,portrait,sid,batches)
            path = local(self.root,row.get("file",""))
            valid = row.get("status")=="done" and path.is_file() and digest(path)==row.get("sha256")
            if sid in self.data["locked"] and row.get("status")=="done":
                if not valid or row.get("content")!=scene_key(job,shot,{},assets):
                    raise ValueError(f"Cảnh khóa {sid} đã thay đổi hoặc mất ảnh. Cần kiểm tra.")
                ready[sid] = path
                verified_shas[sid] = row["sha256"]
            elif valid and compatible and row["key"]==key and not (regenerate and sid in requested):
                ready[sid] = path
                verified_shas[sid] = row["sha256"]
            elif sid in requested:
                todo.append(shot)
            elif row and row.get("status")=="done" and not valid:
                row["status"]="stale"
        task.total = len(todo)
        task.emit("validating")
        if not todo:
            task.check()
            task.emit("saving")
            self.data["last_job"] = dict(status="done",job_id=task.id,orientation=orientation)
            self._save()
            return dict(job_id=task.id,rendered=[],ready=list(ready),settings=settings,execution="exact")
        run = self.root/"outputs"/task.id
        run.mkdir(parents=True)
        job["shots"] = todo
        write_json(run/"input.json",job)
        cmd = [sys.executable,"-B",str(SOURCE_ROOT/"studio.py"),settings["engine"],
               "--story",str(run/"input.json"),"--output",str(run),"--renderer",settings["renderer"],
               "--match-light","--msaa","2","--project-worker"]
        if portrait:
            cmd.append("--portrait")
        if settings["ai"]!="offline" and any("image" not in job["environments"][s["setting"]] for s in todo):
            cmd += ["--ai",settings["ai"],"--ai-cache",str(self.root/"cache")]
        if settings["engine"]=="hybrid":
            cmd += ["--layer-cache",str(self.root/"cache"/"layers-v1")]
            if regenerate or full:
                cmd.append("--force-layers")
        if "--ai" in cmd and settings["ai"] in ("sdxs-cuda","lightning4"):
            cmd += ["--expected-model",settings["model_fingerprint"]]
        if settings["ai"] in ("offline","sdxs-cuda","lightning4"):
            # Lệnh có interpreter chỉ định rõ chạy ngay dưới Job Object hiện có.
            override_python = os.getenv("STORYIMAGESTUDIO_PYTHON")
            if override_python:
                exe = Path(shutil.which(override_python) or override_python).expanduser().absolute()
                if exe.is_file():
                    cmd[0] = str(exe)
                    if "--ai" in cmd:
                        cmd.append("--direct-runtime")
            elif "--ai" in cmd and settings["ai"] in ("sdxs-cuda","lightning4"):
                try:
                    cuda_exe, _ = select_runtime(PathManager(),"cuda",backend=settings["ai"])
                    cmd[0] = str(cuda_exe)
                    cmd.append("--direct-runtime")
                except ValueError:
                    pass
        input_hash = digest(run/"input.json")
        self.data["last_job"] = dict(status="pending",job_id=task.id,orientation=orientation)
        for index,s in enumerate(todo,1):
            previous = group.get(s["id"],{})
            before = previous.get("file") or previous.get("before")
            group[s["id"]] = dict(status="pending",job_id=task.id,input_sha256=input_hash,key=keys[s["id"]],frame=index,
                                  content=scene_key(job,s,{},assets),settings=settings,
                                  attempt=run.relative_to(self.root).as_posix())
            if uses_godot:
                group[s["id"]]["renderer_signature"] = signature
            if "--expected-model" in cmd:
                group[s["id"]]["expected_model"] = settings["model_fingerprint"]
            if before:
                group[s["id"]]["before"] = before
        self._save()
        tick = time.perf_counter()
        if task.gpu and "--direct-runtime" in cmd and "--expected-model" in cmd:
            with task.gpu.bridge(task,cmd[0],self._revision,settings["model_fingerprint"],
                                 settings["ai"],uses_godot,self.root/"project.json") as link:
                task.gpu_env, task.gpu_poll = link
                task.run(cmd,run)
        else:
            if task.gpu and (uses_godot or "--ai" in cmd):
                task.gpu.release("other-backend")
            task.run(cmd,run)
        worker_s = time.perf_counter()-tick
        task.emit("verifying",len(todo))
        if digest(run/"input.json")!=input_hash:
            raise RenderError("input","Đầu vào worker đã thay đổi.")
        try:
            report,files = verify_batch(run,todo,settings["engine"],portrait,check=task.check)
        except RenderError:
            raise
        except (ValueError,OSError,SyntaxError,KeyError,TypeError,IndexError) as exc:
            raise RenderError("manifest",str(exc)) from exc
        if "--expected-model" in cmd and report.get("model_fingerprint")!=settings["model_fingerprint"]:
            raise RenderError("manifest","Sai fingerprint nền worker.")
        hashes = {sid:digest(path) for sid,path in files.items()}
        task.check()
        task.emit("saving",len(todo))
        if (any(digest(Path(path), task.check) != values[0] for path,values in assets.items())
                or (uses_godot and signature != renderer_signature())):
            raise RenderError("input", "Tài nguyên hoặc Godot đã thay đổi trong lúc dựng.")
        task.check()
        for sid,path in files.items():
            if uses_godot and report.get("renderer") != settings["renderer"]:
                group[sid].pop("renderer_signature", None)
            group[sid].update(status="done",file=path.relative_to(self.root).as_posix(),sha256=hashes[sid])
            if "layout" in report:
                group[sid]["warnings"] = report["layout"][group[sid]["frame"]-1]["warnings"]
            ready[sid] = path
            verified_shas[sid] = hashes[sid]
        self.data["last_job"]["status"] = "done"
        tick = time.perf_counter()
        self._save()
        report.update(project_commit_seconds=time.perf_counter()-tick,worker_process_seconds=worker_s,
                      settings_seconds=settings_s,asset_hash_seconds=assets_s)
        ordered = {sid:ready[sid] for sid in all_ids if sid in ready}
        near = review(ordered,run/"contact.jpg",portrait,shas=verified_shas)
        summary = dict(job_id=task.id,orientation=orientation,settings=settings,rendered=[s["id"] for s in todo],
                       ready=list(ordered),near=near,report=report,seconds=time.perf_counter()-started,
                       execution=report.get("execution","full"),
                       sheet=(run/"contact.jpg").relative_to(self.root).as_posix())
        write_json(run/"summary.json",summary)
        return summary
