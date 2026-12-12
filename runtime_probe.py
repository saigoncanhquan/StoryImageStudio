"""Kiểm kê một interpreter và chạy phép thử nhỏ bằng package đã cài."""
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys

PACKAGES = {
    "Pillow": "PIL", "torch": "torch", "torchvision": "torchvision",
    "numpy": "numpy", "scipy": "scipy", "openvino": "openvino",
    "transformers": "transformers", "diffusers": "diffusers",
    "optimum-intel": "optimum.intel", "huggingface-hub": "huggingface_hub",
    "psutil": "psutil", "pip": "pip",
    "accelerate": "accelerate", "safetensors": "safetensors",
}


def smoke(name, module):
    if name == "Pillow":
        import io
        from PIL import Image
        buffer = io.BytesIO()
        Image.new("RGB",(2,2),"red").save(buffer,format="PNG")
        buffer.seek(0)
        with Image.open(buffer) as decoded:
            assert decoded.getpixel((0,0))==(255,0,0)
    elif name == "torch":
        assert (module.ones(2)+1).tolist()==[2,2]
        devices = []
        for index in range(module.cuda.device_count() if module.cuda.is_available() else 0):
            try:
                device = f"cuda:{index}"
                matrix = module.ones((16, 16), device=device)
                assert (matrix @ matrix)[0, 0].item() == 16
                properties = module.cuda.get_device_properties(index)
                try:
                    half = matrix.half()
                    fp16 = (half @ half)[0, 0].item() == 16
                except RuntimeError:
                    fp16 = False
                devices.append(dict(index=index, name=properties.name, vram_bytes=properties.total_memory,
                                    capability=list(properties.major_minor) if hasattr(properties, "major_minor")
                                    else [properties.major, properties.minor], fp16=fp16))
            except (RuntimeError, AssertionError):
                continue
        return dict(build=module.version.cuda or "CPU", available=bool(devices), devices=devices)
    elif name == "numpy":
        assert module.arange(3).sum()==3
    elif name == "torchvision":
        import torch
        assert module.ops.nms(torch.tensor([[0.,0.,1.,1.]]),torch.tensor([1.]),.5).tolist()==[0]
    elif name == "scipy":
        from scipy.linalg import det
        assert det([[2.,0.],[0.,2.]])==4
    elif name == "openvino":
        import numpy as np
        from openvino import opset13 as ops
        parameter = ops.parameter([1],module.Type.f32)
        graph = module.Model([ops.relu(parameter)],[parameter])
        core = module.Core()
        compiled = core.compile_model(graph,"CPU")
        assert compiled([np.array([-2],dtype=np.float32)])[0].tolist()==[0]
        intel_gpu = []
        for device in core.available_devices:
            if device.startswith("GPU"):
                try:
                    name = core.get_property(device, "FULL_DEVICE_NAME")
                    device_type = str(core.get_property(device, "DEVICE_TYPE")).upper()
                    if "intel" in name.lower() and device_type.endswith("INTEGRATED"):
                        if core.compile_model(graph,device)([np.array([-2],dtype=np.float32)])[0].tolist()==[0]:
                            intel_gpu.append(name)
                except RuntimeError:
                    continue
        return dict(devices=core.available_devices, intel_gpu=intel_gpu)
    elif name == "optimum-intel":
        getattr(module,"OVStableDiffusionPipeline")
    elif name == "diffusers":
        getattr(module,"DiffusionPipeline")
        getattr(module,"StableDiffusionPipeline")
        getattr(module,"StableDiffusionXLPipeline")
    elif name == "transformers":
        getattr(module,"CLIPTokenizer")


def probe(smoke_names):
    packages={}
    for name, import_name in PACKAGES.items():
        try:
            dist=importlib.metadata.distribution(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name]={"status":"missing"}
            continue
        entry={"status":"installed","version":dist.version,"location":str(dist.locate_file(""))}
        packages[name]=entry
        if name not in smoke_names:
            continue
        try:
            module=importlib.import_module(import_name)
            entry["module_file"]=getattr(module,"__file__",None)
            entry["details"]=smoke(name,module)
            entry["status"]="ok"
        except Exception as error:
            entry["status"]="error"
            entry["error"]=f"{type(error).__name__}: {error}"
    cfg=Path(sys.prefix)/"pyvenv.cfg"
    settings=dict((line.split("=",1)[0].strip().lower(),line.split("=",1)[1].strip().lower())
                  for line in cfg.read_text(encoding="utf-8").splitlines() if "=" in line) if cfg.is_file() else {}
    return dict(executable=sys.executable, version=platform.python_version(), prefix=sys.prefix,
                base_prefix=sys.base_prefix, is_venv=sys.prefix!=sys.base_prefix,
                system_site_packages=settings.get("include-system-site-packages")=="true",
                packages=packages)


if __name__=="__main__":
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    os.environ["HF_HUB_DISABLE_TELEMETRY"]="1"
    os.environ["OPENVINO_TELEMETRY_OPTOUT"]="1"
    print(json.dumps(probe(set(sys.argv[1:]))))
