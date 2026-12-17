## Story Director Lite 5.4A · 18/12/2026

Nhánh codex/phase54a-story-director-lite kế thừa Dell Final 6b3b5fc. Checkpoint lõi aba60b5, giao diện 5ef1fef, mã và kiểm thử fa93d87. Xem STORY_DIRECTOR_LITE.md và STORY_DIRECTOR_ACCEPTANCE.md. Dùng Ctrl+N để nhập truyện, Dự án → Kiểm tra truyện để xem lại. 148/148 PASS, 64 PNG mới tại runtime-data/director54A/run2/project. Mở gói 04 trong StoryImageStudio_Review54A để duyệt s006, s023, s026 và s027 cùng các ghi chú còn lại. Dell Final giữ PARTIAL, CPU AI giữ BLOCKED. Chờ review trước giai đoạn khác.

## Bàn giao 5.3A.1 · PARTIAL · 17/12/2026

Checkpoint code 26fc97c, nhánh codex/phase53a1-fastpath-closure. 132/132, live 204/204, RGB 24/24 nhóm, RGBA 13/16. Đọc FASTPATH_CLOSURE.md, REVIEW53A.md và CACHE_SAFETY_REPORT.md. Thư mục StoryImageStudio_Review53A1. Không sử dụng lớp lô 30 để ghép riêng. Chờ người dùng duyệt, DELL_NOT_TESTED.

## 5.3A.1 · Kiểm chứng độc lập · 17/12/2026

Nhánh codex/phase53a1-fastpath-closure kế thừa fe18c228. Xác minh SHA, CRC, restore và fsck. Baseline độc lập 124/124, GUI 17/17. Giữ chuỗi lớp theo lô do sai khác RGB khi tráo lớp. Đọc REVIEW53A.md và FASTPATH_CLOSURE.md trước khi dùng số liệu. Dữ liệu thử trong runtime-data/closure531. Không triển khai 5.3B.

## 5.3A · Runtime & Cache-aware Composition Fast Path · 17/12/2026

Nhánh `codex/phase53a-runtime-fastpath` từ `64e29894d5fa047bc3d1872f597ce82d822f01c6` (tree `f582789feb384c6620991d2792c53bb9648fe3be`) trong Git riêng `runtime-data/rtx501git`, work tree `D:\StoryImageStudio` (`.git` mặc định giữ nguyên tại `master`). Xem `RUNTIME_FASTPATH.md`, `CACHE_DEPENDENCY_MATRIX.md`, `FASTPATH_ACCEPTANCE.md` và `benchmarks/phase53a-rtx3060.json`. Dữ liệu đo cuối lưu tại `runtime-data/fast53/final`; gói bàn giao `D:\StoryImageStudio\StoryImageStudio_Review53A`. Triển khai runtime cache bền vững (`runtime-capability-v1.json` + kiểm tra `nvidia-smi` sống), `--project-worker` + `--direct-runtime` trong `studio.py` / `story_engine/project.py`, `_REVIEW_THUMBS` SHA LRU-128 và nhãn GUI (`Reused output`, `Composition only`, `Reused background`, `Rebuilt character layer`, `Full render`). Đạt **124/124** unit test (`71,848 s`), compileall OK, **84/84** RGB legacy, **120/120** archive + **12/12** live Storybook 5.2A.1, **480/480** Hybrid archive, ma trận **24/24** tổ hợp 6 backend khớp RGB forced. Dừng tại checkpoint ổn định để người dùng duyệt trước Phase 5.3B. **DELL_NOT_TESTED**.

## 5.2A.1 · Storybook · 17/12/2026

Nhánh codex/phase52a1-storybook-polish từ 7aaf609 trong Git riêng runtime-data/rtx501git, work tree D:\StoryImageStudio. Giữ nguyên nhánh trước. Xem STORYBOOK_POLISH.md, STORYBOOK_ART_REVIEW.md, STORYBOARD_VALIDATION.md. Gói bàn giao StoryImageStudio_Review52A1, dữ liệu đo runtime-data/polish521. Vòng cuối gate2, không chạy thêm vòng chỉnh. 115/115 test, 84 RGB cũ, 120 ảnh Storybook đạt kỹ thuật. Còn bốn tình huống thiếu dữ liệu và một giới hạn ôm. Dừng chờ người dùng duyệt tranh. DELL_NOT_TESTED.

## 5.2A · Storybook Premium · 16/12/2026

Nhánh codex/phase52a-storybook-production từ bec9289, Git riêng runtime-data/rtx501git. Dữ liệu cuối ở runtime-data/book52/production3. Thư mục StoryImageStudio_Review52A trong project vì ACL ổ D. Đọc STORYBOOK_PRODUCTION.md và STORYBOOK_ART_REVIEW.md. Đã bàn giao để xem tranh, chưa duyệt mỹ thuật. Dừng chờ phản hồi. DELL_NOT_TESTED.

## 5.2A.0 · Thử nghiệm mỹ thuật Sprite · 16/12/2026

Nhánh codex/phase52a-artistic-prototype dùng Git riêng runtime-data/rtx501git, work tree D:\StoryImageStudio. Gốc 6558c2c. Xem ART_DIRECTION.md và thư mục StoryImageStudio_Review52A0. Dữ liệu đo trong runtime-data/art52a0/review. Dừng ở prototype, chờ người dùng chọn hướng. Không mở sản xuất hay Hybrid Premium.

## Chốt nghiệm thu RTX ngày 16/12/2026

Đã đối chiếu 180 ảnh có sẵn và dựng 300 ảnh thiếu, tổng 480/480. Đạt hủy và tiếp tục CUDA. Kiểm tra RGB mở rộng còn sai khác Tower s12 ở lớp Mage trên cả hai renderer. Xem RTX_ACCEPTANCE_51B2.md và benchmarks/phase51b2-rtx3060.json. Thiếu elapsed ngoài worker của Forward+ Tower dọc. Không xác nhận Dell Final Closure.

