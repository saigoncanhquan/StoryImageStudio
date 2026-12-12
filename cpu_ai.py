"""Suy luận ảnh offline, đo các thành phần CPU và tái sử dụng embedding."""
from functools import lru_cache, wraps
import os
import time

from PIL import Image
from story_engine.jobs import worker_stage
from dependencies import is_flat_lcm


def openvino_options(threads, compile_cache):
    options = {"PERFORMANCE_HINT":"LATENCY"}
    if threads:
        options["INFERENCE_NUM_THREADS"] = threads
    if compile_cache is not None:
        compile_cache.mkdir(parents=True, exist_ok=True)
        options["CACHE_DIR"] = str(compile_cache.resolve())
    return options


class CpuImageEngine:
    def __init__(self, model, profile, threads=None, compile_cache=None, reuse_embeddings=True):
        self.stages = {}
        options = openvino_options(threads,compile_cache)
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
        os.environ["OPENVINO_TELEMETRY_OPTOUT"] = "1"
        start = time.perf_counter()
        import numpy as np
        import torch
        self.np,self.torch = np,torch
        self.flat = profile == "lcm" and is_flat_lcm(model)
        self.steps = 1 if profile == "sdxs" else 4
        if self.flat:
            from diffusers import LCMScheduler
            from openvino import Core
            from transformers import CLIPTokenizer
            self.runtime_import_seconds = time.perf_counter()-start
            start = time.perf_counter()
            self.scheduler = LCMScheduler(
                beta_start=0.00085,beta_end=0.012,beta_schedule="scaled_linear",
                clip_sample=False,set_alpha_to_one=True,steps_offset=1,timestep_spacing="leading",
            )
            self.tokenizer = CLIPTokenizer.from_pretrained(str(model),local_files_only=True)
            core = Core()
            graphs = {name:core.read_model(str(model/f"{name}.xml"))
                      for name in ("text_encoder","unet","vae_decoder")}
            self.load_seconds = time.perf_counter()-start
            start = time.perf_counter()
            worker_stage("compiling_model")
            self.models = {name:core.compile_model(graph,"CPU",options) for name,graph in graphs.items()}
            self.compile_seconds = time.perf_counter()-start
            compiled = self.models
            self.scheduler_name = type(self.scheduler).__name__
            encode = self._encode_flat
        else:
            from optimum.intel import OVStableDiffusionPipeline
            self.runtime_import_seconds = time.perf_counter()-start
            start = time.perf_counter()
            self.pipe = OVStableDiffusionPipeline.from_pretrained(
                str(model), device="CPU", local_files_only=True, compile=False, ov_config=options,
            )
            self.load_seconds = time.perf_counter()-start
            start = time.perf_counter()
            worker_stage("compiling_model")
            self.pipe.compile()
            self.compile_seconds = time.perf_counter()-start
            compiled = {"text_encoder":self.pipe.text_encoder.request,
                        "unet":self.pipe.unet.request,
                        "vae_decoder":self.pipe.vae.decoder.request}
            self.scheduler_name = type(self.pipe.scheduler).__name__
            self._profile_forward(self.pipe.text_encoder,"text_encoder")
            self._profile_forward(self.pipe.unet,"unet")
            self._profile_forward(self.pipe.vae.decoder,"vae_decoder")
            self.pipe.set_progress_bar_config(disable=True)
            encode = self._encode_optimum
        self.compiled_cache_hits = {}
        for name, part in compiled.items():
            try:
                self.compiled_cache_hits[name] = bool(part.get_property("LOADED_FROM_CACHE"))
            except (AttributeError,RuntimeError):
                self.compiled_cache_hits[name] = None
        self.encode = lru_cache(maxsize=64)(encode) if reuse_embeddings else encode

    def _timed(self, stage, function, *args, **kwargs):
        start = time.perf_counter()
        result = function(*args,**kwargs)
        self.stages[stage] = self.stages.get(stage,0.0)+time.perf_counter()-start
        return result

    def _profile_forward(self, part, name):
        forward = part.forward

        @wraps(forward)
        def measured(*args, **kwargs):
            return self._timed(name,forward,*args,**kwargs)

        part.forward = measured

    def _encode_optimum(self, prompt):
        embeddings, _ = self.pipe.encode_prompt(prompt,self.pipe.device,1,False)
        return embeddings

    def _encode_flat(self, prompt):
        inputs = self.tokenizer(prompt,padding="max_length",max_length=77,truncation=True,return_tensors="np")
        result = self._timed("text_encoder",self.models["text_encoder"],[inputs.input_ids])
        return next(data.copy() for data in result.values() if data.shape == (1,77,768))

    def _generate_flat(self, prompt, rng):
        np,torch = self.np,self.torch
        hidden = self.encode(prompt)
        # LCM embeds (guidance_scale - 1) * 1000, with dimension from this IR's timestep_cond.
        freq = np.exp(-np.log(10000)*np.arange(128,dtype=np.float32)/127)
        guidance_scale = 8.0
        angle = np.float32((guidance_scale-1)*1000)*freq
        condition = np.concatenate((np.sin(angle),np.cos(angle)))[None,:]
        latents = torch.randn((1,4,64,64),generator=rng)
        self.scheduler.set_timesteps(self.steps)
        denoised = latents
        for timestep in self.scheduler.timesteps:
            result = self._timed("unet",self.models["unet"],{
                "sample":latents.numpy(),"encoder_hidden_states":hidden,
                "timestep":np.asarray([timestep.item()],dtype=np.float32),"timestep_cond":condition,
            })
            latents, denoised = self.scheduler.step(torch.from_numpy(result[0]),timestep,latents,
                                                    generator=rng,return_dict=False)
        decoded = self._timed("vae_decoder",self.models["vae_decoder"],[denoised.numpy()/np.float32(.18215)])
        rgb = decoded[0][0].transpose(1,2,0)/2+.5
        return rgb

    def render(self, prompt, seed):
        self.stages = {}
        start = time.perf_counter()
        rng = self.torch.Generator(device="cpu").manual_seed(seed)
        with self.torch.inference_mode():
            if self.flat:
                pixels = self._generate_flat(prompt,rng)
            else:
                embeddings = self.encode(prompt)
                pixels = self.pipe(prompt_embeds=embeddings,generator=rng,num_inference_steps=self.steps,
                                   guidance_scale=0,height=512,width=512,output_type="np").images[0]
        if pixels.shape != (512,512,3) or not self.np.isfinite(pixels).all():
            raise ValueError("Đầu ra AI sai kích thước RGB hoặc có giá trị không hữu hạn.")
        rgb = self.np.rint(self.np.clip(pixels,0,1)*255).astype("uint8")
        if int(rgb.max())-int(rgb.min()) < 8 or min(int(channel.max()) for channel in rgb.transpose(2,0,1)) < 8:
            raise ValueError("Ảnh AI gần như trống hoặc có kênh màu đen.")
        image = Image.fromarray(rgb)
        return image, {**self.stages,"inference":time.perf_counter()-start}
