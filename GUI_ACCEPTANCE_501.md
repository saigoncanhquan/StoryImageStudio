## Chốt Dell 5.1B.1 · 15/12/2026

P0 đạt. Suite 91/91 trong 118,171 giây, compileall đạt. Godot chạy sau khi đã gắn job, 5 lượt hủy và tiếp tục cùng 5 lượt đóng đạt. Character Studio đạt 20 lượt. Đã sửa mapping Deer. CPU AI còn PARTIAL. Xem DELL_ACCEPTANCE_51B1.md và benchmarks/phase51b1-dell.json.


## Lịch sử trước khi chốt Dell

## Dell 5.1B.1 · 15/12/2026 · PARTIAL

Nhánh codex/dell51b1-acceptance từ 2cf3194. Đã khai báo slot Qt cho Character Studio để xử lý lỗi sập khi mở lại. Sprite và Hybrid đạt 240/240 ảnh kỹ thuật. Suite 90/91, đóng khi chạy Godot đạt khi thử riêng. Cần kiểm tra lại shutdown dưới tải, SDXS và mapping Deer. Xem [nghiệm thu Dell](DELL_ACCEPTANCE_51B1.md). Giữ phạm vi 5.1B.1.

# StoryImageStudio Phase 5.0.1 — Nghiệm thu GUI

Ngày hoàn tất: 15/12/2026
Source đầu vào: `f680f11`
Phạm vi: hardening GUI và UX; không mở rộng renderer.

## Trạng thái

Code và kiểm thử cục bộ hoàn tất. Toàn bộ 73 unit test đạt trên Windows, gồm hai kiểm thử Godot process thật. Không có màn hình RTX trên host Dell nên CUDA, SDXL-Lightning và Forward+ là `NOT_TESTED`. Không thay số cũ Phase 5.0/4.2 vào benchmark Phase 5.0.1.

Máy: Dell OptiPlex 7450 AIO, Intel Core i5-7500T, Intel HD Graphics 630, Windows 10 build 19045, Python 3.13.6, PySide6 6.11.0, Pillow 13.0.0. Không nâng/cài package, không tải model hoặc asset.

`PathManager` đọc `D:\StoryImageStudio\runtime-data\path-review` từ `config.local.json`. Đây là runtime cấu hình hiện hành; thư mục acceptance 4.2/5.0 và thư mục asset là các vị trí dữ liệu riêng. Host không có NVIDIA adapter trong registry Windows; `nvidia-smi` không có trên PATH.

## Thay đổi đã kiểm tra

- Event log GUI UTF-8, worker exception, cancellation, project conflict, shutdown và process tree; ghi ở `<runtime>/logs/gui-events.jsonl`.
- Lưu JSON tạm duy nhất, flush/fsync, atomic replace, dọn tệp tạm khi lỗi.
- Kết quả/lỗi tác vụ cũ không được nhận vào project đang mở. Test render Sprite thực trong lúc đổi project.
- Hủy render Godot thật và đóng cửa sổ khi Godot đang render. Cả hai test kiểm tra PID/tree đã thu hồi bằng log worker.
- Save/Save As, lock và revision conflict; ảnh đã khóa không bị render ghi đè.
- Import storyboard v1, `examples/production.json` legacy 50 cảnh; dữ liệu nguồn giữ nguyên, cảnh báo rõ các suy giảm cần biên tập.
- Background Library duyệt reference/variant, preview, search, time/lighting, orientation, import PNG/JPEG/WebP, kiểm tra lỗi/hash/kích thước, aspect warning và Save As portability. Copy/hash ảnh được xác minh chạy trên worker thread.
- Inspector thu gọn, project settings riêng, search/filter/status/tooltip, filmstrip toggle, nhãn tiếng Việt giữ identifier, action menu theo trạng thái và shortcut.
- Before/After không dùng ảnh hiện hành giả làm ảnh cũ; Canvas giữ transform nếu nguồn không đổi.
- Bảng fallback Lantern hiện đủ 18 dòng cho mỗi hướng với caption, actor, asset, action/pose yêu cầu, kết quả, nguyên nhân, capability và đánh giá. Đã phân loại thành `Chấp nhận được`, `Cần chỉnh pose`, `Cần đổi asset` hoặc `Có thể làm mất ý nghĩa cảnh`; nhấp đúp chuyển cảnh. Bảng chỉ cảnh báo, không tự sửa truyện.