# RTX 3060 / 16-12-2026

Nhánh nghiệm thu `codex/rtx-hybrid-acceptance` dùng kho riêng `runtime-data/rtx501git`, work tree ở gốc dự án. Dùng `git --git-dir=runtime-data/rtx501git --work-tree=. status`. Kho .git vẫn trỏ master 2cf3194, dùng chung cây tệp nên hiện khác biệt. Không checkout master đè lên đây. Xem RTX_ACCEPTANCE_51B2.md để đối chiếu kết quả.

Nguồn Dell đã kiểm chứng đến 2455df0. Chưa xác nhận Final Closure mới hơn vì không phân giải được github.com. Registry theo phiên ở runtime-data/library41/manifest.json. Đặt STORYIMAGESTUDIO_PYTHON trỏ đến runtime-data/closure501/cuda/Scripts/python.exe và STORYIMAGESTUDIO_CACHE_DIR trỏ đến runtime-data/phase50-cache bằng đường dẫn tuyệt đối cho phiên RTX. Không thay đổi Python hệ thống.

# Cập nhật 5.1B.2 · Dell · 15/12/2026

Dell đã đóng mốc triển khai 4de9007 trên codex/phase51b2-hybrid-studio. Đọc HYBRID_STUDIO.md trước khi tiếp tục. RTX chưa thử. Giữ nguyên gói chuyển máy cũ. Xem [hướng dẫn Hybrid](HYBRID_STUDIO.md).

---

## Chốt Dell 5.1B.1 · 15/12/2026

P0 đạt. Suite 91/91 trong 118,171 giây, compileall đạt. Godot chạy sau khi đã gắn job, 5 lượt hủy và tiếp tục cùng 5 lượt đóng đạt. Character Studio đạt 20 lượt. Đã sửa mapping Deer. CPU AI còn PARTIAL. Xem DELL_ACCEPTANCE_51B1.md và benchmarks/phase51b1-dell.json.


## Lịch sử trước khi chốt Dell

## Dell 5.1B.1 · 15/12/2026 · PARTIAL

Nhánh codex/dell51b1-acceptance từ 2cf3194. Đã khai báo slot Qt cho Character Studio để xử lý lỗi sập khi mở lại. Sprite và Hybrid đạt 240/240 ảnh kỹ thuật. Suite 90/91, đóng khi chạy Godot đạt khi thử riêng. Cần kiểm tra lại shutdown dưới tải, SDXS và mapping Deer. Xem [nghiệm thu Dell](DELL_ACCEPTANCE_51B1.md). Giữ phạm vi 5.1B.1.

# 15/12/2026 · Phase 5.1B.1 · Nhân vật và diễn xuất

Kho riêng runtime-data/rtx501git, nhánh codex/phase51b-character-studio, cha 4888554184393a8a9c23e55c55412502d295c2ba. Dùng git --git-dir=runtime-data/rtx501git --work-tree=. status -sb. Không push, không nhập Dell. Đọc CHARACTER_STUDIO.md trước khi thử. Chạy python -B -X utf8 studio.py gui, chọn cảnh Sprite chưa khóa, Ctrl+E rồi Nhân vật và diễn xuất.

- Đã thêm thư viện tư thế và biểu cảm thật, hướng nhìn, xem vai riêng và tương tác, neo hoặc ghim vật đang cầm và chỉnh độ cao cỏ khi trốn. Chỉ lưu theo cảnh và hướng, giữ nguyên lời dẫn, action, nhân vật và các ví dụ. Undo riêng trong hộp thoại và gộp một lệnh khi về Visual Editor.
- 7/7 test riêng, toàn bộ 91/91 đạt trong 73,821 giây, compileall đạt. 120/120 ảnh RGB khớp 4888554. Hai lô mới Tower và Lantern, mỗi lô ngang Full HD 30 ảnh Sprite LITE offline 2D trên Windows RTX 3060 12 GB, RAM 32 GB, đạt technical không cảnh báo. Đã kiểm tra s11, s12 Tower và s03 Lantern, dựng lại đúng từng cảnh, ảnh dọc giữ nguyên, nạp lại và khóa đạt. Không thay thế duyệt mỹ thuật.
- Mở mới 209–356 ms, mở lại 85–119 ms, 69/69 truy vấn mẫu trúng cache khi mở lại ba lần. Trung vị cập nhật 141 ms, RSS cao nhất lấy mẫu 186,93 MiB, khoảng cách timer lớn nhất 55,09 ms. Kéo 384/384 sự kiện Paint ở Qt 125%. Xem benchmarks/phase51b1-rtx3060.json và runtime-data/acting511/measure. Không nạp Torch khi đổi tư thế hoặc cảm xúc.
- Dell, Hybrid GLB và CUDA với chỉnh diễn xuất NOT_TESTED. Giữ Hybrid 5.0.1 PARTIAL. Không mở 5.1B.2 hoặc 5.2.

# Hoàn thiện Phase 5.1A · 15/12/2026

Kho riêng runtime-data/rtx501git, nhánh codex/phase51a-visual-editor, cha f2f8adb. Không push, không tích hợp Dell. Dùng git --git-dir=runtime-data/rtx501git --work-tree=. status -sb. Bundle Phase51A-Completion.bundle cần f2f8adb. Xem VISUAL_EDITOR.md. Chưa mở 5.1B hoặc 5.2.

