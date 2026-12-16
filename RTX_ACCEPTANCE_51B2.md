# Nghiệm thu Hybrid trên RTX 3060 · 16/12/2026

## Phạm vi và nguồn

Máy i5-12400, RAM 32 GB, RTX 3060 12 GiB, Windows. Git riêng runtime-data/rtx501git, nhánh codex/rtx-hybrid-acceptance. Nguồn Dell 2455df037967e6a4a206216d10d2c83b7fee0564, tree 23396267360db0a1d76dfae0abdbe3a1f2666c97, chứa 02b9cf9. Checkpoint recovery 64337d34b4ede8a5183dbf85bc2248353657083f. Không hợp nhất master hay lịch sử RTX cũ. Chưa xác minh Dell Final Closure mới hơn do lỗi DNS GitHub.

## VERIFIED · 480 PNG production và 28 PNG smoke

Mỗi dòng có 30 Tower ngang, 30 Tower dọc, 30 Lantern ngang, 30 Lantern dọc. Ngang 1920×1080 và dọc 1080×1920. Profile LITE chỉ định Hybrid, Godot 4.8, MSAA 2×. Hai cấu hình CUDA dùng Compatibility. Kiểm tra SHA-256 đầu vào, đầu ra, khóa cảnh, fingerprint, asset, giải mã PNG, renderer và ánh xạ manifest. Hai tệp recovery-audit.txt và audit-new.txt ghi 180 ảnh đã có và 300 ảnh dựng tiếp. Không lấy PNG cũ thay thế ảnh mới. Không dùng lại đầu ra project trong các lô đo gốc.

| Cấu hình | PNG | Tổng bên ngoài (s) | Tổng worker (s) | GLB (s) | Godot (s) | Nạp model (s) | Inference (s) | Ghép (s) | Trúng cache nền |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Compatibility |120|66,44|51,68|1,12|24,14|—|—|16,02|—|
| Forward+ |120|Thiếu 1 lô|66,70|1,05|40,04|—|—|15,40|—|
| SDXS |120|310,59|238,97|1,05|26,16|105,62|1,35|15,33|7/14|
| Lightning 4 bước |120|391,28|317,46|1,10|22,12|73,12|91,64|15,27|0/14|

Các thời gian có phần lồng nhau. Tổng worker lấy wall_seconds của studio.py, bao gồm Godot. GLB nằm trong thời gian vẽ. Tổng bên ngoài gồm khởi động và xác minh. Forward+ Tower dọc đã ghi đủ 30 PNG trước gián đoạn, chỉ phục hồi log tổng hợp từ benchmark.json và worker.json. Không suy diễn elapsed, PID, đỉnh RAM hoặc VRAM thiếu của lô đó. Các đỉnh Forward+ tổng hợp chỉ phản ánh ba lô có mẫu. JSON dùng fresh cho số PNG dựng gốc, recovered và after_resume là tập con. 60 ảnh SDXS dọc ghép mới với 7 nền lấy từ cache. Phép kiểm tra ban đầu yêu cầu inference ở mọi lượt CUDA dừng tại Tower dọc. Đã lưu log đó, đối chiếu đủ 4/4 cache và yêu cầu cả nạp model lẫn inference bằng 0 với lượt trúng toàn bộ, yêu cầu inference dương nếu thiếu nền.

Không lỗi ảnh, không OOM retry. 36 cảnh báo diễn xuất Lantern mỗi cấu hình tính cả hai hướng. Chi tiết ở fallback.json. Nhân vật dùng GLB thực, tư thế thay thế theo khả năng rig. Tower dùng Knight, Rogue, Mage và ảnh key1.png neo theo xương. Lantern dùng Deer, Husky, Fox. Không tuyên bố đạo cụ là mesh 3D trong khung ghép. Library41 đủ 10 GLB CC0, SHA-256 ZIP 42f3d70f615b75449b82b5fab6cf79d367f39a7c822f8321d7a07d8400417e29. Deer hide dùng AnimalArmature|Idle_Headlow. Registry nạp được trong Qt. Doctor không ghi được chỉ mục mặc định ngoài workspace. Không chỉnh các project cũ.

## Kiểm thử và GUI

VERIFIED từ tests.txt, focused2.txt, focusgui.txt và compileall.txt trên cùng mã thực thi với checkpoint recovery. Đạt 96/96 bài, 5 Hybrid và 17 GUI trong lượt tập trung, 65 tệp Python biên dịch được. Không chạy lại bài đã đạt khi chỉ bổ sung báo cáo. GUI kiểm tra gồm project switch và callback cũ. Python CUDA 3.13.13 riêng, torch 2.7.1+cu128, FP16, pip check đạt. Đường dẫn và phiên bản trong runtime.txt, discovery.json.

Tower s11 nháp đầu 4,56 s, nháp ấm 97 ms, chọn clip 261 ms, seek 296 ms, orbit 384 ms, kéo 48/48 lần vẽ ở 58,90 FPS, shutdown 50 ms. RAM GUI 158,9 MiB, cây tiến trình 433,4 MiB ở thời điểm lấy mẫu. Tạo icon 0,026–0,269 ms sau khi có lớp. Đo VRAM toàn máy trong lúc có job khác nên không gán toàn bộ cho GUI. Nháp và Full HD khớp pose, thời điểm clip, camera, neo left, biên lệch tối đa 3 px sau quy đổi. So với báo cáo Dell, seek 271–579 ms và orbit 277–540 ms có khoảng giao với RTX. Phép đo Dell thuộc REPORTED_ONLY trong lượt này. NOT_TESTED cho Dell Final Closure và duyệt mỹ thuật.

## Tính lặp lại

