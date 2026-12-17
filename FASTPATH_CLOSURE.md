# Chốt kiểm tra Fast Path · 5.3A.1

**PARTIAL.** Bản kiểm tra độc lập trên Windows i5-12400, RAM 32 GB, RTX 3060 12 GB. Giữ cache chuỗi có thứ tự để bảo toàn ảnh. Chưa thể bảo đảm ghép trực tiếp từ lô 30 hay RGBA giống nhau cho mọi lượt Godot. DELL_NOT_TESTED. Không mở 5.3B.

## Bằng chứng và điều kiện đo

Dùng interpreter runtime-data/closure501/cuda/Scripts/python.exe đã có, HF offline, project và cache riêng. Các lượt L0 không khởi tạo worker. Mỗi lượt còn lại tạo Python mới, cha có thể giữ thumbnail. CPU, RSS worker và bộ nhớ GPU không phải cùng một đại lượng. Số bộ nhớ GPU driver có cả ứng dụng khác. Không suy ra VRAM từ thời gian cache hit.

| Tower s11 ngang SDXS, giây | 5.2A.1 lịch sử, một mẫu | 5.3A đo lại | 5.3A.1 đo lại |
|---|---:|---:|---:|
| Exact | 0,0887 | 0,0709 | 0,0787 |
| Move | 77,4907 | 0,9725 | 0,9738 |
| Scale | 29,3026 | 0,9849 | 0,9655 |
| Animation | 29,4080 | 2,7342 | 2,8718 |
| Camera | 29,2084 | 2,6758 | 3,1568 |
| Attachment | 29,0142 | 3,1221 | 2,8467 |
| Combined | 29,5330 | 3,1021 | 2,8735 |

Hai cột cuối là trung vị ba lần cùng kịch bản tuần tự, mỗi phiên có project mới, một lượt lạnh lớp rồi mới đo. 5.3A giải nén từ Git fe18c228, 5.3A.1 dùng source hiện tại. Không dùng 77,49 để suy ra hệ số tăng tốc. before.json ghi từ 0,117 đến 73,344 giây trước rendering_character, có hai cụm Python và Godot đầu tiên xuất hiện khoảng 73,24 giây. Chưa tách chắc chắn import, ổ đĩa, antivirus và probe. Lần probe đầu độc lập cũng có thể tới 65,39 giây. Các lượt có tải đồng thời được ghi riêng, Move và Scale vượt 1 giây trong điều kiện này.

Mỗi cột đo lại có 28 request gồm 3 exact, 25 worker, 25/25 hit nền, 19 lần dựng Godot tính theo launch render (không gồm --version), 0 nạp model, 0 inference. Peak RSS worker được báo lần lượt khoảng 382 và 324 MiB. Min, median, max và mẫu có trong benchmarks/phase53a1-rtx3060.json và evidence/time0, time1. Runtime đo tách riêng, cold bằng ba khóa backend trống, warm cùng tiến trình 5 lần trung vị 80,9 ms, qua tiến trình 96 ms, cold median 14,057 giây. Doctor full probe thật 18,098 giây. Không đồng nhất cold key với reboot.

## A–H · Phạm vi tái sử dụng

A dựng s11, B s11/s12, C s12/s11 theo thứ tự storyboard bản sao vì selected được đổi thành tập hợp. A, B, C đều miss. C còn làm thay đổi ground_props s11 nên không quy toàn bộ chênh lệch cho thứ tự. D dựng đủ 30 cảnh, 47 lớp vượt trần 12, disabled. E s11 hit từ A, không phải từ D. F s12 miss. G hủy lô hai cảnh khi đang dựng và đang ghép, resume rồi so forced. H mở lại s11 hit. Xem first, last và cancel trong evidence.