- Kéo lớp RGBA, resize, chỉnh đạo cụ, thứ tự, lật, lịch sử và camera dùng chung. Đã thử trên bản sao Tower s11/s12 và Lantern s03. Áp dụng mới cập nhật dự án, lưu theo quy trình hiện hành.
- RTX 3060 12 GB, RAM 32 GB, Sprite LITE 2D. 84/84 test đạt trong 66,829 giây. Compileall đạt. 120/120 ảnh RGB Full HD khớp checkpoint trước. Tower 30 ngang 9,26 giây và 30 dọc 8,26 giây, cả 60 đạt kỹ thuật, không cảnh báo. Chưa duyệt mỹ thuật.
- Qt 125% và 150% giả lập, 16 lượt, 768/768 sự kiện có Paint, 58,53–59,15 lần vẽ/giây khi gửi 60 Hz. P95 cao nhất 5,82 ms. Nháp sau thả 41,48–99,21 ms. Giữ nguyên SHA và mtime ảnh khóa khi thử dựng lại.
- Tower s12 ngang, venv closure501/cuda chọn qua STORYIMAGESTUDIO_PYTHON. SDXS và Lightning sau dịch 192 px đều tái dùng 1/1 nền, không nạp model hay inference. Lượt dùng lại vẫn mất 25,69 và 25,23 giây toàn tác vụ. SDXS hủy ở loading_runtime, mở lại và tiếp tục thành công.
- Số đo benchmarks/phase51a-rtx3060.json. Bằng chứng runtime-data/finish51a, lô 210447e1, proof125, proof150 và log tests.txt. Gói runtime-data/StoryImageStudio_Review51A. Hybrid GLB, Dell và DPI vật lý hai màn hình NOT_TESTED. Giữ Hybrid GLB 5.0.1 PARTIAL. Godot thuần không hỗ trợ lớp 2D.

# 15/12/2026 · Phase 5.1A · Visual Scene Editor

Ưu tiên phần này thay cho chỉ dẫn chờ 5.1 bên dưới. Nhánh codex/phase51a-visual-editor ở kho riêng runtime-data/rtx501git, gốc 7fb4cc3bac352a9099ac14702afb7347bdd4495b. SHA-256 Final501.bundle và git bundle verify đạt. Không push, không cập nhật master, không nhập Dell. Dùng git --git-dir=runtime-data/rtx501git --work-tree=. status -sb tại gốc dự án.

Chạy python -B -X utf8 studio.py gui, chọn cảnh Sprite, Ctrl+E. Đọc GUI_ARCHITECTURE.md và DECISIONS.md. Đã triển khai sửa theo hướng, undo/redo, đồng bộ Inspector, ghép nháp nền và kiểm tra khóa. Chỉ kiểm tra kỹ thuật, chưa duyệt mỹ thuật.

- Windows RTX 3060 12 GB, RAM 32 GB, Sprite LITE offline, nhân vật 2D, không dùng CUDA. Compileall và 80/80 test đạt (69,648 giây). Thử thêm Qt scale 125% (4 test lúc đầu) và 150% (5/5). GUI thật kiểm tra X từ Inspector 9% sang editor rồi trả về 14%.
- Bằng chứng dưới runtime-data/visual51a. finaltests.txt, dpi150.txt, 4ed5f202/editor.png và main.png. Tower d2040984 có sửa s01, render mới 30 ngang 1920×1080 trong 8,486 giây và 30 dọc 1080×1920 trong 8,454 giây, nạp lại kiểm tra technical đạt cả hai, không cảnh báo. Đã xem s01 hai hướng. Lô riêng 8d9fc257 thử s01/s10/s12 chỉ dựng lại s01 ở hướng sửa.
- So sánh trực tiếp art.compose với 7fb4cc3 cho Tower và Lantern chưa sửa cả hai hướng Full HD. 120/120 hash pixel RGB giống nhau, xem baseline.json và latest.json.
- NOT_TESTED trên Dell, đổi màn hình DPI vật lý, Hybrid GLB và CUDA với bố cục mới. 5.0.1 Hybrid GLB vẫn PARTIAL vì thiếu library41. Tin giao việc dừng ở “Không tự thay đổi”, chưa có nội dung tiếp theo.

# Phase 5.0.1 RTX · 15/12/2026 · PARTIAL

Checkpoint code RTX 4a412a1 trên nhánh rtx501 trong runtime-data/rtx501git, baseline 60bffb7. Không tích hợp Dell, không push. Mở GUI theo CUDA501.md với venv closure501/cuda và biến STORYIMAGESTUDIO_PYTHON. Cấu hình này đã chạy thật, tự dò khi bỏ biến chưa nghiệm thu. Không dùng rtx501h.

- Windows, RTX 3060 12 GB, Python 3.13.13, CUDA 12.8 FP16. 75/75 test đạt trong 71,110 giây (tests4.txt), compileall đạt. Đã sửa hai bài test để truyền đúng Godot 4.8 khi đổi thư mục dữ liệu. Các log tests.txt và tests3.txt là các lần lỗi trước khi sửa.
- Tower Sprite LITE ngang 1920×1080, nhân vật 2D. Sáu cảnh s01, s10, s12, s21, s26, s28. SDXS dựng một ảnh, khóa, hủy khi nạp và khi sinh nền, tiếp tục năm ảnh. SHA, mtime, preview và khóa giữ nguyên. Lightning dựng sáu ảnh trong 203,95 giây, riêng tải model 113,64 giây. Đóng GUI lúc Lightning sinh nền mất 0,68 giây. Cả ba lần dừng đều không còn PID đã theo dõi.
- SDXS dự án mới dựng sáu ảnh trong 149.15 giây, dùng lại 0/3 yêu cầu nền. Xem benchmarks/phase501-closure.json và runtime-data/closure501. Có chạy test song song, không dùng số đo này để xếp hạng tốc độ. Chưa xác định nguyên nhân lượt SDXS cũ 119,27 giây.
- Đã xem bảng ảnh SDXS và Lightning. Cần soát vị trí chìa khóa s26 và tỷ lệ nhân vật s12, chưa duyệt mỹ thuật.
- NOT_TESTED cho hai màn hình DPI khác nhau và 16 lô Hybrid GLB, gồm rig, clip, gắn đạo cụ và fallback. DNS raw.githubusercontent.com không hoạt động. Thiếu Knight, Mage, Rogue, Fox, Deer, Husky, Key1, Book1_Closed, Crown, Chest_Closed (.glb) và manifest library41. Khôi phục theo CUDA501.md khi có nguồn. Giữ Phase 5.0.1.

