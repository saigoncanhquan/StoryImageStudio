# Thiết kế nhân vật Storybook

Hồ sơ quyết định loài, màu áo hoặc lông, khăn, tỷ lệ cao, bề ngang và biến thể. Không chọn lại màu theo cảnh. Tóc người lấy từ màu áo pha sẫm, tóc tiên dùng vàng. Hình dáng riêng của Linh dựa theo tên hồ sơ Linh, nên việc đổi tên hoặc áo trong hồ sơ có thể thay đổi diện mạo. Không có bộ sinh danh tính tự động cho nhân vật mới.

| Vai | Dấu hiệu chính | Kiểm tra |
|---|---|---|
| An | Tóc xanh đen vểnh, áo xanh, khăn vàng, cúc dọc | s07, s11, s20 |
| Linh | Mặt hẹp, tóc phía sau và băng hoa, áo đỏ viền thêu | s04, s07, s28 |
| Mây | Tai nhọn, mắt xanh, mũ cong, tóc vàng và cánh | s12, s23, s25 |
| Mi | Mặt thon, mắt rộng, tai dài hồng, khăn đỏ | s04, s08, s20 |
| Bấc | Đầu rộng, tai tròn, mõm kem, khăn xanh | s03, s13, s28 |
| Nâu | Má góc, đuôi chóp kem, tai nhọn, khăn vàng | s11, s18, s20 |

Mỗi bảng character có 16 ô, dựng bằng sprite_actor. Gaze và yaw tạo bốn hướng minh họa, không phải rig quay liên tục. Góc 82° còn dùng thân gần chính diện, miệng ở sát đường viền. Hướng lưng 145° giấu nét mặt và thẻ cảm xúc, chân vẫn đơn giản. Bộ bảy biểu cảm dùng mí, tròng, lông mày, má và miệng. Không huấn luyện, không tải model. Đánh giá nhận diện bằng quan sát các bảng và đối chiếu hồ sơ biên dịch. Bài kiểm tra khác byte chỉ chứng minh biến đổi có tác dụng.
