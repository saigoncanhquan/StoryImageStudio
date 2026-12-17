# Nghiệm thu CPU Dell — Phase 5.3A.1

Ngày chạy: 17-12-2026. Renderer chạy offline trên i5-7500T; không gọi AI background trong Storybook, không sửa storyboard production và mỗi project là bản kiểm thử riêng.

## Trạng thái tổng quát

| Hạng mục | Kết quả | Bằng chứng/giới hạn |
|---|---|---|
| Khôi phục source | PASS | Bundle SHA/refs/fsck, commit và tree khớp checkpoint RTX |
| CPU runtime, Registry, Library41 | PASS | Doctor/manifest; 10 GLB và 10 SHA hợp lệ |
| Full unit suite | PASS | 132 test tổng cộng: 131 PASS, 1 skipped có giải thích |
| Compileall, diff check | PASS | Hoàn tất trên checkpoint đã khôi phục |
| CLI startup, GUI startup/close | PASS | GUI mở cửa sổ và đóng được; Qt QTest PASS |
| GUI live canvas, DPI vật lý, studio thao tác bằng chuột | NOT_TESTED | CUA screenshot trỏ nhầm terminal; không nhận dạng DPI vật lý |
| Storybook Premium CPU | PASS | 120/120 PNG mới, 4 project, hai truyện và hai hướng |
| Hybrid Compatibility | PARTIAL | 120/120 PNG mới; 18 fallback hành động trên mỗi hướng Lantern |
| Fast Path | PARTIAL/PASS L0 | Exact reuse kiểm tra live cho Sprite và Hybrid; L1–L3, cache corruption và revision guards được cover bởi unit suite, chưa chạy thao tác GUI trực tiếp |
| CPU AI | PARTIAL | Backend/probe doctor timeout; chỉ có phép đo Dell cũ, không tính là chạy lại trong lượt này |
| CUDA | SKIPPED_UNSUPPORTED | Dell không có NVIDIA/CUDA |

## Storybook Premium CPU offline

Các bản sao test của Tower và Lantern được dựng fresh với engine Sprite, profile LITE, `ai=offline`. Mỗi câu chuyện có 30 cảnh landscape 1920×1080 và 30 portrait 1080×1920. Tổng 120 PNG mới; không lấy cache làm ảnh fresh.

- Tất cả 120 file có trạng thái `done`; Pillow `verify()`/decode PASS; PNG và kích thước đúng; SHA-256 trùng giá trị project; 120/120 hash file riêng trong từng project.
- Đã duyệt contact sheets cho 4 bộ: nhân vật/đạo cụ liên tục, hướng portrait giữ được chủ thể và tương tác chính; ánh sáng scene ban ngày/đêm đọc được. Đây là kiểm duyệt kỹ thuật, không thay duyệt mỹ thuật độc lập.
- Storybook offline không sử dụng AI background. File storyboard gốc không sửa.
- Bằng chứng chi tiết: `runtime-data/dell-cpu-acceptance-53a1/png-validation.json` và các log/project ngoài Git.

## Hybrid Compatibility

Dựng mới Tower và Lantern, cả hai hướng, dùng Library41 thật với Godot 4.8 Compatibility. 120/120 PNG hợp lệ, đúng kích thước, hash project khớp. Không dùng Forward+, không bật Hybrid Premium.

- Thời gian worker/end-to-end: Tower landscape 35.55/35.83 s; Tower portrait 37.51/37.80 s; Lantern landscape 33.29 s end-to-end; Lantern portrait 32.92 s end-to-end. Lantern CLI log không cung cấp trường worker trong dạng kết quả được lưu; không suy ra worker time.
- Contact sheets xác nhận Fox/Deer/Husky, Knight/Rogue/Mage thật và các đạo cụ chính được vẽ. Star, lantern, bell là prop storyboard không có GLB trong Library41; không thêm primitive thay thế.
- Lantern có 18 cảnh cảnh báo rig trên mỗi hướng: action thiếu `point`, `talk`, `take`, `reach`, `carry`, `sit` được đổi sang `look`; hành động `hug` giữa động vật bốn chân chuyển thành cử chỉ áp đầu. Đây là fallback capability đã báo, không phải thiếu nhân vật. Không sửa mỹ thuật hoặc mapping.
- Cancel/resume/shutdown/child cleanup và stale-result thuộc kiểm tra unit Windows; chạy lô Hybrid này không bị hủy.