# Bàn giao 15/12/2026 · Nghiệm thu RTX 3060 · PARTIAL

Baseline RTX `60bffb7042999931e9d3e57c9e90abc8734c414d`, tree `4b1cd93c967936042ab11c2d6012b17ac8261794`. Không kết luận tương đương checkpoint Dell. Kho riêng `runtime-data/rtx501git` lưu nhánh rtx501, bản sửa code `4e11cc1` và báo cáo tiếp theo. Master chưa cập nhật. Không push.

Đọc `benchmarks/phase501-rtx3060.json` để tách giờ dựng toàn lô, tải pipeline, inference đầu và tiếp theo, nền tái dùng và lượt mở lại kết quả. Dữ liệu đo mới tại `runtime-data/rtx501b` (GUI), `rtx501c` (test cuối), `rtx501e` (Sprite), `rtx501i` và `rtx501j` (nền CUDA), `rtx501n` (kéo và hủy). Hồ sơ giao tại `runtime-data/StoryImageStudio_Review501_RTX`.

Runtime CUDA mặc định chưa đạt. Venv cũ trỏ vào Python 3.11 đã mất. Thử nghiệm dùng Python 3.13 với `STORYIMAGESTUDIO_PYTHON` trỏ vào `runtime-data/rtx501h/.venv/Scripts/python.exe`. Môi trường này phụ thuộc vào các gói cục bộ, dùng bảng metadata lưu sẵn và chỉ cho phép model offline. Xem cấu hình trong ZIP kỹ thuật. Cần đồng bộ phiên bản TorchVision, Torch, Diffusers, Transformers và Hub trong môi trường riêng trước khi nghiệm thu cấu hình tiêu chuẩn.

Thiếu 10 GLB và manifest library41. Danh sách theo `examples/pack41.json`. Không tính smoke Godot thủ tục hoặc Sprite ghép nền CUDA cho Hybrid GLB. Không lấy 18 cảnh báo tham chiếu mỗi hướng làm kết quả mới trên RTX. Một màn hình, chưa kiểm tra chuyển DPI.

# Bàn giao 15/12/2026 · Phase 5.0.1 GUI Hardening

Mở GUI bằng `python -B -X utf8 studio.py gui`. Đọc đầu [TASKS.md](TASKS.md) và [GUI_ARCHITECTURE.md](GUI_ARCHITECTURE.md). Không bắt đầu 5.1.

**Trạng thái hiện tại:** GUI hardening và UX polish đã triển khai. 73/73 test Windows đạt, gồm Sprite render khi đổi project, hủy Godot thật, đóng GUI giữa lúc Godot chạy và xác nhận process tree đã kết thúc. Legacy `production.json` 50 cảnh và storyboard v1 30 cảnh qua adapter/compile. Background Library import thực tế trong worker, kiểm tra format/hash, và Save As copy ảnh project-relative. `compileall` đạt. Xem `runtime-data/phase501-temp/phase501-unittest.txt`.

**Host/runtime:** Dell OptiPlex 7450 AIO, Intel i5-7500T, Intel HD Graphics 630, Windows 10 build 19045, Python 3.13.6, PySide6 6.11.0, Pillow 13.0.0. Không có NVIDIA/RTX 3060. `PathManager` lấy runtime `runtime-data/path-review` từ `config.local.json`; đây là runtime cấu hình hiện hành, khác với các thư mục chứa acceptance 4.2/5.0. Không tải model/asset và không cài/nâng package.

**UI evidence:** ảnh thật ở 1366×768 và 1920×1000, scale Qt mô phỏng 125% và 150% (150% thử 910×512 logical); chi tiết và giới hạn ở [GUI_ACCEPTANCE_501.md](GUI_ACCEPTANCE_501.md). Màn hình vật lý chỉ 1920×1080, 96 DPI; kéo giữa nhiều màn hình hoặc DPI phần cứng khác chưa kiểm tra. RTX/CUDA/Lightning/Forward+ là NOT_TESTED.

**Git:** Checkpoint 5.0.1 nằm trong kho Git cục bộ riêng `runtime-data/phase501-repo`, nhánh `codex/phase501-gui-hardening`, bắt đầu từ `f680f11`. `.git` chính được giữ nguyên vì ACL deny ghi. Checkpoint chưa push. Lấy mã commit hiện hành bằng `git -C runtime-data/phase501-repo rev-parse HEAD`.

**Cửa sổ/UI:** toolbar một hành động chính; Inspector nhóm; Thiết lập project trong menu Dự án; export/reject/issue/rebuild trong Sản xuất; background tại nhóm Phông nền; filmstrip tại Hiển thị. Ảnh so sánh chỉ hiện khi có before. Fallback Lantern 18 cảnh có bảng chi tiết từ benchmark Phase 4.2.

## Nhật ký Phase 5.0

# Bàn giao 14/12/2026 · Production GUI

Mở bằng `python studio.py gui`. Đọc [GUI_ARCHITECTURE.md](GUI_ARCHITECTURE.md) và phần đầu [TASKS.md](TASKS.md). Tự kiểm tra bằng `python -B -X utf8 -m unittest discover -s tests -v`. Không cần thêm model, GLB hoặc đổi Python dùng chung.

