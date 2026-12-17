# Kiểm chứng an toàn cache · 5.3A.1

Kiểm tra trên Windows, bản sao dưới runtime-data/closure531. Đường dẫn bằng chứng tương đối với evidence/ trong gói kỹ thuật. Lỗi được tạo có kiểm soát trên bản sao. Không xóa cache đang dùng, không làm đầy đĩa. Các thử nghiệm có chủ đích dùng os._exit trong worker do chính harness tạo, không can thiệp tiến trình khác.

| # | Trường hợp | Loại | Quan sát và bằng chứng |
|---|---|---|---|
| 1–2 | Đọc và ghi đồng thời, hai writer cùng khóa | REAL_WINDOWS_TEST | 24 lượt, 4 luồng, hai nguồn PNG. Chỉ nhận một trong hai thế hệ hoàn chỉnh. Windows có thể từ chối open/replace thoáng qua. Cho mở lại tối đa 3 lần, writer thất bại giữ tệp cũ. final-test_fastpathall.py.log |
| 3–4 | Crash sau ghi entry và ngay trước replace | FAULT_INJECTION + REAL_WINDOWS_TEST | ZIP thực, tiến trình thoát 73 ở hai điểm. PID 30264/32460 và 24296/32148 đều biến mất. SHA cũ nguyên và giải mã lại được. Tệp tạm vô chủ không tham gia lookup. safety/faults.json |
| 5–6 | Cắt PNG, hỏng manifest | INTEGRATION_TEST | broken/corruption.json. JSON hỏng và lớp cắt cụt có CRC ZIP mới đều bị loại, Godot dựng lại. Output cuối cắt cụt ghép lại từ lớp tốt. RGB cả ba khớp forced. gpu/cuda.json kiểm thêm nền SDXS bị hỏng |
| 7–8 | Khóa cache, khóa output | REAL_WINDOWS_TEST | CreateFileW share=0, đọc và replace cache bị từ chối, SHA cũ giữ nguyên. Khóa output báo lỗi rõ, nhả khóa resume exact. Không báo thành công giả. safety/faults.json |
| 9–10 | Hết dung lượng, từ chối ghi | FAULT_INJECTION | OSError 28 và 13 khi fsync, test riêng ở replace. Giữ nguyên ZIP. Không kiểm ổ đĩa thật hết dung lượng hay thay ACL hệ thống |
| 11–12 | Cancel composition và dựng GLB | REAL_WINDOWS_TEST | GUI dừng 0,2146 và 0,2010 giây. gui1/safety.json. Thêm lô hai cảnh cancel/cancel.json, resume đúng hai ID ở mỗi điểm, so forced |
| 13 | Đóng đang dựng | REAL_WINDOWS_TEST | Đóng sau tín hiệu rendering_character, 0,2764 giây, danh sách PID còn lại rỗng. gui1/gui_storybook_safety.json |
| 14–15 | Chuyển project, callback stale và xung đột revision | INTEGRATION_TEST | GUI bỏ 1 kết quả cũ. repro0/result.json mất trường external trước sửa. repro2/result.json giữ external sau khi thay revision từ ngoài writer_lock. Kiểm cả nhánh lỗi |
| 16 | Resume sau lỗi | INTEGRATION_TEST | Đọc lại output sau mở khóa, dựng lại layer hỏng, hai lượt resume GUI và xác minh SHA. Không dùng kết quả job failed thay cho job pending |
| 17–18 | Hướng và khóa | INTEGRATION_TEST | Tower s07 đã khóa, s11 dọc giữ nguyên hash và mtime qua chỉnh ngang ở bài GUI. Ma trận hai truyện hai hướng và test Save As, lock, undo/redo |

## Giới hạn

Cơ chế bảo vệ giả định đúng giao thức writer_lock và revision. Không cung cấp giao dịch đa tệp trước tác nhân ngoài cố ý đổi rồi trả lại. Không tự dọn tệp tạm sau crash. Không thử mất điện thật, khóa phần cứng hay nhiều máy cùng ghi SMB. Thử concurrency cùng ZIP bằng luồng Windows, không tuyên bố hai GPU worker cùng dựng một project. Runtime cache chỉ là gợi ý, nhận định GPU thật khi dùng Doctor hoặc inference. Xem mục R04, R06, R10, R11 trong REVIEW53A.md.
