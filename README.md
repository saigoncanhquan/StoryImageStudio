# StoryImageStudio

## Studio desktop · Phase 5.0.1

Từ thư mục source, dùng Python đã có Pillow và PySide6. Đã chạy trên Windows với Python 3.11.7, PySide6 6.11.2, Pillow 12.3.0. CLI core vẫn dùng được khi thiếu Qt. Nếu thiếu Qt, dùng môi trường riêng theo [hướng dẫn](GUI_ARCHITECTURE.md).

```powershell
python studio.py gui
```

1. Chọn **Mới** và mở `examples/stories/lantern.json` hoặc dán “Mi đi đến bến cá. Mi chạy.” ở chế độ TXT. Bấm **Tạo nháp / Đọc JSON**. Sửa phân vai, bối cảnh, hành động và kiểm tra. Chọn tên thư mục dự án chưa tồn tại. Mở lại bằng `project.json`. JSON hỗ trợ storyboard v1 và schema `shots` cũ; adapter giữ JSON gốc trong `source` và báo các ánh xạ suy giảm.
2. Để dùng GLB, nạp manifest qua **Tài nguyên → Nạp registry** trước khi tạo dự án. Trong Story Director, ánh xạ từng vai vào đúng asset, chọn engine Hybrid. Style chỉ định mỹ thuật. Danh tính vẫn theo hồ sơ đã gán. Máy thiếu GLB nên dùng Sprite cho nhân vật người hoặc fantasy.
3. Tìm cảnh theo ID, lời kể, vai, địa điểm, action hoặc camera; lọc theo trạng thái và chọn nhiều cảnh bằng Ctrl/Shift. Inspector chia nhóm có thể thu gọn. **Dự án → Thiết lập toàn dự án** giữ style, engine, AI, profile và Godot ngoài luồng sửa scene. Dùng **Phông nền → Thư viện phông nền** để chọn reference/variant hoặc nhập PNG/JPEG/WebP; ảnh được kiểm tra và sao chép trong worker vào project.
4. **Nháp** xem bố cục Sprite. **Ctrl+Enter** dựng cảnh đã chọn; **Dự án → Sản xuất** có dựng tất cả, dựng lại và tiếp tục. Toolbar chỉ nhấn mạnh **Dựng tất cả** và Hủy. So sánh chỉ bật khi có ảnh trước. Zoom và pan giữ trạng thái khi ảnh không đổi; dùng **Vừa** để fit và F11 để xem lớn.
5. Duyệt riêng từng hướng. Khóa bảo vệ ID ở cả hai hướng. **Sản xuất → Xuất PNG** (Ctrl+E) tạo thư mục mới chứa ảnh và `manifest.json`. Cảnh báo fallback mở bảng có scene, asset, action/pose yêu cầu, kết quả, capability và cách đi tới scene.

[Kiến trúc và kiểm thử GUI](GUI_ARCHITECTURE.md) · [Nghiệm thu Phase 5.0.1](GUI_ACCEPTANCE_501.md) · [Ảnh GUI sau hiệu chỉnh](runtime-data/phase501-temp/gui-phase501-1366x768.png) · [Số đo RTX Phase 5.0](benchmarks/phase50-rtx3060.json)

## Phase 4.2 và chuẩn bị GUI

Core Phase 4.2 đã qua bộ test trên Dell và có API đồng bộ để gọi từ worker thread. Phase 5 PySide6 có thể bắt đầu; UI không được chạy render/model nặng trên main thread. Giới hạn là tối đa 3 nhân vật trong một cảnh. Ba hướng sản xuất: Storybook 2D (sprite), Cartoon 3D (KayKit/humanoid), Nature Low-poly (Quaternius bốn chân).

```powershell
python -B -X utf8 studio.py doctor --quick --json
python -B -X utf8 studio.py doctor --full --probe-timeout 30 --register-library runtime-data/library41/manifest.json --json
python -B -X utf8 -m unittest discover -s tests -v
```

