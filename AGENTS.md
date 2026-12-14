# StoryImageStudio

- Trao đổi, báo cáo và cập nhật tài liệu bằng tiếng Việt có dấu. Dùng UTF-8 và đặt tên biến, hàm, lớp bằng tiếng Anh.
- Đọc ARCHITECTURE.md và TASKS.md trước khi sửa. Khảo sát code hiện hành và bảo toàn hành vi đã kiểm thử.
- Ưu tiên chạy offline trên Dell 7450 AIO. Giữ phụ thuộc CPU tối thiểu. Tách môi trường AI theo backend.
- Chỉ tải model lớn sau khi xác định phiên bản, dung lượng và phép đo cần thực hiện. Chỉ dùng dịch vụ phát sinh phí khi người dùng đã cho phép.
- Giữ danh tính nhân vật trong hồ sơ chung. Cả hai renderer phải nhận cùng danh sách cảnh theo thứ tự.
- Kiểm tra nguồn và giấy phép từng gói tài nguyên. Giữ khóa, token, trọng số và ảnh render ngoài Git.
- Xin xác nhận trước thao tác phá hủy dữ liệu. Xuất mỗi lần chạy vào thư mục mới.
- Build, chạy lô thật, kiểm tra ảnh và ghi điều kiện đo vào TASKS.md. Ghi rõ phần nào còn thiếu runtime hoặc chưa được thử trên máy đích.
- Phase 5.0 PySide6 đã được mở sau đánh giá core 4.2. Đọc GUI_ARCHITECTURE.md khi sửa GUI. MVP không dùng ComfyUI.
- Giữ Registry, Doctor, model, dựng, xác minh ảnh và xuất lô ngoài luồng Qt. Dùng Project API, RenderService và tín hiệu hoặc queue. Thử hủy, tiếp tục, ảnh cũ, khóa và đóng trong lúc dựng.
- Ghi rõ thiết bị, hướng, profile và loại nhân vật khi đo. Phân biệt GLB với hình học thủ tục, PNG hợp lệ với duyệt mỹ thuật. Chỗ chưa đo dùng NOT_TESTED.
- Đọc và cập nhật HANDOVER.md (và TASKS.md) sau mỗi nhiệm vụ nhỏ hoặc trước khi dừng phiên; nếu chưa có HANDOVER.md thì tự khởi tạo để không phụ thuộc bộ nhớ hội thoại giữa các máy và các agent.