Bản sửa gán đủ ba góc đèn (-52, ±32, 0) trong nhánh có chỉ đạo, giữ các góc thiết kế và code camera, animation. Không sửa baseline hash. Tower s11 dùng lại bằng chứng det3 của bốn trường hợp riêng, lô, đảo và hủy rồi tiếp tục. SHA-256 RGB trùng trong từng renderer. Không yêu cầu trùng giữa hai renderer.

Mở rộng kiểm tra bằng lô production cùng renderer, lượt riêng và cặp đảo thứ tự. Tower s07, Lantern s03 và s13 (đêm có chuông) trùng RGB cùng hash RGBA từng nhân vật trên Compatibility và Forward+. Chi tiết trong extra-order/results.json.

**INCOMPLETE · Tower s12**. Bản riêng và cặp đảo trùng nhau, khác bản production ở 81 pixel RGB Compatibility và 79 pixel RGB Forward+ trên 2.073.600 pixel. Độ lệch tuyệt đối lớn nhất 9/255 ở đầu ra. Dò ngược đến lớp Mage (tien_may, Sit_Floor_Idle), lần lượt 17 và 16 pixel RGBA khác màu, alpha không đổi. Cùng dữ liệu khung và tọa độ neo. Không đặt lại hash chuẩn.

Đối chứng trong bản sao Godot, không thay đổi source nghiệm thu. Compatibility có cùng ma trận camera và đèn. Đặt lại camera không loại bỏ khác biệt. Lặp Mage 18 lần cho cùng hash. Đưa Mage vào sau các chuỗi nhân vật khác nhau cho hai hash. Nạp trước toàn bộ cast cho kết quả ổn định trong ba chuỗi thử mỗi renderer nhưng làm đổi dữ liệu RGBA ở 16/18 lớp Compatibility và 17/18 lớp Forward+ so với production. Không áp dụng thay đổi này vì ảnh hưởng cảnh khác. Đã cô lập tác động của thứ tự khởi tạo GLB, chưa chứng minh cơ chế raster nội bộ. Xem differences.json, mage1.txt, mage2.txt, mage3.txt và abload.txt. Giữ checkpoint ổn định, không tuyên bố tất cả cảnh đã xác định theo pixel.

## An toàn Windows và CUDA

Tên phép thử khớp thư mục log. Thời gian đo từ gửi yêu cầu đến vòng xử lý job kết thúc. VRAM toàn máy tính bằng MiB, lấy mẫu định kỳ, có thể bỏ qua đỉnh ngắn. Dấu gạch đánh dấu thiếu chuỗi mẫu ở các lượt cũ. Tín hiệu generating_background xác định giai đoạn inference, không truy vết từng kernel.

| Phép thử | Giai đoạn | Dừng (s) | Trước | Đỉnh mẫu | Sau |
|---|---|---:|---:|---:|---:|
|godcancel|rendering_character|0.477|1772|—|1533|
|godclose|rendering_character|1.376|1898|—|1802|
|sdcancel|loading_model|0.329|912|1064|920|
|sdclose|loading_model|0.676|1773|—|1791|
|xlcancel|generating_background|0.687|1015|8130|993|
|xlclose|generating_background|0.821|917|8152|1011|
|sdinfer|generating_background|0.582|975|2419|987|

Không còn PID con đã ghi nhận. Cả ba phép cancel CUDA tiếp tục đúng s11, s12, giữ nguyên storyboard đã sửa và ảnh s07 khóa theo SHA-256 cùng thời điểm ghi. Thử đổi project sau resume. Đóng cửa sổ khi nạp SDXS có bằng chứng phiên trước. Không kết luận VRAM nền của Windows phải về 0.

## Cache và chi phí còn lại

Cùng nền SDXS, mỗi thay đổi độc lập làm thay đổi PNG cuối, giữ nguyên hướng dọc và các cảnh khác. Thời gian tính bằng giây gồm cả khởi chạy, mỗi lần trúng 1/1 nền và không inference.

move 31.93, scale 29.68, animation 27.72, camera 27.85, attachment 28.44.

Lần kết hợp 5 chỉnh sửa mất 33,061 s. Sự kiện rendering_character ở 28,867 s. Tổng bên trong worker 17,741 s. Godot 3,564 s gồm 1,284 s vẽ (357 ms nhập GLB) và 0,211 s ghi PNG lớp. Phần còn lại 2,069 s gồm khởi động, IPC và thoát Godot, không có bộ đếm tách riêng. Fingerprint model 8,72 ms, ghép 175 ms và ghi PNG cuối 74 ms. Dùng lại PNG mất 77 ms.

Đo bổ sung trên bản sao cùng cache bằng cProfile và Python CUDA trực tiếp. Popen 4.5 ms, từ trước Popen đến dòng đầu Python 47.9 ms. Dò runtime độc lập 11.916 s và dò trong studio.py 12.352 s. Import tích lũy trong tiến trình chính 0.171 s. Mở, sao chép và đóng ảnh cache qua Pillow 7.56 ms. Phần cuối từ mốc ghi kết quả đến khi process thoát 0.023 s. Đây là lượt có đo bổ sung, các khoảng có thể lồng nhau. Đường chạy mặc định chọn Python ở tiến trình ngoài rồi kiểm tra lại trong Python CUDA. Không gán toàn bộ 28,867 s cho nạp model. Giữ Cache-aware Composition Fast Path trong backlog.

## Giới hạn

INCOMPLETE cho elapsed ngoài worker của Forward+ Tower dọc, phân rã riêng startup Godot và đỉnh VRAM của ba lần dừng cũ. Không sửa renderer thêm, không dùng worker AI thường trú, không đổi môi trường. Bản giao nằm trong thư mục dự án vì Windows từ chối ghi thư mục ngang cấp.