Doctor quick kiểm kê hồ sơ, asset và model mà không probe runtime AI. Doctor full probe có giới hạn thời gian cho từng backend. `files_present`, `runtime_available` và `last_inference` là ba tín hiệu riêng, không suy luận runtime sẵn sàng chỉ từ việc có trọng số.

Phase 4.2 trên Dell lưu trong `runtime-data/accept42/`; các PNG và contact sheet không nằm trong Git. Benchmark RTX 3060 Phase 4.2 là [benchmarks/phase42-rtx3060.json](benchmarks/phase42-rtx3060.json). Máy kiểm thử hiện tại không có RTX 3060 nên CUDA, Lightning và Forward+ được ghi là chưa chạy. Để đo trên máy phù hợp, dùng cùng `examples/stories/lantern.json`, `examples/stories/tower.json` và manifest library41:

```powershell
$run = "runtime-data/phase42-acceptance-" + [guid]::NewGuid().ToString("N")
python -B -X utf8 benchmark42.py $run --manifest runtime-data/library41/manifest.json --before-sprite runtime-data/dell-lite41 --before-hybrid runtime-data/final-hybrid41
```

Mỗi lần chạy cần thư mục mới. Script ghi kết quả từng lô và contact sheet tổng/7 cảnh trọng điểm; chỉ ghi phép đo thực tế trên host. RTX acceptance cần snapshot CUDA/Lightning và driver phù hợp đã có sẵn cục bộ. Chi tiết source, phép đo và hạn chế hiện tại nằm trong [TASKS.md](TASKS.md), [ARCHITECTURE.md](ARCHITECTURE.md) và [HANDOVER.md](HANDOVER.md).

## Phase 4.1 · Dựng và duyệt trên Dell hoặc RTX

Cần Python, Pillow và Godot 4.8 cho Hybrid. [Nguồn CC0 và cách chuẩn bị 10 GLB](PACK41.md). Mỗi lệnh nghiệm thu dùng thư mục mới. LITE chỉ cần Sprite và không dùng AI.

```powershell
$run = "runtime-data/run-" + [guid]::NewGuid().ToString("N")
$pack = "runtime-data/library41/manifest.json"
python -B studio.py doctor
python -B -m unittest discover -s tests -v
python -B benchmark_visual.py "$run/lite"
python -B benchmark_visual.py "$run/studio" --sheets
python -B benchmark_visual.py "$run/turn" --sheets --manifest $pack
python -B benchmark_visual.py "$run/hybrid" --manifest $pack
python -B story.py check "$run/hybrid/tower" --portrait
```

Dùng đường dẫn manifest thực tế sau khi chạy pack41.py. Hai truyện lantern và tower gồm 30 cảnh mỗi truyện. Lệnh Hybrid dùng Mi = hươu, Bấc = chó tuyết, Nâu = cáo, An = hiệp sĩ, Linh = lữ khách, Mây = pháp sư. Đây là lựa chọn vai cho phép thử GLB. Đối chứng Phase 4 dùng **Sprite** với lantern nguyên bản ở cả hai phiên bản. Truyền thêm `--before <project-lantern-Phase4>` cho lệnh lite. Project trước cần đủ ảnh hai hướng và cùng storyboard. Đọc cặp ảnh từ trái sang phải. Không đối chiếu tốc độ khi còn tiến trình khác.

Trên RTX 3060 đã có đủ model cục bộ, chạy thêm từng lệnh khi muốn đo lại CUDA. Trên Dell chọn `--ai sdxs` khi đã có OpenVINO và snapshot CPU.

```powershell
python -B benchmark_visual.py "$run/cuda" --manifest $pack --ai sdxs-cuda
python -B benchmark_visual.py "$run/quality" --manifest $pack --ai lightning4
```

### Làm việc với manifest

