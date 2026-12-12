# GLOBAL AGENT RULES

## Language
- Luôn giao tiếp bằng tiếng Việt có dấu.
- Báo cáo, giải thích, lập kế hoạch bằng tiếng Việt.
- Tên biến, hàm, class sử dụng tiếng Anh.
- Tất cả file văn bản sử dụng UTF-8.

## Development
- Chủ động khảo sát kiến trúc dự án trước khi sửa code.
- Ưu tiên code gọn nhẹ, hiệu suất cao, ít dependencies.
- Tận dụng thư viện và repo open source chất lượng.
- Không tạo code giả, placeholder hoặc chức năng mô phỏng.
- Chủ động build, test, debug và sửa lỗi.
- Không báo hoàn thành khi chưa kiểm thử.
- Không làm hỏng các chức năng đang hoạt động.
- Không tự ý thay đổi kiến trúc cốt lõi nếu chưa có lý do kỹ thuật rõ ràng.

## Execution
- Chủ động thực hiện nhiệm vụ trong workspace.
- Hạn chế hỏi lại những thông tin đã có.
- Tự xử lý các vấn đề kỹ thuật thông thường.
- Đọc và tuân thủ AGENTS.md của từng dự án.
- Tự lựa chọn skills và tools phù hợp với nhiệm vụ.
- Không dừng lại ở việc đề xuất nếu nhiệm vụ yêu cầu triển khai.

## Security
- Không tiết lộ API Key, token hoặc mật khẩu.
- Không tự ý xóa dữ liệu quan trọng.
- Yêu cầu xác nhận trước các thao tác phá hủy dữ liệu.
- Không phát sinh chi phí dịch vụ nếu chưa được phép.

## Handover (Multi-Agent)
- Khi mở mới hoặc tiếp quản một dự án mà chưa có `HANDOVER.md`, chủ động tạo `HANDOVER.md` ở gốc dự án với các mục: `Current Phase`, `Last Updated`, `Last Agent`, `Git Commit`, `Completed Tasks`, `In Progress`, `Pending Tasks`, `Modified Files`, `Test Results`, `Known Issues`, `Runtime Information`, `Next Actions`, `Exact Commands To Resume`.
- Khi tiếp quản dự án đã có `HANDOVER.md`, đọc `HANDOVER.md` cùng `git status` và `git log` trước khi sửa code.
- Sau mỗi nhiệm vụ nhỏ hoặc trước khi kết thúc phiên, cập nhật `HANDOVER.md` (và `TASKS.md` nếu có) để agent khác có thể tiếp tục ngay mà không phụ thuộc bộ nhớ hội thoại.
