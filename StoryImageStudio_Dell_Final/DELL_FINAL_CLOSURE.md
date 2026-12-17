# Dell Final Closure & Workspace Normalization — PARTIAL

Ngày thực hiện: 17/12/2026 · Thiết bị: Dell OptiPlex 7450 AIO, Intel Core i5-7500T, Intel HD Graphics 630, Windows 10 build 19045.

## Checkpoint và đồng bộ workspace

- Dell trước đồng bộ: commit `2455df037967e6a4a206216d10d2c83b7fee0564`, tree `23396267360db0a1d76dfae0abdbe3a1f2666c97`, nhánh cũ được lưu bằng `refs/backup/dell-before-final-closure`.
- Checkpoint nghiệm thu: `f7731c8d6b1eb0c629723c2899e2c90cad41f066`, tree `55331ab4cf91af65d92bd7ab52a4ac4005543a9a`, nhánh `codex/dell-cpu-acceptance-53a1`.
- Hai thư mục là Git repository độc lập, không phải linked worktree. Đã fetch ref từ `DellAcceptance.bundle`, xác minh ancestry Dell cũ → checkpoint nghiệm thu và checkout nhánh `codex/dell-final-closure` trong workspace chính tại checkpoint f7731c8.
- `D:\StoryImageStudio` hiện giữ nguyên `config.local.json`, `runtime-data`, model/registry/GLB/cache/dự án. Chúng không nằm trong tree Git đích. Không reset, clean, stash, push, merge master hay xóa repo recovery.
- HEAD/tree hiện tại ở workspace chính: f7731c8 / 55331ab4 trước commit tài liệu cuối. Repo recovery giữ nguyên ở `runtime-data\recovery53a1-verify`. Delivery acceptance cũ cũng được giữ nguyên.

## Runtime

- Python đang dùng: `D:\StoryImageStudio\runtime-data\path-review\python\.venv\Scripts\python.exe`; không tạo venv, không nâng cấp package. `pyvenv.cfg` bật `system-site-packages`.
- Data dir: `D:\StoryImageStudio\runtime-data\path-review`; config cục bộ trỏ đúng tới đây. Godot: `D:\StoryImageStudio\tools\godot\Godot_v4.8-stable_win64.exe`, phiên bản 4.8.stable.official.6b1d9928d.
- Doctor quick trước đây PASS; nhận diện đúng i5-7500T, 4 logical CPU, RAM 34,036,035,584 byte, HD 630, không NVIDIA/CUDA. Library41 có 10/10 GLB và manifest đã được nghiệm thu ở checkpoint trước.
- PySide6 6.11.0, Pillow 13.0.0, NumPy 2.5.5, OpenVINO 2026.5.1, Torch 2.15.0+cpu, Diffusers 0.43.0; không đổi môi trường.

## GUI live

- Cửa sổ StoryImageStudio 5.0 thật đã mở. Điều khiển bằng Windows accessibility/clipboard automation, không dùng thao tác chuột vật lý.
- New → nhập `examples/stories/tower.json` → phân tích báo 30 cảnh hợp lệ → tạo project thử riêng trong `runtime-data/path-review/outputs/dell-final-closure-20261217/gui-tower-test` → sửa caption scene s01 → Apply/Save → gọi Preview Sprite. Preview hoàn tất; GUI hiển thị worker elapsed 0.1 s. Đây không phải phép đo end-to-end.
- Save và storyboard import/create: PASS. Save As, mở lại project, project switch, lock/unlock, orientation isolation, render selected/all, cancel/resume và chỉnh thao tác Visual/Character/Hybrid Studio: NOT_TESTED.
- Bằng chứng ảnh GUI dùng `QScreen.grabWindow(window.winId())` trong tiến trình Qt thật. Màn hình Windows 1920×1080, vùng khả dụng 1920×1050; cửa sổ 1280×705. Qt báo logical DPI 96×96, physical DPI khoảng 95.6×95.6, DPR 1.0; chưa hiệu chuẩn DPI vật lý. Ảnh `gui-tower-live-qt.png` mở project Tower và preview s01 được lưu trong ZIP GUI.
- Live RGBA FPS, preview end-to-end cold/warm và RAM peak GUI: NOT_TESTED. Không lấy timer tick làm FPS. Không có thao tác vật lý.