**Hiện trạng**. 60/60 test Windows và compileall đạt. Kiểm tra lại 240 ảnh GUI hai truyện, 50 ảnh đo tải và 180 PNG riêng cho GPU. Hủy, tiếp tục, duyệt, khóa, xuất, kiểm tra hash thành công. Bốn lô Hybrid GUI dùng hình học thủ tục. Thiếu GLB khiến Tower sai hình dáng người, ưu tiên mở `runtime-data/accept50-3d95e444/tower-sprite/project.json`. Mẫu Hybrid Lightning có ảnh thật ở `runtime-data/gpu50-204c4189/hybrid-lightning/project.json`. Chỉ duyệt và khóa thử s01 Lantern Sprite. Ảnh còn lại cần người dùng duyệt.

**Bằng chứng**. [Số đo RTX](benchmarks/phase50-rtx3060.json), `runtime-data/accept50-3d95e444/Phase50-Evidence.zip` gồm ảnh chụp, log test, worker, sự kiện và manifest. Đã xem ảnh trên Qt Windows và thử thêm scale 125%. Chẩn đoán tại runtime-data/diag50-9f00efe9. Không lấy thời gian từ máy này làm số Dell.

**Git**. Nhánh master gốc ở 1d29b3a, thư mục .git chính bị giới hạn quyền ghi. Các checkpoint 2d86da9, ce2ea5b, 468a5d4, 0a28e7e và mốc tài liệu cuối nằm trong nhánh phase50 của kho Git cục bộ `runtime-data/phase50-git`, dùng cùng cây source. Lịch sử đi kèm `runtime-data/accept50-3d95e444/StoryImageStudio-Phase50.bundle`. Xem bằng `git bundle list-heads runtime-data/accept50-3d95e444/StoryImageStudio-Phase50.bundle`. Có thể clone bundle vào thư mục mới. Không reset cây nguồn hiện hành. Chưa push.

**Việc còn lại**. Trên Dell có manifest local, chạy `python -B -X utf8 benchmark50.py --manifest runtime-data/library41/manifest.json` và lưu số liệu mới vào [phase50-dell.json](benchmarks/phase50-dell.json) khi đã đối chiếu. Trên RTX cần bộ rig đã có để hoàn tất ma trận benchmark42.py. Xác minh GLB trước khi kết luận về 7 cảnh mỹ thuật. Chưa kiểm tra chuyển cửa sổ giữa màn hình nhiều DPI. Không mở 4.3.

## Nhật ký trước bàn giao

# Phase 5.0 · 14/12/2026 · Hiệu chỉnh giao diện và bảo vệ trạng thái

Đã kiểm tra 60/60 test Windows, compileall. Đã bổ sung vai, địa điểm, đạo cụ, cảnh báo Tower khi thiếu GLB cho người, tiếp tục lô hủy sớm, kiểm tra ảnh cũ và thứ tự xuất. Dell 4.2 có 18 cảnh báo Lantern mỗi hướng, đã hiện trong cửa sổ đối chiếu và xác nhận bằng metadata rig. Tái dùng icon, tránh nạp lại thumbnail khi có SHA-256. Lô 50 cảnh có max tick 109 ms ở lần đo sau, trước tối ưu 488 ms. Qt Windows 100%, thử thêm QT_SCALE_FACTOR=1.25 trên vùng 1092×564. Chưa kiểm chứng đổi DPI giữa hai màn hình.

# Phase 5.0 · 14/12/2026 · Studio PySide6 và smoke Windows

Chạy python studio.py gui. 6/6 test Qt ban đầu đạt, gồm worker thật trên Windows, test xung đột, lỗi worker, cảnh báo rig từ metadata pack41 và đóng khi dựng. Nghiệm thu GUI 30 cảnh đang chạy, thư mục runtime-data/accept50-cfa82f8a. Đã đo 6 lô core 180 PNG Lantern ngang trên RTX, dùng nhân vật thủ tục, chưa có library41 ở đây.

# Phase 5.0 · 14/12/2026 · Dự án, duyệt và xuất ảnh

Thêm stage_update, scale từng vai, review_images theo hướng, ảnh trước, cảnh báo và dịch vụ lưu bản sao, xuất manifest, kiểm tra model. Controller dùng bản làm việc, worker và hàng đợi. 45 test cũ và 4 test dịch vụ đạt. Sprite 2 cảnh thật, duyệt, khóa, dựng lại, xuất vào thư mục tạm, kiểm tra xung đột. Hai lượt Hybrid RTX không GLB qua Compatibility và Forward+.

# Phase 5.0 · 14/12/2026 · Vòng đời worker

Khởi điểm 1d29b3a, sau dfccdc4 chỉ thêm Review41.ps1. Máy i5-12400 RTX 3060, Python 3.11.7, Qt 6.11.2 có sẵn. RenderService hủy cả hàng đợi và job đang chạy, dùng Job Object Windows. 45/45 test đạt khi đặt STORYIMAGESTUDIO_CACHE_DIR dưới runtime-data/phase50-cache. .git chính chỉ đọc, dùng kho Git cục bộ runtime-data/phase50-git trên cùng cây làm việc để tạo checkpoint. Chưa có phiên Dell.

# Phase 4.2 · 13/12/2026

Đã bảo toàn commit `7bdb2dc` và các thay đổi Phase 4.2 đang có trong workspace. Đọc 10 mục của `runtime-data/library41/manifest.json`, xác minh SHA-256, không tải lại GLB. Doctor quick nhận đúng loại tài liệu; doctor full có timeout từng probe và JSON UTF-8. Registry transaction, model fingerprint cache, progress service, cancellation Windows và các sửa bố cục có test.

Trên Dell đã dựng Sprite và Hybrid Compatibility cho lantern/tower, 30 cảnh mỗi truyện, ngang/dọc; 240 PNG đạt kiểm tra kỹ thuật. Hồi quy các engine không đổi đạt 250/250 byte-identical. Đã xem contact sheet wide cho 7 cảnh trọng điểm và các sheet tổng ở `runtime-data/accept42/`.

