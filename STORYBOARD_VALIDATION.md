# Kiểm tra tính nhất quán storyboard · 5.2A.1

Tại thư mục dự án chạy `python -B -m story_engine.story_validation examples/stories/tower.json examples/stories/lantern.json`. Kết quả JSON ghi ra stdout. Mã thoát 1 khi có lỗi, 0 khi chỉ có cảnh báo hoặc không có vấn đề. Không ghi vào dự án, không đọc ảnh, không gửi dữ liệu ra ngoài. Báo cáo lần chạy này ở validated.json trong gói 03.

## Cách đọc

- Schema v1 kiểm kiểu, trường lạ, pose, gaze (left, right, front), yaw và turn. Facing dùng góc quay, không có ID đích nhìn. Lỗi cấu trúc đầu tiên dừng phân tích tệp đó.
- Kiểm tra trực tiếp tên vai, tham chiếu đạo cụ, hành động cần hai vai, góc máy đôi. Dùng compile_board riêng cho từng khổ để kiểm trạng thái tay, chuyển chủ, điểm neo, khóa và giới hạn khác. Nếu không biên dịch được, báo lỗi đầu tiên của khổ đó, không dự đoán các trạng thái phía sau.
- Cảnh báo anchor cho put chưa có neo địa điểm. Cảnh báo framing xét tâm và chân dự kiến sau độ dịch, tỷ lệ phóng lớn hoặc cận cảnh. Có thể cảnh báo đúng dụng ý máy quay hoặc bỏ sót giao nhau sau khi ghép. Đối chiếu boxes và items thực tế trong batch.json.
- Held là chủ trong khung, Transferred là sự kiện trao cho chủ mới. Pinned cố định hiển thị theo khổ, giữ owner và event. Placed là vật trên sàn của địa điểm hiện tại. Hidden ghi lý do chủ ngoài khung, khác địa điểm hoặc vật đã được thay thế. Đây là trạng thái báo cáo, schema chưa có lệnh ẩn. Not specified là chưa có sự kiện, không suy đoán từ lời dẫn.

## Kết quả hai truyện gốc

120 hàng theo khổ, 0 lỗi cấu trúc, 4 cảnh báo thiếu neo ở Tower s22, s25 và Lantern s25, s26. Có 16 cảnh báo khung theo hướng, trong đó có cận cảnh có chủ ý. Không cộng số cảnh báo với số lỗi mỹ thuật. Không có cảnh báo biên hoặc giao nhau của phép ghép 120 PNG.

## Đề nghị biên tập thủ công

| Cảnh | Thiếu dữ liệu | Đề nghị cho bản sao nếu tác giả đồng ý |
|---|---|---|
| Tower s21 | An quỳ nhưng không có ổ khóa thấp | Cần hình ổ khóa thuộc cổng, tâm ổ và quan hệ giữa tay với ổ. Giữ chìa của An. |
| Tower s22 | put chỉ mô tả đặt chìa xuống | Cần lớp hốc đá có mép trước và mốc đặt chìa. Neo x của địa điểm chỉ giải quyết vị trí ngang. |
| Tower s30 | Chỉ An có sit | Xác nhận cả Linh và Mây cùng ngồi rồi chỉ định pose cho từng vai nếu đúng ý. |
| Lantern s17 | Nâu chỉ về xa, thiếu đích phát sáng | Xác định vật, phía bờ và độ xa trước khi chọn nền hoặc lớp sáng. Tránh nhân đôi đèn Mi cầm. |

Các đề nghị này do đọc lời dẫn và xem ảnh thủ công. Không có phân tích ngôn ngữ tự nhiên hay chỉnh storyboard tự động.
