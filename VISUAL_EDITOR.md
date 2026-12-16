## 5.2A · Storybook Premium · 16/12/2026

Với Storybook, cẳng tay ôm và ngón được phát theo vai, ánh sáng theo vật và chủ. Pin tách khỏi vai. Khi kéo chỉ đổi lớp, khi thả tính lại ghép và thứ tự. Dữ liệu visual từng hướng giữ độc lập. Chỉnh vai có thể ngắt nối ôm, chỉnh vật ưu tiên trên tự bám tay.

# Cập nhật 5.1B.2 · Dell · 15/12/2026

Ctrl+E mở cả cảnh Hybrid có đủ GLB và chưa khóa. Góc máy chung tác động cả hai hướng. Orbit trong GLB · Diễn xuất và camera chỉ áp dụng hướng hiện tại. Xem [hướng dẫn Hybrid](HYBRID_STUDIO.md).

---

# Chỉnh bố cục trực quan · Phase 5.1A

Mở bản sao dự án bằng `python -B -X utf8 studio.py gui`. Chọn Sprite, chọn hướng và cảnh chưa khóa, nhấn **Ctrl+E**. Nếu Inspector có chỉnh sửa hợp lệ đang chờ, cửa sổ chính áp dụng chúng vào bản làm việc trước khi mở. **Hủy** chỉ bỏ thao tác trong hộp thoại.

## Thao tác

- Chọn vai hoặc đạo cụ trên ảnh hoặc trong danh sách. Khi hai lớp che nhau, chọn trong danh sách trước khi kéo.
- Kéo đối tượng để dịch. Kéo góc trên bên phải để đổi cỡ theo tỷ lệ. Nhân vật có tâm biến đổi ở chân, đạo cụ ở giữa. Nhấn Esc khi đang kéo để bỏ lần kéo đó.
- Dùng con lăn để phóng to, kéo vùng nền trống để di chuyển khung nhìn, Ctrl+0 để vừa khung. Phím mũi tên dịch 0,1%, giữ Shift dịch 1%. Các đường căn và vùng an toàn 5% chỉ hiện trên màn hình.
- Lật ngang và lên đầu hoặc xuống cuối áp dụng giữa các vai. Đạo cụ đi cùng vai khi kéo. Có thể dịch riêng đạo cụ, cần xem lại điểm tiếp xúc sau khi thả.
- Góc máy dùng chung cả hai hướng. Chọn Cận cảnh, Trung cảnh, Toàn cảnh hoặc góc hợp lệ khác. Đặt lại hướng chỉ xóa biến đổi riêng của hướng đang xem. Đổi camera bằng danh sách hoặc hoàn tác.
- Ctrl+Z/Y hoàn tác và làm lại trong phiên. Mỗi lần kéo có thay đổi tạo một lệnh. Dấu * và nút Áp dụng phản ánh khác biệt với lúc mở. Khi quay về trạng thái đầu, hộp thoại sạch. Thay đổi chưa lưu có từ trước trong cửa sổ chính được giữ nguyên.
- Nhấn **Áp dụng bố cục** để chuyển thay đổi qua Project, sau đó lưu và dựng lại. Chỉ ảnh hưởng cảnh và hướng đã chỉnh, ngoại trừ góc máy dùng chung. Ảnh khóa phải mở khóa trước. Không thay đổi lời dẫn, thứ tự vai hoặc hồ sơ nhân vật.

## Ba mức hiển thị

1. Trong lúc kéo, Qt dùng các lớp RGBA từ Sprite. Nền, bóng, nhân vật, đạo cụ, hiệu ứng và tiền cảnh giữ thứ tự vẽ. Không khởi chạy tiến trình, ghi dự án hay gọi mô hình trên mouse move.
2. Sau khi thả, worker ghép lại nháp Sprite 960×540 hoặc 540×960. Bóng, ánh sáng, đạo cụ trao tay, trường hợp chạm biên và điểm neo có thể khác đôi chút so với lớp tạm.
3. Ảnh chính thức do RenderService dựng. Nháp ngoại tuyến không dùng nền AI làm cam kết về màu, ánh sáng hoặc chất lượng ảnh cuối. Dịch vai không đổi khóa nền CUDA.

## Phạm vi đã kiểm tra

| Cấu hình | Chỉnh trực tiếp | Phạm vi |
|---|---|---|
| Sprite offline | Có | Hai hướng, nhân vật 2D, đạo cụ, camera, lịch sử |
| Sprite + SDXS | Có | Nháp Sprite, kiểm tra CUDA riêng trên Tower s12 |
| Sprite + Lightning | Có | Nháp Sprite, kiểm tra CUDA riêng trên Tower s12 |
| Auto LITE | Có | Chọn Sprite theo cấu hình hiện tại |
| Auto FAST/QUALITY | Ẩn | Có thể chọn Hybrid. Chọn Sprite rõ ràng để sửa |
| Hybrid GLB | Ẩn | NOT_TESTED, thiếu library41 |
| Godot thuần | Ẩn | Không áp dụng lớp 2D này |

Storyboard v1 đọc dữ liệu cũ mà không chèn trường mới. Khi lưu biến đổi, visual.version bằng 1, các nhánh wide và portrait chứa dx, dy theo tỷ lệ khung, scale, mirror và order. Dùng Lưu thành nếu cần tiếp tục dùng ứng dụng cũ chưa hiểu visual. Xem benchmarks/phase51a-rtx3060.json để biết điều kiện đo và các mục chưa thử.
