## Chốt Dell 5.1B.1 · 15/12/2026

P0 đạt. Suite 91/91 trong 118,171 giây, compileall đạt. Godot chạy sau khi đã gắn job, 5 lượt hủy và tiếp tục cùng 5 lượt đóng đạt. Character Studio đạt 20 lượt. Đã sửa mapping Deer. CPU AI còn PARTIAL. Xem DELL_ACCEPTANCE_51B1.md và benchmarks/phase51b1-dell.json.

### Phạm vi và bằng chứng

Dell OptiPlex 7450 AIO, i5-7500T, Intel HD 630, Windows 10, RAM 32 GB. Từ d455465 trên codex/dell51b1-acceptance. Hồ sơ gốc 240/240 Full HD và hồi quy Sprite 120/120, Hybrid 120/120 được giữ nguyên. Không đổi renderer. Các số đo mới ở runtime-data/final511.

### Dừng worker Windows

Log gốc không lưu PID tồn tại sau 12 giây. Không thể quy lỗi cũ cho PID cụ thể. Khi tái hiện, worker 3596 là thành viên duy nhất của job trong khi Godot 10080 và console 9764 vẫn chạy. Lần đóng khác báo WinError 32 ở gl_compatibility.log. Launcher venv có thể sinh Python con trước khi gắn job. Kiểm tra PID đơn thuần cũng có thể gặp PID được tái sử dụng, chưa có bằng chứng điều này xảy ra.

Worker Windows được tạo tạm dừng, gắn vào job riêng rồi tiếp tục qua NtResumeProcess. Nếu không gắn được thì dừng worker vừa tạo. Tác vụ nền đợi worker, handle thành viên và danh sách job rỗng, kể cả con xuất hiện sau snapshot. Qt vẫn xử lý sự kiện và giữ cửa sổ mở nếu quá 15 giây. Không đặt giới hạn cưỡng bức cho việc chờ handle thoát, nên driver treo có thể giữ tác vụ ở trạng thái chờ. Thời gian từng bước tính từ lúc bắt đầu dừng, không cộng dồn các mốc.

Đợt trung gian còn thấy PID 1588 sau khi job rỗng. Sau bổ sung chờ handle, 5/5 hủy rồi mở lại và dựng s001, 5/5 đóng sau khi có lớp PNG thật, 124–374 ms để dừng. Hai cặp cuối chạy cùng một tiến trình tải CPU tối đa 60 giây mỗi cặp. Kiểm tra PID độc lập sau dừng đạt. Xem final0–final4 và shutdown.json. Bài kiểm tra dùng Godot Compatibility thật, tự động trả lời hộp thoại xác nhận.

### Character Studio

Giữ nguyên Slot. Tower s11 ngang Sprite, 20 lần mở và đổi vai nhanh, 10 lần đóng khi Future đang chạy. Không callback muộn, không sập. RSS sau dọn từ 73,0 lên 75,6 MiB, đỉnh lấy mẫu 75,8 MiB. Lượt thử đầu hết hạn trong QTest.qWait, đo lại bằng processEvents và nhường CPU cho worker. Xem acting.json.

### Deer và RTX

Đã sao lưu manifest.before.json. Áp dụng patch.json theo RFC 6902 trên bản sao manifest v1 có deer ở vị trí 4, kiểm tra SHA của Deer.glb theo inventory.json trước khi thay manifest rồi nạp lại registry. Giữ khóa cũ cho storyboard, sửa giá trị clip của hide và alias sang AnimalArmature|Idle_Headlow. Fingerprint registry Deer mới 57e1cd54a6f4228783fe270cb82626f79b1f79cffed530d0f59844cee268e95d. Project đã nhập giữ snapshot riêng. Đối chiếu toàn bộ khai báo với GLB và Godot 4.8 đạt cho 6 vai. Probe ban đầu lỗi khi khởi tạo, probe trì hoãn đến khi SceneTree sẵn sàng đạt. Không có lượt dùng clip này trong Tower/Lantern hai hướng, nên không có ảnh trước/sau cần dựng.

### CPU AI · PARTIAL

PYTHONPATH ưu tiên soxr_ext cp310 trong D:/pip_packages. Trace cũ đi từ optimum.intel qua Transformers AutoProcessor, processing_utils, audio_utils đến soxr. Python 3.13.6 với -I nạp đúng soxr 1.1.0 và OVStableDiffusionPipeline. Audio không phải đầu vào của pipeline ảnh. CLI LCM vẫn bị pip check chặn do audioread 3.1.0 thiếu standard-aifc và standard-sunau. Metadata PyPI cho wheel 3.13.0 lần lượt 10.492 và 7.364 byte, standard-chunk 4.944 byte. Không tải wheel. Duyệt tự động từ chối sao chép hàng loạt package sang venv riêng và thử bốn lượt AI. Chưa đo inference SDXS, cache miss/hit hoặc ảnh sau chỉnh qua CLI trong lần chốt này. Số liệu LCM trực tiếp trong benchmark thuộc lần trước.

## Lịch sử trước khi chốt Dell

## Dell 5.1B.1 · 15/12/2026 · PARTIAL

