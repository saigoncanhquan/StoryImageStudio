# StoryImageStudio

## Source và dữ liệu runtime

Source dùng Git tại `D:\StoryImageStudio`. Godot portable, model, tài nguyên nhập, cache và các ảnh render mới dùng `D:\StoryImageStudioData` theo mặc định. Để tạo thư mục và kiểm tra trước khi render, chạy `python studio.py doctor`.

Thứ tự xác định runtime là `STORYIMAGESTUDIO_DATA_DIR`, trường `data_dir` trong `config.local.json` ở gốc source, rồi thư mục `StoryImageStudioData` cạnh source. Đường dẫn tương đối tính từ gốc source. Ví dụ thử runtime tùy chỉnh trong PowerShell.

```powershell
$env:STORYIMAGESTUDIO_DATA_DIR = 'E:\StoryImageStudioData'
python studio.py doctor
python studio.py sprite --story examples/production.json
```

Hoặc tạo `config.local.json` với nội dung `{"data_dir":"E:/StoryImageStudioData"}`. Các cờ `--output`, `--godot`, `--model` vẫn dùng được. Godot, snapshot, tài nguyên tham chiếu và nền cache cũ được dò tại workspace khi cần. Ảnh cũ vẫn ở thư mục đầu ra của lần chạy trước.

Khi đồng bộ, chỉ đưa mã, test, storyboard mẫu, manifest, tài liệu, script và benchmark JSON vào Git. Đặt tệp tải xuống trong runtime và bỏ cấu hình cá nhân ngoài index. Các tệp đã theo dõi cần kiểm tra bằng `git ls-files` và `git status` vì quy tắc ignore chỉ áp dụng cho tệp chưa được theo dõi. [Danh mục tải và dung lượng](DOWNLOADS.md)

## Phase 2

```powershell
python dependencies.py
python studio.py sprite --story examples/production.json
python studio.py godot --story examples/production.json
python studio.py hybrid --story examples/production.json --atlas
python studio.py sprite --story examples/production.json --ai sdxs
python studio.py sprite --story examples/production.json --ai lcm
```

Thêm `--portrait` cho 1080×1920. Mỗi lô mới có job.json, output-manifest.json, benchmark.json và contact-sheet.jpg. `--atlas` xuất thêm sprite-sheet.png từ các lớp RGBA Godot. Muốn lấy một chuỗi tư thế của một nhân vật, liệt kê nhân vật đó làm actor đầu tiên trong các shot với animation_frame tương ứng. Cài psutil tùy chọn để đo RSS.

Godot tự tìm qua PATH hoặc tools/godot. Dùng `--godot` hoặc GODOT_BIN để chỉ định tệp. Dùng `--renderer forward_plus` để thử Forward+ với fallback về Compatibility. `--model` nhận thư mục snapshot OpenVINO tải sẵn; `dependencies.py` in URL, tên tệp còn thiếu và thư mục mặc định. Hai lệnh AI chỉ chạy với runtime và checkpoint cục bộ đầy đủ.

Để dùng tài nguyên tải thủ công, đặt đường dẫn tương đối với storyboard. Hồ sơ cast nhận `model` GLB/GLTF và `sprites` ánh xạ `pose` hoặc `pose:expression` sang PNG. Environment và prop nhận `image` PNG. Với Godot, đặt `animation` và `animation_frame` ở placement. Frame quy đổi theo 30 FPS. Ghi tác giả, nguồn, phiên bản và giấy phép của từng tệp nhập vào asset manifest trước khi chia sẻ.

POC dựng minh họa truyện offline trên Windows. Bản mẫu kể chuyện cáo Mai, thỏ Lam và gấu Bình đi tìm ngọn hải đăng.

## Chạy trên máy hiện tại

```powershell
python studio.py sprite --count 50
python studio.py sprite --count 30 --portrait
```

Mỗi lô nằm trong outputs, kèm job.json và benchmark.json. Sửa examples/beacon.json để đổi thứ tự, số cảnh, dàn nhân vật và màu trang phục. CLI mặc định xuất một ảnh cho mỗi cảnh.

## Chuyển máy

Sau khi mã đã được push, clone repo và kiểm kê Python trước khi cài thêm. Sprite dùng Pillow sẵn có nếu chạy được. Khi cần bổ sung thư viện, tạo môi trường kế thừa package của Python gốc.

```powershell
git clone https://github.com/saigoncanhquan/StoryImageStudio.git
cd StoryImageStudio
python studio.py runtime
python studio.py sprite --count 50
python studio.py runtime --prepare
```

