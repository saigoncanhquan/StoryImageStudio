"""Biên tập storyboard và quản lý dự án StoryImageStudio."""
import argparse
import json
from pathlib import Path
import sys
from story_engine.director import character_library, draft, import_board, prompt, read
from story_engine.project import Project, PROFILES, ENGINES, BACKENDS, write_json
from story_engine.scenes import compile_board


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command",required=True)
    cmd = commands.add_parser("library")
    cmd.add_argument("stories",type=Path,nargs="+")
    cmd.add_argument("--out",type=Path,required=True)
    cmd = commands.add_parser("compile")
    cmd.add_argument("story",type=Path)
    cmd.add_argument("--out",type=Path,required=True)
    cmd.add_argument("--portrait",action="store_true")
    for name in ("draft","prompt"):
        cmd = commands.add_parser(name)
        source = cmd.add_mutually_exclusive_group(required=True)
        source.add_argument("--input",type=Path)
        source.add_argument("--text")
        cmd.add_argument("--out",type=Path,required=True)
        if name=="draft":
            cmd.add_argument("--library",type=Path)
    for name in ("validate","create","update","render","resume","regenerate","lock","unlock","status"):
        cmd = commands.add_parser(name)
        if name!="validate":
            cmd.add_argument("project",type=Path)
        if name in ("validate","create","update"):
            cmd.add_argument("story",type=Path)
            cmd.add_argument("--repair",action="store_true")
        if name in ("create","render","resume","regenerate"):
            cmd.add_argument("--profile",choices=PROFILES)
            cmd.add_argument("--engine",choices=ENGINES)
            cmd.add_argument("--ai",choices=BACKENDS)
            cmd.add_argument("--renderer",choices=("auto","gl_compatibility","forward_plus"))
        if name in ("render","resume","regenerate","lock","unlock"):
            cmd.add_argument("--ids",nargs="+",required=name in ("regenerate","lock","unlock"))
        if name in ("render","resume","regenerate"):
            cmd.add_argument("--portrait",action="store_true")
    args = parser.parse_args()
    name = args.command
    options = {k:v for k,v in vars(args).items() if k in ("profile","engine","ai","renderer") and v}
    try:
        if name in ("library","compile"):
            if args.out.exists():
                raise ValueError("Tệp đích đã tồn tại. Chọn tên mới.")
            if name=="library":
                data = character_library(*(import_board(path)["characters"] for path in args.stories))
            else:
                data = compile_board(import_board(args.story),args.portrait)
            args.out.parent.mkdir(parents=True,exist_ok=True)
            write_json(args.out,data)
            print(args.out)
            return
        if name in ("draft","prompt"):
            if args.out.exists():
                raise ValueError("Tệp đích đã tồn tại. Chọn tên mới.")
            args.out.parent.mkdir(parents=True,exist_ok=True)
            text = args.input.read_text(encoding="utf-8-sig") if args.input else args.text
            if name=="prompt":
                args.out.write_text(prompt(text),encoding="utf-8")
            else:
                library = read(args.library) if args.library else None
                data = import_board(args.input,library=library) if args.input else draft(text,library=library)
                write_json(args.out,data)
                compile_board(data)
            print(args.out)
            return
        if name in ("validate","create","update"):
            board = import_board(args.story,args.repair)
            data = compile_board(board)
            if name=="create":
                Project.create(args.project,board,**options)
            if name=="update":
                Project.load(args.project).update(board)
            print(f"{len(data['shots'])} cảnh, {len(data['cast'])} nhân vật, {len(data['environments'])} nền.")
            return
        project = Project.load(args.project)
        if name in ("lock","unlock"):
            project.approve(args.ids,name=="lock")
            print("Cảnh đang khóa",project.data["locked"])
        elif name=="status":
            print(json.dumps({k:v for k,v in project.data.items() if k!="storyboard"},indent=2,ensure_ascii=False))
        else:
            def report_render(result):
                print(json.dumps({k:v for k,v in result.items() if k!="report"},ensure_ascii=False))
                if result.get("sheet"):
                    print(project.root/result["sheet"])
                for detail in result.get("report",{}).get("layout",[]):
                    if detail["warnings"]:
                        print(detail["scene"],", ".join(detail["warnings"]))

            report_render(project.render(args.portrait,args.ids,name=="regenerate",**options))
            if name=="resume" and not args.portrait:
                portrait_rows = project.data["outputs"].get("portrait",{})
                if any(row.get("status") in ("pending","failed") for row in portrait_rows.values()):
                    report_render(project.render(True,args.ids,False,**options))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
