# RTX 3060 / 16-12-2026

Tower s12 có thể lệch màu tại một số pixel giữa lượt riêng và production trên cả hai renderer. Dữ liệu khung và neo không đổi. Xem RTX_ACCEPTANCE_51B2.md.

Nạp registry theo phiên bằng manifest.json trong runtime-data/library41. Phép thử Tower s11 dùng An, Walking_A ở 0,23 giây, vai 32°, độ sâu 0,11, tỷ lệ 0,83, camera 18°/7°, key gắn left. Đạo cụ key dùng ảnh key1.png của gói asset neo vào xương GLB. Không dựng mesh chìa khóa 3D trong lượt ghép này. Ở cả nháp và bản cuối, tâm key trùng socket left. Chênh lệch biên sau nhân đôi tọa độ nháp tối đa 2 px cho An và 3 px cho Linh. Lớp nháp vẫn kéo trong mặt phẳng ảnh. Phiên Godot kết thúc không còn PID con. Xem RTX_ACCEPTANCE_51B2.md.

# Hybrid Character & Camera Studio trên Dell

## Cách dùng

Chọn project Hybrid có model GLB cho mọi vai trong cảnh, chọn hướng và cảnh chưa khóa. Nhấn Ctrl+E, chờ nháp 960×540 hoặc 540×960. Kéo lớp để căn bố cục. Khi thả, editor cập nhật nháp qua adapter và có thể dùng lại lớp Godot còn hợp lệ. Một lần kéo tạo một bước hoàn tác.

Chọn vai, mở **GLB · Diễn xuất và camera…**. Xem tên model, chọn Clip thật và thả thanh Thời điểm. So sánh vai riêng với toàn cảnh. Chỉnh Xoay, Sâu, Cỡ, Orbit và Cao. Với vật đang cầm, chọn neo khả dụng và góc xoay ảnh. Dùng **Theo góc máy** để bỏ orbit riêng. **Góc máy · cả hai hướng** là preset chung. Ctrl+Z và Ctrl+Y thao tác trong hộp thoại. Chọn **Dùng trong bố cục**, áp dụng tại editor rồi lưu và dựng lại cảnh. Hủy để bỏ nháp. Việc mở editor có thể áp dụng thay đổi inspector đang chờ. Preview không xuất ảnh chính thức.

## Quy ước và vòng đời

Lớp RGBA có sẵn đủ cho kéo nhưng thiếu dữ liệu pose mới. Khởi động Godot từng lần seek tốn phần lớn thời gian chờ. Vì vậy dùng lại batch.gd theo phiên với file yêu cầu và kết quả tạm, không nhúng cửa sổ. Windows gắn Job Object trước khi chạy. Một phiên giữ model đã nhập, tối đa 6 kết quả lớp và 48 biểu tượng theo yêu cầu. Khóa dựa trên dữ liệu hình ảnh gồm fingerprint asset, clip, thời điểm, ánh sáng và camera. Tách transform ghép 2D. Đóng editor dừng worker nền.

Trong visual.wide hoặc visual.portrait, actors nhận clip, seconds, turn và distance tùy chọn. Orbit dùng orbit.yaw và orbit.pitch theo độ trên camera trực giao của lớp. Trục Y thế giới hướng lên, mặt đất y=0. Ảnh ghép dùng gốc trên trái, dx/dy theo tỷ lệ khung, neo chân trên bố cục. Sâu điều chỉnh bố cục, không đặt Z thế giới. props.bone chiếu neo xương ra ảnh, rotation xoay PNG. Vật trên đất vẫn thuộc logic cảnh. Không ghi lại lời dẫn, vai, hành động hoặc quyền sở hữu. Project cũ không cần chuyển đổi.

## Nghiệm thu kỹ thuật một phần

Dell i5-7500T, HD 630 ANGLE, Windows 10. Xem benchmarks/phase51b2-dell.json. 95/95 test, compileall đạt. Đóng 5/5 phiên không còn PID trong cây, gồm lúc khởi động và cập nhật. Bốn phiên có ảnh đầu trong 10,18–14,75 giây. Lượt bổ sung thấy process sau 718 ms, tạo icon từ lớp có sẵn mất 0,05–0,31 ms, undo/redo không tạo thêm icon. Không tính thời gian dựng GLB vào thời gian thu nhỏ. Nhập model 27–343 ms. Cold start gồm khởi tạo Godot và vẽ lần đầu. Seek 271–579 ms, orbit 277–540 ms, đổi clip 285–600 ms gồm dựng lớp, PNG và ghép. Có lượt vượt 500 ms. Undo có cache 157–344 ms. Kéo thử 30 bước ở 60 Hz đạt 59,95–59,99 sự kiện Paint/s, không gửi thêm yêu cầu Godot khi kéo. Đỉnh GUI 136,6 MiB, tổng RSS cây lấy mẫu 360,8 MiB. Đóng 29–274 ms. Chưa đủ mẫu kết luận rò bộ nhớ dài hạn.

Tower s07/s11/s12 và Lantern s02/s03/s08 ngang và dọc có 12 cặp Full HD khác RGB, giữ nguyên caption, action, prop và vai. Kiểm tra riêng dx, orbit và Walking_A ở 0/0,23 giây. Bốn PNG đạo cụ thử trên bản sao s11 dùng cùng slot logic key. Key tay phải khớp ảnh gốc như dự kiến, nên điều kiện ban đầu đòi 9 hash khác nhau sai. Kiểm lại 8 hash và 4 neo đạt.

So với 02b9cf9 dựng mới cùng nhóm ba cảnh và thứ tự trên Dell, Sprite 12/12 và Hybrid 12/12 khớp RGB. So với ảnh Hybrid lô 30 cảnh lưu trước chỉ 1/12 khớp. Chưa xác định nguyên nhân, chưa thể kết luận toàn bộ 240 ảnh. Không coi đây là duyệt mỹ thuật. 36 cảnh báo Lantern cũ gồm 8 lượt áp đầu thay ôm và 28 lượt nhìn thay động tác. Kiểm tra ý nghĩa và vật cầm trước khi chọn clip thay thế. Không có bằng chứng mới về sai mapping.

Chưa đo riêng chuyển project giữa phiên, đóng đúng thời điểm nhập từng GLB, độ trễ tra cứu icon và chạy dài hạn. RTX NOT_TESTED. Xem [ma trận](HYBRID_CAPABILITY_MATRIX.md).