RTX 3060 không có trên máy đang dùng. Các lượt Forward+, CUDA, Lightning và Hybrid AI ở `benchmarks/phase42-rtx3060.json` được đánh dấu `not_run`; không dùng số Phase 4.1 thay cho kết quả 4.2. Đây là kiểm chứng chéo còn lại, không chặn mở Phase 5 PySide6. Toàn bộ test hiện tại: 45/45; compileall và diff check sạch.

## Trạng thái hiện tại

- Bộ kiểm thử: `python -B -m unittest discover -s tests -v` — 45/45 đạt.
- Build syntax: `python -B -X utf8 -m compileall -q story_engine tests story.py studio.py benchmark_visual.py benchmark42.py pack41.py` — đạt.
- `git diff --check` — đạt. Phase 4.2 được lưu thành Git checkpoint ở bước kết thúc phiên; hash lấy từ `git log -1 --oneline`.
- Việc còn lại: chạy `benchmark42.py` trên RTX 3060 khi có máy và runtime/model cục bộ. Không tải model, asset hoặc ghi số ước tính.
- Lệnh tiếp quản: đọc trạng thái đầu `TASKS.md`, chạy `python -B -X utf8 studio.py doctor --quick --json` và bộ unittest. Không cần dựng lại các lô trong `runtime-data/accept42/`.

## Lịch sử

# Phase 4.1 · 12/12/2026 · Codex

- Kiểm kê tại 48304f3. Doctor xác nhận Dell 7450, i5-7500T, Intel HD 630, Python 3.13.6, Godot 4.8. Không có NVIDIA. LITE lantern đối chứng 60 PNG trong runtime-data/before41, ngang 9,81 s và dọc 11,35 s.
- Đã thêm registry v1, schema mở rộng, cảnh báo nháp và truyện Tiếng chuông dẫn thuyền. Chưa mở GUI.

## Kết quả cuối trên Dell

- Checkpoint tích hợp `36674ce`, sau đó hiệu chỉnh registry, pose, kiểm tra PNG, hủy khi băm model và cập nhật tài liệu. Lấy checkpoint cuối bằng `git log -1 --oneline`. Chưa triển khai GUI. Chạy `python -B -m compileall -q story_engine tests story.py studio.py benchmark_visual.py pack41.py` và `python -B -m unittest discover -s tests -v`, đạt 33/33. Xem lệnh dựng lại trên hai máy ở đầu README.md.
- Dữ liệu nằm trong runtime-data ngoài Git. Gói gốc pack41, manifest cuối library41/manifest.json v1.1, preview.jpg, turn41/turnaround.jpg (8 góc × 6 nhân vật trên gói v1, ánh xạ look không đổi), sockets41b/preview.jpg, dell-sheets41/{characters,poses,expressions,interactions,lighting}.jpg. Manifest hoạt động với cả draft và create. Dùng tệp examples/pack41.json để tải lại nếu đổi máy.
- [Số đo chi tiết](benchmarks/phase41-dell.json). Dell i5-7500T, Intel HD 630 ANGLE, Windows 10, Python 3.13.6, Godot 4.8 Compatibility MSAA 2×. Dựng offline 30 cảnh mỗi lượt ở 1920×1080 và 1080×1920. Có các tiến trình cùng chạy, không kết luận chênh lệch hiệu năng giữa hai phiên bản. Project.render tính cả worker, kiểm tra và bảng duyệt.

| Truyện | Sprite ngang / dọc (s) | Hybrid GLB ngang / dọc (s) |
|---|---|---|
| lantern | 12,76 / 11,34 | 41,14 / 34,10 |
| tower | 13,17 / 13,67 | 42,31 / 40,83 |

- 240/240 PNG, 8/8 lô đạt Project.technical, không có cảnh báo layout, chạy lại không dựng thêm. Đối chứng cùng lantern Sprite bản gốc 48304f3 ở before41 với dell-lite41/compare-wide.jpg và compare-portrait.jpg, mỗi cặp trái cũ, phải mới. Truyện tower dùng vai người và fantasy mới, bản cũ không hỗ trợ. Hybrid là thử nghiệm phân vai riêng, Mi dùng hươu và Bấc dùng chó tuyết. Xem đường dẫn sheet trong dell-lite41/results.json và final-hybrid41/results.json.
- Đã xem các bảng ảnh. Cận mặt Sprite dễ đọc hơn, phân biệt được bến thuyền, rừng thông và tháp. Sau lần thử đầu đã đổi dáng núp của cáo để thấy mặt, viền vàng cho chìa khóa, chỉnh góc xoay khi ôm và gắn vật gần mõm theo xương đầu. Chưa duyệt xuất bản. Đã đánh dấu trong final-hybrid41 các cảnh lantern s04/s15 (cận mặt và che khuất), s20/s28 (ôm), tower s05/s21 (quỳ) và s28 (ôm). KayKit dùng khung giơ tay thay clip ôm riêng. Quaternius thiếu nhiều động tác nhân hóa, clip không có dùng look. Hình đêm tối, chuyển động tay chưa luôn rõ. Chưa kiểm thử blend shape bằng model thật, chưa duyệt mù với người xem độc lập.
- SDXS CPU 4 luồng OpenVINO từ snapshot có sẵn, Sprite tower s01/s02 tại ai41, 2 PNG ngang chung 1 nền mới. Project.render 226,53 s, worker báo 123,91 s, inference 14,43 s, RSS lấy mẫu tối đa khoảng 10,13 GiB. Xem ảnh thấy nhất quán bối cảnh núi và bến. Không tải thêm model AI. Chưa có máy RTX 3060 để chạy lại CUDA, Lightning và Forward+. Không lấy kết quả RTX đời trước thay cho 4.1.

## Lịch sử Phase 4 trước 4.1

## Trạng thái Phase 4.1 (lưu trữ)
Phase 4.2 — Core đã qua kiểm thử trên Dell; sẵn sàng bắt đầu Phase 5 PySide6. RTX 3060 còn cần kiểm chứng chéo.

