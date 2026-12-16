## 5.2A · Storybook Premium · 16/12/2026

Chọn Storybook Premium. Nét cong nhẹ, màu giấy, lớp xa lạnh, ánh ấm theo nguồn. Xem STORYBOOK_ART_REVIEW.md và STORYBOOK_CHARACTER_GUIDE.md. Điểm chủ quan 85/100. Dữ liệu prototype bên dưới giữ làm đối chiếu.

# Hướng mỹ thuật 5.2A.0 · prototype Sprite CPU

## Khảo sát trước khi sửa

Đối chiếu runtime-data/acting511/measure/compare.jpg với timeline hai truyện và mã nguồn ở 6558c2c.

- Hồ sơ nhân vật giữ màu áo, khăn, loài và tỷ lệ, thiếu cấu trúc tóc, bàn tay và chi tiết vải. An và Linh có đầu gần giống nhau, Mi và Bấc chủ yếu phân biệt nhờ tai.
- sprite.py là nhánh cũ. Với storyboard, studio.py gọi story_engine/art.py, dùng lite.sprite_actor. Mắt ít chuyển hướng, miệng nhỏ, đỉnh đầu và gấu áo đều tròn, tay ống gấp khúc và bàn tay bóng tròn. Chuyển động nói, nghe và ôm chưa rõ. Viền hậu kỳ và đổi màu không thay đổi cấu trúc hình.
- Tower s11 có hai tay sát mắt và chìa khóa gần mặt. Cỏ tam giác cắt ngang chân. Tower s12 dùng establishing, hệ số ngồi và tỷ lệ hồ sơ 0,86 nên Mây bị lọt giữa rừng. Đạo cụ tự do nằm quá xa. Ở bến cảng, cọc và mép ván có độ tương phản gần bằng mắt nhân vật. Bóng dưới chân ít nối với hướng sáng. Núi, cây lặp, trời đêm cần tách lớp sáng lạnh với đèn ấm.
- Storyboard xác định nhân vật, đạo cụ, diễn xuất và góc máy. s20 ôm nhưng vẫn cầm đèn là ca khó được chọn trước khi dựng. Không sửa câu chuyện hoặc điểm đặt thủ công. Giữ transform theo hướng, dữ liệu neo, thứ tự lớp, zoom camera, LiveLayers, thumbnail và lệnh hoàn tác. Chỉ thay nhánh minh họa khi người dùng chọn rõ style mới.

## Cách xem thử

Trong hộp thoại tạo hoặc sửa truyện, chọn một trong ba mục Premium có đuôi Sprite. Chọn engine Sprite, LITE, offline. Không tự chuyển dự án cũ. Phong cách là thiết lập chung của truyện, có ảnh hưởng cả hai hướng. Nên dùng bản sao riêng để giữ bản đã khóa. Tùy chọn mới đi qua trường style phiên bản 1, dùng lại khóa cảnh, không bổ sung thuộc tính bắt buộc. Character Studio và ảnh nháp dùng cùng hàm dựng với worker. Trường hợp ảnh sprite nhập ngoài tiếp tục dùng ảnh có sẵn.

Mở sáu tệp compare theo thứ tự 01–06. Mỗi cột có ảnh ngang rồi ảnh dọc. Gốc của Tower là storybook, gốc của Lantern là 3d-cartoon. Thư mục frames chứa nguyên PNG do Project.render sinh, cùng scene và hồ sơ cho từng bộ. Không can thiệp câu chuyện. Khung tổng hợp chỉ thay đổi kích thước khi dàn trang. Bảng characters dùng cùng hàm sprite_actor, thể hiện sáu nhân vật ở 12 ô, không qua ánh sáng môi trường. Cột nghiêng bản gốc được đánh dấu chưa hỗ trợ. Góc nghiêng mới là minh họa phẳng với yaw 82°, không có điều khiển xoay 3D trong Sprite. Hướng lưng còn dùng thân và chân nhìn chính diện.

## Chấm điểm chủ quan

Thang điểm lần lượt là thiết kế nhân vật, diễn xuất, màu và sáng, bố cục, nhất quán, đọc trên điện thoại. Đây là nhận xét sau khi xem bảng so sánh, chưa có đánh giá người dùng hay nghiệm thu sản xuất.

| Phong cách | /25 | /20 | /15 | /15 | /15 | /10 | Tổng |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gốc | 12 | 9 | 8 | 8 | 12 | 6 | 55 |
| Storybook Premium | 20 | 14 | 13 | 12 | 13 | 8 | 80 |
| Cartoon Premium | 20 | 15 | 12 | 12 | 14 | 9 | 82 |
| Paper-cut Premium | 18 | 13 | 12 | 11 | 13 | 8 | 75 |

