# Lộ trình

Một source dùng trên Dell và RTX. Phase 4 cung cấp dịch vụ và CLI để biên tập, kiểm tra và dựng từng cảnh. Chưa mở giao diện desktop.

1. **POC CPU offline** — kiểm tra CLI, sprite, mã nhân vật ổn định và xuất PNG ngang/dọc trên Dell.
2. **Đối chứng 3D** — chạy cùng manifest và độ phân giải trên Godot standard, so sánh tổng thời gian, độ nhất quán, bố cục và chi phí thay đạo cụ.
3. **Nền sinh cục bộ** — đối chiếu SDXS/OpenVINO với decoder gốc và TAESD trên CPU. Trên máy RTX 3060, đối chiếu SDXS với SDXL-Lightning bốn bước. Đo nạp lạnh, nền mới, nền tái dùng và giới hạn bộ nhớ.
4. **Sản xuất truyện** — nhập TXT, SRT hoặc JSON, nhập kết quả LLM, tách hồ sơ và trạng thái, điều phối ba profile, lưu project và dựng chọn lọc. Bộ nghiệm thu gồm ba truyện, mỗi truyện 30 cảnh ngang và dọc. Tách phép đo 50 prompt SDXS khỏi phép đo dựng truyện dùng lại nền. Duyệt bố cục không chữ và ghi lại cặp gần giống. *(Đã hoàn tất nghiệm thu trên RTX 3060 — xem `benchmarks/phase4-rtx3060.json`; còn kiểm chứng chéo trên Dell và duyệt mù độc lập trước khi mở Phase 5).*
5. **UI PySide6** — dự kiến dùng dịch vụ Project cho trình biên tập timeline, bảng lỗi continuity, khóa ảnh và duyệt contact sheet. Chạy các thao tác dựng ngoài luồng UI. Không tải model trong quá trình mở project.

## Phase 4.1 trên Dell

Đã chạy hai truyện 30 cảnh, cả hai hướng, Sprite và Hybrid GLB. Xem [kết quả](benchmarks/phase41-dell.json) và [hạn chế mỹ thuật](TASKS.md). Còn duyệt độc lập, tư thế ôm và quỳ, kiểm chứng morph mặt, đo lại RTX 3060 trước khi cân nhắc GUI.

## Việc cần kiểm chứng tiếp

- Chạy lại project Phase 4 trên Dell với Sprite, Hybrid Compatibility và SDXS OpenVINO. Dùng đúng các storyboard trong `examples/stories`.
- Duyệt mù khả năng hiểu truyện với người xem độc lập. Đánh giá tay chạm đạo cụ, tư thế ôm, diện tích đứng của nhân vật và vật che do AI tạo.
- Đánh giá thay đổi phối cảnh khi dịch máy sang góc nhìn khác và khả năng dùng chung nền tham chiếu giữa hai tỷ lệ. Duyệt lại Cartoon và Low-poly trên truyện dài trước khi chốt cho xuất bản.
