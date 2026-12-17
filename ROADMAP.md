## 5.4A · 18/12/2026

Story Director Lite đã có luồng nhập ngoại tuyến, hồ sơ, cảnh báo hai khổ, đề xuất có hoàn tác và xuất prompt. Kiểm chứng trên Dell bằng truyện 32 cảnh. Mốc hiện tại là duyệt storyboard và ảnh trong StoryImageStudio_Review54A. Chưa mở 5.5, Hybrid Premium, Persistent AI Worker hoặc vòng Dell Final mới.

## 5.3A.1 · PARTIAL · 17/12/2026

Đã kiểm tra an toàn và sửa lỗi có bằng chứng. Chờ review FASTPATH_CLOSURE.md. Muốn chia sẻ lớp giữa các lô phải chứng minh tính độc lập của Godot, đặc biệt Tower s12. Chưa nghiệm thu Dell, chưa mở 5.3B. PERSISTENT_AI_WORKER_DESIGN.md chỉ là đề xuất.

## 5.3A · Runtime & Cache-aware Composition Fast Path · 17/12/2026

Hoàn thành nghiệm thu kỹ thuật Fast Path 4 cấp (`exact`, `composition`, `layers`/`reused_background`, `full`) và Runtime Discovery Cache trên RTX 3060 Windows (`DELL_NOT_TESTED`). Mở backlog **Phase 5.3B** (sau khi người dùng duyệt `StoryImageStudio_Review53A`): tách khóa `layers-v1` từ mức dãy batch sang mức từng cảnh để lần sửa đơn lẻ đầu tiên sau batch đa cảnh cũng đạt Composition only; đánh giá Persistent AI Worker nếu cần tối ưu lạnh AI; chuẩn bị nghiệm thu Dell 7450 CPU khi chuyển máy.

## 5.2A.1 · Storybook · 17/12/2026

Khép lại vòng chỉnh thủ tục. Chờ người dùng xét bộ ảnh và quyết định có nghiệm thu CPU Dell hay không. DELL_NOT_TESTED. Chưa lập lịch triển khai. Nếu cần ôm có bàn tay khuất đúng lớp, hốc đá hoặc điểm sáng xa, cần quyết định về tranh mẫu, lớp nền và dữ liệu tác giả trước.

## 5.2A · Storybook Premium · 16/12/2026

Đã gửi 5.2A để xem tranh. Chờ xét mỹ thuật và thử máy Dell. Còn giới hạn vòng tay, ngón, góc nghiêng, vật nằm trên sàn và điểm neo trong kiến trúc cảnh. Không mở giai đoạn mới.

## 5.2A.0 · Thử nghiệm mỹ thuật Sprite · 16/12/2026

Dừng ở so sánh ba hướng mỹ thuật. Cần người dùng chọn dựa trên sáu cặp bố cục, nhất là cử chỉ s20, s11 và dáng ngồi s12. Chưa duyệt production. Chưa đo Dell. Hạn chế determinism Hybrid cũ vẫn giữ nguyên.

# RTX 3060 / 16-12-2026

Còn mở kiểm tra thứ tự khởi tạo GLB của Mage ở Tower s12. Giữ nguyên hai hash thực đo và kiểm tra ảnh hưởng lên các lớp khác trước khi sửa.

Đối chiếu SHA và báo cáo Dell Final Closure khi có kết nối. Giữ Cache-aware Composition Fast Path trong backlog. Chưa triển khai worker AI thường trú, chưa mở 5.2. Nghiệm thu kỹ thuật không thay cho duyệt mỹ thuật các cảnh Lantern có cảnh báo diễn xuất.

# Cập nhật 5.1B.2 · Dell · 15/12/2026

Hybrid GLB đã có chỉnh clip, góc và neo. Chưa mở 5.2. Đưa hành động cần nhân vật động vật nhân hóa vào backlog 5.2. Xem [hướng dẫn Hybrid](HYBRID_STUDIO.md).

