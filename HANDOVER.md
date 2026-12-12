# Phase 4.1 · 12/12/2026 · Codex

- Kiểm kê tại 48304f3. Doctor xác nhận Dell 7450, i5-7500T, Intel HD 630, Python 3.13.6, Godot 4.8. Không có NVIDIA. LITE lantern đối chứng 60 PNG trong runtime-data/before41, ngang 9,81 s và dọc 11,35 s.
- Đã thêm registry v1, schema mở rộng, cảnh báo nháp và truyện Tiếng chuông dẫn thuyền. Đang kiểm thử tích hợp, chưa mở GUI.

# Bàn giao Tiến độ Dự án (HANDOVER.md)

- Mốc tích hợp 32/32 unittest, 250 ảnh hồi quy, 10 GLB nạp và dựng được, 48 ảnh xoay. Đọc TASKS.md mục Phase 4.1, PACK41.md và benchmark_visual.py. Đang dựng lại cả hai hướng trên Dell sau chỉnh nền và ID. Chưa có RTX trên máy này.

## Lịch sử Phase 4 trước 4.1

## Current Phase
Phase 4 — Hoàn tất nghiệm thu trên RTX 3060 (Sẵn sàng kiểm chứng chéo trên Dell 7450 / chuẩn bị Phase 5 GUI)

## Last Updated
2026-12-12 16:45 (UTC+7)

## Last Agent
Antigravity (Tiếp quản từ phiên OpenAI Codex dừng ở commit `df6eed8`)

## Git Commit
- Base commit đã tiếp quản: `df6eed8c79923a7d20c1dfd048783fd978b4e1f5` (`Update StoryImageStudio 12/12/2026 16:10`)
- Git checkpoint local #1: `b670ebe` (`Phase 4: setup handover docs, fix over-shoulder prop & style artifacts, harden draft/resume`)
- Git checkpoint local #2: được tạo ngay sau bản cập nhật tài liệu này (xem `git log -n 1` để lấy hash mới nhất)

## Completed Tasks
- **Phase 1–3.1**: Đã hoàn thành và lưu trữ trong `TASKS.md` và `benchmarks/{dell-7450,phase2-dell-7450,phase3-rtx3060,phase31-rtx3060}.json`.
- **Phase 4 — Thiết lập Multi-Agent & Gia cố code (`b670ebe`)**:
  - Tạo `DECISIONS.md` (10 quyết định kiến trúc cốt lõi) và `HANDOVER.md`; sửa encoding tiếng Việt ở dòng 47 trong `DOWNLOADS.json`.
  - Sửa lỗi `over_shoulder` (`yaw > 100`) dán đạo cụ lên lưng nhân vật và bổ sung posterize nền `low-poly` trong `story_engine/art.py`.
  - Bỏ từ khóa `"diorama"` khỏi `ART["paper-cut"]` và `ART["low-poly"]` trong `story_engine/scenes.py`.
  - Giới hạn `actors[:3]` cho từng cảnh trong `story_engine/director.py:draft()`.
  - Nâng cấp `story.py resume` tự tiếp tục nhánh `portrait` nếu có cảnh đang ở trạng thái `pending`/`failed`.
  - Bổ sung 3 unit test trong `tests/test_story_engine.py` (tổng 20/20 PASS).
- **Phase 4 — Nghiệm thu toàn diện trên RTX 3060 (12/12/2026)**:
  - Kiểm thử vòng đời CLI `story.py` tại `runtime-data/phase4-acceptance/lifecycle` (`draft` TXT/SRT, `prompt`, `library`, `compile`, `validate --repair`, `render` chọn lọc, `resume` ngang và tự phát hiện phục hồi nhánh dọc `s02` `recovered=True`, `lock`/`unlock`, chặn `update`/`regenerate` cảnh khóa, `update` chọn lọc, `regenerate`, `status`).
  - Nghiệm thu 3 truyện 30 cảnh (`lantern`, `garden`, `letter`) ngang/dọc với profile `QUALITY` (`Hybrid` + `lightning4`): 6/6 lô đạt `30/30` unique, 0 lỗi, `warnings = {}`. Kiểm tra trực quan cả 6 `contact.jpg`.
  - Nghiệm thu đa phong cách & truyện dài: `FAST` `cartoon` 30 cảnh ngang/dọc (60 PNG, 30/30 unique), `LITE` Hybrid `low-poly` 30 cảnh ngang/dọc (60 PNG, 30/30 unique), `LITE` Sprite 50 cảnh ngang/dọc (100 PNG, 50/50 unique) và phép đo `sdxs-50` độc lập trên cache trống (`13,901 s` checkpoint 50, `14,426 s` verified, 50/50 PNG).
  - Regression test 370 PNG across Phase 1–3.1: `350/350` PNG khớp từng byte + `20/20` PNG Godot thuần (`gl_compatibility`, `forward_plus`) hợp lệ.
  - Tổng hợp số liệu vào `benchmarks/phase4-rtx3060.json`, cập nhật `TASKS.md`, `README.md`, `ROADMAP.md`.

