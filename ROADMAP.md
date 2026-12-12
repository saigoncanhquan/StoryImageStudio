# Lộ trình

Một source dùng trên Dell và RTX. Phase 4 cung cấp dịch vụ và CLI để biên tập, kiểm tra và dựng từng cảnh. Core Phase 4.2 đã sẵn sàng để mở Phase 5 PySide6; nghiệm thu RTX 3060 Phase 4.2 tiếp tục trên máy có card mà không chặn GUI.

1. **POC CPU offline** — kiểm tra CLI, sprite, mã nhân vật ổn định và xuất PNG ngang/dọc trên Dell.
2. **Đối chứng 3D** — chạy cùng manifest và độ phân giải trên Godot standard, so sánh tổng thời gian, độ nhất quán, bố cục và chi phí thay đạo cụ.
3. **Nền sinh cục bộ** — đối chiếu SDXS/OpenVINO với decoder gốc và TAESD trên CPU. Trên máy RTX 3060, đối chiếu SDXS với SDXL-Lightning bốn bước. Đo nạp lạnh, nền mới, nền tái dùng và giới hạn bộ nhớ.
4. **Sản xuất truyện** — nhập TXT, SRT hoặc JSON, nhập kết quả LLM, tách hồ sơ và trạng thái, điều phối ba profile, lưu project và dựng chọn lọc. Phase 4.2 đã kiểm tra transaction, cache fingerprint, service API, hồi quy Dell và thay đổi mỹ thuật trọng yếu. Xem [trạng thái Phase 4.2](TASKS.md#trạng-thái-hiện-tại) và [benchmark RTX 3060](benchmarks/phase42-rtx3060.json); RTX 3060 Phase 4.2 còn chờ máy phù hợp.
5. **UI PySide6** — bắt đầu từ dịch vụ Project và RenderService; dựng/nhập model chạy ngoài luồng UI. UI phải hiện giới hạn ba diễn viên mỗi cảnh và không tải model khi mở project. Ba production styles: Storybook 2D, Cartoon 3D và Nature Low-poly.

## Phase 4.1 trên Dell

Đã chạy hai truyện 30 cảnh, cả hai hướng, Sprite và Hybrid GLB. Phase 4.2 có thêm contact sheet và regression. Xem [kết quả Dell Phase 4.1](benchmarks/phase41-dell.json), [benchmark Phase 4.2](benchmarks/phase42-rtx3060.json) và [hạn chế mỹ thuật](TASKS.md). Duyệt mù và model có blend shape vẫn là công việc chất lượng sản phẩm, không chặn GUI.

## Việc cần kiểm chứng tiếp

- Chạy benchmark Phase 4.2 trên RTX 3060 với cùng storyboard và asset đã đăng ký: Hybrid Compatibility, Forward+, SDXS CUDA, SDXL-Lightning và hai Hybrid AI, cả ngang/dọc. Ghi cold start, model load, inference, composition, cache, RAM, VRAM, tổng thời gian và sheet trước/sau.
- Tiếp tục duyệt mù khả năng hiểu truyện và tài nguyên rig sản xuất khi sẵn sàng; đây không phải điều kiện mở Phase 5.
