"""Đường dẫn source, runtime và tài nguyên cũ."""
import json
import os
from pathlib import Path

SOURCE_ROOT = Path(__file__).resolve().parent


class PathManager:
    RUNTIME_DIRS = (
        "models/cpu", "models/gpu", "assets/characters", "assets/environments",
        "assets/props", "assets/sprites", "tools/godot", "downloads", "cache", "outputs",
    )

    def __init__(self, source=SOURCE_ROOT):
        self.source = Path(source).resolve()
        self.config = self.source / "config.local.json"
        self.data = self.source.with_name("StoryImageStudioData")
        self.origin = "default"
        value = os.environ.get("STORYIMAGESTUDIO_DATA_DIR")
        if value:
            self.origin = "STORYIMAGESTUDIO_DATA_DIR"
        elif self.config.is_file():
            try:
                settings = json.loads(self.config.read_text(encoding="utf-8-sig"))
                value = settings["data_dir"]
                if not isinstance(value, str) or not value.strip():
                    raise ValueError("data_dir phải là đường dẫn dạng chuỗi.")
            except (ValueError, TypeError, KeyError, OSError) as error:
                raise ValueError(f"{self.config}: {error}") from error
            self.origin = str(self.config)
        if value:
            self.data = (self.source / Path(value).expanduser()).resolve()

    def runtime_path(self, folder):
        relative = Path(folder)
        cache = os.environ.get("STORYIMAGESTUDIO_CACHE_DIR")
        if cache and relative.parts[:1] == ("cache",):
            return Path(cache).resolve().joinpath(*relative.parts[1:])
        return self.data / relative

    def ensure(self, folder):
        path = self.runtime_path(folder)
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise ValueError(f"Không tạo được {path}. Kiểm tra quyền ghi hoặc đặt STORYIMAGESTUDIO_DATA_DIR.") from error
        return path

    def initialize(self):
        for directory in self.RUNTIME_DIRS:
            self.ensure(directory)

    def model_candidates(self, folder, backend):
        return [self.data/"models"/backend/folder, self.data/"models"/folder,
                self.source/"models"/backend/folder, self.source/"models"/folder]

    def godot_folders(self):
        return [self.data/"tools/godot", self.source/"tools/godot", self.source/"tools/bin"]

    def asset(self, storyboard, filename, category):
        name = Path(filename).expanduser()
        candidates = [storyboard.parent/name, self.data/name,
                      self.data/"assets"/category/name, self.source/name,
                      self.source/"assets"/category/name]
        return next((p.resolve() for p in candidates if p.is_file()), candidates[0].resolve())

    def background_roots(self, output=None):
        if output is not None:
            # Giữ cache cũ của những lệnh dùng --output.
            return [output/".background-cache", self.runtime_path("cache/backgrounds"),
                    self.source/"outputs/.background-cache"]
        return [self.runtime_path("cache/backgrounds"), self.source/"outputs/.background-cache"]

    def godot_environment(self, output=None):
        cache = self.ensure("cache/godot") if output is None else output/"godot-userdata"
        cache.mkdir(parents=True, exist_ok=True)
        environment = os.environ.copy()
        if os.name == "nt":
            environment["APPDATA"] = str(cache)
        else:
            environment["XDG_DATA_HOME"] = str(cache)
            environment["XDG_CACHE_HOME"] = str(cache)
        return environment