## In Progress
- Không có (Phase 4 trên RTX 3060 đã hoàn tất nghiệm thu).

## Pending Tasks
- Chạy kiểm chứng chéo Phase 4 trên máy đích **Dell OptiPlex 7450 AIO** (`LITE` Sprite, Hybrid Compatibility và OpenVINO `sdxs` CPU).
- Duyệt mù khả năng hiểu truyện với người xem độc lập, hiệu chỉnh rig glTF/tài nguyên sản xuất thực tế.
- Chỉ mở **Phase 5 GUI (PySide6)** khi người dùng quyết định sau khi rà soát kết quả Phase 4 trên cả RTX 3060 và Dell.

## Modified Files
- `DECISIONS.md` (tạo mới)
- `HANDOVER.md` (tạo mới / cập nhật)
- `DOWNLOADS.json` (sửa dấu tiếng Việt dòng 47)
- `story_engine/director.py`, `story_engine/scenes.py`, `story_engine/art.py`, `story.py`
- `tests/test_story_engine.py`
- `benchmarks/phase4-rtx3060.json` (tạo mới)
- `TASKS.md`, `README.md`, `ROADMAP.md`

## Test Results
- `python -B -m unittest discover -s tests -v`: **20/20 PASS**
- `python -B dependencies.py --verify-gpu`: **31/31 verified (`true`)**
- `python -B studio.py doctor`: **PASS (`NVIDIA_RTX_12GB`)**
- `QUALITY` 3 truyện 30 cảnh ngang/dọc: **180/180 PNG**, `30/30` unique ở cả 6 lô, 0 lỗi, `warnings = {}`
- `FAST` `cartoon` 30 cảnh + `LITE` Hybrid `low-poly` 30 cảnh + `LITE` Sprite 50 cảnh: **220/220 PNG**, 100% unique mỗi lô, 0 lỗi, `warnings = {}`
- `sdxs-50` cache trống: **50/50 PNG** 512×512 phân biệt, `13,901 s` checkpoint 50 (`14,426 s` verified)
- Regression Phase 1–3.1: **350/350 PNG trùng từng byte** + **20/20 PNG Godot** hợp lệ

## Known Issues
- **Máy đích Dell 7450 AIO**: Chưa chạy lại bộ Phase 4 trên Dell với OpenVINO `sdxs` CPU và Intel HD 630 trong phiên RTX này.
- **Chất lượng mỹ thuật**:
  - Nhân vật nội bộ hiện vẫn là khối hình học cơ bản (đủ kiểm chứng bố cục, góc máy, hướng nhìn, đạo cụ và variant); tài nguyên rig glTF sản xuất vẫn chờ nhập khi vào dự án xuất bản.
  - Ở `lantern wide` (`QUALITY`), cặp `s13` và `s16` có `rgb_mae = 2,9599` (cùng nhân vật Bấc một mình trên nền đầm lau).
  - Nếu không khóa `image` hoặc `references[view]` chung, ảnh AI sinh cho `wide` và `portrait` có thể hơi khác về chi tiết phụ hoặc sắc thái nền.

## Runtime Information
- **Source Workspace**: `D:\StoryImageStudio`
- **Runtime Data**: `D:\StoryImageStudioData`
- **Thư mục nghiệm thu mới**: `runtime-data/phase4-acceptance/` (ngoài Git; giữ nguyên toàn bộ `runtime-data/phase4/` cũ không sửa đổi)
- **Máy trạm hiện tại**: B760M GAMING PLUS WIFI DDR4, Core i5-12400, RAM 31,84 GiB, RTX 3060 12.288 MiB VRAM (driver 610.88, CUDA 12.8)
- **Python chính / CUDA venv**: `Python 3.11.7` / `D:\StoryImageStudioData\python\cuda\.venv\Scripts\python.exe` (`torch 2.8.0+cu128`, `diffusers 0.43.0`, `transformers 5.23.0`, `accelerate 1.15.0`, `safetensors 0.8.0`)
- **Godot portable**: `D:\StoryImageStudioData\tools\godot\Godot_v4.8-stable_win64_console.exe` (`4.8.stable.official.6b1d9928d`)

## Next Actions
1. Trên máy Dell 7450 AIO sau khi kéo commit mới nhất: chạy `python -B studio.py doctor`, `python -B -m unittest discover -s tests -v`, và chạy thử 1 truyện `examples/stories/lantern.json` bằng `--profile LITE` và `--profile LITE --engine hybrid --ai sdxs`.
2. Rà soát lại `benchmarks/phase4-rtx3060.json` và các `contact.jpg` trong `runtime-data/phase4-acceptance/` trước khi quyết định mở Phase 5 (UI PySide6).

## Exact Commands To Resume
```powershell
Set-Location D:\StoryImageStudio
git status --short
git log -n 5 --oneline
python -B -m unittest discover -s tests -v
python -B studio.py doctor
```
