"""Đọc manifest cục bộ, chụp hồ sơ và tài nguyên đã chọn vào project mới."""
from copy import deepcopy
from pathlib import Path
from shutil import rmtree
from uuid import uuid4
import struct

from PIL import Image
from .jobs import RenderError

from .director import read
from .project import DEFAULTS, Project, prepare_assets, asset_fields, digest, local
from .scenes import compile_board, fingerprint
from .schema import ASSET, CHARACTER, LOCATION, PROPS, SCHEMA, check

GROUPS = {"prop":"props", "environment":"locations"}
RULES = {"characters":CHARACTER, "locations":LOCATION,
         "props":SCHEMA["properties"]["props"]["additionalProperties"]}


def resources(root, profile):
    files = {}
    for parent,key in asset_fields(profile):
        path = local(root,parent[key])
        files[path] = digest(path)
        if path.suffix.lower()==".gltf":
            model = read(path)
            for part in model.get("buffers",[])+model.get("images",[]):
                uri = part.get("uri","")
                if uri and not uri.startswith("data:"):
                    child = local(path.parent,uri)
                    files[child] = digest(child)
    return files


class Registry:
    def __init__(self,*paths):
        self.entries = {}
        for path in paths:
            root = Path(path).resolve().parent
            manifest = read(path)
            if not isinstance(manifest,dict) or type(manifest.get("version")) is not int or manifest["version"]!=1 or not isinstance(manifest.get("assets"),list):
                raise ValueError(f"Manifest v1 không hợp lệ ở {path}")
            for raw in manifest["assets"]:
                if not isinstance(raw,dict):
                    raise ValueError(f"Mục tài nguyên trong {path} cần là object.")
                entry = deepcopy(raw)
                profile = entry.pop("profile",None)
                expected = entry.pop("fingerprint",None)
                rule = dict(ASSET,required=[k for k in ASSET["required"] if k!="fingerprint"])
                check(entry,rule)
                key = entry["id"]
                if key in self.entries:
                    raise ValueError(f"ID tài nguyên bị lặp {key}")
                group = GROUPS.get(entry["type"],"characters")
                check(profile,RULES[group],key)
                if "asset" in profile:
                    raise ValueError(f"{key} không cho phép metadata lồng nhau.")
                if group=="props" and profile["kind"] not in PROPS["enum"] and "image" not in profile:
                    raise ValueError(f"{key} cần ảnh PNG.")
                files = resources(root,profile)
                index = {p.relative_to(root).as_posix():v for p,v in files.items()}
                actual = fingerprint([entry,profile,index])
                if expected is not None and actual!=expected:
                    raise ValueError(f"Sai fingerprint của {key}")
                profile["asset"] = dict(entry,fingerprint=actual)
                self.entries[key] = group,profile,root,files

    def resolve(self,board,bindings=None,*,validate=True):
        """Giữ ID vai, thay hồ sơ theo bindings hoặc chuỗi ID trong storyboard."""
        board = deepcopy(board)
        bindings = bindings or {}
        assigned = set()
        copies = {}
        for group in RULES:
            for name,old in board[group].items():
                slot = group+"."+name
                if slot not in bindings and not isinstance(old,str):
                    continue
                key = bindings.get(slot,old)
                if key not in self.entries or self.entries[key][0]!=group:
                    raise ValueError(f"{slot} thiếu asset đúng loại {key}")
                assigned.add(slot)
                _,profile,root,files = self.entries[key]
                item = deepcopy(profile)
                prefix = Path("assets")/item["asset"]["fingerprint"]
                for path,sha in files.items():
                    copies[prefix/path.relative_to(root)] = path,sha
                for parent,k in asset_fields(item):
                    parent[k] = (prefix/local(root,parent[k]).relative_to(root)).as_posix()
                if isinstance(old,dict):
                    item["name"] = old["name"]
                board[group][name] = item
        if set(bindings)-assigned:
            raise ValueError(f"Ô tài nguyên không tồn tại {sorted(set(bindings)-assigned)}")
        if validate:
            compile_board(board)
        return board,copies

    def create(self,folder,board,bindings=None,*,cancel=None,**settings):
        def check_cancel():
            if cancel is not None and cancel.is_set():
                raise RenderError("cancelled","Đã hủy nhập thư viện.")

        check_cancel()
        target = Path(folder).absolute()
        if target.exists() or target.is_symlink():
            raise FileExistsError(target)
        board,copies = self.resolve(board,bindings)
        stage = target.with_name(f".{target.name}-{uuid4().hex}.partial")
        stage.mkdir(parents=True)
        try:
            for relative,(source,sha) in copies.items():
                check_cancel()
                dest = local(stage.resolve(),relative)
                dest.parent.mkdir(parents=True,exist_ok=True)
                with source.open("rb") as src, dest.open("xb") as dst:
                    for block in iter(lambda:src.read(1024**2),b""):
                        check_cancel()
                        dst.write(block)
                if digest(dest,check_cancel)!=sha or digest(source,check_cancel)!=sha:
                    raise ValueError(f"Tài nguyên đã thay đổi khi sao chép {source.name}")
                if dest.suffix.lower()==".png":
                    with Image.open(dest) as image:
                        image.verify()
                if dest.suffix.lower()==".glb":
                    with dest.open("rb") as model:
                        expected = struct.pack("<4sII",b"glTF",2,dest.stat().st_size)
                        if model.read(12)!=expected:
                            raise ValueError(f"GLB không hợp lệ {source.name}")
            project = Project(stage,dict(version=1,storyboard=board,settings=DEFAULTS|settings,
                                         outputs={},locked=[]))
            prepare_assets(project.root,compile_board(board))
            project.save()
            check_cancel()
            if target.exists() or target.is_symlink():
                raise FileExistsError(target)
            stage.rename(target)
            project.root = target.resolve()
            return project
        finally:
            if stage.exists():
                rmtree(stage)
