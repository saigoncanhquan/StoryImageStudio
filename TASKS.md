# Trạng thái ngày 11/12/2026

## Nghiệm thu CPU AI ngày 12/12/2026

- [x] Hai wheel được cài bằng subprocess riêng với `PIP_CONFIG_FILE=NUL`, `--no-index` và `--no-deps`. Pip user dùng `global.target=D:/pip_packages` đã được vô hiệu trong lần cài. Transformers 5.15.1 và Hub 1.33.0 import từ venv. Tokenizers 0.22.2 dùng qua cấu hình cục bộ chỉ ưu tiên package đó. PyTorch global vẫn là bản CPU 2.14.0. `include-system-site-packages` giữ giá trị true và `pip check` sạch.
- [x] Chạy Optimum Intel offline với SDXS PNDM một bước. Lưu 20 PNG RGB 512×512, một bản upscale/crop 1920×1080 và contact sheet. Kiểm tra đầu ra hữu hạn trước khi xuất PNG. Khi xem ảnh, một số nền có vật thể phụ do model tự sinh, chẳng hạn hai nguồn sáng trên bầu trời.
- [x] Warm inference theo cấu hình auto, 1, 2 và 4 thread lần lượt là 11,77, 36,93, 19,31 và 11,54 giây ở prompt warm của mỗi lượt thử. Dùng 4 thread cho lô chính. Mốc 1/5/10/20 nền cộng dồn lần lượt là 58,99/107,10/166,81/284,33 giây. Đỉnh RSS lấy mẫu của lô chính là 7,35 GiB. VAE decoder chiếm 190,17 giây trên 235,77 giây inference.
- [x] Compile cache SDXS tạo bốn blob. Compile có ghi cache lần đầu là 16,18 giây và lần dùng lại là 3,78 giây. Lượt dùng lại chạy trong cùng tiến trình đã import runtime nên không so trực tiếp thời gian khởi động đầu-cuối với cold start.
- [x] Hybrid 2.5D xuất 50 ảnh Full HD với 10 nền SDXS trong 220,98 giây khi cache PNG trống và 66,91 giây khi cache đủ 10 nền. Hai lô không báo lỗi PNG. Lô đầu sinh nền trong 116,76 giây và tái sử dụng compiled cache cho cả ba thành phần. Lô sau dùng 10/10 PNG đã lưu và thời gian suy luận bằng 0.
- [ ] Kiểm tra backend SD15-LCM IR phẳng và hồi quy sau khi các lệnh nghiệm thu hoàn tất.

## Tái sử dụng Python ngày 12/12/2026

- [x] Kiểm kê Python từ launcher, PATH, uv và các venv của StoryImageStudio, AI_Shared, temp_LongTieng và temp_VoiceStudio. Báo cáo cục bộ ở `runtime-data/path-review/python/inventory.json`.
- [x] Venv dự án tại `runtime-data/path-review/python/.venv` kế thừa Python 3.13.6. Đã chạy Sprite trực tiếp và kiểm tra CLI gọi từ Python 3.10 thiếu Pillow tự chuyển sang venv để xuất PNG. Package native đang dùng lại gồm torch 2.14.0+cpu, torchvision 0.29.0+cpu, NumPy 2.4.4, Pillow 12.2.0 và SciPy 1.18.1.
- [x] Python 3.13 hiện đọc được OpenVINO 2026.5.1, Diffusers 0.43.0 và Optimum Intel 2.4.0 từ D:/pip_packages, cập nhật trạng thái runtime thiếu của lượt trước. OpenVINO đã chạy đồ thị thử và text encoder SDXS cục bộ trên CPU. Text encoder compile khoảng 3,00 giây và xử lý một prompt khoảng 0,84 giây. Lần thử này chỉ đo thành phần text encoder.
- [x] Đã thay thế kết quả tạm thời về xung đột OpenVINO. Hai wheel Transformers 5.15.1 và Hub 1.33.0 đã cài offline vào venv. Tái sử dụng Tokenizers 0.22.2 qua cấu hình chỉ trong venv. Pip check sạch, đã sinh được ảnh SDXS RGB 512×512 offline.
- [ ] Hai venv Python 3.10 dành cho audio có torch 2.7.1+cu128 nhưng CUDA không khả dụng trên Dell và Diffusers lỗi import với Transformers hiện tại. Giữ các môi trường đó nguyên trạng. Thử profile CUDA trên máy có RTX 3060 khi có phần cứng.

