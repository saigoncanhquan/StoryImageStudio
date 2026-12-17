# Storybook 5.2A.1 · Đọc cảnh và kiểm tra liên tục

## Khảo sát trước khi sửa, ngày 17/12/2026

Gốc 7aaf609. Đã kiểm SHA-256 năm tệp, giải mã và tính lại RGB 120 PNG, đối chiếu ID, khổ, ghi chú của 120 hàng continuity.json và CONTINUITY.md trong 02_StorybookArt52A.zip. Đối chiếu với batch.json gói kỹ thuật, bảng ảnh và storyboard hai truyện. Có 44 ảnh cần xem, 18 hạn chế tương tác, 16 chưa rõ nội dung, 10 hạn chế bố cục, 32 chỉ qua kỹ thuật. Giữ cả 12 cảnh chỉ định trước khi thử.

| Cảnh | Mức | Nguồn và dấu hiệu | Hướng xử lý và tiêu chí xem hai khổ |
|---|---|---|---|
| Tower 11 | P1 | Tiền cảnh đè răng khóa | Giảm lá tại vật cầm, còn nhận được tư thế nấp và thấy răng |
| Tower 19 | P1 | Khung nhóm dọc, ba hộp rộng 24–29% | Tăng diện tích nhóm, phân lớp, nhìn được khóa và sao ở 360 px |
| Tower 21 | P0 | Thiếu tài nguyên ổ khóa và đích | Chỉ rõ dữ liệu cần thêm, giữ chìa trong tay An |
| Tower 22 | P0 | Thiếu hốc đá | Giữ sự kiện đặt và vị trí phía sàn, không tự thêm hốc |
| Tower 28 | P1 | Nối tay ôm quá thẳng | Vai đến cổ tay thành đường cong, tránh mặt và không che vật |
| Tower 30 | P0 | Hai vai nghe trong dữ liệu dù lời kể dùng số nhiều | Không đổi pose, đề nghị biên tập, tăng cỡ nhóm dọc |
| Lantern 17 | P0 | Không có đèn ở xa trong cảnh | Ghi thiếu nguồn sáng, giữ hành động chỉ, không tạo thêm vật |
| Lantern 20 | P1 | Tay cáo dài, chỗ nối rõ, đèn gần thân | Co tay về phía vai bạn, giữ quai đèn ở bàn tay Mi |
| Lantern 21 | P1 | Đèn và chuông gần nhau, dáng reo cùng hàng | Tách hai tâm và không che mặt ở 360 px |
| Lantern 23 | P1 | Góc rộng, người nhỏ trên điện thoại | Tăng hộp nhóm và giữ bước chân, không che vật |
| Lantern 26 | P1 | Tìm chỗ trống làm đèn đổi bên, chuông quá xa | Bỏ chọn lại phía, kiểm khoảng cách và chồng từ s25 đến s30 |
| Lantern 28 | P1 | Ôm thẳng do tay chung, thân gấu rộng | Kiểm tay vòng, mắt cáo, khoảng cách hai vật |

Hồ sơ Mi tai dài, Bấc thân rộng và Nâu có đuôi làm chiều cao hiển thị chênh khi ép cùng bề ngang. Không đổi hồ sơ. Ở s25–30 của Tower, tọa độ x của khóa ngang lần lượt là 365, 960, 1277, 1574, 614, 614 trên 1920. Ở s26–30 của Lantern, đèn đổi phía dù không ai cầm lại. Đây là vấn đề chọn khoảng trống trong art.compose. Không có hệ tọa độ thế giới để tái chiếu vật qua mọi góc máy.

## Kết quả theo tiêu chí trên

Mỗi hàng là một vấn đề chính, xem hai hướng Full HD và bản rộng 360 px. Bản trái là sản xuất 5.2A. Bản phải là gate2. Trong gói 02 mở gate/sheets/{truyện}-{số}-{portrait hoặc wide}.jpg. Không chọn lại cảnh.

| Cảnh | Trạng thái | Nhận xét |
|---|---|---|
| Tower 11 | FIXED | Còn bụi ở chân, thấy trọn cán và răng khóa ở hai khổ. |
| Tower 19 | IMPROVED | Biên trên nhóm dọc từ y 1232 lên 764 trên 1920. Thấy sao cạnh Linh và chìa của An. Chưa diễn được dốc. |
| Tower 21 | DATA_LIMITATION | Tư thế và chìa còn đúng, không có ổ khóa để hướng vào. |
| Tower 22 | DATA_LIMITATION | Chìa sát bàn tay rồi sát sàn bên phải. Không có hốc đá. |
| Tower 28 | IMPROVED | Khuỷu cong, bàn tay không vươn quá ngực bạn, hai đầu vẫn chạm sát. |
| Tower 30 | DATA_LIMITATION | Nhóm dọc lớn hơn, chỉ An ngồi. Không đổi trạng thái nghe của hai bạn. |
| Lantern 17 | DATA_LIMITATION | Nâu vẫn chỉ tay. Mặt trăng không thay được đích sáng xa. |
| Lantern 20 | IMPROVED | Cẳng tay Nâu bớt ngang, Mi giữ đèn. Còn đường nối ống tay. |
| Lantern 21 | IMPROVED | Dọc trước hai tâm vật chỉ lệch 2 px theo y, nay lệch 320 px. Chuông còn gần tai Mi. |
| Lantern 23 | IMPROVED | Biên trên nhóm dọc từ 1146 lên 840. Thấy bước Mi và đèn, hai bạn sau còn hơi đối xứng. |
| Lantern 26 | FIXED | Đèn ở x 868 dọc, chuông 620 rồi 619. Ngang x 1379 và 1108. Hai vật cạnh nhau đến s30. Đánh đổi là bề ngang Bấc dọc giảm từ 870 xuống 605 px, khoảng trống trên tăng. |
| Lantern 28 | ARCHITECTURE_LIMITATION | Cổ tay bớt thẳng nhưng hai lớp phẳng chỉ cho thấy tiếp xúc phía trước. Cần hình vai, cánh tay khuất và bàn tay nhiều góc để ôm tự nhiên. |

