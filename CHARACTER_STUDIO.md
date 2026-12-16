## 5.2A · Storybook Premium · 16/12/2026

Storybook dùng cùng sprite_actor cho thẻ và lớp cảnh, 16 dáng, bảy cảm xúc. Không gửi thẻ cảm xúc khi quay lưng. Kiểm tra tay nối với bạn và ánh đèn trong khung chung. Hình riêng trên nền trung tính không có đủ lớp tương tác. Xem STORYBOOK_INTERACTION_MATRIX.md.

# Cập nhật 5.1B.2 · Dell · 15/12/2026

Với Hybrid, chọn vai trong Visual Editor rồi mở GLB · Diễn xuất và camera. Chọn clip thật, thả thanh thời gian và dùng trong bố cục. Giới hạn Sprite bên dưới thuộc phiên bản trước. Xem [hướng dẫn Hybrid](HYBRID_STUDIO.md).

---

# Nhân vật và diễn xuất · 5.1B.1

## Dùng trên dự án Sprite

1. Mở dự án bằng `python -B -X utf8 studio.py gui`. Chọn hướng, chọn cảnh chưa khóa, nhấn Ctrl+E và chọn **Nhân vật và diễn xuất…**. Nút này dùng cho vai Sprite được vẽ bằng mã. Dự án Auto LITE chọn Sprite. Với Auto FAST/QUALITY, hãy chọn Sprite rõ ràng nếu cần chỉnh.
2. Chọn vai. Khung trên nền xám hiển thị vai và vật gắn. Khung dưới hiển thị các vai cùng cảnh ở góc máy hiện hành. Nền nháp offline có thể khác nền AI chính thức.
3. Chọn tư thế, cảm xúc hoặc hướng nhìn. Danh sách nhóm lọc tư thế. Để thử tương tác, chỉnh vai thứ nhất rồi chọn vai thứ hai trong cùng hộp thoại. Xem lại khoảng cách bàn tay trong khung dưới.
4. Nếu vai cầm vật, chọn Theo tư thế, Tay, Đầu, Thắt lưng hoặc Ghim vào khung. Ghim giữ vị trí và cỡ trong khung theo hướng đang sửa. Nó không chuyển quyền sở hữu vật trong truyện. Khi trở lại neo, độ dịch riêng được đặt về 0. Chọn **Dùng trong bố cục**, chọn đạo cụ rồi kéo hoặc đổi cỡ trong Visual Editor. Đạo cụ trên đất đã có vị trí độc lập. Với cảnh trốn, giảm Độ cao cỏ để lộ chân. 0% ẩn lớp cỏ tự sinh.
5. Ctrl+Z/Y thao tác trong cửa sổ đang mở. Đặt lại diễn xuất xóa tư thế, nét mặt và hướng nhìn riêng của vai. Hủy bỏ các thay đổi trong hộp thoại. **Dùng trong bố cục** chuyển cả nhóm thay đổi thành một lệnh của Visual Editor. **Áp dụng bố cục** chuyển vào bản làm việc. Lưu dự án và dựng lại để có ảnh chính thức.

## Phạm vi dữ liệu

Chỉnh sửa ở đây chỉ tác động một cảnh và một hướng. Góc máy của Visual Editor vẫn dùng chung hai hướng. Thuộc tính diễn xuất riêng được ưu tiên sau trạng thái gốc, nên có thể che giá trị chung của Inspector. Đặt lại diễn xuất để thấy giá trị chung. Không thay action, lời dẫn, hồ sơ, thứ tự vai hoặc diễn biến cầm, trao, đặt vật. Không ghi lên cảnh khóa.

Schema storyboard v1 mở rộng các trường tùy chọn trong visual.version 1. Nhánh wide/portrait lưu actors theo ID với pose, expression và gaze, props theo ID với slot hoặc pin gồm x, y, size, cùng grass. Tọa độ pin là tỷ lệ chiều rộng và cao, cỡ theo cạnh ngắn. Các phép dịch và tỷ lệ 5.1A tiếp tục áp dụng. Không cần chuyển đổi dự án cũ. Nên Lưu thành khi cần mở lại bằng bản cũ vì bộ kiểm tra cũ không nhận trường mới.

## Kiểm kê Sprite và giới hạn