```powershell
python -B story.py registry $pack
python -B story.py draft --manifest $pack --text "Hiệp sĩ nhặt chìa khóa ở bến cá. Hiệp sĩ trao chìa khóa cho Pháp sư." --out "$run/tale.json"
python -B story.py create "$run/tale" "$run/tale.json" --manifest $pack --engine hybrid --ai offline
python -B story.py render "$run/tale" --progress --timeout 300
python -B story.py mark "$run/tale" --ids s002 --issue "Kiểm tra bàn tay nhận chìa khóa"
python -B story.py check "$run/tale"
```

Sau khi sửa và xem lại, dùng `resolve` rồi `lock` cùng project và danh sách ID. Hủy bằng Ctrl+C rồi dùng `resume`. Dựng chọn lọc bằng `--ids`. Project giữ ảnh cũ và lưu từng lượt trong outputs. Dùng `project.json` trường storyboard làm nguồn đã phân giải khi cập nhật storyboard liên kết manifest. Draft có thể thiếu dữ kiện và được ghi trước khi kiểm tra để người viết sửa. Cảnh quá ba vai bị từ chối, bản nháp giữ nguyên danh sách.

## Phase 4 · Dựng một truyện

`story.py` quản lý storyboard và project. Lệnh `studio.py` cũ vẫn nhận các mẫu Phase 1–3.1. Ví dụ PowerShell sau tạo một project riêng và chỉ dựng lại những cảnh cần thiết.

```powershell
$project = 'D:\StoryImageStudioData\projects\den-dam-lau'
python story.py validate examples/stories/lantern.json
python story.py create $project examples/stories/lantern.json --profile QUALITY
python story.py render $project --ids s01 s06 s07
python story.py resume $project
python story.py lock $project --ids s07
python story.py render $project --portrait
python story.py status $project
python story.py regenerate $project --ids s06
python story.py unlock $project --ids s07
python story.py update $project examples/stories/lantern.json
```

Mỗi project dùng thư mục mới. `project.json` giữ cả văn bản, storyboard, lựa chọn khi tạo và danh mục ảnh theo chiều. Mỗi lượt thực sự dựng tạo một thư mục `outputs/<id>`. Mở `contact.jpg` ở đó để xem các cảnh hợp lệ theo thứ tự, không caption. `summary.json` ghi cảnh vừa dựng, cảnh sẵn sàng, cặp gần giống và số đo. CLI in đường dẫn bảng ảnh. Ảnh còn thiếu sẽ không có mặt trong bảng. Lệnh `resume` tự tiếp tục cả nhánh dọc nếu phát hiện lượt dựng `portrait` đang dở (`pending`/`failed`).

| Profile | Chọn tự động | Dùng khi |
|---|---|---|
| LITE, mặc định | Sprite và nền offline | Máy Dell hoặc cần chạy nhẹ |
| FAST | SDXS CUDA nếu qua kiểm tra, nền offline khi thiếu | Duyệt bố cục |
| QUALITY | Lightning 4 bước trên cấu hình CUDA FP16 đủ VRAM, sau đó SDXS CUDA và offline | Chọn ảnh để xuất bản sau duyệt |

FAST và QUALITY thử xuất một ảnh Godot Compatibility trước khi chọn Hybrid, fallback Sprite nếu thử thất bại. Ghi đè bằng `--engine sprite|hybrid|godot`, `--renderer gl_compatibility|forward_plus|auto`, `--ai offline|sdxs|sdxs-cuda|lightning4`. Trên Dell có thể chọn `--profile LITE --engine hybrid --ai sdxs` để dùng OpenVINO đã nghiệm thu. Godot thuần dùng nền 3D riêng, phù hợp kiểm tra hình khối. Dùng Hybrid để ghép nền, đạo cụ minh họa và kiểm tra bố cục. Lựa chọn tạm thời ở lệnh render chỉ áp dụng cho lượt đó. Lỗi trong khi dựng được ghi vào worker.log, tránh đổi model âm thầm giữa các cảnh.

### Từ văn bản đến storyboard

