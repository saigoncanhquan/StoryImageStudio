"""Ghi sự kiện vận hành vào runtime, không ghi bí mật hay nội dung truyện."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from threading import Lock

from paths import PathManager


_LOCK = Lock()


def _plain(value):
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_plain(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def log_event(event, *, root=None, **fields):
    """Append một JSONL event; lỗi ghi log không được chặn thao tác của người dùng."""
    try:
        folder = Path(root) if root is not None else PathManager().runtime_path("logs")
        folder.mkdir(parents=True, exist_ok=True)
        record = {
            "time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "event": str(event),
            "pid": os.getpid(),
            **{key: _plain(value) for key, value in fields.items()},
        }
        line = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        with _LOCK, (folder / "gui-events.jsonl").open("a", encoding="utf-8", newline="\n") as stream:
            stream.write(line)
            stream.flush()
        return True
    except (OSError, ValueError, TypeError):
        return False
