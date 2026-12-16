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