```powershell
python story.py draft --text 'Thỏ Kem và Cáo Mận đi đến bến cá. Kem nhặt đèn. Kem trao đèn cho Mận.' --out runtime-data/nhap.json
python story.py draft --input truyen.srt --out runtime-data/phu-de.json
python story.py prompt --input truyen.txt --out runtime-data/yeu-cau.txt
python story.py validate tra-loi.json --repair
python story.py create D:\StoryImageStudioData\projects\truyen-moi tra-loi.json --repair
python story.py compile examples/stories/garden.json --portrait --out runtime-data/bo-cuc.json
python story.py library examples/stories/letter.json examples/stories/garden.json --out runtime-data/thu-vien.json
python story.py draft --library runtime-data/thu-vien.json --input truyen.txt --out runtime-data/nhap-2.json
```

Dùng UTF-8. Bản nháp tách câu TXT hoặc giữ khối SRT, thời điểm bắt đầu và thời lượng. Quy tắc tiếng Việt nhận tên trong thư viện, các mẫu như “Thỏ Kem”, một số địa điểm, hành động và đạo cụ. Khi thiếu ánh xạ, kiểm tra tệp nháp đã ghi và bổ sung trước khi tạo project. Cần biên tập đại từ, câu nhiều hành động và nhân vật ngoài thư viện. Lệnh prompt chỉ ghi tệp để tự gửi cho LLM. Nhập câu trả lời theo [JSON Schema](story_engine/storyboard.schema.json). `--repair` chỉ gỡ hàng rào Markdown và dấu phẩy cuối ngoài chuỗi. Khóa lặp hoặc nội dung mâu thuẫn sẽ báo lỗi.

Ba storyboard 30 cảnh gồm [Đốm sáng bên đầm lau](examples/stories/lantern.json), [Món quà từ hạt giống](examples/stories/garden.json) và [Lá thư mời hội](examples/stories/letter.json). Dùng `compile` để xem prompt, trạng thái và bố cục đã giải quyết đầy đủ. Các tệp ảnh, model, sprite và lớp che dùng đường dẫn tương đối tính từ project hoặc thư viện runtime cùng loại. Sao chép tệp tham chiếu vào project nếu muốn mang sang máy khác. Đặt `image` hoặc `references` theo góc nhìn để khóa tranh nền đã duyệt. Dùng `ground: natural` nếu tranh đã có sẵn mặt sàn.

### Kiểm tra lại

```powershell
python -B -m unittest discover -s tests -v
python benchmark_story.py runtime-data/kiem-tra-50
python benchmark_story.py runtime-data/kiem-tra-truyen --stories QUALITY
```

Chọn thư mục mới cho từng phép đo. Lệnh đầu về SDXS chạy 50 prompt phân biệt, giữ nguyên seed và kiểm tra từng PNG cache. Số liệu nghiệm thu Phase 4 trên RTX 3060 nằm trong [benchmark Phase 4](benchmarks/phase4-rtx3060.json). Quy tắc bàn giao và quyết định kiến trúc xem trong [HANDOVER.md](HANDOVER.md) và [DECISIONS.md](DECISIONS.md); kết quả duyệt hình và giới hạn còn lại ghi trong [TASKS.md](TASKS.md).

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

`make_plates.py --profile openvino` nhận snapshot IR. Thư mục đích tạo nền phải mới. `inference.json` ghi kết quả đo. Xem TASKS.md để biết phần nào đã chạy trên phần cứng thật.

## Phase 3 trên Windows có NVIDIA

```powershell
python studio.py doctor
python studio.py runtime
python dependencies.py --verify-gpu
python studio.py sprite --story examples/production.json --ai sdxs-cuda
python studio.py hybrid --story examples/production.json --ai lightning4 --renderer gl_compatibility
python studio.py hybrid --story examples/production.json --ai auto --portrait
```