`runtime` liệt kê Python từ launcher, PATH, uv, venv dự án và các venv nhận diện được cạnh workspace. Báo cáo gồm phiên bản, đường dẫn cài, kết quả import, phép thử nhỏ và pip check. `runtime --prepare` in đường dẫn Python tại `python/.venv` trong runtime data. Có thể chọn Python gốc khác bằng `--base-python`. Khi cần cài offline, gọi Python vừa in với `-m pip install --no-index --find-links <thư-mục-wheel> <package-còn-thiếu>`. Chạy tiếp `-m pip check` trên cùng interpreter. Chọn wheel cùng ABI và giữ nguyên bản torch/torchvision đang chạy được, đặc biệt trên máy CUDA.

Nếu Python hiện tại thiếu runtime, lệnh render thử các interpreter đã có và khởi chạy lại bằng interpreter đạt kiểm tra. Dùng `STORYIMAGESTUDIO_PYTHON` khi cần chọn chính xác một executable. Profile Lightning yêu cầu smoke test CUDA thành công. Lệnh tự chọn chỉ kiểm tra và tái sử dụng package.

Trên máy nhận, `git pull --ff-only` lấy commit mới trên nhánh đang theo dõi. Có thể đặt lệnh trong Task Scheduler mỗi 5 phút với thư mục làm việc là thư mục clone, bằng tài khoản đã xác thực GitHub.

Để bật lịch từ bản clone trên máy nhận, chạy `& .\tools\Enable-Pull.ps1` sau lần pull thủ công thành công. Tác vụ có tên `StoryImageStudio - Git pull`. Kiểm tra lần chạy gần nhất bằng `Get-ScheduledTaskInfo -TaskName 'StoryImageStudio - Git pull'`. Lịch dùng tài khoản Windows hiện tại.

## Godot và các nền tùy chọn

Dùng Godot 4 standard có giao diện đồ họa. Đặt GODOT_BIN trỏ tới executable, hoặc dùng --godot. Trên Windows ưu tiên bản console để xem lỗi.

```powershell
python studio.py godot --count 50 --godot D:\Tools\Godot\Godot_v4.4.1-stable_win64_console.exe
python studio.py sprite --count 50 --plates D:\StoryPlates
```

Thư mục nền chứa dawn.png, coast.png và night.png. Core crop ảnh theo tỷ lệ đích. Có thể dùng tranh có sẵn hoặc tạo nền bằng make_plates.py trong môi trường AI riêng đã có torch, diffusers, transformers và snapshot đầy đủ. Với OpenVINO cần thêm optimum-intel và openvino.

```powershell
python make_plates.py models/sdxs outputs/plates --profile sdxs
python studio.py sprite --plates outputs/plates --count 50
```

## CPU AI offline

Chạy bằng Python đã qua `pip check` và kiểm thử OpenVINO. Trên máy Dell hiện tại, venv dự án kế thừa PyTorch, OpenVINO và các thư viện native. Hai wheel Transformers 5.15.1 và Hugging Face Hub 1.33.0 nằm trong venv. Tokenizers 0.22.2 được ưu tiên qua một tệp .pth chỉ của venv, trỏ tới package sẵn có. Python của các ứng dụng khác giữ cấu hình cũ.

```powershell
python studio.py hybrid --story examples/production.json --count 50 --ai sdxs --ai-threads 4
python studio.py sprite --story examples/production.json --count 1 --ai lcm
python benchmark_cpu.py --compare --count 20
```

SDXS nạp snapshot Optimum, dùng PNDM một bước và kiểm tra pixel RGB hữu hạn trước khi lưu. SD15-LCM IR phẳng dùng OpenVINO Runtime trực tiếp với LCMScheduler bốn bước. Các tệp checkpoint không cần đổi định dạng. Compile cache lưu trong `cache/openvino`. Cache PNG lưu theo model, runtime, prompt, seed và thread, dùng lại nền gốc 512 px cho các tỷ lệ đầu ra. Prompt trùng trong một lần nạp pipeline có thể dùng lại embedding. Lệnh benchmark thử cấu hình thread trên các tiến trình riêng và đo các mốc 1, 5, 10, 20 ảnh trong một lô.

Tùy chọn openvino nhận snapshot IR, lightning4 nhận pipeline Diffusers đã ghép trọng số Lightning bốn bước. Thư mục đích tạo nền phải mới. inference.json ghi thời gian nạp và thời gian từng nền. Xem TASKS.md để biết phần nào đã chạy trên phần cứng thật.