---

## Chốt Dell 5.1B.1 · 15/12/2026

P0 đạt. Suite 91/91 trong 118,171 giây, compileall đạt. Godot chạy sau khi đã gắn job, 5 lượt hủy và tiếp tục cùng 5 lượt đóng đạt. Character Studio đạt 20 lượt. Đã sửa mapping Deer. CPU AI còn PARTIAL. Xem DELL_ACCEPTANCE_51B1.md và benchmarks/phase51b1-dell.json.


## Lịch sử trước khi chốt Dell

## Dell 5.1B.1 · 15/12/2026 · PARTIAL

Nhánh codex/dell51b1-acceptance từ 2cf3194. Đã khai báo slot Qt cho Character Studio để xử lý lỗi sập khi mở lại. Sprite và Hybrid đạt 240/240 ảnh kỹ thuật. Suite 90/91, đóng khi chạy Godot đạt khi thử riêng. Cần kiểm tra lại shutdown dưới tải, SDXS và mapping Deer. Xem [nghiệm thu Dell](DELL_ACCEPTANCE_51B1.md). Giữ phạm vi 5.1B.1.

# 15/12/2026 · 5.1B.1

Đã triển khai Character & Acting Studio cho Sprite 2D. Các hạng mục sau mới ghi backlog. Chưa mở 5.1B.2 hoặc 5.2.

- Cache-aware Composition Fast Path. Xác minh toàn bộ khóa và dữ liệu nền trước khi khởi động CUDA. Khi tất cả nền hợp lệ, ghép trực tiếp mà không nạp runtime CUDA. Khi thiếu hoặc sai khóa, quay lại quy trình hiện có. Không triển khai persistent GPU worker.
- Backlog 5.2 gồm chỉnh lớp tiền cảnh tùy ý bằng mặt nạ, xử lý chồng lấn phức tạp và khớp hai tay khi trao vật. Cần kiểm kê riêng bộ ảnh nhập sẵn và backend 3D trước khi mở điều khiển tương ứng.

# Trạng thái 15/12/2026 · 5.1A

Đã triển khai lớp kéo trực tiếp, camera theo góc có sẵn, lịch sử và kiểm tra Sprite offline/CUDA. Phạm vi chưa đo gồm Dell, Hybrid GLB RTX và đổi DPI giữa màn hình vật lý. Giữ 5.0.1 Hybrid GLB PARTIAL. Backlog dự kiến cho 5.1B gồm điểm tập trung tùy ý và framing tự do theo từng hướng. Chưa mở 5.1B hoặc 5.2.

# Lộ trình

Phase 5.0.1 đã hoàn tất hardening/UX trên Dell Windows và toàn bộ unit test. 150%/125% được mô phỏng bằng Qt; chuyển DPI vật lý và màn hình khác DPI chưa kiểm tra. RTX 3060 không có trên Dell, nên CUDA/Lightning/Forward+ của Phase 5.0.1 là NOT_TESTED. Không mở Phase 5.1 trong lượt này.

