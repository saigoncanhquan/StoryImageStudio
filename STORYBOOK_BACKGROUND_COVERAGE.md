# Nền Storybook · 27 mã, 22 mẫu

Tập hợp 12 ID của bốn truyện, tám ID do director.PLACES và GUI công bố cùng bảy ID bổ sung qua adapter của examples/production.json. Registry ngoài dự án nhận profile người dùng, không có danh sách hữu hạn cho các gói nhập. Kiểm tra danh mục bằng test_location_inventory. Bộ cảnh cũ beacon không dùng schema này.

| ID | Mảng Premium | Ngang | Dọc | Ánh sáng | Biến thể | Fallback và giới hạn |
|---|---|---|---|---|---|---|
| bed | Luống hoa, nhà xa | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| ben_ca | Nhà chài, thuyền và ván | Có | Có | Ngày và đêm | Seed, giờ, camera | Dùng chung wharf |
| bo_song | Dải nước giữa hai bờ | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| bridge | Vòm cầu đá trên nước | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| canh_dong | Sườn đồi và hoa thấp | Có | Có | Ngày và đêm | Seed, giờ, camera | Dùng chung hill |
| cliff | Mỏm đá bên vịnh | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| dam_lau | Bờ lau và đầm | Có | Có | Ngày và đêm | Seed, giờ, camera | Dùng chung marsh |
| gate | Cổng vòm, trụ và sân đá | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| grove | Táo đỏ, hàng cây | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| hill | Sườn đồi và hoa thấp | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| khu_rung | Thông, tán, hoa ven đường | Có | Có | Ngày và đêm | Seed, giờ, camera | Dùng chung wood |
| khu_vuon | Luống hoa, nhà xa | Có | Có | Ngày và đêm | Seed, giờ, camera | Dùng chung bed |
| lantern_room | Khung kính, đèn treo và sàn | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| market | Sạp mái sọc | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| marsh | Bờ lau và đầm | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| ngoi_nha | Mái nhà và sàn gỗ | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| orchard | Hàng mận tím | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| pier | Bến, tháp nhỏ và thuyền | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| post | Nhà bưu điện, biểu tượng thư | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| return | Bãi triều cát | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| san_truong | Đồng hồ sân trường, cờ | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| square | Dây cờ trên sàn hội | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| tower | Tháp đèn và bậc đá | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| tunnel | Miệng hầm đá | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| wharf | Nhà chài, thuyền và ván | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| wood | Thông, tán, hoa ven đường | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |
| yard | Nhà và sân lát | Có | Có | Ngày và đêm | Seed, giờ, camera | Không dùng nền cũ, hình học 2D |

Bốn atlas × 27 ô dùng seed 401, ngày và đêm, tỷ lệ 16:9 và 9:16. Kiểm tra thu nhỏ. Chỉ sáu địa điểm trong Tower và Lantern có lô chính 120 ảnh Full HD cả hai khổ. Các lớp trời, núi, cây hoặc nước, mốc, nền đất và tiền cảnh dùng lại họa tiết chung. Trời bình minh và chạng vạng có bảng màu riêng. Trạng thái fog, foggy, mist, rain, rainy có hiệu ứng nhẹ. Không diễn giải tự do chuỗi thời tiết. Camera thay khung theo crop, zoom, pan. Không xoay không gian hoặc tạo góc nhìn 3D. Cây và hoa có thể dày ở mép, chi tiết điểm sáng tương đối lớn khi xem bản nháp.

Ảnh tham chiếu, nền nhập và plate có sẵn được ưu tiên. Mã lạ không có ảnh đi qua scenery cũ. Không đánh dấu chúng là Premium. Không có chiếu sáng động từ từng cửa sổ. Phòng đèn chỉ có nội thất biểu tượng. Các biến thể chung địa hình thay đổi góc và màu, chưa có neo cố định cho mọi đạo cụ.