## Kiểm kê model CPU ngày 12/12/2026

- [x] Cấu hình cục bộ nhận runtime-data/path-review. Hai thư mục models/cpu/sdxs và models/cpu/sd15-lcm-int8 đã được dò theo tên ngắn, hiện nằm ngoài danh sách tệp Git theo dõi.
- [x] SDXS revision f6cacf7a521e8801904f821bafa9dec7e4d10594 có 23 tệp, 3.014.402.207 byte. SD15-LCM revision 2601cbedab7372b644c2411ec5cb2f8154e6a137 có 17 tệp, 4.171.661.677 byte. Tất cả khớp kích thước và SHA-256 hoặc Git blob SHA-1 theo metadata snapshot cục bộ. Đọc được XML, các tham chiếu offset và size kiểm tra đều nằm trong tệp trọng số.
- [x] Windows 10 x64 build 19045 và AVX2 được xác nhận tại máy. OpenVINO 2024.6 công bố hỗ trợ Windows 10 x64 và Intel Core thế hệ 6–14. [Yêu cầu hệ thống OpenVINO 2024](https://docs.openvino.ai/2024/about-openvino/release-notes-openvino/system-requirements.html)
- [x] Đã thay thế trạng thái thiếu runtime cũ. Venv Python 3.13 kế thừa OpenVINO, Optimum Intel và Diffusers đã chạy được SDXS offline.
- [x] SDXS đã chạy với Optimum. Đã bổ sung đường nạp trực tiếp SD15-LCM IR phẳng, theo lịch khuếch tán của model nguồn. Kết quả chạy nằm ở phần nghiệm thu CPU AI. [Scheduler model nguồn](https://huggingface.co/SimianLuo/LCM_Dreamshaper_v7/blob/main/scheduler/scheduler_config.json)

## Tách source và dữ liệu runtime

- [x] Tập trung phân giải đường dẫn trong PathManager. Ưu tiên biến môi trường, cấu hình cá nhân, rồi mặc định thư mục cạnh source. Giữ đọc tương thích cho model, tài nguyên, Godot portable và cache cũ.
- [x] Chạy doctor với đường dẫn mặc định và tùy chỉnh. Dell i5-7500T, Intel HD 630 và Godot 4.8 portable được nhận diện. Bản PyTorch đang dùng trên Dell là CPU. Checkpoint AI được bổ sung và kiểm kê trong phần ngày 12/12.
- [x] Tạo đủ 10 thư mục runtime trong cấu hình thử `runtime-data/path-review`. Kiểm tra ba unit test PathManager. Xác minh 50 PNG Phase 1 giống từng byte. Lô Sprite dọc, Godot ngang và Hybrid ngang đều xuất đủ 50 ảnh, kèm manifest. Các lô lần lượt ghi 6,38 giây, 29,27 giây và 23,41 giây wall-clock CLI trong lượt hồi quy. Các số đo Phase 1 và Phase 2 tiếp tục lưu nguyên trong benchmarks.
- [x] Kiểm toán `git ls-files --stage`, `git ls-files -ci --exclude-standard`, `git status --short` và `git check-ignore`. Index trống, các tệp runtime mẫu được ignore và danh sách tệp chưa theo dõi chỉ gồm mã, test, storyboard, metadata, tài liệu và script. Giữ index và kho GitHub nguyên trạng.
- [ ] Phiên chỉ được ghi trong workspace nên Windows từ chối tạo `D:\StoryImageStudioData`. Chạy `python studio.py doctor` khi tài khoản có quyền tạo thư mục ở ổ D, hoặc cấu hình runtime ở vị trí khác có quyền ghi.
- [ ] Kiểm tra doctor, CUDA và model GPU trên máy RTX 3060 thực tế. Xác minh pipeline OpenVINO khi đã có snapshot tương thích.

## Phase 2 — Core và lô 50 cảnh

- [x] Storyboard mới có 50 mô tả tình tiết, ba nhân vật, 10 bối cảnh, 27 ID đạo cụ và năm góc máy. Cả ba đường dựng dùng cùng storyboard và đều ghi output-manifest.json.
- [x] Kiểm tra hồi quy 50 PNG từ lệnh Sprite cũ. Tất cả giống từng byte so với lô tham chiếu Phase 1. Giữ ảnh ngang và dọc.
- [x] Tự phát hiện Godot 4.8 portable trong tools/godot. Chạy thật bằng Compatibility qua ANGLE trên Intel HD 630. Chạy một Godot worker cho cả lô.
- [x] Ghép nhân vật chính RGBA từ Godot với hai sprite và nền offline. Xuất atlas, ba contact sheet ngang và một contact sheet dọc.
- [x] Smoke test nạp tệp glTF cục bộ với mesh kỹ thuật, xuất một lớp RGBA và atlas thành công. Rig và clip animation trên tài nguyên sản xuất vẫn chờ kiểm thử.
- [x] Kiểm tra báo lỗi thiếu snapshot trong Phase 2. Trạng thái lúc đó được thay thế bằng hai snapshot cục bộ và phần nghiệm thu CPU AI.
- [ ] Suy luận thật SDXS-512-0.9 và SD15-LCM INT8, đo lô cache lạnh và cache ấm. Xác nhận phiên bản runtime, scheduler và khả năng chạy trên i5 thế hệ 7.
- [ ] Nhập ba nhân vật có rig và animation, xác minh clip/frame, hiệu chỉnh chất lượng và đo lại. Các hình học và sprite hiện tại dùng để kiểm chứng đường dựng. Tài nguyên sản xuất cần động tác và biểu cảm rõ ràng, đạo cụ phân biệt được bằng hình ảnh, nội cảnh/ngoại cảnh riêng và tương tác có chủ đích.
- [ ] Xác minh Forward+ và fallback trên máy có RTX 3060. Đo VRAM. Các phép đo CPU/iGPU hiện tại không có số VRAM.
- [ ] Hoàn thiện đạo diễn theo hành động, continuity tự động, parallax nhiều lớp và kiểm thử chất lượng ảnh AI sau upscale. Hoãn UI đến khi đã kiểm chứng core và chất lượng sản xuất.

| Lô đo thật | Wall-clock CLI đến hết xác minh PNG | Đỉnh RSS lấy mẫu | Lỗi ảnh |
|---|---:|---:|---:|
| Sprite, 50 ảnh 1920×1080 | 7,623 s | 266,2 MiB | 0/50 |
| Godot, 50 ảnh 1920×1080 | 30,730 s | 333,5 MiB | 0/50 |
| 2.5D, nền offline, 50 ảnh 1920×1080 | 24,319 s | 271,8 MiB | 0/50 |
| Sprite + nền AI | Chưa đo | — | — |
| 2.5D + nền AI | Chưa đo | — | — |

Các lô ngang chạy nối tiếp. Đo wall-clock bên trong CLI gồm kiểm tra dependency và kiểm tra toàn bộ PNG, chưa tính khởi động interpreter hoặc xuất contact sheet. Đỉnh RSS là giá trị lấy mẫu, có thể thấp hơn đỉnh tức thời. Worker Godot tính riêng thời gian dựng/đọc texture và ghi PNG, tổng thời gian còn gồm khởi động và các bước điều phối. Lô Sprite dọc 50 ảnh cũng đạt đủ 50 ảnh, đo trong lúc lô Godot đầu tiên chạy nên lưu riêng. Xem [số liệu gốc](benchmarks/phase2-dell-7450.json).

### Duyệt ảnh

Các thumbnail giữ được màu khăn và hình dáng nhận diện. Khác biệt góc máy rõ hơn ở Godot, trong khi Sprite chủ yếu thay kích thước và độ nghiêng. Hậu cảnh Godot còn lặp và hai cảnh đầu/cuối của mỗi địa điểm thiếu vật thể đặc trưng. Nhiều hành động mới có trong caption, biểu cảm nhìn khó phân biệt ở khung rộng, các nhân vật thường đứng cùng hàng. Bản 2.5D có chênh lệch ánh sáng và chất liệu giữa nhân vật 3D và sprite. Không thấy chồng lấn nghiêm trọng trong các mẫu đã xem. Chưa có cơ sở duyệt upscale AI.

## Đã kiểm chứng trên máy

- [x] Workspace ban đầu chỉ có .git, nhánh master chưa có commit. origin trỏ tới saigoncanhquan/StoryImageStudio.
- [x] Registry nhận diện Dell OptiPlex 7450 AIO, Core i5-7500T 2,70 GHz và Intel HD Graphics 630. Win32 GlobalMemoryStatusEx báo tổng RAM vật lý hệ điều hành nhìn thấy 31,70 GiB. Windows build 19045. CIM bị hạn chế quyền trong phiên này.
- [x] Python 3.13.6, Pillow 12.2.0, torch 2.14.0+cpu. Kiểm tra torch.cuda.is_available() trả False. Hệ thống có PySide6; OpenVINO và Diffusers chưa có trong interpreter đang dùng.
- [x] Đối chiếu năm repo, model card, giấy phép từng gói tài nguyên trong ARCHITECTURE.md.
- [x] Dựng năm cảnh có cáo, thỏ và gấu từ cùng hồ sơ, xuất lô ngang/dọc. Đọc lại toàn bộ PNG. Hai lô 50 ảnh bật/tắt cache cho 50 cặp tệp giống từng byte. Đã xem trực tiếp một cảnh đủ ba nhân vật.
- [x] Kiểm tra nhập bộ nền PNG ngoài trên năm cảnh, từ chối ID nhân vật ngoài danh mục, chạy compileall và trợ giúp CLI.

## Kết quả đo

Mỗi dòng là một lần chạy thực trên Dell. Tính từ trước khi chuẩn bị nền đến khi ghi xong ảnh cuối. Thời gian đọc kiểm tra PNG, khởi động Python và biên tập kịch bản nằm ngoài phép đo. Ba bối cảnh tạo bằng Pillow. Cùng truyện năm cảnh với nhiều vị trí nhân vật.

| Lệnh sau python studio.py | Kích thước | Ảnh khác nhau | Thời gian | Thư mục trong outputs |
|---|---|---:|---:|---|
| sprite --count 50 --no-cache | 1920×1080 | 50 | 3,438 s | sprite-20261211-225650-e47a0901 |
| sprite --count 50 | 1920×1080 | 50 | 2,363 s | sprite-20261211-225656-6daa2144 |
| sprite --count 30 --portrait | 1080×1920 | 30 | 1,400 s | sprite-20261211-225700-7b53c7e9 |

Cache giảm khoảng 31% thời gian dựng và ghi trong cặp đo ngang. Giữ cache theo lô. Chưa đủ dữ liệu để xếp hạng Godot, OpenVINO hay CUDA.

Các số đo gốc từ benchmark.json đã được tập hợp trong [benchmarks/dell-7450.json](benchmarks/dell-7450.json).

## Trạng thái Git

Các tệp hiện nằm trong workspace. Phiên này chỉ có quyền đọc .git, nên git add bị từ chối khi tạo .git/index.lock. Chưa có commit hoặc push. Script tools/Enable-Pull.ps1 dành cho máy nhận đã clone và có upstream; đã kiểm tra cú pháp PowerShell. Cần kiểm tra tác vụ thực tế sau lần pull đầu tiên trên máy nhận.

## Bàn giao Phase 1

- [ ] **Godot.** Đã viết project 4.x Compatibility và CLI. Lệnh chuẩn là `python studio.py godot --count 50 --godot ĐƯỜNG_DẪN_EXE`. Cần Godot 4 standard bản Windows x64, có thể đặt bản portable trong tools/bin. Trong phiên hiện tại lệnh không tìm được executable và proxy từ chối tải bản 4.4.1 từ kho chính thức. Chạy smoke một ảnh trước, sau đó 50 ngang, 30 dọc và đối chiếu cảnh với Sprite. Lưu phiên bản, tên adapter, thời gian và kết quả xem ảnh.
- [x] **CPU AI.** Bàn giao cũ được thay thế bằng phần nghiệm thu SDXS và IR phẳng. Các phép đo dùng VAE cục bộ của snapshot.
- [ ] **RTX 3060.** Trên máy có CUDA PyTorch, chạy cùng ba nền bằng SDXS và Lightning bốn bước, đo thời gian, đỉnh VRAM, kiểm tra chất lượng. Chọn backend theo kết quả trên 12 GB.
- [ ] **Nội dung.** Thử truyện thật có 30–50 tình tiết, so dáng, biểu cảm, trang phục và bố cục. POC hiện dùng nhân vật hình học, danh tính và khăn cố định.
- [ ] **Đồng bộ.** Đã cấu hình origin. Kiểm tra nhánh mặc định và lịch sử GitHub khi fetch được. Đồng bộ qua nhánh phù hợp trước khi cài lịch pull trên máy nhận. Proxy phiên này chặn cả git ls-remote.
- [ ] **Engine C và UI.** Chờ kết quả hai engine và lô truyện thật theo ROADMAP.md.