## Fast Path và cache

- Render lại `s11` trên project Sprite trả `execution=exact`, `rendered=[]`; tương tự Hybrid Compatibility trả `execution=exact`, `rendered=[]`.
- Full suite bao gồm revision/cache/dependency protections Phase 5.3A.1, khóa ảnh, cancel/resume và các trường hợp Fast Path. Không mở independent scene cache, giữ giới hạn phụ thuộc thứ tự batch đã ghi nhận. Không đổi baseline hash.
- Live L1/L2/L3 (di chuyển, scale, pose, biểu cảm, animation, camera, attachment, lighting), corruption, undo/redo, Save/reopen chưa kiểm chứng qua GUI trong lượt này.

## Benchmark CPU Sprite

Tải tổng hợp dùng một storyboard test 50 cảnh lặp từ cảnh hợp lệ, không có đạo cụ chuyển địa điểm. Không phải storyboard production. Mỗi lô fresh tạo project mới và render selected IDs; warm là lần gọi tiếp trong cùng project, chỉ đo exact PNG reuse. Landscape 1920×1080; portrait 1080×1920; profile LITE, Sprite/Pillow CPU, AI offline.

| Ảnh | Hướng | Fresh worker | Fresh end-to-end | RAM đỉnh process tree | Warm exact reuse end-to-end |
|---:|---|---:|---:|---:|---:|
| 12 | ngang | 5.824 s | 6.083 s | 122,458,112 B | 0.358 s |
| 12 | dọc | 6.572 s | 6.825 s | 123,265,024 B | 0.392 s |
| 30 | ngang | 15.098 s | 15.392 s | 124,506,112 B | 0.521 s |
| 30 | dọc | 14.136 s | 14.419 s | 123,072,512 B | 0.526 s |
| 50 | ngang | 21.250 s | 21.516 s | 123,596,800 B | 0.645 s |
| 50 | dọc | 25.271 s | 25.566 s | 123,772,928 B | 0.671 s |

50 ảnh nằm trong ngưỡng tham chiếu ≤60 giây cho cả hai hướng. RAM là peak sampled của tiến trình CLI cùng các tiến trình con, lấy mẫu mỗi 25 ms. `warm_worker_seconds=null` vì exact reuse bỏ qua worker. Runtime discovery, cache lookup con, character/background render, composition, PNG encoding riêng lẻ không được CLI xuất nên `NOT_MEASURED`; thời gian worker/end-to-end không phân rã giả định. Live RGBA FPS và warm preview ≤500 ms chưa đo; warm exact batch không đại diện preview.

## CPU AI (không chặn nghiệm thu offline)

Data dir Dell đã có output SDXS OpenVINO/SD15 LCM INT8 từ trước. Các log cũ ghi SDXS cold first image 47.28 s, warm inference median 11.70 s, RAM peak khoảng 7.88 GB; LCM một ảnh đầu 69.30 s, RAM peak khoảng 7.60 GB. Tuy vậy doctor hiện hành timeout ở probe 30 s và chưa chạy cache miss/hit mới trong checkpoint nghiệm thu. Vì vậy kết quả CPU AI của lượt này là `NOT_TESTED` sau khôi phục; số liệu cũ chỉ là tham khảo. Không chạy batch AI hay tạo backend mới.

## Regression, an toàn và bước còn lại

- 132 test tổng cộng: 131 PASS, 1 skipped fixture GLB; compileall và `git diff --check` PASS. Không thay đổi mã để che lỗi.
- GUI live startup/close được; GUI automation test PASS. Kiểm tra thủ công New/Open/Save As/import storyboard/preview/render selected/render all/cancel/resume và các studio chưa được xác nhận trên màn hình vật lý.
- Original, Cartoon Premium, Paper-cut Premium regression live: NOT_TESTED trong lượt này; không có thay đổi renderer/code. Archive integrity/PNG validity được kiểm tra cho 240 đầu ra Storybook và Hybrid mới.
- Điểm cần xử lý tiếp: lặp lại CPU AI probe nếu cần xác nhận phiên bản này; duyệt live GUI/DPI; giải quyết capability rig Lantern nếu người dùng yêu cầu. Chờ người dùng review trước Story Director Lite.
