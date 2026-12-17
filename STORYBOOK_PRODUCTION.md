# Storybook Premium · 5.2A.1

Trạng thái mới nhất nằm trong STORYBOOK_POLISH.md. Phiên bản 4 của khóa dựng Storybook làm mới kết quả chưa khóa khi dựng lại. Không chuyển đổi file dự án. Layout dọc nhóm, đặt vật, cận cảnh tương tác và hình nhân vật đi qua art.compose cho cả preview và xuất. Mốc neo địa điểm ưu tiên hơn vị trí sàn dự phòng. Không sửa lớp 3D, nền CUDA hoặc tài nguyên. 27 địa điểm giữ mã cũ. 120 ảnh mới đạt kiểm tra kỹ thuật. Phần dưới ghi lại mốc 5.2A.

# Storybook Premium · 5.2A

## Khảo sát trước khi sửa mã · bec9289

Xem đủ 12 khung trong index-storybook-premium và sáu hàng nhân vật của prototype. Đối chiếu premium.actor, landscape, relief, art.compose, scenes.compile_board và gallery.

| Ưu tiên | Nguồn | Bằng chứng và hướng xử lý |
|---|---|---|
| P0 | Lớp, tiếp xúc | Lantern s20 hai nắm tay không ôm, đèn trôi. Cả hai tay đã bị ép vào một PNG và điểm cầm khi ôm là tọa độ cố định khác cổ tay. Cần lớp tay trước, tay sau và quai thật. |
| P0 | Đạo cụ | Tower s07 khóa trùng giữa hai tay ở bản ngang nhưng phép lấy trung bình không giới hạn tầm với, có thể kéo vật khỏi tay khi người dùng di chuyển. Giữ chủ sở hữu theo timeline. |
| P1 | Tư thế, tiền cảnh | Tower s11 bụi cao 8–17% ở chân. An còn cười nhẹ do neutral. Cho nép, hạ trọng tâm, che thân dưới có kiểm soát. Không đổi trường cảm xúc. |
| P1 | Hình thể, bố cục | Tower s12 chân giày đứng và hai hình tròn ngồi cùng tồn tại, sao nhỏ. Lan truyền từ nhánh sit vẽ bồi lên chân mặc định. |
| P1 | Khuôn mặt, tỷ lệ | Lantern s03 gấu to, tay nghe gần mắt, biểu cảm lo chưa đọc rõ. An và Linh chung tóc mái và trục mắt. Cần phân biệt theo hồ sơ ổn định. |
| P1 | Ánh sáng | Lantern s13 không có đèn trong cảnh, chuông nhỏ ở mép dưới. s20 relief tô theo tâm riêng nhân vật, chưa chiếu sang bạn và nền. Không tự thêm nguồn đèn ở s13. |
| P1 | Địa điểm | Mới có bốn ID dùng landscape. Hai bến gần như giống nhau. Cần đối chiếu cả PLACES và các truyện mẫu. |
| P2 | Chất liệu | Viền cổ, nếp gấu, vệt màu trên tóc, phản quang đồng, lá sát máy. |
| BACKLOG | Tài nguyên, kịch bản | Không có pose an ủi riêng, không có trường vị trí ổ khóa. Tower s30 chỉ An có sit trong dữ liệu biên dịch. Không suy diễn từ lời dẫn. Không thêm rig, GLB hay sửa truyện. |

## Đánh giá sớm trước khi mở rộng

Project.render trên bản sao, cùng sáu cảnh × hai hướng. gate1 cho thấy vai cắt thẳng, bụi thành dãy hình trụ, tay xa ở s12 bị khuất. gate2 làm tròn vai và thay nhịp lá, nhưng tại s20 đường tay đi chéo từ vai còn dài. gate3 nối phần cẳng tay từ ngực và hạ nền bụi. 12/12 PNG đúng khổ và không có cảnh báo layout. Xem gate1 và gate3 trong gói kỹ thuật, từng cặp 5.2A.0 bên trái và 5.2A bên phải.

Đủ cơ sở mở rộng kiểm thử. s07 đọc được hai cổ tay trên vòng khóa, s11 che thân dưới, s12 có hai bàn tay ở gối, s03 dễ thấy chênh lệch dáng và lông mày, s13 chuông lớn hơn, s20 đèn ngoài thân và tay đi qua ngực bạn. Còn vết nối trên tay Nâu, bóng đèn ước lượng, chân ngồi nhìn thẳng và ánh mắt Mi chưa theo sát Bấc. Chưa có quyết định duyệt mỹ thuật.

## Dựng và tương thích

Chọn Storybook Premium · Sprite, engine Sprite, LITE và offline. Lưu trên bản sao nếu muốn giữ tất cả ảnh cũ. ID storybook-premium giữ nguyên, là tùy chọn chung của truyện. Không tự thay mặc định. Phiên bản storyboard vẫn là 1. Không thêm trường bắt buộc. Hai hướng có nhánh visual riêng.

compile_board xử lý trạng thái và sở hữu trước. art.compose dùng premium.landscape cho địa điểm nhận diện được nếu không có ảnh thay thế. premium.actor gọi book_acting cho chi, nét mặt và tay. book_light tạo lớp nguồn sáng khi đã biết tọa độ thật. PreviewController, Project.render và Character Studio đều gọi đường ghép này. Mặt nạ màu ấm giảm theo bình phương khoảng cách còn lại, thêm vệt hắt elip sát sàn. Trời, mặt nước và viền sáng điều chỉnh theo giờ. Đèn và sao dùng cùng cơ chế với cường độ khác nhau. Đây là xấp xỉ 2D, ánh sáng có thể xuyên vật cản. Khi night đi cùng warm, trộn thêm phần lạnh cho nhân vật.

