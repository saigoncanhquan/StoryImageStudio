# Bằng chứng GUI Dell — Phase 5.3A.1

- Khởi chạy `python -B -X utf8 studio.py gui` với `STORYIMAGESTUDIO_DATA_DIR=D:\StoryImageStudio\runtime-data\path-review`.
- Cửa sổ ứng dụng StoryImageStudio 5.0 xuất hiện trong Windows accessibility tree. Menu Dự án/Hiển thị/Sản xuất/Tài nguyên/Hệ thống, nút Mới/Mở/Lưu, orientation, Render all và Hủy lô được nhận dạng. Trạng thái khởi đầu hiển thị “Chưa mở dự án”.
- Yêu cầu đóng cửa sổ đã thực hiện; sau đó window inventory không còn cửa sổ ứng dụng. Không còn process GUI được khởi chạy trong bước này.
- Qt automated tests trong full suite PASS (bao gồm `tests/test_gui.py`, `tests/test_visual.py`, `tests/test_character_studio.py`, `tests/test_fastpath.py`, `tests/test_studio_services.py`, `tests/test_phase42.py`). Full suite: 132 test tổng cộng, 131 PASS, 1 skipped.
- Các thao tác live New/Open/Save/Save As, import storyboard, preview, render selected/all, cancel/resume và studio editor chưa được thực hiện thủ công trên màn hình vật lý.
- Computer-use accessibility tree đọc được, nhưng screenshot API lại hiển thị terminal thay cho vùng ứng dụng. Vì vậy ảnh màn hình ứng dụng, DPI vật lý, độ phân giải monitor và FPS Live RGBA là `NOT_TESTED`; không dùng simulated DPI hay timer tick thay FPS.
- Không có screenshot GUI đáng tin cậy để phân phối. ZIP GUI chứa báo cáo này và danh sách kiểm thử; không gắn ảnh terminal nhầm làm ảnh GUI.
