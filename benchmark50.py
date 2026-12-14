"""Nghiệm thu GUI trên máy thật. Mọi lần đo đều tạo thư mục mới."""
from time import perf_counter
START = perf_counter()

import argparse
import json
from pathlib import Path
import platform
import sys
from unittest.mock import patch
from uuid import uuid4

import psutil
import PySide6
from PySide6.QtCore import QEventLoop, QSettings, QTimer, Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from benchmark42 import BINDINGS, STORIES
from dependencies import nvidia_devices
from doctor import windows_hardware
from story_engine.director import read
from story_engine.project import write_json
from story_engine.registry import Registry
from studio_gui.window import Window


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",type=Path)
    parser.add_argument("--gallery",type=Path,help="Dự án đã dựng, chỉ mở để chụp.")
    parser.add_argument("--out",type=Path,default=Path("runtime-data"))
    args = parser.parse_args()
    root = args.out/("accept50-"+uuid4().hex[:8])
    root.mkdir(parents=True)
    print(root,flush=True)
    app = QApplication([])
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)
    window = Window(QSettings(str(root.resolve()/"settings.ini"),QSettings.Format.IniFormat))
    window.resize(1366,705)
    window.show()
    app.processEvents()
    boot = perf_counter()-START
    process = psutil.Process()
    controller, jobs = window.ctrl,window.jobs
    results = dict(startup_seconds=boot,host=windows_hardware(),nvidia=nvidia_devices(),
                   python=sys.version.split()[0],pyside=PySide6.__version__,platform=platform.platform(),
                   qt=app.platformName(),dpr=window.devicePixelRatioF(),runs=[],
                   glb=str(args.manifest) if args.manifest else "NOT_TESTED")
    log = (root/"events.jsonl").open("x",encoding="utf-8")
    def record(event):
        print(json.dumps(dict(event,t=round(perf_counter()-START,4)),ensure_ascii=False),file=log,flush=True)
    errors,values = [],[]
    controller.error.connect(errors.append)
    controller.result.connect(lambda name,value:values.append(value))
    jobs.progress.connect(record)
    def delay(ms):
        loop = QEventLoop()
        QTimer.singleShot(ms,loop.quit)
        loop.exec()
    delay(500)
    results["idle_rss"] = process.memory_info().rss
    timer = QTimer(interval=50,timerType=Qt.TimerType.PreciseTimer)
    samples = []
    def sample():
        now = perf_counter()
        rss = process.memory_info().rss
        total = rss
        try:
            for child in process.children(recursive=True):
                try:
                    total += child.memory_info().rss
                except psutil.Error:
                    pass
        except psutil.Error:
            pass
        samples.append((now,rss,total))
    timer.timeout.connect(sample)

    def run(label,fn,cancel=False):
        values.clear()
        errors.clear()
        samples.clear()
        start = perf_counter()
        record(dict(operation=label))
        timer.start()
        fn()
        assert jobs.busy,label
        sent = False
        while jobs.busy:
            delay(25)
            if cancel and not sent and any(e.get("stage")=="composing" for e in window.events):
                jobs.cancel()
                sent = True
            if perf_counter()-start>1900:
                jobs.cancel()
                raise TimeoutError(label)
        timer.stop()
        sample()
        if cancel:
            assert sent and errors and errors[-1]["code"]=="cancelled",errors
        elif errors or not values:
            raise ValueError((label,errors))
        gaps = [(b-a)*1000 for a,b in zip([start]+[s[0] for s in samples], [s[0] for s in samples])]
        item = dict(task=label,seconds=perf_counter()-start,peak_gui_rss=max(s[1] for s in samples),
                    peak_tree_rss=max(s[2] for s in samples),max_tick_ms=max(gaps),
                    p95_tick_ms=sorted(gaps)[int(.95*len(gaps))])
        if cancel:
            item.update(error=errors[-1])
        elif jobs.task=="render":
            value = values[-1]
            item.update(job_id=value["job_id"],rendered=len(value["rendered"]),ready=len(value["ready"]),
                        warnings=sum(map(len,window.messages.values())),settings=value["settings"])
        results["runs"].append(item)
        write_json(root/"benchmark.json",results)
        print(label,round(item["seconds"],3),flush=True)
        return values[-1] if values else None

    def screenshot(name):
        if window.thumb_job:
            while not window.thumb_job.done():
                delay(40)
        delay(200)
        assert window.grab().save(str(root/(name+".png")))

    pack = Registry(args.manifest) if args.manifest else Registry()
    # Tự đóng thông báo cuối thao tác, giữ nguyên worker, dữ liệu và Qt.
    with patch.object(QMessageBox,"information"),patch.object(QMessageBox,"warning") as warnings:
        if args.gallery:
            run("gallery",lambda:controller.open(args.gallery))
            screenshot("studio-dark")
            window.theme()
            window.resize(1920,1000)
            screenshot("studio-light")
            window.resize(1366,705)
            window.theme()
        for story in ("lantern","tower"):
            board = read(STORIES/(story+".json"))
            for engine in ("sprite","hybrid"):
                folder = root/(story+"-"+engine)
                bindings = BINDINGS[story] if engine=="hybrid" and args.manifest else None
                run(folder.name+"-create",lambda:controller.create(folder,board,pack,bindings,engine=engine,ai="offline"))
                window.side.setCurrentIndex(0)
                run(folder.name+"-open",lambda:controller.open(folder))
                assert window.list.count()==30
                window.inspector.fields["camera"].setCurrentText("medium")
                window.inspector.actor_fields["scale"].setText("0.97")
                assert window.apply()
                run("save",controller.save)
                if story=="lantern" and engine=="sprite":
                    run("selected",lambda:window.produce("selected"))
                    run("cancel",lambda:window.produce("all"),True)
                    run("resume",lambda:window.produce("resume"))
                    run("approve",lambda:window.review("approved"))
                    run("lock",lambda:window.review("lock"))
                    target = run("export",lambda:controller.export("wide","approved",[],root,True))
                    assert len(read(target/"manifest.json")["images"])==1
                for side in ("wide","portrait"):
                    window.side.setCurrentIndex(0 if side=="wide" else 1)
                    label = folder.name+"-"+side
                    value = run(label,lambda:window.produce("all"))
                    assert len(value["ready"])==30
                    audit = run(label+"-audit",lambda:jobs.start("benchmark_audit",window.audit))
                    assert audit["passed"],audit
                    if story=="lantern" and engine=="hybrid" and args.manifest:
                        assert len(audit["warnings"])==18
                    screenshot(label)
        extra = root/"sprite-50"
        board = read(STORIES/"lantern.json")
        first = board["scenes"][0]
        board["scenes"] = [dict(first,id=f"f{i:03}",camera=("medium","wide","close_up")[i%3])
                           for i in range(1,51)]
        board["title"] = "Đo tải 50 cảnh từ s01"
        window.side.setCurrentIndex(0)
        run("create-50",lambda:controller.create(extra,board,engine="sprite",ai="offline"))
        result = run("sprite-50",lambda:window.produce("all"))
        assert len(result["rendered"])==50
        assert run("sprite-50-audit",lambda:jobs.start("benchmark_audit",window.audit))["passed"]
        exported = run("export-50",lambda:controller.export("wide","all",[],root,True,True))
        assert len(read(exported/"manifest.json")["images"])==50
        if warnings.called:
            raise ValueError(warnings.call_args)
    window.close()
    log.close()


if __name__=="__main__":
    main()
