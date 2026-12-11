# Lộ trình

Phase 2 giữ cả A và B, bổ sung C và bộ cung cấp nền AI. Ba đường đã xuất 50 ảnh thật với tài nguyên minh họa kỹ thuật. Mốc tiếp theo là thay bằng asset có rig, chạy AI trên máy Dell và đo lại các lô trước khi bắt đầu UI.

1. **POC CPU offline** — kiểm tra CLI, sprite, mã nhân vật ổn định và xuất PNG ngang/dọc trên Dell.
2. **Đối chứng 3D** — chạy cùng manifest và độ phân giải trên Godot standard, so sánh tổng thời gian, độ nhất quán, bố cục và chi phí thay đạo cụ.
3. **Nền sinh cục bộ** — đối chiếu SDXS/OpenVINO với decoder gốc và TAESD trên CPU. Trên máy RTX 3060, đối chiếu SDXS với SDXL-Lightning bốn bước. Đo nạp lạnh, nền mới, nền tái dùng và giới hạn bộ nhớ.
4. **Lô truyện thật** — biên tập 30–50 cảnh khác nhau, kiểm tra nhân vật ở cả hai tỷ lệ; tính tổng từ khi đọc truyện đã chia cảnh đến PNG cuối kể cả sinh nền. Ngân sách tối đa 600 giây cho 50 ảnh. Nếu vượt, giảm số nền độc lập, thử backend C++ hoặc engine C theo kết quả đo.
5. **UI PySide6** — khi core đã xác minh, xây màn hình chọn truyện, xem trước, chọn backend, tiến độ và xuất lô.
