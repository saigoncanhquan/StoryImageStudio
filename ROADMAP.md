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