`doctor` xác định `NVIDIA_CUDA` hoặc `NVIDIA_RTX_12GB` qua phép nhân ma trận CUDA, khả năng FP16, compute capability và dung lượng VRAM. Khi CUDA chưa dùng được, phép thử Intel dùng đồ thị OpenVINO GPU hoặc ảnh Godot Compatibility. Nếu các phép thử GPU đều không thành công, profile là `CPU_ONLY`. Chỉ định Python với `STORYIMAGESTUDIO_PYTHON`, AI với `--ai` và renderer với `--renderer`. Các lệnh Sprite, SDXS OpenVINO và LCM của Dell tiếp tục dùng cùng storyboard.

`--ai auto` ưu tiên Lightning trên profile 12 GB khi có snapshot và runtime phù hợp. SDXS CUDA, SDXS OpenVINO, LCM và nền offline là các lựa chọn tiếp theo. Khi chạy Lightning, truyền `--model` tới pipeline đã ghép hoặc dùng `--model` cho SDXL Base và `--lightning-unet` cho UNet 4 bước. Đường dẫn mặc định, danh sách tệp còn thiếu và cách tải thủ công nằm trong [DOWNLOADS.md](DOWNLOADS.md). Các tác vụ Diffusers chạy offline.

SDXS sinh nền 512×512 và dùng một bước. Lightning chạy FP16 với Euler trailing, bốn bước và CFG 0. CLI lô sinh nền Lightning 1344×768 hoặc 768×1344 theo hướng ảnh, rồi crop và resize tới khung xuất. `make_plates.py --profile lightning4` hỗ trợ xuất 1024×1024. `--ai-batch 0` tự chọn batch. Khi thiếu VRAM, pipeline giảm batch hoặc chuyển từng module qua GPU. Godot kết thúc trước khi bắt đầu suy luận AI.

`--match-light` thêm bóng tiếp xúc và điều chỉnh nhẹ màu nhân vật bằng vùng nền quanh chân. Hybrid Lightning tự bật tùy chọn này. Trường `foreground` trong environment nhận một PNG RGBA đã căn theo nền để che tiền cảnh. Placement quyết định vị trí và thứ tự sâu. Có thể thử `--msaa 2` hoặc `--msaa 4` cho Godot. Mặc định MSAA tắt.

```powershell
python benchmark_gpu.py --suite core
python benchmark_gpu.py --suite ai
python benchmark_gpu.py --suite upscale
python upscale.py .\anh-nguon.png --tile 128 --factor 2
```

Benchmark core dùng cả 50 cảnh và tạo contact sheet cho từng tỷ lệ. Benchmark AI mặc định sinh ảnh vuông ở độ phân giải gốc của mỗi model trên cùng 10 prompt và năm lượt seed. Các mốc 1, 5, 10, 20 và 50 tính cộng dồn từ đầu một lượt, ghi sau khi nền tương ứng đã vào cache PNG. Lượt sau đọc lại cache trong tiến trình mới. Sau phép đo nền, hai backend chạy Hybrid ngang và dọc ở Full HD, mỗi lô ghép 50 cảnh với 10 nền dùng lại theo bối cảnh. `--ai-cache` cho phép chỉ định cache riêng khi cần cô lập phép đo.

Trên card 12 GB, Lightning dùng VAE tiling để giảm bộ nhớ giải mã. Benchmark upscale dùng các nền minh họa offline và ghi ảnh so sánh cùng vùng crop. Lô render dùng Lanczos mặc định. Số liệu theo adapter trong JSON là VRAM lấy mẫu của toàn card. PyTorch báo riêng bộ nhớ cấp phát và giữ lại bởi allocator. Windows WDDM có thể đưa bộ nhớ GPU dự trữ sang RAM chia sẻ.

Số liệu RTX 3060 đã xác minh nằm trong [benchmark Phase 3.1](benchmarks/phase31-rtx3060.json). Xem [nhận xét chất lượng và điều kiện đo](TASKS.md#phase-31--kiểm-chứng-sản-xuất-ai-trên-rtx-3060) trước khi chốt nền cho một lô video.
