# Khả năng tương tác Storybook

| Tác vụ | Hoạt động thực tế | Giới hạn và minh chứng |
|---|---|---|
| Trao và nhận | Hai cổ tay cùng hướng về giữa, nếu đủ gần dùng điểm chung. Bàn tay phủ vòng hoặc quai. | Tower s07 và s23, Lantern s07. Ngưỡng hai điểm 1,12 lần cạnh vật. Khi xa giữ theo chủ. |
| Cầm và mang | Điểm grip ở cổ tay, hand là tâm vật mặc định sau chỉnh. Đèn thả dưới quai, khóa lệch về vòng, chuông dưới tay. | Lantern s08, s12, s15. Dáng nâng không mô phỏng lực, lắc hay xoay vật tự do. |
| Ôm | Tay xa sau thân, tay xa của người nhận thu lại, cẳng tay gần phủ phía trước đối phương theo hai điểm ngực. | Lantern s20, s28, Tower s28. Tắt lớp nối nếu vị trí quá xa, đổi thứ tự hoặc có chỉnh vai, hoặc vai đầu còn cầm vật. |
| Chỉ và vươn | Ngón trỏ kéo dài, khuỷu và cổ tay riêng. Khi chỉ thì chuyển vật sang tay còn lại trên cùng vai. | Lantern s22, Tower s18. Không tìm vật ngoài khung. |
| Nhặt, đặt, quỳ | Tay hạ, gối gập, sắp vật cũ tránh chồng chỗ hạ. | Tower s06, s21, s25 và Lantern s26. Không có tọa độ ổ khóa hoặc hốc. Vật tự do có thể đổi bên. |
| Nấp | Đầu nghiêng, thân hạ, lớp lá theo chiều cao và điều khiển cỏ. | Tower s11, Lantern s11. Có thể che một phần vật. |
| Nói và nghe | Tay đưa về tai hoặc mở ra, mắt và đầu đổi theo dáng. | Lantern s03. Không đồng bộ khẩu hình âm thanh. |
| An ủi, che mắt riêng | Chưa có pose riêng trong 16 pose Sprite. | Không giả lập bằng ôm hay sợ. |
| Sách, vương miện, rương | Không có kind Sprite v1 tương ứng. | Không mượn tài nguyên GLB. |

Chỉ dùng căn cặp give/hug cho hai vai hướng vào nhau, đủ dữ liệu, không có neo chân, x hoặc depth tường minh, vùng cấm hoặc sprite nhập. Sau giá trị mặc định mới áp thay đổi thủ công. Không tự đổi ownership hoặc lời dẫn. Các slot, pin và biến đổi vật thủ công ưu tiên trên bám tay tự động. Khi tách hoặc ghim vật, ngón phủ tự động không đi theo vật rời. Lớp cẳng tay và ngón thuộc vai. Lớp hắt sáng thuộc vật, di chuyển cùng chủ nếu không pin. Trong khi kéo dùng proxy Qt, sau khi thả dựng lại. Cửa sổ xem riêng trên nền trung tính dùng lớp chính và vật, xem phần nối giữa hai người trong khung cảnh chung.
