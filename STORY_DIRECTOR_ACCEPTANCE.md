# Nghiệm thu Story Director Lite 5.4A · 18/12/2026

**PASS kỹ thuật trong phạm vi 5.4A. Mỹ thuật cần duyệt.** Nhánh `codex/phase54a-story-director-lite` kế thừa trực tiếp Dell Final `6b3b5fc`. Lõi `aba60b5`, GUI `5ef1fef`, mã và fixture kiểm thử `fa93d87`. Các commit bàn giao chỉ cập nhật số liệu và tài liệu. Xem cách sử dụng và bảng kiểm kê trong STORY_DIRECTOR_LITE.md.

## Điều kiện và kiểm thử

Dell OptiPlex 7450 AIO, i5-7500T, Intel HD 630, RAM 32 GB, Windows 10 build 19045. Dùng Python 3.13.6 hiện có trong `runtime-data/path-review/python/.venv`, PySide6 6.11.0, Pillow 13.0.0. Dữ liệu path-review và Godot 4.8 Compatibility giữ nguyên. Không cài thêm gì. Không sửa renderer, storyboard mẫu cũ, thuật toán cache hoặc Project API.

| Phép thử | Kết quả | Bằng chứng |
|---|---|---|
| unittest discover -s tests -v | PASS 148/148, 145,078 s, 0 skip | 132 ca cũ và 16 ca mới, gồm GLB thật, hủy và đóng cửa sổ khi Godot chạy, khóa, revision và Fast Path |
| compileall, git diff --check | PASS | 81 tệp Python được Git theo dõi, so từ Dell Final |
| Tower và Lantern | PASS dữ liệu | Mỗi truyện 30 cảnh × 2 khổ, đầu vào renderer giữ nguyên khi thêm tùy chọn director. Không dựng lại lô 240 ảnh |
| Dữ liệu lỗi và thiếu | PASS | ID, tên và bí danh, rig thiếu dáng, location, action, thời gian ngược, chuyển ngày, chuyển vật sai, câu hỏi, phủ định, JSON hỏng và dữ liệu cần duyệt |
| Hồ sơ và bố cục | PASS | Tỷ lệ, variant, lặp camera, biên dọc, khóa, state đặt tay, visual riêng và đề xuất nhiều cảnh |
| GUI thật | PASS theo luồng dưới đây | Qt Windows, 1920×1080, 96 DPI logic, tỷ lệ 1.0, QWidget.grab. Không đo mật độ vật lý |
| AI và phạm vi cũ | BLOCKED / NOT_TESTED | OpenVINO giữ BLOCKED theo Dell Final, CUDA không hỗ trợ. Không gọi LLM. Các phần nghiệm thu Dell trước còn thiếu giữ nguyên trạng thái |

Qt automation mở cửa sổ thật, điều khiển widget với đường dẫn tệp và thư mục tạo dự án cấp sẵn thay hộp chọn tệp. Nhập TXT, chọn 9:16 và Sprite, gán bí danh cho Mi, kiểm tra, điều hướng tới s003, áp dụng góc wide, Undo, Redo, tạo, lưu, mở lại và kiểm tra storyboard bằng nhau. Chọn s014 và dựng mới 1080×1920 từ cửa sổ chính mất 26,76 s gồm thời gian chờ giao diện. Đây là phép đo một lần, chưa tách chi phí khởi động. Ảnh GUI ở gói 03. Không dùng chuột vật lý. Phiên bổ sung thử SRT, chặn JSON lỗi, dán JSON fixture trong Markdown, sao chép prompt, áp dụng 12 đề xuất rồi Undo/Redo, ẩn cảnh báo và lọc một cảnh. Không thử chất lượng phản hồi của AI bên ngoài.

## Đo trên mã cuối

Đơn vị ms trừ cột bộ nhớ. Mỗi cỡ đo một lần, dùng 26 câu đầu truyện và nối các câu đi, ngồi xen kẽ. Đọc tệp, tách và lập nháp là các phép đo riêng. Kiểm tra đầy đủ gồm phân giải thư viện, kiểm schema, biên dịch hai khổ, continuity, bố cục và đề xuất. Quét và gợi ý cũng được đo tách rời để chẩn đoán. Không cộng các cột. Không tạo tiến trình con khi kiểm tra.