## Last Updated
2026-12-12 16:45 (UTC+7)

## Last Agent
Antigravity (Tiếp quản từ phiên OpenAI Codex dừng ở commit `df6eed8`)

## Git Commit
- Base commit đã tiếp quản: `df6eed8c79923a7d20c1dfd048783fd978b4e1f5` (`Update StoryImageStudio 12/12/2026 16:10`)
- Git checkpoint local #1: `b670ebe` (`Phase 4: setup handover docs, fix over-shoulder prop & style artifacts, harden draft/resume`)
- Git checkpoint local #2: được tạo ngay sau bản cập nhật tài liệu này (xem `git log -n 1` để lấy hash mới nhất)

## Completed Tasks
- **Phase 1–3.1**: Đã hoàn thành và lưu trữ trong `TASKS.md` và `benchmarks/{dell-7450,phase2-dell-7450,phase3-rtx3060,phase31-rtx3060}.json`.
- **Phase 4 — Thiết lập Multi-Agent & Gia cố code (`b670ebe`)**:
  - Tạo `DECISIONS.md` (10 quyết định kiến trúc cốt lõi) và `HANDOVER.md`; sửa encoding tiếng Việt ở dòng 47 trong `DOWNLOADS.json`.
  - Sửa lỗi `over_shoulder` (`yaw > 100`) dán đạo cụ lên lưng nhân vật và bổ sung posterize nền `low-poly` trong `story_engine/art.py`.
  - Bỏ từ khóa `"diorama"` khỏi `ART["paper-cut"]` và `ART["low-poly"]` trong `story_engine/scenes.py`.
  - Giới hạn `actors[:3]` cho từng cảnh trong `story_engine/director.py:draft()`.
  - Nâng cấp `story.py resume` tự tiếp tục nhánh `portrait` nếu có cảnh đang ở trạng thái `pending`/`failed`.
  - Bổ sung 3 unit test trong `tests/test_story_engine.py` (tổng 20/20 PASS).
- **Phase 4 — Nghiệm thu toàn diện trên RTX 3060 (12/12/2026)**:
  - Kiểm thử vòng đời CLI `story.py` tại `runtime-data/phase4-acceptance/lifecycle` (`draft` TXT/SRT, `prompt`, `library`, `compile`, `validate --repair`, `render` chọn lọc, `resume` ngang và tự phát hiện phục hồi nhánh dọc `s02` `recovered=True`, `lock`/`unlock`, chặn `update`/`regenerate` cảnh khóa, `update` chọn lọc, `regenerate`, `status`).
  - Nghiệm thu 3 truyện 30 cảnh (`lantern`, `garden`, `letter`) ngang/dọc với profile `QUALITY` (`Hybrid` + `lightning4`): 6/6 lô đạt `30/30` unique, 0 lỗi, `warnings = {}`. Kiểm tra trực quan cả 6 `contact.jpg`.
  - Nghiệm thu đa phong cách & truyện dài: `FAST` `cartoon` 30 cảnh ngang/dọc (60 PNG, 30/30 unique), `LITE` Hybrid `low-poly` 30 cảnh ngang/dọc (60 PNG, 30/30 unique), `LITE` Sprite 50 cảnh ngang/dọc (100 PNG, 50/50 unique) và phép đo `sdxs-50` độc lập trên cache trống (`13,901 s` checkpoint 50, `14,426 s` verified, 50/50 PNG).
  - Regression test 370 PNG across Phase 1–3.1: `350/350` PNG khớp từng byte + `20/20` PNG Godot thuần (`gl_compatibility`, `forward_plus`) hợp lệ.
  - Tổng hợp số liệu vào `benchmarks/phase4-rtx3060.json`, cập nhật `TASKS.md`, `README.md`, `ROADMAP.md`.

## In Progress
- Không có (Phase 4 trên RTX 3060 đã hoàn tất nghiệm thu).

## Pending Tasks
- Chạy kiểm chứng chéo Phase 4 trên máy đích **Dell OptiPlex 7450 AIO** (`LITE` Sprite, Hybrid Compatibility và OpenVINO `sdxs` CPU).
- Duyệt mù khả năng hiểu truyện với người xem độc lập, hiệu chỉnh rig glTF/tài nguyên sản xuất thực tế.
- Chỉ mở **Phase 5 GUI (PySide6)** khi người dùng quyết định sau khi rà soát kết quả Phase 4 trên cả RTX 3060 và Dell.

## Modified Files
- `DECISIONS.md` (tạo mới)
- `HANDOVER.md` (tạo mới / cập nhật)
- `DOWNLOADS.json` (sửa dấu tiếng Việt dòng 47)
- `story_engine/director.py`, `story_engine/scenes.py`, `story_engine/art.py`, `story.py`
- `tests/test_story_engine.py`
- `benchmarks/phase4-rtx3060.json` (tạo mới)
- `TASKS.md`, `README.md`, `ROADMAP.md`

## Test Results
- `python -B -m unittest discover -s tests -v`: **20/20 PASS**
- `python -B dependencies.py --verify-gpu`: **31/31 verified (`true`)**
- `python -B studio.py doctor`: **PASS (`NVIDIA_RTX_12GB`)**
- `QUALITY` 3 truyện 30 cảnh ngang/dọc: **180/180 PNG**, `30/30` unique ở cả 6 lô, 0 lỗi, `warnings = {}`
- `FAST` `cartoon` 30 cảnh + `LITE` Hybrid `low-poly` 30 cảnh + `LITE` Sprite 50 cảnh: **220/220 PNG**, 100% unique mỗi lô, 0 lỗi, `warnings = {}`
- `sdxs-50` cache trống: **50/50 PNG** 512×512 phân biệt, `13,901 s` checkpoint 50 (`14,426 s` verified)
- Regression Phase 1–3.1: **350/350 PNG trùng từng byte** + **20/20 PNG Godot** hợp lệ

