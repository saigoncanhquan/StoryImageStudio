"""Kiểm tra dữ liệu cấu trúc, không suy diễn từ lời dẫn và không lưu dự án."""
import argparse
import json
from pathlib import Path

from .scenes import PAIR, compile_board
from .schema import check


def validate(board, *, jobs=None):
    issues = []
    frames = []

    def issue(code, message, scene=None, side=None, level="error"):
        issues.append(dict(level=level, code=code, scene=scene, side=side, message=message))

    try:
        check(board)
    except (ValueError, TypeError) as exc:
        issue("schema", str(exc))
        return dict(issues=issues, frames=frames)

    for scene in board["scenes"]:
        names = scene["actors"]
        sid = scene["id"]
        if len(names)<2 and (scene["action"] in PAIR or scene["camera"] in ("two_shot","over_shoulder")):
            issue("partner", "Cần vai thứ hai.", sid)
        for name in sorted(set(names)-board["characters"].keys()):
            issue("actor", f"Thiếu hồ sơ {name}.", sid)
        items = {scene.get(k) for k in ("prop","replaces","water_target")}
        items.update(c.get("held") for c in scene.get("state",{}).values())
        for item in sorted(items-board["props"].keys()-{None,""}):
            issue("prop", f"Chưa khai báo {item}.", sid)
        if scene["action"]=="put" and scene.get("prop") not in board["locations"].get(
                scene["location"],{}).get("anchors",{}):
            issue("anchor", "Vật đặt xuống thiếu neo địa điểm. Kiểm tra vị trí qua các góc máy.",
                  sid, level="warning")

    for side in ("wide","portrait"):
        try:
            job = compile_board(board, side=="portrait")
            if jobs is not None:
                jobs[side] = job
        except ValueError as exc:
            # Chính bộ biên dịch kiểm tra quyền sở hữu, thứ tự trao, nhận và khóa.
            issue("continuity", str(exc), side=side)
            continue
        last = {}
        for shot in job["shots"]:
            sid = shot["id"]
            visual = shot.get("visual",{})
            props = {key:dict(status="Not specified") for key in board["props"]}
            # Ẩn khỏi khung khác với mất chủ. Không kế thừa ghim giữa hai cảnh.
            for key, state in last.items():
                props[key] = dict(state, status="Hidden")
            if shot.get("replaces"):
                last[shot["replaces"]] = dict(reason="replaced")
                props[shot["replaces"]] = dict(status="Hidden", reason="replaced")
            for key in shot["ground_props"]:
                last[key] = dict(location=shot["location"], reason="other_location")
                props[key] = dict(status="Placed", location=shot["location"])
            for name,c in shot["placement"].items():
                key = c["held"]
                if key:
                    event = "Transferred" if shot["action"]=="give" and key==shot["prop"] else "Held"
                    last[key] = dict(owner=name, reason="offscreen_owner")
                    binding = visual.get("props",{}).get(key,{})
                    props[key] = dict(status="Pinned" if "pin" in binding else event, owner=name, event=event)
                change = visual.get("actors",{}).get(name,{})
                x = c["x"] + change.get("dx",0)
                y = c.get("ground_y",.886-.135*c["depth"]) + change.get("dy",0)
                if (not .1<=x<=.9 or not .1<=y<=.96 or change.get("scale",1)>1.4
                        or shot["camera"]=="close_up"):
                    issue("framing", f"{name} cần kiểm tra biên ảnh, có thể là cận cảnh có chủ ý.",
                          sid, side, "warning")
            frames.append(dict(scene=sid, side=side, props=props))
    return dict(issues=issues, frames=frames)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    reports = {}
    for path in parser.parse_args().files:
        reports[str(path)] = validate(json.loads(path.read_text(encoding="utf-8-sig")))
    print(json.dumps(reports, ensure_ascii=False, indent=2))
    return int(any(i["level"]=="error" for r in reports.values() for i in r["issues"]))


if __name__=="__main__":
    raise SystemExit(main())
