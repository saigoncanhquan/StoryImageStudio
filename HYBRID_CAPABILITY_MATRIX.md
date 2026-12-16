# Khả năng Hybrid 5.1B.2

| GLB | Clip Godot trùng GLB | Neo dựa trên rig | Morph |
|---|---:|---|---:|
| Knight | 76 | Tay phải, trái, đầu | 0 |
| Mage | 76 | Tay phải, trái, đầu | 0 |
| Rogue | 76 | Tay phải, trái, đầu | 0 |
| Fox | 12 | Đầu, không có tay người | 0 |
| Deer | 13 | Đầu, không có tay người | 0 |
| Husky | 12 | Đầu, không có tay người | 0 |

Giữ AnimalArmature|Idle_Headlow của Deer. File capability.json trong gói kỹ thuật chứa SHA-256, root, bone, thời lượng, clip và record từng asset. Khả năng theo rig không đồng nghĩa đã thử mọi tổ hợp.

- SUPPORTED cho cả sáu model gồm RGBA, khung bao pixel, ánh sáng cảnh, xoay hướng, chọn clip và seek theo thời lượng, camera trực giao yaw/pitch, ghép trên neo được khai báo. Kiểm tra seek theo mẫu.
- SMALL_EXTENSION gồm phát liên tục theo timeline, chỉnh target và kích thước chiếu trực giao, thêm mapping lưng khi xác minh được xương. Chưa có điều khiển này.
- NEW_BACKEND_REQUIRED với kiến trúc lớp hiện tại cho depth chung, che khuất 3D giữa vai, kéo XYZ có va chạm và giữ chân tự động. Neo chân bố cục không đảm bảo tiếp đất vật lý.
- UNSUPPORTED với tài nguyên hiện tại gồm blend shape khuôn mặt, tay người trên thú bốn chân, FOV phối cảnh trong camera trực giao, vật cầm 3D thật trong lớp PNG.