| Nhóm | Khả năng đã xác minh qua mã | Giới hạn và quyết định |
|---|---|---|
| Tư thế | 16 mã của lite.sprite_actor. Đứng, bước, chạy, ngồi, quỳ, nói, nghe, reo, ôm đồ, đưa tay, nhặt, chỉ, dang tay ôm, che mắt, sợ và giật mình | Có hình thu nhỏ thật. Tư thế nhặt không tự nhặt đồ trong truyện |
| Biểu cảm | neutral, happy, afraid, surprised, worried, sad, determined | worried và sad có thể trùng pixel. Chỉ hiện một mẫu cho mỗi ảnh khác nhau. Ẩn lựa chọn nét mặt khi quay lưng |
| Hướng | Trái/phải bằng yaw và lật, chính diện bằng gaze. Phản ánh cả lật ngang của Visual Editor | Không có xoay đầu 3D độc lập. Lưng là hiệu ứng của góc xoay lớn |
| Cử chỉ | Tay, chân, đầu theo từng tư thế | Không có điều khiển từng khớp hoặc ngón tay |
| Tương tác | Bố cục nhiều vai. give dùng điểm tay khi có, hug có quy tắc khoảng cách | Không tự ghép khớp hai vai. Không đổi action để ép chạm tay |
| Đạo cụ | Diều, đèn, giỏ, hạt, hoa, chìa khóa, bản đồ, táo, thư, bình tưới, chuông, sao và ảnh tùy chọn | Chỉnh vật đã có, không thêm nội dung vào truyện |
| Điểm neo | Sprite vẽ bằng mã xuất eyes, head, hand, belt. hand là điểm 2D theo tư thế, carry lấy giữa hai tay. eyes phục vụ căn mặt và cảnh báo | Mở rộng nhỏ cho vật đang cầm bằng hand/head/belt hoặc pin. Phụ kiện cố định theo hồ sơ vẫn dùng cơ chế cũ. Chưa đổi neo bình đang tưới. Không có rig xương |
| Camera | 10 góc có sẵn, gồm toàn, trung, cận, qua vai, thấp, cao, hai người, nhóm và hành động | Điều chỉnh tại Visual Editor. Điểm tập trung tùy ý chưa hỗ trợ |
| Ánh sáng | Hướng sáng theo nền, warm, soft, cool, night và cân sáng với nền | Ảnh mẫu trên nút dùng màu phong cách, ảnh trong cảnh có ánh sáng thực của nháp |
| Tiền cảnh | Cỏ sinh theo hide và ảnh foreground phủ sau cùng | Mở rộng nhỏ cho độ cao cỏ. Cảnh báo vùng an toàn 5%, gần mắt và chồng lấn là ước lượng. Tách vùng che của ảnh tiền cảnh tùy ý để backlog |
| Phong cách | storybook, cartoon, paper-cut, low-poly có xử lý lớp. 3d-cartoon dùng lớp Sprite cơ sở. Dáng, loài, màu áo, khăn và biến thể theo hồ sơ | Không suy ra hình ảnh từ mô tả trang phục. Sprite nhập sẵn phụ thuộc tổ hợp ảnh thực có, chưa hỗ trợ bộ chọn diễn xuất này |
| Backend khác | Giữ thiết lập Sprite và cache nền 5.1A | Không dùng lớp Sprite thay GLB. Diễn xuất mới cần Sprite. Godot thuần cần triển khai riêng, Hybrid GLB NOT_TESTED |

## Hiệu năng và bằng chứng

Thumbnail dùng sprite_actor và art_finish. Cache LRU tối đa 512 PNG trong RAM của tiến trình. Khóa gồm hồ sơ chuẩn hóa, biến thể đã áp dụng, tư thế, biểu cảm, hướng nhìn, yaw, mirror và style. Đóng cửa sổ vẫn giữ cache, thoát ứng dụng sẽ mất cache. Worker dùng lại PreviewController. Không gọi inference hay tải model. Tốc độ đo từ yêu cầu đến lúc cửa sổ có đủ ảnh, không chỉ đến khi khung hiện ra.

Xem benchmarks/phase51b1-rtx3060.json. Ảnh kiểm thử thuộc bản sao. Kiểm tra kỹ thuật không thay thế người duyệt mỹ thuật.