Hai lần chỉnh sau lần đầu. Gate0 có bốn ảnh dọc cảnh báo giao hộp, sao và chuông bị che một phần, chuông s26 chồng đèn. Gate1 giảm rộng hai vai sau, canh tay khi đặt vật. Gate2 hạ bụi khi có vật cầm, giữ vị trí vật theo tay khi áp độ dịch. Không hạ ngưỡng cảnh báo. 24/24 ảnh cuối không có cảnh báo ghép và trùng RGB lẫn layout với lô sản xuất. Tự chấm và số đếm ở STORYBOOK_ART_REVIEW.md.

## Phạm vi kỹ thuật

- Dùng lại khung camera và nền. Chỉ điều chỉnh zoom/pan nền vẽ khi tương tác hoặc có nhóm dọc phù hợp, không tạo địa điểm mới. Bố cục nhóm 3 chỉ đổi tự động cho group, wide, establishing dọc. Áp transform màn hình sau bố cục. Giữ neo chân, x, độ sâu, scale chỉ định. Cảnh có vật cản và vùng cấm không dùng xếp nhóm mới.
- Giữ hướng explicit. Thay chi tiết mặt góc nghiêng, dịch tâm mặt ba phần tư. Với hướng mặc định chỉ đổi cao độ mắt trong các hành động có đích, không phân tích lời dẫn. Giới hạn cẳng tay ôm theo chiều rộng vai. Trao vật tiếp tục dùng hai grip và giới hạn tiếp xúc hiện có.
- Giá trị x dự phòng đi theo thứ tự các vật trên sàn của địa điểm, tối đa bốn vị trí. Chỉ tái sử dụng quy ước màn hình, không ánh xạ không gian qua camera. Thay thứ tự, nhặt bớt, nền nhập, neo, vùng cấm hoặc đổi tay có thể cần đặt riêng. Trong cảnh put vật còn sát tay, sau đó mới xuống sàn. Tower s25–30, khóa ngang cố định 1379, dọc 868. Tâm sao dọc x 623 rồi 619. Trong Lantern s25–30 đèn không đổi bên. Kiểm tra continuity.json ở gói 03. Chi tiết bốn cảnh thiếu dữ liệu ở STORYBOARD_VALIDATION.md.
- Còn hạn chế ngoài nhóm 12. Tower s05 chìa ở trên ván, s12 dọc sao gần hoa, s25 dọc Mây nhỏ hơn. Lantern s25 còn nhiều trời. Hình tay, ánh sáng khuất và phép quay đầu vẫn theo mô hình 2D. Không có vòng tự sửa tiếp.

## Đo và xác minh trên máy phát triển

Windows i5-12400, 32 GB, RTX 3060, Sprite CPU offline LITE. Cùng 12 ảnh so mốc 5.2A mất 4,185 s dựng so với 3,917 s, tỷ lệ 1,068. Tower 30 ngang 7,055 s và dọc 7,308 s. Lantern ngang 8,085 s và dọc 8,553 s. Cả lô 31,001 s so với 30,780 s, thời gian bao ngoài Project.render 57,821 s. RSS worker lấy mẫu cao nhất 85,72 MiB. Không đo toàn bộ RAM hệ thống.

Preview lạnh cache nền trung bình 151,47 ms, ấm 132,34 ms, lớn nhất ấm 178,91 ms. Kéo An ngang Tower s11 trong Qt 48 lần vẽ trên 0,819 s, 58,60 FPS. Hai lượt mở lại gallery trúng 46/46. Trên 24 ảnh thử, quy đổi preview sang Full HD lệch tối đa 3 px ở biên nhân vật, 4 px ở tâm vật. Không yêu cầu preview trùng từng pixel. Đối chiếu ảnh Full HD trực tiếp với worker trên 12 ảnh đo và so trạng thái cả 120 với mốc gốc.

Bằng chứng gồm kiểm tra dự án cũ, khóa ở hai phiên bản, sửa riêng s07 ngang, lưu mở lại, Qt kéo và hoàn tác, 84 RGB ngoài Storybook, 115 test và kiểm tra Git. DELL_NOT_TESTED. Dừng chờ người dùng duyệt.