1. **POC CPU offline** — kiểm tra CLI, sprite, mã nhân vật ổn định và xuất PNG ngang/dọc trên Dell.
2. **Đối chứng 3D** — chạy cùng manifest và độ phân giải trên Godot standard, so sánh tổng thời gian, độ nhất quán, bố cục và chi phí thay đạo cụ.
3. **Nền sinh cục bộ** — đối chiếu SDXS/OpenVINO với decoder gốc và TAESD trên CPU. Trên máy RTX 3060, đối chiếu SDXS với SDXL-Lightning bốn bước. Đo nạp lạnh, nền mới, nền tái dùng và giới hạn bộ nhớ.
4. **Sản xuất truyện** — nhập TXT, SRT hoặc JSON, nhập kết quả LLM, tách hồ sơ và trạng thái, điều phối ba profile, lưu project và dựng chọn lọc. Phase 4.2 đã kiểm tra transaction, cache fingerprint, service API, hồi quy Dell và thay đổi mỹ thuật trọng yếu. [Báo cáo 4.2](benchmarks/phase42-rtx3060.json) lưu bằng chứng Dell. Kiểm chứng GPU bổ sung nằm trong báo cáo 5.0.
5. **UI PySide6** — quản lý dự án, Story Director, storyboard, inspector, ảnh nháp, hàng đợi dựng, duyệt, xuất PNG, thư viện và chẩn đoán. Phase 5.0.1 thêm lifecycle guard, legacy adapter, Background Library, fallback review và responsive UI. Xem [nghiệm thu](GUI_ACCEPTANCE_501.md).
6. **Phase 5.1 sau nghiệm thu** — chuẩn bị tiếp theo, chưa bắt đầu: gói phát hành, mở rộng thao tác batch, tiếp tục usability review. Không mở rộng engine chỉ vì mỹ thuật chưa hoàn hảo.

## Phase 4.1 trên Dell

Đã chạy hai truyện 30 cảnh, cả hai hướng, Sprite và Hybrid GLB. Phase 4.2 có thêm contact sheet và regression. Xem [kết quả Dell Phase 4.1](benchmarks/phase41-dell.json), [benchmark Phase 4.2](benchmarks/phase42-rtx3060.json) và [hạn chế mỹ thuật](TASKS.md). Duyệt mù và model có blend shape vẫn là công việc chất lượng sản phẩm, không chặn GUI.

## Việc Phase 4.2 từng để mở

- Chạy benchmark Phase 4.2 trên RTX 3060 với cùng storyboard và asset đã đăng ký: Hybrid Compatibility, Forward+, SDXS CUDA, SDXL-Lightning và hai Hybrid AI, cả ngang/dọc. Ghi cold start, model load, inference, composition, cache, RAM, VRAM, tổng thời gian và sheet trước/sau.
- Tiếp tục duyệt mù khả năng hiểu truyện và tài nguyên rig sản xuất khi sẵn sàng; đây không phải điều kiện mở Phase 5.

## Phase 5.3A.1 — Dell Recovery & CPU Acceptance (2026-12-17)

Đã khôi phục checkpoint RTX `ea85dfa57c6022b3de7fd63a90a347cb77c99ce2` (tree `84279cbc8ce51070943e2676be7459da546afb64`) trên nhánh nghiệm thu cô lập. Full suite có 132 test tổng cộng: 131 PASS, 1 SKIPPED; Storybook CPU offline và Hybrid Compatibility mỗi backend dựng 120 PNG mới. Benchmark tổng hợp đạt 50 ảnh trong 21.52 s ngang và 25.57 s dọc end-to-end.

Nghiệm thu ở trạng thái PARTIAL vì GUI live/DPI vật lý, CPU AI chạy lại và visual regression các profile khác chưa được xác nhận trong lượt này. Lantern Hybrid dùng fallback capability rig có cảnh báo. Không bắt đầu Phase 5.3B, Persistent AI Worker hoặc Story Director Lite. Chi tiết: [DELL_CPU_ACCEPTANCE.md](DELL_CPU_ACCEPTANCE.md).

## Dell Final Closure · 17/12/2026

Checkpoint closure bắt đầu từ f7731c8 đã chuẩn hóa ở workspace chính. Giữ CPU AI optional; thiếu dependency metadata không chặn Sprite/Hybrid offline. Các phép GUI studios/Fast Path L1–L3 live còn lại là backlog nghiệm thu, không thay đổi kiến trúc.

Story Director Lite ở trạng thái khảo sát trong `STORY_DIRECTOR_NEXT.md`. Chờ review của người dùng trước khi lập pha triển khai. Không mở Persistent AI Worker, Hybrid Premium hay Production Workflow.
