# CUDA ngoại tuyến trên RTX 3060

## Chạy GUI trên máy này

Trong PowerShell tại thư mục dự án, chọn interpreter cho worker theo biến cấu hình của StoryImageStudio. GUI vẫn dùng Python có PySide6. Các biến chỉ áp dụng cho phiên PowerShell hiện tại.

```powershell
Set-Location D:\StoryImageStudio
$env:STORYIMAGESTUDIO_PYTHON = (Resolve-Path .\runtime-data\closure501\cuda\Scripts\python.exe).Path
$env:STORYIMAGESTUDIO_CACHE_DIR = "$PWD\runtime-data\phase50-cache"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
& $env:STORYIMAGESTUDIO_PYTHON -I -m pip check
& $env:STORYIMAGESTUDIO_PYTHON -I -B runtime_probe.py Pillow numpy torch transformers diffusers huggingface-hub accelerate safetensors
python studio.py gui
```

Kiểm tra trường status của từng gói được yêu cầu, thiết bị CUDA và fp16 trong JSON. Không có biến chọn worker, ứng dụng có thể tìm lại interpreter hệ thống hoặc venv cũ trỏ vào Python 3.11 đã mất.

## Tái lập từ gói đã cài

Máy đo dùng Python 3.13.13 Windows x64. Chỉ chạy với hai nguồn cục bộ tin cậy. Chương trình kiểm tra Requires-Python, các phụ thuộc bắt buộc và phiên bản trong `cuda501.lock`. Đây là khóa phiên bản, chưa khóa hash wheel. Venv mới dùng bản sao module, thư viện native và metadata thật, không dùng system-site-packages hay sitecustomize. Không sao chép lệnh console từ Scripts của ứng dụng khác. Gọi pip qua python -m pip.

```powershell
python prepare_cuda501.py --check-only
if ($LASTEXITCODE) { throw 'Dependency mismatch' }
python prepare_cuda501.py --root runtime-data\cuda501-rebuild
if ($LASTEXITCODE) { throw 'Build failed' }
```

Khi dựng lại, đổi đường dẫn worker thành `runtime-data\cuda501-rebuild\cuda\Scripts\python.exe` và chạy lại probe. Mỗi lần dựng chọn thư mục mới. Nguồn mặc định cho Transformers 4.57.6 và Hub 0.36.0 là `D:\TempsVenv\cit-voice-studio\Lib\site-packages`, có thể chỉ định bằng `--extra`. Các gói còn lại lấy từ Python chạy script, gồm Torch 2.7.1+cu128 và Diffusers 0.33.1. TorchVision 0.29.2 trên hệ thống yêu cầu Torch >=2.14.0. Hai pipeline này không cần cài TorchVision. Không dùng venv thử nghiệm rtx501h.

## Khôi phục GLB

Khi máy truy cập được raw.githubusercontent.com, chạy `powershell.exe -NoProfile -File .\Restore41.ps1` tại D:\StoryImageStudio. Script dùng danh sách URL cố định, đối chiếu kích thước và Git blob trước khi chạy pack41.py và kiểm tra Registry. Giữ nguyên thư viện đã có. Duyệt preview, kiểm tra clip, xương và điểm gắn đạo cụ trên GLB thật trước khi nghiệm thu Hybrid.
