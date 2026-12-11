# Kiến trúc StoryImageStudio

## Ranh giới source và runtime

PathManager xác định gốc source từ vị trí mã nguồn và mặc định tìm thư mục StoryImageStudioData bên cạnh. Biến môi trường ưu tiên cao hơn config.local.json. Cấu trúc runtime gồm models/cpu, models/gpu, assets theo bốn nhóm, tools/godot, downloads, cache và outputs. Lệnh doctor tạo cây thư mục khi quyền ghi cho phép và báo từng đường dẫn nếu thiếu.

Thiết lập rõ trong lệnh chạy được ưu tiên. Snapshot và Godot dò runtime rồi workspace cũ, asset kiểm tra đường dẫn theo storyboard trước khi dò thư viện runtime. Cache nền mới ghi vào cache/backgrounds theo mặc định. Godot worker dùng cache/godot làm gốc dữ liệu người dùng, riêng lệnh có --output đặt dữ liệu worker trong thư mục lô. Đầu ra mặc định ghi vào runtime mới, các lô cũ vẫn đọc trực tiếp tại vị trí cũ. DOWNLOADS.json giữ metadata Godot và model ngoài Git blob dung lượng lớn.

## Core Phase 2

Storyboard mở rộng trong examples/production.json chứa cast, environments, props, camera, ánh sáng, placement và trạng thái mô tả theo từng cảnh. CLI giữ đường dựng Sprite cũ cho storyboard Phase 1. Storyboard mở rộng dùng production.py cho bố cục 2D. Godot nhận cùng job JSON và dựng trong một worker. Hybrid chọn actor đầu tiên từ lớp RGBA Godot, crop alpha và đặt cùng các sprite trong một hệ tọa độ bố cục. Bản hybrid hiện không xuất độ sâu vật lý.

backgrounds.py điều phối hai profile CPU trong cpu_ai.py. SDXS dùng Optimum Intel với scheduler của snapshot; SD15-LCM IR phẳng dùng OpenVINO Runtime và LCMScheduler. Cache khóa theo nội dung checkpoint, phiên bản runtime, profile, thread, prompt và seed. PNG cache chứa ảnh RGB 512×512 trước khi crop theo tỷ lệ đích. Chỉ khởi tạo pipeline ở lần cache miss đầu tiên và tái dùng embedding theo prompt trong cùng pipeline. Cache native OpenVINO nằm dưới cache/openvino và persist theo cấu hình thread. make_plates.py tiếp tục là CLI độc lập và dùng chung CPU engine ở profile openvino.

## Luồng dữ liệu

`examples/beacon.json` chứa danh mục nhân vật và các cảnh theo thứ tự truyện. Mỗi cảnh chọn bối cảnh, nhân vật từ trái sang phải và đạo cụ. Trường caption mô tả cảnh cho người biên tập. Nếu yêu cầu nhiều khung hơn số cảnh, CLI phân bổ khung liên tiếp cho từng cảnh và thay đổi vị trí nhẹ theo chỉ số khung. Để minh họa 50 tình tiết riêng, soạn 50 mục shots.

`studio.py` kiểm tra hồ sơ, ghi job.json, gọi một renderer cho cả lô, rồi đọc giải mã từng PNG. Thư mục xuất riêng theo lần chạy giúp giữ lô lỗi để chẩn đoán. benchmark.json chỉ được ghi sau khi đã kiểm tra số ảnh dự kiến, định dạng, kích thước và độ sáng có biến thiên. SHA-256 của pixel dùng để đếm số khung khác nhau. Việc kiểm tra chất lượng hội họa cần xem ảnh.

## Engine A

Pillow vẽ nền gồm các lớp phong cảnh và ghép sprite RGBA với hình tai, màu lông, khăn cố định. Cache theo kích thước, góc lật và hồ sơ nhân vật. Có thể thay nền bằng ảnh PNG qua --plates. Bản demo dùng toàn bộ hình tự dựng.

