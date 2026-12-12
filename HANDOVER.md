# Bàn giao Tiến độ Dự án (HANDOVER.md)

## Current Phase
Phase 4 — Dịch vụ sản xuất truyện (Đang tiếp quản và hoàn thiện nghiệm thu toàn phần trên RTX 3060)

## Last Updated
2026-12-12 16:22 (UTC+7)

## Last Agent
Antigravity (Tiếp quản từ phiên OpenAI Codex dừng ở commit `df6eed8`)

## Git Commit
- Base commit đã tiếp quản: `df6eed8c79923a7d20c1dfd048783fd978b4e1f5`
- Trạng thái hiện tại: Chuẩn bị tạo Git checkpoint local #1 sau khi hoàn tất Bước 2 (20/20 unit test PASS).

## Completed Tasks
- **Phase 1–3.1**: Đã hoàn thành và ghi nhận đầy đủ trong `TASKS.md` và `benchmarks/{dell-7450,phase2-dell-7450,phase3-rtx3060,phase31-rtx3060}.json`.
- **Kiểm kê tiếp quản (12/12/2026)**:
  - Xác nhận `python -B -m unittest discover -s tests -v`: 17/17 unit test đạt.
  - Xác nhận `python -B studio.py doctor`: profile `NVIDIA_RTX_12GB`, Godot `4.8.stable.official.6b1d9928d`, CUDA venv `D:\StoryImageStudioData\python\cuda\.venv\Scripts\python.exe` đã qua smoke test.
  - Xác nhận `python -B dependencies.py --verify-gpu`: 31/31 tệp trọng số/cấu hình GPU (`sdxs-512-0.9`, `sdxl-base`, `SDXL-Lightning`) hợp lệ 100%.
  - Đối chiếu kết quả chạy dở tại `runtime-data/phase4` của phiên Codex trước: đã có `sdxs` (50/50), `sdxs-repeat` (50/50), `quality` (`lantern`), `production` (chạy trước khi `garden.json` và `letter.json` được sửa), `extra` (8 cảnh `cartoon`, 8 cảnh `low-poly`, 2 cảnh `gltf`, hồi quy 4 lô Hybrid 200/200 PNG), `regression` (150/150 PNG Sprite).

- **Bước 1 & Bước 2 (12/12/2026)**:
  - Tạo `DECISIONS.md`, `HANDOVER.md`, sửa encoding `DOWNLOADS.json`.
  - Sửa lỗi `over_shoulder` dán đạo cụ lên lưng nhân vật và bổ sung posterize nền `low-poly` trong `story_engine/art.py`.
  - Bỏ từ khóa `"diorama"` khỏi `ART["paper-cut"]` và `ART["low-poly"]` trong `story_engine/scenes.py`.
  - Giới hạn 3 diễn viên/cảnh trong `story_engine/director.py:draft()`.
  - Nâng cấp `story.py resume` tự tiếp tục nhánh `portrait` dở dang.
  - Bổ sung 3 unit test trong `tests/test_story_engine.py`: 20/20 PASS.

## In Progress
- Chuẩn bị Git checkpoint local #1 và chuyển sang Bước 3 (kiểm thử vòng đời CLI `story.py`).

## Pending Tasks
- Bước 2: Sửa code (`director.py`, `scenes.py`, `art.py`, `story.py`, `test_story_engine.py`) và tạo Git checkpoint local #1.
- Bước 3: Kiểm thử thực tế vòng đời CLI (`draft`, `prompt`, `library`, `compile`, `validate --repair`, `create`, `render`, `resume`, `lock`, `unlock`, `update`, `regenerate`, `status`) trên thư mục mới `runtime-data/phase4-acceptance/lifecycle`.
- Bước 4: Chạy `benchmark_story.py runtime-data/phase4-acceptance/quality --stories QUALITY` (3 truyện × 30 cảnh × 2 chiều = 180 PNG) và kiểm tra trực quan toàn bộ contact sheet.
- Bước 5: Nghiệm thu truyện dài 30–50 cảnh với `FAST` (`cartoon`), `LITE` Hybrid (`low-poly`), `LITE` Sprite (50 cảnh ngang/dọc) và phép đo độc lập `sdxs-50`.
- Bước 6: Chạy regression test toàn diện Phase 1, Phase 2, Phase 3 và Phase 3.1.
- Bước 7: Tạo `benchmarks/phase4-rtx3060.json`, cập nhật `TASKS.md`, đồng bộ tài liệu và tạo Git checkpoint local cuối.
- Ngoài phạm vi máy RTX hiện tại: Chạy kiểm chứng chéo Phase 4 trên máy đích Dell OptiPlex 7450 AIO (OpenVINO `sdxs` CPU, Sprite, Hybrid Compatibility).

## Modified Files
- `DOWNLOADS.json`, `DECISIONS.md`, `HANDOVER.md`, `TASKS.md`
- `story_engine/director.py`, `story_engine/scenes.py`, `story_engine/art.py`, `story.py`, `tests/test_story_engine.py`

## Test Results
- `python -B -m unittest discover -s tests -v`: 20/20 PASS (`4.354s`).
- `python -B dependencies.py --verify-gpu`: 31/31 verified (`true`).
- `python -B studio.py doctor`: PASS (`NVIDIA_RTX_12GB`, Godot 4.8 portable, CUDA runtime sẵn sàng).

## Known Issues
- Các lô `runtime-data/phase4/production` cũ chưa chạy lại sau bản sửa `garden.json`, `letter.json`, `art.py`, `scenes.py`. Chuẩn bị chạy mới toàn bộ tại `runtime-data/phase4-acceptance/`.
- Dell OptiPlex 7450 AIO (OpenVINO `sdxs` CPU) chưa chạy lại trên máy đích.

## Runtime Information
- **Source Workspace**: `D:\StoryImageStudio`
- **Runtime Data**: `D:\StoryImageStudioData` (~415,9 GiB trống trên ổ D tại thời điểm kiểm kê)
- **Máy trạm hiện tại**: B760M GAMING PLUS WIFI DDR4, Core i5-12400 (12 logical CPUs), RAM 31,84 GiB, NVIDIA GeForce RTX 3060 12.288 MiB VRAM (driver 610.88, CUDA 12.8)
- **Python chính**: `3.11.7`
- **Python CUDA venv**: `D:\StoryImageStudioData\python\cuda\.venv\Scripts\python.exe` (`torch 2.8.0+cu128`, `diffusers 0.43.0`, `transformers 5.23.0`, `accelerate 1.15.0`, `safetensors 0.8.0`)
- **Godot**: `D:\StoryImageStudioData\tools\godot\Godot_v4.8-stable_win64_console.exe` (`4.8.stable.official.6b1d9928d`)
- **GPU Models đã xác minh**: `models/gpu/sdxs-512-0.9`, `models/gpu/sdxl-base`, `models/gpu/SDXL-Lightning` (31/31 tệp hợp lệ)
- **CPU OpenVINO Models**: Chưa có trên máy RTX (thuộc cấu hình máy Dell 7450 AIO)

## Next Actions
1. Triển khai Bước 2 trên `story_engine/director.py`, `story_engine/scenes.py`, `story_engine/art.py`, `story.py` và `tests/test_story_engine.py`.
2. Chạy `python -B -m unittest discover -s tests -v` xác nhận 20/20 test đạt.
3. Tạo Git checkpoint local #1 trước khi chạy các lô nghiệm thu lớn.

## Exact Commands To Resume
```powershell
Set-Location D:\StoryImageStudio
python -B -m unittest discover -s tests -v
python -B studio.py doctor
python -B dependencies.py --verify-gpu
```