## Kiểm thử thật

Lệnh: `python -B -X utf8 -m unittest discover -s tests -v` — `73/73 PASS`, 69,238 giây. Bản ghi: `runtime-data/phase501-temp/phase501-unittest.txt`.

Các test P0 trọng yếu:

- `test_close_window_during_real_godot_render_reaps_process_tree` — Windows Godot thật, đóng GUI khi worker chạy, xác nhận process tree kết thúc.
- `test_real_godot_render_cancellation_reaps_process_tree` — hủy ở stage `rendering_character`, xác nhận lỗi `cancelled` và cây process kết thúc.
- `test_render_finishing_after_project_switch_is_not_adopted` — Sprite thực hoàn tất sau khi chuyển project; ảnh không hiển thị vào project mới.
- `test_locked_image_is_not_regenerated_or_overwritten` — ảnh khóa giữ nguyên SHA; ảnh khác tiếp tục dựng.
- `test_background_import_runs_off_main_thread_and_updates_project` — ghi nhận thread ID, sao chép/hash ảnh thật trên worker và cập nhật project.
- `test_import_storyboard_and_legacy_shots_without_losing_source` — storyboard Garden v1 30 cảnh và legacy production 50 cảnh.
- `test_fallback_reference` — 18 fallback rows ở cả project và reference Dell Phase 4.2.

Log JSONL từ hai lần chạy Godot thật cuối cùng, có PID, danh sách PID con, mã thoát và `process_tree_reaped: true`:

- Hủy khi đang render: `runtime-data/phase501-temp/p0-final/p0-godot-cancel.jsonl`.
- Đóng cửa sổ khi Godot đang chạy: `runtime-data/phase501-temp/p0-final/p0-godot-window-close.jsonl`.

`python -B -X utf8 -m compileall -q studio_gui story_engine tests studio.py` và `git diff --check` đạt.

## DPI và ảnh chụp

Màn hình vật lý duy nhất: 1920×1080 ở 96 DPI, devicePixelRatio 1.0. Ảnh giao diện được chụp ngày 14/12/2026 khi chạy ứng dụng Windows thật trên project 30 cảnh `runtime-data/accept50-9f5ca16b/tower-hybrid`:

- Cửa sổ 1366×768 ở scale 100%: `runtime-data/phase501-temp/gui-phase501-1366x768.png`.
- Cửa sổ 1920×1000 ở scale 100%: `runtime-data/phase501-temp/gui-phase501-1920x1000.png`.
- Qt scale 125%, cửa sổ 1536×820 logical: `runtime-data/phase501-temp/gui-phase501-125pct-sim.png` (1920×1025 pixmap).
- Qt scale 150%, cửa sổ 910×512 logical: `runtime-data/phase501-temp/gui-phase501-150pct-small-sim.png` (1365×768 pixmap). Sau thu gọn toolbar/menu, cửa sổ vừa khung; phần Inspector cuộn dọc.
- Ảnh trước Phase 5.0: `runtime-data/accept50-9f5ca16b/gui-captures/gui-main-tower-hybrid.png`.

125%/150% là mô phỏng `QT_SCALE_FACTOR`; không phải nghiệm thu màn hình vật lý. Kéo giữa màn hình khác DPI: `NOT_TESTED`. Screenshot hiện hành dùng project và ảnh đã có; không render ảnh mới.

## Chưa kiểm chứng / giới hạn

- RTX 3060, CUDA SDXS, SDXL-Lightning, Hybrid + AI và Forward+: `NOT_TESTED` vì host chỉ có Intel HD 630.
- Startup cold, model load/inference, GPU VRAM và benchmark tốc độ renderer: không đo trong Phase 5.0.1.
- DPI vật lý 125%/150%, nhiều màn hình, đổi DPI khi kéo cửa sổ: `NOT_TESTED`.
- Không đánh giá hoặc thay đổi chất lượng mỹ thuật engine; fallback warning không tự sửa nội dung. Blend shape không được giả lập.
- Git checkpoint được tạo trong kho riêng `runtime-data/phase501-repo` trên nhánh `codex/phase501-gui-hardening`; `.git` chính không bị sửa và checkpoint chưa push. Xem hash bằng lệnh trong `HANDOVER.md`.

Xem số liệu có cấu trúc ở [benchmarks/phase501-dell.json](benchmarks/phase501-dell.json) và các giới hạn host ở [HANDOVER.md](HANDOVER.md).