- **Cartoon Premium** nên xem trước cho video dọc. Mắt lớn, viền đậm và mảng sáng tách tay khỏi áo ở s07. Khuôn miệng khi nói vẫn ít biến thiên, đường viền làm một số khuỷu tay trông cứng. Chi phí hoàn thiện tương đối thấp nhất, tập trung vào ôm, cầm và các góc đầu.
- **Storybook Premium** cho bến cảng lúc hoàng hôn và tán rừng dịu hơn, nét hòa vào màu áo, điểm sáng nhỏ trên nền giấy. Đêm s13 hơi bạc, nên chỉnh tương phản cục bộ và bổ sung nét cọ theo chất liệu nếu được chọn. Chi phí trung bình vì cần thử lại bảng màu theo địa điểm.
- **Paper-cut Premium** có viền sáng, bóng các mảnh, đầu và núi góc cạnh. Một số nếp cắt ở má gãy, đường núi cạnh tranh với mặt. Chi phí cao nhất vì cần thiết kế riêng các lớp giấy ở tai, tóc, ngón tay và vật cầm, đồng thời giảm chi phí lớp đổ bóng.

## Ảnh cần xem kỹ

- Tower s07 đã đưa chìa khóa vào khoảng giữa hai bàn tay, nhưng góc cổ tay khi nhận còn thẳng.
- Tower s11 đã hạ vật cầm khỏi mắt. Nét mặt neutral của An chưa thể hiện rõ sự dè chừng, bụi cây còn quá thấp để kể trọn động tác nép. Không tự thay biểu cảm trong truyện.
- Tower s12 vẫn là cảnh toàn. Tỷ lệ đã tăng và sao gần Mây hơn, nhưng cảm giác ngồi còn giống ngồi xổm, chân chưa thả tự nhiên.
- Lantern s03 có chênh lệch về tỷ lệ gấu và thỏ giữa hai hướng vì giới hạn bề ngang thay đổi theo cử chỉ. s13 chuông còn nhỏ khi xem dọc. s20 là ca yếu nhất về diễn xuất. Tay vòng sang người kia nhưng không có tách lớp cẳng tay trước/sau đối phương, đèn còn lơ lửng ở vài góc.
- Thiết kế vẫn dùng chung cấu trúc cơ thể và bảng dáng. Nền mới chuyên cho pier, wharf, wood và marsh. Các địa điểm khác và nền người dùng cung cấp tiếp tục qua cơ chế hiện tại. Không áp phong cách Premium cho GLB.

## Số đo trên máy phát triển

i5-12400, RAM 32 GB, máy có RTX 3060, dựng Sprite bằng CPU không inference. Mỗi phong cách 4 job × 3 cảnh. Không tính khởi động process vào render_seconds. Thời gian ngoài gồm cả khởi động và kiểm tra. RAM là đỉnh RSS worker lấy mẫu, có thể bỏ sót đỉnh ngắn. Mỗi lượt Qt kéo An trên Tower s11 ngang, 48 sự kiện theo nhịp 60 Hz, không gửi công việc nền lúc giữ chuột. Preview là trung bình 12 lượt render_draft có RGBA ở nửa kích thước mỗi chiều. Đo gallery cho An và Bấc, gồm cả dựng thumbnail và mã hóa PNG.

| Kiểu | Render 12 ảnh (s) | Ngoài (s) | So gốc | Nháp TB / lớn nhất (ms) | Gallery đầu / lặp (ms) | FPS | RSS MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gốc | 2,010 | 5,176 | 1,00 | 51,8 / 93,9 | 174,3 / 0,06 | 58,75 | 92,03 |
| Storybook | 3,327 | 7,300 | 1,66 | 134,0 / 179,1 | 159,2 / 0,07 | 58,75 | 64,40 |
| Cartoon | 2,243 | 5,508 | 1,12 | 89,3 / 120,6 | 114,4 / 0,09 | 58,81 | 60,90 |
| Paper-cut | 4,079 | 9,303 | 2,03 | 128,7 / 167,6 | 150,0 / 0,06 | 58,85 | 64,54 |

Paper-cut vượt nhẹ mục tiêu 2×. Giữ chất lượng thử nghiệm. File benchmark ghi các phép đo độc lập bằng đồng hồ đơn điệu cho lớp nhân vật gốc, lấy nền và phép ghép. Phần còn lại của ghép gồm crop, ánh sáng, resize, bóng và đạo cụ. Lượt gallery lặp đạt 46/46 lần truy vấn cache mỗi phong cách. Không suy diễn tốc độ Dell. Dell CPU NOT_TESTED.

## Đối chiếu

RGB của 5 style cũ × 6 cảnh × 2 hướng khớp 60/60 với mã từ git archive 6558c2c. Đối chiếu lại 48 bản ghép tại chỗ với PNG từ worker. Trên 36 bản Premium, hộp nhân vật sau quy đổi nháp lệch tối đa 4 px và tâm đạo cụ tối đa 3 px. Các hộp nhân vật cách mép tối thiểu 5,09%. Không chứng nhận mọi chi tiết đều nằm ngoài vùng giao diện TikTok. Đã thử kéo trực tiếp, một lệnh mỗi lần kéo, undo/redo, đổi dáng, đổi neo, cache, khóa, lưu và mở lại. Khóa còn được kiểm tra bằng stage_update. Không chạy lại 480 ảnh Hybrid. Giới hạn Mage s12 của Hybrid giữ nguyên.