## Known Issues
- **Máy đích Dell 7450 AIO**: Chưa chạy lại bộ Phase 4 trên Dell với OpenVINO `sdxs` CPU và Intel HD 630 trong phiên RTX này.
- **Chất lượng mỹ thuật**:
  - Nhân vật nội bộ hiện vẫn là khối hình học cơ bản (đủ kiểm chứng bố cục, góc máy, hướng nhìn, đạo cụ và variant); tài nguyên rig glTF sản xuất vẫn chờ nhập khi vào dự án xuất bản.
  - Ở `lantern wide` (`QUALITY`), cặp `s13` và `s16` có `rgb_mae = 2,9599` (cùng nhân vật Bấc một mình trên nền đầm lau).
  - Nếu không khóa `image` hoặc `references[view]` chung, ảnh AI sinh cho `wide` và `portrait` có thể hơi khác về chi tiết phụ hoặc sắc thái nền.

## Runtime Information
- **Source Workspace**: `D:\StoryImageStudio`
- **Runtime Data**: `D:\StoryImageStudioData`
- **Thư mục nghiệm thu mới**: `runtime-data/phase4-acceptance/` (ngoài Git; giữ nguyên toàn bộ `runtime-data/phase4/` cũ không sửa đổi)
- **Máy trạm hiện tại**: B760M GAMING PLUS WIFI DDR4, Core i5-12400, RAM 31,84 GiB, RTX 3060 12.288 MiB VRAM (driver 610.88, CUDA 12.8)
- **Python chính / CUDA venv**: `Python 3.11.7` / `D:\StoryImageStudioData\python\cuda\.venv\Scripts\python.exe` (`torch 2.8.0+cu128`, `diffusers 0.43.0`, `transformers 5.23.0`, `accelerate 1.15.0`, `safetensors 0.8.0`)
- **Godot portable**: `D:\StoryImageStudioData\tools\godot\Godot_v4.8-stable_win64_console.exe` (`4.8.stable.official.6b1d9928d`)

## Next Actions (lưu trữ từ Phase 4.1)
1. Trên máy Dell 7450 AIO sau khi kéo commit mới nhất: chạy `python -B studio.py doctor`, `python -B -m unittest discover -s tests -v`, và chạy thử 1 truyện `examples/stories/lantern.json` bằng `--profile LITE` và `--profile LITE --engine hybrid --ai sdxs`.
2. Rà soát lại `benchmarks/phase4-rtx3060.json` và các `contact.jpg` trong `runtime-data/phase4-acceptance/` trước khi quyết định mở Phase 5 (UI PySide6).

## Exact Commands To Resume
```powershell
Set-Location D:\StoryImageStudio
git status --short
git log -n 5 --oneline
python -B -m unittest discover -s tests -v
python -B studio.py doctor
```

## Dell Recovery Synchronization & CPU Acceptance — 2026-12-17

- Checkpoint RTX đã xác minh: `ea85dfa57c6022b3de7fd63a90a347cb77c99ce2` / tree `84279cbc8ce51070943e2676be7459da546afb64`; nhánh nghiệm thu cô lập `codex/dell-cpu-acceptance-53a1`.
- Dell cũ được giữ bằng `refs/backup/dell-before-53a1` tại `2455df037967e6a4a206216d10d2c83b7fee0564`; checkpoint cũ là ancestor nên thay đổi riêng đã nằm trong lịch sử khôi phục.
- Báo cáo: [DELL_RECOVERY_REPORT.md](DELL_RECOVERY_REPORT.md), [DELL_CPU_ACCEPTANCE.md](DELL_CPU_ACCEPTANCE.md), [benchmark JSON](benchmarks/dell-cpu-acceptance-53a1.json).
- Full unittest có 132 test, 131 PASS / 1 SKIPPED; Storybook offline 120/120 PNG hợp lệ; Hybrid Compatibility 120/120 với fallback hành động Lantern đã ghi rõ. 50 ảnh CPU đạt 21.52 s wide và 25.57 s portrait end-to-end trên tải tổng hợp.
- GUI mở/đóng và Qt suite PASS; GUI live, DPI vật lý, CPU AI chạy lại và visual regression các profile khác vẫn PARTIAL/NOT_TESTED theo báo cáo.
- Tiếp tục từ acceptance branch. Không reset/clean repo Dell gốc, không push. Chờ người dùng review trước Story Director Lite.

## Dell Final Closure & Workspace Normalization — PARTIAL · 17/12/2026

Workspace chính đã chuyển an toàn từ 2455df0 sang `codex/dell-final-closure`, kế thừa checkpoint Dell đã nghiệm thu f7731c8 (tree 55331ab4). Recovery repo, backup ref, acceptance delivery và toàn bộ runtime/user data được giữ nguyên. Runtime Dell cũ được tái sử dụng; không cài package.

Live GUI: import Tower 30 cảnh, tạo project thử riêng, sửa/lưu caption và gọi Preview Sprite đạt. Ảnh Qt grab thật, màn hình 1920×1080, DPI do Qt báo chưa hiệu chuẩn, được đóng gói trong `03_GUI_Dell_Final.zip`. Live RGBA FPS, studios, Save As/open/reopen và các tình huống worker đang chạy còn NOT_TESTED.

Fast Path Sprite test-only: full 0.749s → exact 0.0216s (0 ảnh mới) → forced full 0.6861s. Hybrid focused test 5/5 PASS; fixture GLB trước đó skip đã chạy được. Full baseline Dell vẫn 131/132 PASS, 1 SKIPPED; không chạy lại vì code không đổi. CPU AI bị lỗi metadata NumPy/Transformers trước model load; optional, không sửa môi trường.

Đọc `DELL_FINAL_CLOSURE.md`, `STORY_DIRECTOR_NEXT.md`, `benchmarks/dell-final-closure.json`. Chờ người dùng review trước Story Director Lite.