| Cảnh | Đọc | Tách | Lập nháp | Kiểm tra đầy đủ | Quét | Gợi ý | Tạo bảng GUI | Mở kiểm tra | Ngắt Qt lớn nhất | RSS MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 0,56 | 1,54 | 24,82 | 7,01 | 0,18 | 0,06 | 65,83 | 33,20 | 72,10 | 147,45 |
| 50 | 0,56 | 0,74 | 27,77 | 9,41 | 0,21 | 0,10 | 99,12 | 28,13 | 106,92 | 148,33 |
| 100 | 0,54 | 1,09 | 21,70 | 19,06 | 0,49 | 0,27 | 119,35 | 46,28 | 127,30 | 150,30 |

Mục tiêu kiểm tra 50 cảnh trong một giây đạt. QTimer 10 ms chỉ đo khoảng ngắt khi xử lý bảng, không đo FPS. GUI lúc đầu tạo 1.200 combobox cho 100 cảnh, tốn 2.349 ms. Giờ chỉ tạo cho hàng đang biên tập. Phiên đo cuối đạt đỉnh 150,30 MiB. Chưa kiểm thử tải kéo dài. Xem benchmarks/phase54a-dell.json.

## Tiếng chuông giữa màn sương

Fixture 32 câu ở tests/fixtures/tieng_chuong.txt, mục tiêu gợi ý 30. Ba vai Mi, Bấc, Nâu dùng Sprite thủ tục, ba địa điểm bờ sông, bến cá, đầm lau. Trong bản chọn dựng có hai thao tác biên tập nội dung có chủ ý ngoài thiết lập tên, khổ và engine. Thêm bí danh Thỏ Nhỏ cho Mi và đổi s003 từ medium sang wide. Không sửa JSON. Thử 12 đề xuất ở phiên riêng không ghi vào dự án.

| Truyện | Lỗi | Cảnh báo | Gợi ý | Cảnh cần xem lại |
|---|---:|---:|---:|---:|
| Tower | 0 | 38 | 14 | 5 |
| Lantern | 0 | 44 | 10 | 6 |
| Tiếng chuông sau chỉnh | 0 | 37 | 18 | 6 |

Bảy ghi chú NEEDS_REVIEW thuộc sáu cảnh. s006 và s025 chứa “mái chèo”, từ khóa “chèo” dễ bị hiểu là hành động. Kiểm tra đổi vai ở s008, s012, s017, s025. s032 vừa ngồi vừa nghe, nháp ưu tiên ngồi. Số cảnh báo gồm cả hai khổ và tương tác có chủ ý.

Dựng toàn lô bằng Project.render với regenerate=True, LITE, Sprite CPU offline, Storybook Premium. 32 ảnh 1920×1080 trong 19,77 s, 32 ảnh 1080×1920 trong 20,08 s. Cả hai lần chạy full và qua Project.technical. Kiểm định PNG, kích thước, giải mã, so SHA-256 với project, 64/64 hash khác nhau. Ảnh s014 thử riêng không cộng vào lô. Mã cuối đã dựng lại dữ liệu đầu vào và đối chiếu bằng nhau với storyboard cùng validation.json của lô.

Đã xem bốn bảng ảnh. Mi giữ khăn đỏ, Bấc khăn xanh và Nâu giữ tạo hình cáo. Mi nhặt chuông s004, trao s014, Bấc cầm s015 và đặt s027. Chuông còn ở bến tới s032. Nền bến có cầu gỗ, bờ sông và đầm lau khá giống nhau. Sương, dấu khắc và chi tiết thuyền mắc cạn chưa được thể hiện rõ. Có 12 trung cảnh, 11 góc hai vai và 9 góc khác. Nhóm ba vai xếp theo chiều sâu ở bản dọc.

**Nên duyệt tay** s006 về khoảng trên đầu, s023 và s026 dọc về khoảng trống bên phải chuông, s027 về vị trí đặt. Chưa có neo cho bục gỗ, ảnh cho thấy chuông trên sàn bến. Sau s027 cần kiểm tra neo nếu thay góc. Không tự sửa mỹ thuật hoặc đánh dấu ảnh đã duyệt. Bảng ảnh không thay thế xem từng ảnh gốc.

## Tệp kiểm chứng

Dự án thử và PNG ở `runtime-data/director54A/run2/project`. Gói 02 có log, thông số, báo cáo và kịch bản kiểm chứng. Gói 03 chứa bảy ảnh cửa sổ. Gói 04 có truyện, storyboard, validation, SHA-256 gốc, 64 JPEG chất lượng 90 cạnh dài 1280 px và bốn contact sheet. Dừng tại 5.4A và chờ review.
