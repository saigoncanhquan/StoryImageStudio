"""Biên tập storyboard và quản lý dự án StoryImageStudio."""
import argparse
import json
from pathlib import Path
import sys
from story_engine.director import character_library, draft, import_board, prompt, read
from story_engine.project import Project, PROFILES, ENGINES, BACKENDS, write_json
from story_engine.scenes import compile_board
from story_engine.jobs import RenderError
from story_engine.registry import Registry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command",required=True)
    cmd = commands.add_parser("registry",help="Liệt kê tài nguyên đã kiểm tra trong manifest.")
    cmd.add_argument("manifests",type=Path,nargs="+")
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
            cmd.add_argument("--manifest",type=Path,action="append")
    for name in ("validate","create","update","render","resume","regenerate","lock","unlock","status",
                 "check","mark","resolve"):
        cmd = commands.add_parser(name)
        if name!="validate":
            cmd.add_argument("project",type=Path)
        if name in ("validate","create","update"):
            cmd.add_argument("story",type=Path)
            cmd.add_argument("--repair",action="store_true")
        if name=="create":
            cmd.add_argument("--manifest",type=Path,action="append",help="Có thể khai báo nhiều lần.")
            cmd.add_argument("--bindings",type=Path,help="Tệp JSON ánh xạ nhóm.vai sang ID tài nguyên.")
        if name in ("create","render","resume","regenerate"):
            cmd.add_argument("--profile",choices=PROFILES)
            cmd.add_argument("--engine",choices=ENGINES)
            cmd.add_argument("--ai",choices=BACKENDS)
            cmd.add_argument("--renderer",choices=("auto","gl_compatibility","forward_plus"))
        if name in ("render","resume","regenerate","lock","unlock","mark","resolve"):
            cmd.add_argument("--ids",nargs="+",required=name not in ("render","resume"))
        if name=="mark":
            cmd.add_argument("--issue",required=True)
        if name in ("render","resume","regenerate"):
            cmd.add_argument("--full-verify",action="store_true")
            cmd.add_argument("--timeout",type=float,help="Giới hạn thời gian, tính bằng giây.")
            cmd.add_argument("--progress",action="store_true",help="Ghi sự kiện JSON vào stderr.")
        if name in ("render","resume","regenerate","check"):
            cmd.add_argument("--portrait",action="store_true")
    args = parser.parse_args()
    name = args.command
    options = {k:v for k,v in vars(args).items() if k in ("profile","engine","ai","renderer") and v}
    try:
        if name=="registry":
            registry = Registry(*args.manifests)
            print(json.dumps([profile["asset"] for _,profile,_,_ in registry.entries.values()],
                             ensure_ascii=False,indent=2))
            return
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
                registry = Registry(*args.manifest) if args.manifest else None
                if registry:
                    data = draft(text,args.input.stem if args.input else "Truyện",
                                 bool(args.input and args.input.suffix.lower()==".srt"),library,registry)
                else:
                    data = import_board(args.input,library=library) if args.input else draft(text,library=library)
                write_json(args.out,data)
                for warning in data.get("warnings",[]):
                    print(warning,file=sys.stderr)
                if registry:
                    registry.resolve(data)
                else:
                    compile_board(data)
            print(args.out)
            return
        if name in ("validate","create","update"):
            if name=="create" and args.manifest:
                board = (read(args.story,args.repair) if args.story.suffix.lower()==".json"
                         else import_board(args.story,args.repair))
                bindings = read(args.bindings) if args.bindings else {}
                if not isinstance(bindings,dict) or not all(isinstance(v,str) for v in bindings.values()):
                    raise ValueError("Bindings phải là đối tượng JSON với giá trị ID dạng chuỗi.")
                project = Registry(*args.manifest).create(args.project,board,bindings,**options)
                data = compile_board(project.data["storyboard"])
            else:
                if name=="create" and args.bindings:
                    raise ValueError("--bindings cần --manifest.")
                board = import_board(args.story,args.repair)
                data = compile_board(board)
                if name=="create":
                    Project.create(args.project,board,**options)
                if name=="update":
                    Project.load(args.project).update(board)
            print(f"{len(data['shots'])} cảnh, {len(data['cast'])} nhân vật, {len(data['environments'])} nền.")
            return
        project = Project.load(args.project)
        if name=="check":
            result = project.technical(args.portrait)
            print(json.dumps(result,ensure_ascii=False,indent=2))
            if not result["passed"]:
                raise SystemExit(1)
        elif name in ("mark","resolve"):
            if name=="mark" and not args.issue.strip():
                raise ValueError("Cần mô tả lỗi.")
            project.mark(args.ids,args.issue if name=="mark" else None)
            print(json.dumps(project.data["review"],ensure_ascii=False,indent=2))
        elif name in ("lock","unlock"):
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

            options["full_verify"] = args.full_verify
            options["timeout"] = args.timeout
            if args.progress:
                options["progress"] = lambda event: print(json.dumps(event,ensure_ascii=False),
                                                          file=sys.stderr,flush=True)
            report_render(project.render(args.portrait,args.ids,name=="regenerate",**options))
            if name=="resume" and not args.portrait:
                portrait_rows = project.data["outputs"].get("portrait",{})
                if any(row.get("status") in ("pending","failed","cancelled") for row in portrait_rows.values()):
                    report_render(project.render(True,args.ids,False,**options))
    except RenderError as exc:
        parser.exit(2,json.dumps(exc.details,ensure_ascii=False)+"\n")
    except (ValueError,OSError,KeyError,TypeError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