`make_plates.py` là bước tùy chọn chạy một lần cho ba bối cảnh. Nạp snapshot cục bộ, tắt truy cập Hub, dùng seed cố định. Profile sdxs chạy một bước, CFG 0. Profile openvino cần IR cho Stable Diffusion. Profile lightning4 cần pipeline SDXL đã ghép UNet Lightning bốn bước, scheduler Euler trailing. Nhánh PyTorch chọn thiết bị CUDA có nhiều VRAM nhất khi khả dụng. Core sprite độc lập với torch. Các profile suy luận đang chờ xác nhận bằng trọng số thật.

## Engine B và C ở Phase 1

Godot 4 standard dùng Compatibility, camera trực giao, SubViewport độc lập và vật liệu dùng lại. Mesh nhân vật được tạo từ cùng hồ sơ với Sprite. Mỗi cảnh dựng đạo cụ, thay ánh sáng nền và chờ frame_post_draw trước khi đọc texture về PNG. Chạy trong phiên desktop có ngữ cảnh đồ họa. Lô 3D có tính thời gian khởi động tiến trình Godot.

Engine C dự kiến xuất lớp nhân vật RGBA và lớp chiều sâu từ Godot để ghép nền đã cache. Hiện POC B xuất ảnh cảnh hoàn chỉnh. Chưa triển khai C hoặc UI.

## Các nguồn đã đối chiếu

| Thành phần | Giấy phép được nguồn công bố | Khả năng áp dụng |
|---|---|---|
| [FastSD CPU](https://github.com/rupeshs/fastsdcpu) | MIT cho mã | Upstream có Windows, SDXS-512, OpenVINO và TAESD. Benchmark được công bố dùng i7-12700. Máy i5 cần đo riêng. |
| [SDXS](https://github.com/IDKiro/sdxs) và [SDXS-512-0.9](https://huggingface.co/IDKiro/sdxs-512-0.9) | Mã Apache-2.0, checkpoint OpenRAIL++ | Ứng viên tạo nền ở 512 px, một bước. Kiểm tra mất chi tiết khi crop sang 16:9 hoặc 9:16. |
| [Bản IR SDXS](https://huggingface.co/rupeshs/sdxs-512-0.9-openvino/tree/main) và [Optimum Intel](https://huggingface.co/docs/optimum-intel/openvino/inference) | Model card IR ghi OpenRAIL++ | Kiểm tra tokenizer, scheduler, decoder và phiên bản Optimum Intel khớp snapshot trước khi chốt môi trường. |
| [TAESD](https://github.com/madebyollin/taesd) | MIT | Chọn decoder theo họ latent. TAESD cho SD1/2, TAESDXL cho SDXL. So sánh độ sắc và màu với decoder đi cùng model. |
| [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) | MIT cho mã | Có backend Windows CPU, CUDA, Vulkan và định dạng GGUF. Ứng viên thay thế khi chi phí RAM hoặc thời gian nạp Python quá cao. Phải thử đúng kiến trúc checkpoint. |
| [Godot](https://github.com/godotengine/godot) | MIT | POC dùng GDScript, bản standard và OpenGL Compatibility. |
| [SDXL-Lightning](https://huggingface.co/ByteDance/SDXL-Lightning) | OpenRAIL++ cho trọng số | Đánh giá trên RTX 3060 12 GB với SDXL base và đúng checkpoint bốn bước. Ghi cả đỉnh VRAM trước khi chọn mặc định. |

Các gói cụ thể có trang tác giả ghi CC0 gồm [Quaternius Farm Animal](https://quaternius.com/packs/farmanimal.html), [Kenney Nature Kit](https://kenney.nl/assets/nature-kit) và [KayKit Adventurers bản miễn phí](https://kaylousberg.itch.io/kaykit-adventurers). Khi nhập gói, giữ license đi kèm, nguồn và phiên bản. Các gói này chưa được đưa vào repo.
