# 5.3B · Thiết kế để thảo luận

Chưa triển khai. Quyết định mở phase thuộc người dùng. Thiết kế chỉ nhắm chi phí lặp khi thực sự thiếu nền CUDA.

## Hiện trạng và quyền sở hữu

RenderService xếp hàng một tác vụ mỗi dịch vụ. Project.render giữ writer_lock, tạo input.json và thư mục theo job, rồi RenderJob.run tạo Python tạm dừng trên Windows, gắn Job Object và mới cho chạy. Worker ghi progress.txt, benchmark.json và output-manifest.json. GUI nhận sự kiện qua hàng đợi và bỏ callback lỗi thời. Sau khi xác minh, tiến trình cha mới cập nhật project. CudaImageEngine hiện sống trong generate và được đóng cuối lượt. L0 không tạo worker, L1/L2 vẫn tạo worker ghép. Background cache hit không cần một dịch vụ GPU thường trú.

## Đề xuất

1. Để worker hiện nay kiểm tra fingerprint và đọc nền trước. Bỏ qua dịch vụ khi Sprite offline, Hybrid offline hoặc đủ nền, kể cả lúc chưa từng khởi tạo CUDA. GUI và Godot không import torch. Chỉ trình điều phối ứng dụng được yêu cầu mở dịch vụ khi thật sự thiếu nền.
2. Trình điều phối sở hữu một tiến trình GPU theo phiên ứng dụng, một yêu cầu chạy tại một thời điểm và tối đa một pipeline nặng. Khóa theo adapter để tránh hai phiên cùng tự giữ model. Mỗi job tiếp tục có cây tiến trình riêng. Dịch vụ GPU có Job Object riêng do cha giữ, tạo suspended, gắn trước resume, kill-on-job-close, không cho kế thừa handle. Không đưa dịch vụ dùng chung vào cây của job đang chờ.
3. Kênh cục bộ riêng theo phiên, ưu tiên pipe có ACL theo tài khoản, nonce và bắt tay phiên bản. Khung JSON UTF-8 có độ dài, giới hạn kích thước và trường hợp lệ. Không pickle, không đường dẫn tùy ý, không chạy lệnh do client cung cấp. Dữ liệu ảnh đi qua staging riêng job. Dịch vụ không được ghi project.json hay thay PNG đã duyệt.
4. Worker gửi NEED với phiên, job_id, revision, generation, request_id, deadline, profile, model hash, cấu hình, seed, prompt, kích thước và danh sách khóa thiếu. Cha trả ACK hoặc BUSY. Dịch vụ phát READY, STAGE, HEARTBEAT, RESULT (tên tương đối, kích thước, SHA) hoặc ERROR. CANCEL, RELEASE và SHUTDOWN có ACK. Cha từ chối ID lạ, kết quả trùng, quá hạn hoặc khác revision. Kiểm tra path, symlink, mode, CRC và SHA rồi mới cho worker xuất bản cache nguyên tử. Retry chỉ yêu cầu chưa được xác nhận. Không chuyển model hoặc giảm chất lượng âm thầm.

## Trạng thái và lỗi

| Trạng thái | Sự kiện | Chuyển tiếp và hành động |
|---|---|---|
| STOPPED | thiếu nền, CUDA phù hợp | STARTING, tạo và kiểm tra handshake |
| STARTING | READY | EMPTY, xác minh lại interpreter và GPU |
| EMPTY | yêu cầu hợp lệ | LOADING, kiểm SHA và VRAM trống |
| LOADING | đã nạp | RESIDENT, ghi riêng thời gian import và load |
| RESIDENT | cùng model | RUNNING, chạy tuần tự theo microbatch |
| RUNNING | đã xác minh kết quả | RESIDENT, đặt lại đồng hồ idle |
| RESIDENT | đổi model hoặc hết hạn | EVICTING, xóa tham chiếu, đồng bộ stream, thu gom, empty_cache và đo lại |
| EVICTING | đã giải phóng | EMPTY hoặc STOPPED, nếu VRAM chưa giải phóng thì kết thúc cây riêng trước khi tải model khác |
| LOADING / RUNNING | cancel, timeout, chuyển project | CANCELLING, hủy token trước, chặn publish, chờ ranh giới batch |
| Bất kỳ | lỗi pipe, crash, treo, OOM kéo dài | FAILED, kết thúc đúng cây, xác nhận PID và bộ nhớ, báo lỗi có thể resume |
| Bất kỳ | đóng ứng dụng | DRAINING, ngừng nhận job, hủy công việc, đợi hữu hạn ngoài Qt rồi STOPPED |

Đề xuất thử idle 30/120 giây. Giới hạn tải phải dựa trên P95 cold thực đo, không dùng timeout của preview. Heartbeat không thay thế deadline. Khi kernel không ngắt được, hết thời gian ân hạn thì đóng Job Object dịch vụ và chờ PID biến mất. Không diệt theo tên tiến trình. Theo dõi allocated, reserved, free, peak và số đo driver trước/sau. OOM thử giảm batch như hiện hành, ghi cấu hình thật. Sau lỗi chỉ tự khởi động lại tối đa một lần khi chưa publish. Không phục hồi ghi dở. Nếu không có CUDA, giữ offline và cơ chế chọn backend hiện tại. Dell không được tạo dịch vụ hay tự chạy CPU AI. DELL_NOT_TESTED.

## Phạm vi, nghiệm thu và rollback

Điểm tích hợp dự kiến gồm story_engine/jobs.py (sở hữu phiên, IPC), project.py (token/revision), studio.py (miss), gpu_ai.py (vòng đời engine), python_runtime.py (chọn interpreter), GUI controller (sự kiện và đóng). Không thay renderer hoặc định dạng project. Bật qua cờ mặc định tắt. Tắt cờ, drain rồi dùng đường chạy một lần hiện tại với cùng cache đã xác minh.

| Kịch bản | Số đo và điều kiện chấp nhận đề xuất |
|---|---|
| L0, ghép RGBA, offline, đủ nền | 0 lần khởi động dịch vụ, 0 load, 0 inference |
| SDXS và Lightning, 1/5/30 nền, lạnh và nóng | ≥3 lượt, min/median/max, import/load/inference/IPC/PNG tách biệt, cùng cấu hình và batch, RGB khớp đường một lần khi deterministic |
| Đổi model liên tiếp, idle, OOM | Không bao giờ đồng thời hai model nặng, xác minh bộ nhớ theo PID, peak không tăng dần qua 10 vòng |
| Hủy lúc nạp và chạy, thoát, mất pipe, project switch | Không PID mồ côi, không kết quả cũ được nhận, lock và orientation còn nguyên, resume được |
| Hỏng manifest, disk full mô phỏng, callback lặp | Từ chối artifact sai, giữ bản tốt, không treo GUI |

Rủi ro lớn nhất là tranh VRAM với Godot, thời gian hủy kernel, khác biệt theo batch thực và quyền ghi nhầm phiên. Chỉ đề xuất bật nếu phép đo lặp trên RTX chứng minh lợi ích khi miss, không phát sinh chi phí khởi động trên đường hit và qua đủ kiểm thử sự cố.