Khóa render scene_key thêm storybook_revision=3 cho style này khi có settings. Khóa nội dung không phụ thuộc lần đổi nét vẽ để bảo toàn ảnh đã khóa. Lệnh dựng lại bỏ cache hình prototype chưa khóa. Kiểm tra kỹ thuật có thể báo cache cũ cho ảnh prototype giữ khóa. Không tự mở khóa hay tự ghi đè. File người dùng nhập giữ nguyên. Có kiểm tra project cũ, byte và mtime ảnh khóa ở hai hướng, lệnh lưu, mở lại, xuất bản sao chưa duyệt và tính độc lập s07/s12. Không dựng lại 480 ảnh Hybrid. Không đổi CUDA, Godot hay asset.

## Kết quả đo ngày 16/12/2026

Windows, i5-12400, RAM 32 GB. Máy có RTX 3060 nhưng Sprite chạy Pillow CPU offline. Không nạp model. 120 PNG mới do bốn lượt Project.render trong production3. Cột ngoài tính từ gọi render đến khi trả về, gồm khởi chạy và xác minh. Đơn vị giây.

| Lô 30 cảnh | Dựng | Trong đó PNG | Ngoài |
|---|---:|---:|---:|
| Tower ngang | 7,200 | 2,93 | 13,29 |
| Tower dọc | 7,382 | 2,83 | 13,60 |
| Lantern ngang | 8,118 | 2,79 | 14,63 |
| Lantern dọc | 8,080 | 2,78 | 14,28 |
| Tổng | 30,780 | 11,32 | 55,80 |

Đỉnh RSS worker lấy mẫu 86,56 MiB. Bộ riêng 50 ảnh ngang qua adapt_legacy_shots từ examples/production.json mất 18,633 s dựng và 28,782 s bên ngoài. 176 thông báo ánh xạ gồm vật, biểu cảm và hành động thiếu trong v1. Bộ này chỉ đo tải. Không đưa vào 120 ảnh duyệt.

So sánh sáu cảnh × hai hướng, bốn worker × ba ảnh. Số gốc và prototype lấy từ benchmark 5.2A.0 cùng máy. Gốc theo style từng truyện. Lượt mới đối chiếu RGB với cả lô 30 và ghép tại chỗ. Nháp bật Live RGBA ở nửa mỗi chiều. RSS là mẫu worker, không bao gồm toàn bộ GUI.

| Phiên bản | Dựng 12 ảnh | Ngoài | Nháp TB ms | RSS MiB | FPS |
|---|---:|---:|---:|---:|---:|
| Gốc | 2,010 | 5,176 | 51,84 | 92,03 | 58,75 |
| Prototype | 3,327 | 7,300 | 133,97 | 64,40 | 58,75 |
| Production | 3,917 | 8,622 | 146,01 | 65,21 | 58,72 |

Chi phí dựng 1,18 lần prototype và 1,95 lần gốc. Đo lồng bằng đồng hồ đơn điệu, không cộng các mục con. Trung bình 194,59 ms ghép gồm 70,24 ms lớp nhân vật, 31,74 ms nền và 92,61 ms phần còn lại. Hình học chân, tay, áo 9,01 ms, nét mặt 1,49 ms, xác định dáng 0,019 ms, tương tác 0,162 ms, texture 47,20 ms, ánh sáng 31,38 ms. Phần hình học chưa tách riêng đường tóc và đầu. Đo LRU riêng trong process đã nạp, 12 lượt xóa cache nền trước mỗi cặp. Nháp lạnh 144,42 ms, ấm 123,93 ms, tối đa 161,27 ms khi ấm. Hộp sau quy đổi lệch tối đa 4 px, tâm đạo cụ 3 px. Không so pixel ảnh nháp với Full HD.

Qt QTest kéo An, Tower s11 ngang, DPR 1, 48 sự kiện theo nhịp 60 Hz. 48 lần vẽ, p95 2,85 ms xử lý, chờ cập nhật sau thả 169,73 ms, đúng một lệnh. Hai thư viện thumbnail An và Bấc TB 180,89 ms lần đầu, 0,069 ms khi lặp, 46/46 hit. Mở Character Studio trong phép đo riêng khoảng 429 ms kể cả 80 ms chờ ổn định, 26 nhịp timer Qt, khoảng cách lớn nhất 36 ms. Không suy rộng sang mọi thiết bị.

## Kiểm tra còn lại trên Dell

DELL_NOT_TESTED. Khôi phục bundle trên nhánh riêng, so SHA và tree. Dùng cùng Pillow và bản sao hai truyện. Chạy test, dựng hai hướng, đánh giá lại tai Mi, mặt Nâu, tay ôm, sao và đèn. Đo thời gian ngoài worker cho 50 ảnh so với mục tiêu 60 giây. Đo kéo 48 sự kiện so với 30 FPS, xem nháp ấm, RSS, khóa và lưu lại. Chưa có phê duyệt mỹ thuật cuối.