Nhánh codex/dell51b1-acceptance từ 2cf3194. Đã khai báo slot Qt cho Character Studio để xử lý lỗi sập khi mở lại. Sprite và Hybrid đạt 240/240 ảnh kỹ thuật. Suite 90/91, đóng khi chạy Godot đạt khi thử riêng. Cần kiểm tra lại shutdown dưới tải, SDXS và mapping Deer. Xem [nghiệm thu Dell](DELL_ACCEPTANCE_51B1.md). Giữ phạm vi 5.1B.1.

### Điều kiện và kết quả

Dell OptiPlex 7450 AIO, i5-7500T, 32 GB, Windows 10, Python 3.13.6, PySide6 6.11.0, Pillow 13.0.0, NumPy 2.5.5, OpenVINO 2026.5.1. Runtime runtime-data/path-review, bằng chứng runtime-data/phase51b1-dell. Tree đầu 4cd30c5ea3e4fbb7c6e285226adeee987f9c53a2.

| LITE offline | Hướng | Giây Project.render | RGB giống accept42 |
|---|---|---:|---:|
| Tower-Sprite | wide | 13.29 | 30/30 |
| Tower-Sprite | portrait | 13.28 | 30/30 |
| Lantern-Sprite | wide | 11.29 | 30/30 |
| Lantern-Sprite | portrait | 10.72 | 30/30 |
| Tower-Hybrid | wide | 35.47 | 30/30 |
| Tower-Hybrid | portrait | 45.85 | 30/30 |
| Lantern-Hybrid | wide | 34.35 | 30/30 |
| Lantern-Hybrid | portrait | 30.53 | 30/30 |

- PASS Doctor quick, discovery Godot 4.8, SHA-256 và header 10 GLB, 4 PNG đạo cụ. Registry tuyệt đối trên Dell, đường dẫn asset trong project tương đối. Tower dùng Knight/Rogue/Mage, Lantern dùng Deer/Husky/Fox. Godot Compatibility ANGLE HD 630 D3D11, 188/188 lớp vai có anchors. Xem assets.json, job.json và log trong gói review.
- PARTIAL Hybrid về diễn xuất. Mỗi hướng Lantern có 14 lần thay bằng look có thể mất nghĩa và 4 lần áp đầu thay ôm. Chi tiết fallback.json. Deer khai báo AnimalArmature|Idle_2_HeadLow không có trong GLB, cần xác nhận Idle_Headlow trước khi sửa registry. Không thấy lỗi clip trong log. Chưa duyệt toàn bộ tiếp xúc vật, ánh sáng và bố cục. Hybrid editing NOT_IMPLEMENTED trong GUI.
- PASS hồi quy Sprite sau sửa so với trước sửa trên Dell, 120/120 RGB. post.py hủy khi composing, mở lại và tiếp tục hai truyện. Sáu lượt sửa s11/s12 Tower và s03 Lantern chỉ làm cũ đúng cảnh và hướng. Mở lại giữ dữ liệu, dựng đổi SHA sau 1,93–2,26 giây, s01 khóa giữ SHA và mtime. Lời dẫn gốc giữ nguyên.
- PASS QTest Windows 1920×1080 100% khoảng 95,6 DPI. Khởi động đến xử lý sự kiện đầu 1,62 giây gồm import. Kéo vai 59,92–59,97 Paint/s khi gửi 60 Hz, nháp 68–137 ms. P50/P95 tính đến đầu Paint, không đo quét màn hình. Xem metrics.json cho resize và đạo cụ. Lần thử kéo giữa khung s11 chọn nhầm vật và chờ quá hạn sau lật. Đo lại bằng chọn danh sách. Qt 125/150% giả lập s11 hai hướng đạt. Mixed DPI NOT_TESTED.
- Character Studio có 16 pose và 6 biểu cảm phân biệt trong mẫu. Mở mới ba vai 374–528 ms, mở lại cả sáu lượt trúng 138/138, cập nhật tối đa 377 ms, đỉnh 204 MiB. Có tải đồng thời trong một phần phép đo. Gaze, neo, ghim, cỏ, camera, lịch sử và khóa có test tự động. Xem focused.log và suite.log.
- PARTIAL an toàn. Sandbox chặn TemporaryDirectory. Ngoài sandbox vẫn tái hiện access violation ở kết nối signal khi mở lần hai. Khai báo Slot tường minh, 7/7 đạt. Compileall đạt. Suite 98,838 giây thất bại ở process_tree_reaped khi đóng Godot, các PID đã biến mất khi kiểm tra sau đó. Chạy riêng đạt trong 15,567 giây, xem close.log và hai log jsonl. Chưa xác định nguyên nhân chậm. Hủy Godot đạt trong suite.
- FAIL SDXS. Probe 30 giây timeout. CLI bị chặn bởi kiểm tra phụ thuộc audioread, API trực tiếp lỗi import soxr_ext. Đổi vị trí và cache SDXS NOT_TESTED. PASS một ảnh LCM INT8 qua backgrounds.generate và compose trực tiếp trên Tower s12, cache 0/1. Xem direct2.json cho thời gian và RAM toàn tiến trình có cả lần import SDXS lỗi. Chưa xác minh qua GUI. Không sửa Python dùng chung.