## Fast Path

- Thử trên project Tower tạo riêng: render s01 fresh `full`, 0.749 s; chọn lại cùng scene trả `exact`, rendered 0, 0.0216 s; forced regenerate trả `full`, 0.6861 s. Kích thước/hash PNG và fallback chỉ dùng dữ liệu test riêng.
- Trước đó Dell checkpoint đã đạt L0 exact PNG reuse cho Sprite/Hybrid. Không chạy lại 240 ảnh.
- Composition only, partial regeneration, cache corruption recovery, orientation isolation, undo/redo, save/reopen và các thao tác thay move/scale/pose/camera/attachment/lighting trên Hybrid: NOT_TESTED trong lượt này. Không thay đổi dependency key, revision protection hay thứ tự batch.

## Test và regression

- Baseline checkpoint: full suite 132 test tổng, 131 PASS, 1 SKIPPED, 0 FAIL; compileall và `git diff --check` PASS. Không chạy lại full suite vì source không đổi.
- Điều tra fixture GLB bị skip: chạy lại `tests/test_hybrid_studio.py` bằng venv Dell, manifest Library41 và Godot 4.8 hiện tại; 5/5 PASS, gồm `test_glb_batch_order_does_not_change_lighting`, elapsed 24.807 s. Lỗi sandbox temp ACL ban đầu được tách khỏi test result; lần chạy với quyền ghi temp hợp lệ PASS.
- Chạy thêm smoke Fast Path Sprite nêu trên. Không chạy live Original/Cartoon/Paper-cut regression; các ảnh sản xuất 240 đã nghiệm thu không render lại.
- Cancel/resume dưới tải, đóng khi worker đang chạy, stale result, locked output, cache corruption và process cleanup: NOT_TESTED live trong lượt cuối. Test suite checkpoint trước là bằng chứng trước đó.

## CPU AI OpenVINO — optional, blocker xác định

- Runtime phát hiện model SDXS trong 0.006 s và SD15 LCM INT8 trong 0.007 s. Khởi tạo engine dừng trước model load/inference, lần lượt khoảng 10.505 s và 9.882 s.
- Lỗi cụ thể khi import Transformers: `ValueError: Unable to compare versions for numpy>=1.17: need=1.17 found=None`. NumPy 2.5.5 import được nhưng package metadata discovery trả `None`; `D:\pip_packages` có hai thư mục metadata NumPy 2.2.6 và 2.5.5. Thử đổi thứ tự PYTHONPATH tạm thời dẫn tới xung đột khác: Transformers tìm tokenizers `>=0.23.1,<0.24.0`, môi trường tìm thấy 0.22.2.
- Không sửa shared Python, không cài package, không tải model. Model load, inference, cache miss/hit, peak RAM và SD15 smoke chưa tới bước chạy: NOT_TESTED. CPU AI giữ optional; blocker không ảnh hưởng nghiệm thu offline.

## Story Director Lite — khảo sát, chưa triển khai

`STORY_DIRECTOR_NEXT.md` ghi schema, director hiện hữu, continuity/validation, GUI import và đề xuất phạm vi/test nhỏ nhất. Không có LLM/API mới.

## Trạng thái bàn giao

PARTIAL vì còn thiếu phép thử GUI studio/Fast Path L1–L3 live, FPS/latency/RAM GUI, safety dưới worker và CPU AI inference. Các phần offline đã có bằng chứng độc lập được giữ nguyên. Không triển khai Story Director Lite; chờ review của người dùng.

