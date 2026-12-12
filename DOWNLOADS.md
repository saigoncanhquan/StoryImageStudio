# Tải runtime và model

Thư mục đích trong bảng tính từ runtime data do `python studio.py doctor` hiển thị. Trên máy gốc, mặc định là `D:\StoryImageStudioData`. Dung lượng dùng số làm tròn mà nhà phát hành công bố. Các mục tùy chọn chỉ cần khi chạy backend tương ứng. Metadata dành cho chương trình nằm trong [DOWNLOADS.json](DOWNLOADS.json).

| Thành phần | Tệp hoặc snapshot | Dung lượng công bố | Thư mục đích | Nguồn |
|---|---|---:|---|---|
| Godot 4.8 Windows x64 | `Godot_v4.8-stable_win64.exe.zip` | 66,8 MB | Tải vào `downloads`, giải nén vào `tools/godot` | [ZIP chính thức](https://github.com/godotengine/godot-builds/releases/download/4.8-stable/Godot_v4.8-stable_win64.exe.zip) |
| SDXS OpenVINO | Snapshot `rupeshs/sdxs-512-0.9-openvino`, revision `f6cacf7` | 3,01 GB | `models/cpu/sdxs-512-0.9-openvino` | [Danh sách tệp](https://huggingface.co/rupeshs/sdxs-512-0.9-openvino/tree/f6cacf7) |
| SD15-LCM INT8 | Snapshot IR phẳng `rupeshs/sd15-lcm-square-openvino-int8`, revision `2601cbe` | 4,17 GB | `models/cpu/sd15-lcm-square-openvino-int8` | [Danh sách tệp](https://huggingface.co/rupeshs/sd15-lcm-square-openvino-int8/tree/2601cbe) |
| SDXL-Lightning GPU, tùy chọn | `sdxl_lightning_4step_unet.safetensors` | 5,14 GB | `models/gpu/SDXL-Lightning` | [Tệp chính thức](https://huggingface.co/ByteDance/SDXL-Lightning/resolve/main/sdxl_lightning_4step_unet.safetensors) |

## Cài và kiểm tra

1. Chạy `python studio.py doctor` để tạo thư mục và kiểm kê dữ liệu. Nếu thư mục mặc định bị giới hạn quyền, đặt `STORYIMAGESTUDIO_DATA_DIR` tới nơi có quyền ghi.
2. Với Godot, đối chiếu SHA-256 trong DOWNLOADS.json bằng `Get-FileHash -Algorithm SHA256` trước khi giải nén. Giữ `Godot_v4.8-stable_win64.exe` và `Godot_v4.8-stable_win64_console.exe` cùng thư mục. Bản portable cũ trong source được dò tự động.
3. Snapshot Hugging Face gồm nhiều tệp. Giữ nguyên cấu trúc thư mục, không cần giải nén. Dùng `hf download REPO --revision REV --local-dir "ĐÍCH"`. Chạy lại cùng lệnh sau khi kết nối phục hồi để tận dụng dữ liệu đã tải. Với SDXS, `model_index.json` đặt ở gốc snapshot cùng `unet`, `text_encoder`, `vae_decoder`, `tokenizer` và `scheduler`. SD15-LCM dạng IR phẳng giữ các cặp `.xml` và `.bin` cùng bộ tokenizer ở gốc model. Chế độ `--ai lcm` nạp trực tiếp các tệp đó bằng OpenVINO Runtime.
4. Chạy `python studio.py runtime` để kiểm kê package đã cài. Khi cần bổ sung wheel, dùng `python studio.py runtime --prepare` để tạo venv kế thừa Python gốc. Sprite cần Pillow; CPU AI cần runtime OpenVINO, Optimum Intel và Diffusers tương thích. Trên RTX 3060 giữ bản PyTorch CUDA phù hợp driver. Tệp UNet Lightning cần SDXL Base và bước ghép thành pipeline Diffusers cục bộ trước khi chạy `make_plates.py --profile lightning4`. Dung lượng 5,14 GB chỉ tính tệp UNet. [Optimum Intel](https://huggingface.co/docs/optimum-intel/openvino/inference) · [PyTorch](https://pytorch.org/get-started/locally/) · [Hướng dẫn SDXL-Lightning](https://huggingface.co/ByteDance/SDXL-Lightning)
# Tài nguyên GPU Phase 3

Danh mục `gpu_snapshots` trong [DOWNLOADS.json](DOWNLOADS.json) ghi tên từng tệp, kích thước chính xác theo byte và SHA-256 của các trọng số. Ba nguồn checkpoint công bố giấy phép OpenRAIL++. Kiểm tra điều khoản theo từng model card trước khi phân phối.

Chạy `python dependencies.py --verify-gpu` để kiểm tra kích thước và SHA-256 của 31 tệp tại các thư mục runtime chuẩn. Các giá trị SHA-256 của tệp Safetensors lấy từ Git LFS. SHA-256 của tệp cấu hình và tokenizer được ghi sau khi đối chiếu Git blob SHA-1 của từng tệp với metadata nguồn.

| Gói | Kích thước tải | Thư mục dưới runtime |
|---|---:|---|
| [SDXS-512-0.9](https://huggingface.co/IDKiro/sdxs-512-0.9/tree/main) | 2.685.733.471 byte | `models/gpu/sdxs-512-0.9` |
| [Thành phần FP16 của SDXL Base 1.0](https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0/tree/main) | 1.806.037.776 byte | `models/gpu/sdxl-base` |
| [UNet Lightning 4 bước](https://huggingface.co/ByteDance/SDXL-Lightning/blob/main/sdxl_lightning_4step_unet.safetensors) | 5.135.149.736 byte | `models/gpu/SDXL-Lightning` |
| [Diffusers 0.43.0, Apache-2.0](https://pypi.org/project/diffusers/0.43.0/) | 6.518.637 byte | `downloads` |
| [importlib-metadata 8.7.0, Apache-2.0](https://pypi.org/project/importlib-metadata/8.7.0/) | 27.656 byte | `downloads` |
| [zipp 4.1.2, MIT](https://pypi.org/project/zipp/4.1.2/) | 10.581 byte | `downloads` |
| [Real-ESRGAN Vulkan Windows, BSD-3-Clause](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) | 45.474.481 byte | `downloads`, giải nén vào `tools/realesrgan` |

Trên máy RTX, snapshot SDXL thấy trong runtime chứa một phần tệp Flax, ONNX và OpenVINO. Với lối nạp trọng số rời, chỉ cần hai text encoder, VAE FP16, các tệp cấu hình/tokenizer và UNet Lightning. Manifest đã loại UNet SDXL Base, checkpoint nguyên khối, Refiner và các định dạng của runtime khác.

Chạy tại gốc source bằng PowerShell. Chọn `@('sdxs')` cho SDXS hoặc `@('sdxl','lightning')` cho Lightning. Lệnh dựng URL tải trực tiếp từ repo, revision và tên tệp trong manifest. Tệp đầy đủ đã có được kiểm tra kích thước và SHA-256 nếu có. Tệp tải dở của lệnh được giữ dưới đuôi `.partial` để tiếp tục lần sau.

```powershell
$runtime = 'D:\StoryImageStudioData'
$catalog = Get-Content -Raw -Encoding UTF8 .\DOWNLOADS.json | ConvertFrom-Json
$profiles = @('sdxl','lightning')
foreach ($group in $catalog.gpu_snapshots | Where-Object { $_.id -in $profiles }) {
    foreach ($file in $group.files) {
        $dest = Join-Path (Join-Path $runtime $group.destination) $file.filename
        if (Test-Path -LiteralPath $dest -PathType Leaf) {
            if ((Get-Item -LiteralPath $dest).Length -eq $file.bytes -and
                (!$file.sha256 -or (Get-FileHash -LiteralPath $dest).Hash -eq $file.sha256)) { continue }
            throw "Tệp hiện có khác manifest, hãy kiểm tra $dest"
        }
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
        $partial = "$dest.partial"
        $url = "https://huggingface.co/$($group.repo)/resolve/$($group.revision)/$($file.filename)"
        if (!(Test-Path -LiteralPath $partial) -or (Get-Item -LiteralPath $partial).Length -lt $file.bytes) {
            curl.exe -fL --retry 3 -C - -o $partial $url
            if ($LASTEXITCODE) { throw "Tải lỗi $url" }
        }
        if ((Get-Item -LiteralPath $partial).Length -ne $file.bytes -or
            ($file.sha256 -and (Get-FileHash -LiteralPath $partial).Hash -ne $file.sha256)) {
            throw "Kiểm tra tệp tải về thất bại: $partial"
        }
        Move-Item -LiteralPath $partial -Destination $dest
    }
}
```

Nếu máy thiếu runtime Diffusers, tạo venv CUDA riêng từ Python đã qua smoke test. Các wheel được cài offline với `--no-deps` để dùng lại torch, Transformers, Accelerate và Safetensors đang có. Trên máy RTX của phiên này, ba wheel đã nằm trong runtime và đã được cài.

```powershell
$targets = foreach ($wheel in $catalog.gpu_wheels) {
    $target = Join-Path (Join-Path $runtime $wheel.destination) $wheel.filename
    if (!(Test-Path -LiteralPath $target)) {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
        curl.exe -fL --retry 3 -o "$target.partial" $wheel.url
        if ($LASTEXITCODE) { throw "Tải lỗi $($wheel.url)" }
        if ((Get-FileHash -LiteralPath "$target.partial").Hash -ne $wheel.sha256) { throw "Sai SHA-256" }
        Move-Item -LiteralPath "$target.partial" -Destination $target
    }
    if ((Get-FileHash -LiteralPath $target).Hash -ne $wheel.sha256) { throw "Sai SHA-256" }
    $target
}
$cudaPython = python studio.py runtime --prepare --cuda-env
$env:PIP_CONFIG_FILE = 'NUL'
& $cudaPython -I -m pip install --no-index --no-deps @targets
& $cudaPython -I runtime_probe.py torch diffusers transformers accelerate safetensors
```

Real-ESRGAN portable chứa cả trọng số anime NCNN. Giữ thư mục `models` cạnh EXE. Đường tải nằm trong `gpu_upscale.url`.

```powershell
$package = $catalog.gpu_upscale
$archive = Join-Path $runtime "downloads/$($package.filename)"
curl.exe -fL --retry 3 -C - -o $archive $package.url
if ($LASTEXITCODE -or (Get-Item -LiteralPath $archive).Length -ne $package.bytes) { throw 'ZIP tải chưa đủ' }
Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $runtime $package.destination)
```
