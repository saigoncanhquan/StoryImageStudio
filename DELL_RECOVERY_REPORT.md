# Báo cáo khôi phục Dell — Phase 5.3A.1

Ngày kiểm tra: 17-12-2026. Phạm vi này khôi phục checkpoint 5.3A.1 để nghiệm thu CPU; không tái tạo 5.3B và không triển khai Persistent AI Worker.

## Kiểm tra nguồn và đồng bộ

- Bundle nhận tại `D:\StoryImageStudio_Dell_Transfer\Phase53A1.bundle`, SHA-256 `3611dfff8ec3ad87950d4e821791490e1488077cab356a6a7ee7a6ba60cb7841`; `git bundle verify`, refs và `git fsck` hợp lệ.
- ZIP dự phòng `01_Source53A1.zip`, SHA-256 `9ceae2ff1f380552dd8f5c4dbff38cc5183f8acf0f0ebaadab0f61090858b4ce`; kiểm tra CRC 169 mục, không có mục lỗi. Không giải nén ZIP lên project.
- Checkpoint RTX: nhánh `codex/phase53a1-fastpath-closure`, commit `ea85dfa57c6022b3de7fd63a90a347cb77c99ce2`, tree `84279cbc8ce51070943e2676be7459da546afb64`.
- Dell trước đồng bộ: nhánh `codex/phase51b2-hybrid-studio`, commit `2455df037967e6a4a206216d10d2c83b7fee0564`, tree `23396267360db0a1d76dfae0abdbe3a1f2666c97`; working tree sạch. Đây là ancestor của checkpoint 5.3A.1.
- Tạo backup ref `refs/backup/dell-before-53a1` trỏ tới commit Dell cũ. Checkout nghiệm thu cô lập tại `D:\StoryImageStudio\runtime-data\recovery53a1-verify`, nhánh `codex/dell-cpu-acceptance-53a1`, khởi đầu đúng commit/tree checkpoint RTX. Repo/worktree ban đầu không bị reset, clean hoặc stash.
- Không push, không sửa master, không thêm CUDA hay tải model/GLB. Chưa có thay đổi mã nguồn; thay đổi nghiệm thu chỉ là tài liệu/bằng chứng.

## Dell runtime đã phát hiện

- Dell OptiPlex 7450 AIO; Intel Core i5-7500T 2.70 GHz; 4 logical CPU; RAM 34,036,035,584 byte (~31.7 GiB); Intel HD Graphics 630; Windows 10 build 19045. Không có NVIDIA/CUDA.
- Python 3.13.6. Import thành công: PySide6 6.11.0, Pillow 13.0.0, NumPy 2.5.5, OpenVINO 2026.5.1, Torch 2.15.0+cpu, psutil 7.2.2, diffusers 0.43.0, transformers 5.15.1, optimum-intel 2.4.0.
- Môi trường riêng sẵn có: `D:\StoryImageStudio\runtime-data\path-review\python\.venv`; không đổi Python dùng chung và không nâng package.
- Godot 4.8 stable, executable `D:\StoryImageStudio\tools\godot\Godot_v4.8-stable_win64.exe`. Kiểm thử Hybrid dùng Compatibility. Không chọn Forward+ làm mặc định.
- Data dir kiểm tra: `D:\StoryImageStudio\runtime-data\path-review`; đường dẫn được truyền qua `STORYIMAGESTUDIO_DATA_DIR` và `GODOT_BIN` ở tiến trình kiểm thử, không ghi cứng đường dẫn RTX vào source.
- Doctor quick phát hiện phần cứng và registry. Doctor full thấy registry 10 asset và Godot; probe OpenVINO/LCM hết thời hạn 30 giây nên trạng thái probe doctor là `PARTIAL`, không phải lỗi renderer offline.
- Registry Library41: manifest có 10 GLB (Knight, Mage, Rogue, Fox, Deer, Husky, Key1, Book1_Closed, Crown, Chest_Closed). GLB v2, độ dài header hợp lệ, 10/10 SHA khớp manifest. Deer action mapping dùng `AnimalArmature|Idle_2_HeadLow` theo manifest. Không import trùng hoặc thay asset.

## Kiểm thử và GUI

- Full unittest: 132 test tổng cộng, `OK`, gồm 131 PASS và 1 skipped do fixture manifest không có trong kiểm thử batch GLB. Các kiểm tra Windows cancel/resume/process cleanup và Qt được chạy trong suite.
- `compileall` qua `story_engine`, `tests`, `story.py`, `studio.py`, benchmark scripts: PASS. `git diff --check`: PASS.
- GUI tiến trình mở được và accessibility tree nhận diện cửa sổ StoryImageStudio 5.0 cùng menu, toolbar, trạng thái “Chưa mở dự án”; đã yêu cầu đóng và cửa sổ biến mất khỏi inventory. Các GUI QTest trong suite PASS.
- Ảnh chụp màn hình live bị CUA chụp nhầm cửa sổ terminal, vì vậy duyệt trực quan màn hình vật lý, DPI vật lý và các thao tác trong live canvas được đánh `NOT_TESTED`. Không suy diễn từ DPI mô phỏng.

## Trạng thái giới hạn

- Worktree source cuối bắt đầu ở checkpoint target. Hash/commit/tree cuối sau khi commit hồ sơ sẽ được ghi trong báo cáo nghiệm thu.
- CPU AI artifacts cũ trong data dir Dell có kết quả SDXS OpenVINO và SD15 LCM INT8, nhưng được đo ở các lượt trước. Chúng là bằng chứng runtime tồn tại, không được tính như phép đo chạy lại theo checkpoint 5.3A.1 trong lượt này.
- WMI trực tiếp từ doctor bị từ chối quyền; phần cứng được doctor nhận diện qua API hệ thống khác. Điều kiện DPI vật lý chưa xác minh.
