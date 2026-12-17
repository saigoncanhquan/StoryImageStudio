"""Kiểm tra giao thức và ranh giới công bố, không cần driver NVIDIA."""
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from PIL import Image

from story_engine.gpu_protocol import packet, receive, identity, validate, LIMIT, pictures
from story_engine.gpu_session import GpuSession, device_lease
from story_engine.jobs import RenderError, RenderJob, RenderService


class SessionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.key = b"key"
        self.session = GpuSession()
        self.addCleanup(self.session.release)
        self.task = RenderJob("wide",None,threading.Event(),60)
        self.ticket = dict(version=1,session=self.session.session,generation=1,revision=4,
                           job=self.task.id,request=uuid4().hex,deadline=time.monotonic()+30,
                           backend="sdxs-cuda",model="abcd")
        inputs = [["lake",12]]
        key = hashlib.sha256(json.dumps([2,"sdxs-cuda","abcd",{},[512,512],0,inputs[0]]).encode()).hexdigest()
        self.msg = dict(self.ticket,inputs=inputs,keys=[key],runtime={},dimensions=[512,512],batch=0)

    def test_ipc_auth_size_and_corruption(self):
        file = self.root/"request"
        packet(file,self.key,self.msg)
        self.assertEqual(receive(file,self.key),self.msg)
        with self.assertRaises(ValueError):
            receive(file,b"other")
        with self.assertRaises(ValueError):
            packet(file,self.key,dict(text="x"*LIMIT))
        file.write_bytes(file.read_bytes()[:-1])
        with self.assertRaises(ValueError):
            receive(file,self.key)

    def test_stale_generation_revision_and_request(self):
        validate(self.msg,self.ticket)
        for name in self.ticket:
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate(dict(self.msg,**{name:"changed"}),self.ticket)
        for name,value in (("inputs",[["lake",13]]),("inputs",[["river",12]]),
                           ("dimensions",[1080,1920]),("keys",["../output"]),
                           ("batch",2),("runtime",{"torch":"different"})):
            with self.assertRaises(ValueError):
                validate(dict(self.msg,**{name:value}),self.ticket)
        old = dict(self.ticket,deadline=time.monotonic()-1)
        with self.assertRaises(ValueError):
            validate(dict(self.msg,**old),old)

    def test_staged_sha_and_png(self):
        file = self.root/"0.png"
        Image.new("RGB",(512,512),"red").save(file)
        msg = dict(id=identity(self.msg),sha=[hashlib.sha256(file.read_bytes()).hexdigest()],
                   stages=[dict(images=1,inference_seconds=.5)])
        self.assertEqual(next(pictures(msg,self.root))[0][0].size,(512,512))
        file.write_bytes(file.read_bytes()[:64])
        with self.assertRaises(ValueError):
            list(pictures(msg,self.root))
        with self.assertRaises(ValueError):
            list(pictures(dict(msg,sha=[]),self.root))

    def test_bounded_oom_and_no_resolution_change(self):
        from types import SimpleNamespace
        from gpu_ai import CudaImageEngine

        class OutOfMemory(RuntimeError):
            pass

        class Stub:
            torch = SimpleNamespace(cuda=SimpleNamespace(
                OutOfMemoryError=OutOfMemory, empty_cache=lambda:None))
            retries = 0
            batch = 2
            offload = False
            calls = []

            def infer(self, requests, size):
                self.calls.append((len(requests), size))
                raise OutOfMemory()

            def enable_offload(self):
                self.offload = True

        stub = Stub()
        with self.assertRaises(OutOfMemory):
            list(CudaImageEngine.batches(stub, [("a",1),("b",2)], (512,512)))
        self.assertEqual(stub.calls, [(2,(512,512)),(1,(512,512)),(1,(512,512))])
        self.assertEqual(stub.retries,2)

    def test_deny_and_enospc_before_grant(self):
        target = self.root/"grant"
        packet(target,self.key,dict(old=True))
        for error in (PermissionError(13,"denied"),OSError(28,"full")):
            with patch.object(Path,"replace",side_effect=error),self.assertRaises(OSError):
                packet(target,self.key,dict(old=False))
            self.assertEqual(receive(target,self.key),dict(old=True))
            self.assertEqual(list(self.root.iterdir()),[target])

    def test_transition_and_timeout(self):
        with self.assertRaises(RuntimeError):
            self.session._move("RUNNING")
        with patch.object(self.session,"process") as proc:
            proc.poll.return_value = None
            with self.assertRaises(RenderError):
                self.session._alive(time.monotonic()-10,1)
            proc.poll.return_value = 73
            with self.assertRaises(RenderError):
                self.session._alive(time.monotonic(),1)

    def test_default_lazy_and_disable(self):
        service = RenderService()
        self.addCleanup(service.close)
        self.assertIsNone(service.gpu)
        service.persistent(True)
        old = service.gpu
        self.assertEqual(old.launches,0)
        service.persistent(False).result(timeout=5)
        self.assertIsNone(service.gpu)
        self.assertEqual(old.state,"STOPPED")

    @unittest.skipUnless(sys.platform=="win32","Mutex Windows")
    def test_only_one_service(self):
        with device_lease():
            with self.assertRaises(RenderError),device_lease():
                self.fail("Phiên thứ hai chiếm GPU")
        with device_lease():
            pass

    def test_cancel_before_service(self):
        self.task.cancel.set()
        with self.assertRaises(RenderError):
            self.task.check()
        self.assertIsNone(self.session.process)

    def test_shutdown_cancels_queued_job(self):
        service=RenderService()
        service.persistent(True)
        ready = threading.Event()

        class Example:
            def render(self,cancel,**other):
                ready.set()
                return cancel.wait(5)

        fut,_ = service.submit(Example())
        self.assertTrue(ready.wait(2))
        service.close()
        self.assertTrue(fut.result(timeout=3))
        with self.assertRaises(RuntimeError):
            service.submit(Example())

    def test_resident_model_switch_stops_first(self):
        s = self.session
        s.config = ("exe","sdxs-cuda","hash",0,{})
        with patch.object(s,"process",object()), patch.object(s,"_stop",side_effect=RuntimeError) as stop:
            with self.assertRaises(RuntimeError):
                s._infer(self.task,"exe",dict(self.msg,backend="lightning4"),self.root,lambda:None)
            stop.assert_called_once_with("switch")

    def test_duplicate_poll_serves_only_once(self):
        s = self.session
        project = self.root/"project.json"
        project.write_text('{"revision":4}')
        with s.bridge(self.task,"exe",4,"abcd","sdxs-cuda",False,project) as (env,poll):
            data = json.loads(env["STORY_GPU_TICKET"])
            folder = Path(data.pop("root"))/self.task.id
            secret = bytes.fromhex(data.pop("secret"))
            msg = dict(self.msg,**data)
            packet(folder/"need",secret,msg)
            with patch.object(s,"_infer",return_value=dict(id=identity(msg))) as infer:
                with patch("subprocess.Popen") as worker, patch.object(s,"process",worker):
                    worker.poll.return_value = None
                    poll(worker)
                    poll(worker)
                    self.assertEqual(infer.call_count,1)
                    self.assertTrue((folder/"grant").exists())