Kiểm tra độc lập trên project mới bằng GUI không chạy A trước. Dựng 30 ảnh ngang SDXS, chỉnh vị trí trong Visual Editor, lưu, chọn s11. Lần đầu 3,130 giây, một Godot, một nền hit và không nạp AI. Ba lượt tiếp theo chỉ ghép, trung vị 1,242 giây, vượt mục tiêu 1 giây. Exact trên GUI đủ 30 ảnh 0,207 giây. Regenerate cùng nền khớp RGB. Trong phiên khác, nhãn warm_composition do harness cũ đặt thực tế là layers, phải đọc execution và status. Character Studio có thay biểu cảm, Hybrid Studio chọn Walking_A, Undo/Redo, mở lại, khóa và hủy có ảnh và log. Preview lạnh 1,510 giây, warm trung vị 108,4 ms. Đếm 48 paint trong lúc kéo, 69,6 paint/s trên Qt, không phải tốc độ quét màn hình.

Cùng job s12 và transform như lượt riêng, thay đúng lớp Tien May từ D rồi gọi compose. Kiểm tra tự ghép từ lớp gốc trùng PNG riêng trước khi tráo. Lệch 17 pixel RGBA, cực đại 69, alpha không đổi. Kết quả cuối đổi 81 pixel RGB, cực đại 9, tái hiện cả trước và sau. Do đó không xuất lớp lô dài thành hit riêng, không tách từng actor, không sửa renderer và không dùng tolerance.

## Hồi quy và tài nguyên

- UNIT_TEST trước sửa 124/124. Sau sửa kiểm tra revision chặn nhầm Save As ở 4 ca. Đã sửa, giữ đủ assertion. Chạy lại Services 11, Hybrid Studio 5, Fast Path 17 và toàn bộ 132/132. Compileall 78 tệp. Không cộng các tập con.
- LIVE_RENDER_REGRESSION trên ảnh mới. 60 Original và 24 Cartoon/Paper-cut qua compose, 120 Storybook qua Project, khớp RGB tham chiếu. 24 nhóm trên 6 backend × 2 truyện × 2 hướng, Tower s11/s12 và Lantern s03/s13/s20, 60 khung so forced trùng RGB. 13/16 nhóm Hybrid trùng cả lớp. Ba nhóm Tower dọc Compatibility, SDXS và Lightning lệch 1 pixel ở Linh s11, delta tối đa 1, alpha không đổi. Hai lượt forced cũng cho chênh lệch này ở SDXS và Lightning. Không điều chỉnh baseline. Forward+ so với chính nó.
- ARCHIVE_INTEGRITY kiểm SHA 480 PNG cũ. Không tính vào live. INTEGRATION_TEST và FAULT_INJECTION tách trong CACHE_SAFETY_REPORT.md.
- Hai lượt miss CUDA thật chạy tuần tự, mỗi model một lượt, không dùng làm thống kê hiệu năng. SDXS nền hỏng 160,814 giây, load 124,364 và inference 8,623. Lightning cache trống 148,831 giây, load 112,460 và inference 9,752. VRAM toàn máy mẫu trước/đỉnh/sau lần lượt 1639/3372/1640 và 1640/12037/939 MiB. Lightning sát trần. Cả hai ghép nóng trùng forced khi cố định nền. So với ảnh nền solo 5.3A trùng cả hai. So với nền production trước đó SDXS khác 172880 pixel, delta tối đa 20. Lịch sử dùng nhóm hai, lượt mới một. Không suy diễn nguyên nhân tuyệt đối và không hứa bit-exact khi thay nhóm inference.
- Không phát hiện thay đổi mỹ thuật trong nhóm có điều kiện tương ứng. Không thay thế đánh giá mỹ thuật của người dùng. Không kiểm chứng mọi tổ hợp model, GPU, driver, khóa, cancel và hướng. Không có P0/P1 đã xác nhận còn mở trong tập đã sửa. Chưa chứng minh cache độc lập theo scene an toàn.

Dừng tại checkpoint bàn giao, không chuyển Dell, không push, không triển khai worker thường trú. Xem REVIEW53A.md, CACHE_SAFETY_REPORT.md và PERSISTENT_AI_WORKER_DESIGN.md.
