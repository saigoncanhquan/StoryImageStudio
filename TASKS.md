## Kết quả Story Director Lite · 18/12/2026

Đã kiểm kê, mở rộng TXT/SRT/JSON, hồ sơ, continuity, đề xuất có Undo/Redo và prompt clipboard. Tower, Lantern kiểm dữ liệu hai khổ. Dell 7450 i5-7500T, LITE Sprite thủ tục, Storybook Premium offline. Tiếng chuông giữa màn sương 32 cảnh mới ở mỗi khổ Full HD, ngang 19,77 s và dọc 20,08 s. Qt Windows đã thử nhập, áp dụng, lưu, mở lại và dựng chọn. Kiểm tra 50 cảnh mất 9,41 ms. 148/148 PASS. Còn duyệt biên ảnh và vị trí chuông, xem STORY_DIRECTOR_ACCEPTANCE.md. LLM ngoài và thao tác chuột vật lý NOT_TESTED.

## Kết quả cuối 5.3A.1 · 17/12/2026

Đã sửa lỗi Save As do kiểm revision lúc tạo bản sao. Windows RTX 3060, i5-12400, Hybrid người và động vật, Sprite, Storybook, hai hướng. 132/132, 78 tệp compileall, 60+24+120 RGB khớp, 480 SHA lưu trữ. Nền CUDA thật mỗi model một lần miss. GUI all → selected phải dựng lại GLB lần đầu, ghép nóng median 1,242 giây. PARTIAL do giới hạn batch và sai khác lớp. Xem benchmarks/phase53a1-rtx3060.json.

## 5.3A.1 · RTX Windows · 17/12/2026

Đã đo lại Tower s11 SDXS ở khổ ngang, cache nền nóng. Kiểm tra A–F và H trên bản sao Hybrid Compatibility. Cùng đầu vào ghép s12, thay lớp lô 30 làm đổi 81 pixel RGB. Giữ ranh giới thứ tự. Sửa xác minh runtime, cache ZIP, revision, tài nguyên và nhận diện renderer. 17/17 test Fast Path sau sửa. Dell chưa thử.

## 5.3A · Runtime & Cache-aware Composition Fast Path · 17/12/2026

Windows 11, Intel Core i5-12400, RAM 32 GB, NVIDIA GeForce RTX 3060 12 GB, offline, nhánh `codex/phase53a-runtime-fastpath` (`runtime-data/rtx501git`). Runtime discovery từ `9,1685 s` (cold) / `9,9582 s` (doctor full đã qua smoke test) xuống median **`0,0505 s`** trong tiến trình và **`0,0577 s`** xuyên tiến trình (mục tiêu `<= 0,200 s`). Benchmark `Tower s11` Hybrid SDXS CUDA (median 3 lần, 100% khớp RGB forced): `exact` **`0,0449 s`**; L1 `composition` `move` từ `77,4907 s` xuống **`0,7059 s`** (`cpu=0,125 s`, `109,8x`), `scale` từ `29,3026 s` xuống **`0,7018 s`** (`41,8x`, `0` Godot, `0` AI); L2 `layers` (cached bg, `0` inference) `animation` `29,408 s` → **`2,3388 s`**, `camera` `29,2084 s` → **`2,4356 s`**, `attachment` `29,0142 s` → **`2,4296 s`**, `combined` `29,533 s` → **`2,4666 s`**; Sprite + SDXS CUDA `reused_background` median **`0,6965 s`**. Ma trận 6 backend × `{tower, lantern}` × `{wide, portrait}`: **24/24** PASS khớp RGB forced (`0` Godot ở warm Hybrid, `0` inference; lô 3 cảnh `Lantern` Hybrid mất `0,9267–1,3416 s` tổng cộng tức `~0,31–0,45 s/cảnh`). Storybook local light `s13` (`0,6322–0,6530 s`) & 2-actor hug `s20` (`0,7239–0,7701 s`) chạy L3 `full` khớp `art.compose()` trực tiếp. Live RGBA `VisualEditor` Hybrid: cold `1,7101 s`, warm preview median **`0,0889 s`**, kéo **`81,4 FPS`**, `undo_stack_count=4`. GUI thật `s11`: `Rebuilt character layer` `2,6464 s`, `Composition only` `0,8748 s`, `Reused output` `0,0938 s`; `locked_preserved=True`, `portrait_isolated=True`, stale project switch bị bỏ qua (`1`), cancel/close giữa `composing`/`rendering_character` dọn sạch PID (`stop_s=0,142–0,2739 s`, `remaining=[]`, resume đúng `composition`/`layers`). Full unit tests **124/124** (`71,848 s`), compileall & `diff --check` OK, **84/84** legacy RGB, **120/120** archive + **12/12** live Storybook 5.2A.1, **480/480** Hybrid archive SHA khớp. Xem `benchmarks/phase53a-rtx3060.json` và `FASTPATH_ACCEPTANCE.md`. **DELL_NOT_TESTED**.

## 5.2A.1 · Storybook · 17/12/2026

Windows i5-12400, RAM 32 GB, RTX 3060, Sprite Storybook Premium LITE CPU offline, người và thú nhân hóa, không inference. Đã kiểm 120 hàng cũ, dựng gate0 và hai lượt chỉnh, chốt 24 ảnh gate2. Dựng lại Tower và Lantern mỗi truyện 30 ngang và 30 dọc Full HD. 120/120 qua kỹ thuật, 24 khớp RGB gate, 12 khớp lô đo. 60 Original và 24 Cartoon/Paper-cut giữ RGB. Focused 6 Polish, 9 Storybook, 5 Hybrid Studio. Full 115/115 trong 86,765 s. Compileall 74 tệp. Đã thử kéo, cache mẫu, Undo/Redo, lưu mở lại, khóa cũ và mới, tách cảnh và khổ. Có kiểm hủy và đóng trong bộ test. Không chạy lại ma trận Hybrid, CUDA hoặc Dell. Xem benchmarks/phase52a1-rtx3060.json. Chờ duyệt mỹ thuật.

## 5.2A · Storybook Premium · 16/12/2026

i5-12400, 32 GB, RTX 3060, Windows. Sprite CPU LITE offline, người, tiên và thú nhân hóa. 120 PNG mới, 30 mỗi hướng mỗi truyện, không cảnh báo kỹ thuật. 109/109 test, compileall 71 file, 84/84 RGB ngoài phạm vi. Kéo An 58,72 FPS. Mẫu 50 ảnh ngang 28,78 giây ngoài worker trên máy này, thông báo adapter lưu riêng. Xem benchmarks/phase52a-rtx3060.json. Chưa đo Dell hoặc duyệt thương mại.

## 5.2A.0 · Thử nghiệm mỹ thuật Sprite · 16/12/2026

Đã dựng 48 PNG từ Project.render với Sprite CPU LITE offline trên i5-12400, RAM 32 GB, RTX 3060 không inference. Tower s07, s11, s12 và Lantern s03, s13, s20, cả ngang và dọc. RGB cũ 60/60, unit test 100/100, Qt kéo An 58,75–58,85 FPS. Paper-cut mất 2,03 lần render gốc. Project cũ mở nguyên trạng, khóa thật s11 giữ nguyên cả hai tệp trên ba style. Xem benchmarks/phase52a0-rtx3060.json. Dell NOT_TESTED.

## Chốt nghiệm thu RTX ngày 16/12/2026

Đã đối chiếu 180 ảnh có sẵn và dựng 300 ảnh thiếu, tổng 480/480. Đạt hủy và tiếp tục CUDA. Kiểm tra RGB mở rộng còn sai khác Tower s12 ở lớp Mage trên cả hai renderer. Xem RTX_ACCEPTANCE_51B2.md và benchmarks/phase51b2-rtx3060.json. Thiếu elapsed ngoài worker của Forward+ Tower dọc. Không xác nhận Dell Final Closure.

# RTX 3060 / 16-12-2026

Đã phục hồi 10 GLB, xác minh mapping Deer, nạp Registry qua Qt và thử diễn xuất, camera, khóa phiên bản bố cục theo hướng. Đã tái hiện và sửa sai lệch RGB theo thứ tự lô. Chạy 5 bài Hybrid, 17 GUI và toàn bộ 96 bài đều đạt. Compileall đạt trên 65 tệp. Điều kiện đo i5-12400, RAM 32 GB, RTX 3060 12 GiB, Godot 4.8, nhân vật GLB thật, LITE chỉ định Hybrid, MSAA 2×. Xem RTX_ACCEPTANCE_51B2.md và hai benchmark RTX để biết số ảnh từng hướng, nền và giới hạn. Không suy rộng sang duyệt mỹ thuật hoặc Dell Final Closure.

# Cập nhật 5.1B.2 · Dell · 15/12/2026

Đã đo 5 phiên, 95 test, 24 ảnh Full HD, 24 đối chiếu RGB cùng lô. Còn điều tra lệch với lô cũ, đo chuyển project giữa phiên, duyệt che khuất và tiếp đất. Xem [hướng dẫn Hybrid](HYBRID_STUDIO.md).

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

# Phase 5.0.1 · RTX 3060 · 15/12/2026

12 lô × 30 cảnh đạt kiểm tra kỹ thuật, 360 ảnh mới và 360 lượt dùng lại kết quả dự án. Sprite offline, Sprite + SDXS và Sprite + Lightning đều chạy hai hướng trên hai truyện. CUDA dùng cấu hình thử riêng. 21 nền mới, 7 lượt tái dùng nền SDXS. Lượt Lantern ngang nạp SDXS 119,27 giây, cần theo dõi khi chuẩn hóa runtime.

- Đã kiểm tra baseline 60bffb7, diff từ f680f11, sửa kiểm tra tên dành riêng Windows và đồng bộ luồng đọc thumbnail khi kết thúc test. 74/74 test đạt, compileall và git diff --check đạt.
- Đã chạy GUI PySide6 thật bằng Qt, nhập storyboard cũ, chỉnh sửa, duyệt, khóa, xuất, hủy và tiếp tục, đóng lúc Godot đang chạy. Không còn PID con được theo dõi. Xem số đo kèm điều kiện và kết quả từng hướng tại `benchmarks/phase501-rtx3060.json`.
- Đã đo Sprite offline ngang và dọc cho Lantern và Tower. Đối chiếu ID cảnh, nhân vật và lời dẫn từ job với storyboard. Xem riêng Tower s11, s12 và Lantern s20 trước khi duyệt mỹ thuật.
- Còn mở trong 5.0.1 gồm runtime CUDA mặc định, bốn cấu hình Hybrid GLB khi có library41, xác nhận fallback thực tế và thử hai màn hình DPI khác nhau. Không nghiệm thu thay bằng số liệu cũ.

# Phase 5.0.1 · GUI Hardening & UX Polish · 14/12/2026

**Trạng thái:** hoàn thành code và kiểm thử cục bộ; nghiệm thu DPI vật lý đa màn hình và GPU RTX không áp dụng trên Dell hiện tại. Không bắt đầu 5.1.

- [x] An toàn/lifecycle: ghi event UTF-8; save JSON nguyên tử và dọn tệp tạm; bỏ kết quả/lỗi từ tác vụ project cũ; không nhận ảnh cũ làm ảnh hiện hành. Test Sprite đổi project trong lúc render; test hủy Godot và đóng GUI khi worker Godot chạy trên Windows, xác nhận process tree đã kết thúc.
- [x] Import: storyboard v1 và `examples/production.json` legacy 50 cảnh đều qua `compile_board`; giữ source gốc, cảnh báo transition, props nhân bản theo địa điểm và pose carry không đủ dữ liệu.
- [x] Background Library: duyệt local references/variants, search, hướng ảnh, time/lighting, preview, import PNG/JPEG/WebP, xác thực format/kích thước/SHA, cảnh báo aspect ratio, lưu project-relative và Save As. Hash/copy import chạy trong worker; test file hỏng, SHA và portability.
- [x] UX: inspector thu gọn; project settings tách riêng; search/status filter/tooltip/filmstrip; action, pose, camera, lighting và trạng thái hiển thị tiếng Việt nhưng lưu identifier gốc; toolbar một hành động chính; nút theo trạng thái; preview giữ zoom và compare yêu cầu ảnh `before`.
- [x] Fallback: dialog bảng đủ 18 warning Lantern wide hiện có với scene, caption, actor, asset, action/pose, kết quả, nguyên nhân, capability/đánh giá; nhấp đúp chuyển cảnh. Warning không tự sửa nội dung.
- [x] Hiển thị: Qt Windows thật 1920×1080/96 DPI; chụp cửa sổ 1366×768 và 1920×1000; Qt scaling mô phỏng 125% và 150%, 150% ở 910×512 logical vừa khít 1365×768 pixmap. Đổi DPI vật lý/đa màn hình: NOT_TESTED.
- [x] `python -B -X utf8 -m compileall -q studio_gui story_engine tests studio.py` và `python -B -X utf8 -m unittest discover -s tests -v`: 73/73 PASS. Test thật Godot/Windows chạy được. Log: `runtime-data/phase501-temp/phase501-unittest.txt`.
- [ ] RTX 3060/CUDA/Lightning/Forward+: NOT_TESTED — registry Windows chỉ thấy Intel HD Graphics 630; không có `nvidia-smi`. Không thay kết quả bằng benchmark 5.0/4.2.
- [x] Git checkpoint 5.0.1: đã lưu trong kho Git cục bộ `runtime-data/phase501-repo`, nhánh `codex/phase501-gui-hardening`; không push và không đổi `.git` chính.

**Bằng chứng giao diện và thông tin host:** [GUI_ACCEPTANCE_501.md](GUI_ACCEPTANCE_501.md), [phase501-dell.json](benchmarks/phase501-dell.json), log unit test và screenshot trong `runtime-data/phase501-temp/`.

# Phase 5.0 · Kết quả ngày 14/12/2026

**Đã triển khai GUI. Nghiệm thu một phần.** Trên Windows build 26200, i5-12400, RTX 3060 12 GB, driver 610.88, Godot 4.8, Python 3.11.7, PySide6 6.11.2. Không thay các package dùng chung. Không tải model hoặc bộ GLB. Chi tiết ở [benchmark RTX](benchmarks/phase50-rtx3060.json) và [tài liệu GUI](GUI_ARCHITECTURE.md).

- [x] Kiểm tra cửa sổ hiện qua nhánh `studio.py gui`, compileall, 60/60 unittest. Log UTF-8 ở `runtime-data/accept50-3d95e444/unittest.txt`. Test Qt cô lập QSettings và dùng offscreen. Nghiệm thu dùng Qt Windows và engine thật.
- [x] Tạo, mở, sửa camera và tỷ lệ, lưu hai truyện. 240/240 PNG được kiểm tra lại với Project.technical ở cả 8 tổ hợp. Duyệt, khóa và xuất một ảnh. Test dựng lại ảnh bị từ chối, đóng khi đang dựng, bản sao, tranh chấp ghi và ảnh bị thay.
- [x] Lô tải riêng 50 cảnh biến thể từ s01. Sprite 11,317 giây, kiểm tra 1,029 giây, xuất 0,957 giây. Kiểm lại thứ tự, kích thước và SHA-256 cho đủ 50 file. Không cộng dữ liệu các lần đo thử trước vào số nghiệm thu.
- [x] Đã kiểm tra ảnh chụp sáng/tối, khung ngang/dọc, bảng ảnh Hybrid Lightning và Tower. Bài đo Qt 100% dùng vùng 1366×705 và 1920×1000. Đã xem thêm ảnh QT_SCALE_FACTOR=1.25. Đã xem 18 cảnh báo từ dữ liệu Dell 4.2 trong GUI, test metadata pack41 tái hiện 18 cảnh báo. Không dùng chúng làm kết quả render GLB 5.0.
- [x] Doctor quick/full, CUDA chạy được. 31/31 file GPU qua kiểm tra hash. OpenVINO và LCM-IR không sẵn sàng. Giữ runtime gốc, chuyển cache chung sang runtime-data/phase50-cache. Sáu phép đo dùng benchmark42.measure, Lantern ngang, 30 cảnh mỗi lượt. Hybrid Compatibility 20,71 s, Forward+ 16,87 s, Sprite SDXS CUDA 86,33 s, Sprite Lightning 126,75 s, Hybrid SDXS 47,51 s, Hybrid Lightning 63,90 s. Tất cả 180 ảnh đạt kiểm tra và hit cache khi chạy lại. Thời gian gồm chi phí nạp và kiểm tra, khác thời gian inference.
- [ ] Dell 5.0 và nghiệm thu hai máy với GLB là NOT_TESTED. Máy này không có runtime-data/library41/manifest.json hoặc bản sao GLB. Chưa đo đủ ma trận 4.2 RTX cả hai truyện, hai hướng với rig thật. Giữ nguyên báo cáo 4.2 ban đầu. Còn cần đánh giá nét mặt, góc tối, tương tác ôm và quỳ. Không mặc định duyệt mỹ thuật dựa trên PNG hợp lệ.

| Lô Qt thật, nhân vật thủ tục | Ngang | Dọc |
|---|---:|---:|
| Lantern Sprite | 0,611 s cho 1 ảnh, hủy lô kế sau 0,780 s, tiếp tục 29 ảnh trong 6,767 s | 6,546 s |
| Lantern Hybrid | 12,738 s | 11,779 s |
| Tower Sprite | 7,738 s | 7,692 s |
| Tower Hybrid | 12,109 s | 13,591 s |

Khởi động 1,354 s tính từ đầu script, RSS rỗi 157,9 MiB, đỉnh GUI khi dựng 218,1 MiB và đỉnh cây 483,4 MiB trong lô offline. QTimer 50 ms có p95 khoảng 63–68 ms khi dựng 29–50 ảnh, khoảng lớn nhất 419 ms lúc tiếp tục. Có chạy test đồng thời trong một phần lần đo. Tệp đo và sự kiện trong runtime-data/accept50-3d95e444. Kết quả core ở runtime-data/gpu50-204c4189, chẩn đoán ở runtime-data/diag50-9f00efe9. Tower Hybrid chưa có GLB hiển thị gấu thay người, GUI cảnh báo 30 cảnh mỗi hướng. Dùng Tower Sprite hoặc gán GLB. Cảnh ôm trong Hybrid Lightning vẫn giống đưa tay về phía nhau.

## Nhật ký milestone theo thứ tự mới đến cũ

# Phase 5.0 · 14/12/2026 · Hiệu chỉnh giao diện và bảo vệ trạng thái

Đã kiểm tra 60/60 test Windows, compileall. Đã bổ sung vai, địa điểm, đạo cụ, cảnh báo Tower khi thiếu GLB cho người, tiếp tục lô hủy sớm, kiểm tra ảnh cũ và thứ tự xuất. Dell 4.2 có 18 cảnh báo Lantern mỗi hướng, đã hiện trong cửa sổ đối chiếu và xác nhận bằng metadata rig. Tái dùng icon, tránh nạp lại thumbnail khi có SHA-256. Lô 50 cảnh có max tick 109 ms ở lần đo sau, trước tối ưu 488 ms. Qt Windows 100%, thử thêm QT_SCALE_FACTOR=1.25 trên vùng 1092×564. Chưa kiểm chứng đổi DPI giữa hai màn hình.

# Phase 5.0 · 14/12/2026 · Studio PySide6 và smoke Windows

Chạy python studio.py gui. 6/6 test Qt ban đầu đạt, gồm worker thật trên Windows, test xung đột, lỗi worker, cảnh báo rig từ metadata pack41 và đóng khi dựng. Nghiệm thu GUI 30 cảnh đang chạy, thư mục runtime-data/accept50-cfa82f8a. Đã đo 6 lô core 180 PNG Lantern ngang trên RTX, dùng nhân vật thủ tục, chưa có library41 ở đây.

# Phase 5.0 · 14/12/2026 · Dự án, duyệt và xuất ảnh

Thêm stage_update, scale từng vai, review_images theo hướng, ảnh trước, cảnh báo và dịch vụ lưu bản sao, xuất manifest, kiểm tra model. Controller dùng bản làm việc, worker và hàng đợi. 45 test cũ và 4 test dịch vụ đạt. Sprite 2 cảnh thật, duyệt, khóa, dựng lại, xuất vào thư mục tạm, kiểm tra xung đột. Hai lượt Hybrid RTX không GLB qua Compatibility và Forward+.

# Phase 5.0 · 14/12/2026 · Vòng đời worker

Khởi điểm 1d29b3a, sau dfccdc4 chỉ thêm Review41.ps1. Máy i5-12400 RTX 3060, Python 3.11.7, Qt 6.11.2 có sẵn. RenderService hủy cả hàng đợi và job đang chạy, dùng Job Object Windows. 45/45 test đạt khi đặt STORYIMAGESTUDIO_CACHE_DIR dưới runtime-data/phase50-cache. .git chính chỉ đọc, dùng kho Git cục bộ runtime-data/phase50-git trên cùng cây làm việc để tạo checkpoint. Chưa có phiên Dell.

# Phase 4.2 · 13/12/2026

## Trạng thái hiện tại

- [x] Giữ nguyên checkpoint 7bdb2dc và các thay đổi cục bộ Phase 4.2; không reset/revert. Library41 được nạp từ `runtime-data/library41/manifest.json`, 10 mục được kiểm tra qua Registry, gồm SHA-256 của từng tài nguyên. Không tải lại GLB.
- [x] Doctor quick/full phân biệt storyboard, registry, asset manifest và download manifest; nhận thư viện đăng ký ngoài thư mục mặc định; báo tệp model, runtime và dấu vết inference tách biệt; có JSON UTF-8 và timeout theo probe. Kiểm tra Dell: quick thành công; full với timeout 20 giây trả `timeout` cho OpenVINO và LCM-IR, không báo runtime là sẵn sàng.
- [x] Tạo project registry trong thư mục staging, xác minh file nguồn/đích, định dạng PNG/GLB và hủy stage khi lỗi. Test thiếu asset, thay đổi khi sao chép, lỗi ghi, hủy và project đích có sẵn.
- [x] Cache fingerprint model theo metadata file, xác minh lại khi metadata đổi và có `full_verify`; test cache hit, model đổi, cache hỏng, file hỏng giữ nguyên metadata và hủy khi băm.
- [x] Dịch vụ render có progress event chuẩn, queue cho GUI, cancellation, timeout, lỗi có cấu trúc và resume. Test hủy process tree thật trên Windows. Giới hạn 3 diễn viên trong một cảnh được công bố; không cắt bớt vai.
- [x] Bổ sung cử chỉ/quy tắc theo capability metadata: cận mặt theo anchor, ngăn đạo cụ vào vùng mắt/mặt, pose quỳ theo rig, động vật bốn chân áp đầu khi thiếu hug với cảnh báo. Đã xem sheet Phase 4.2; night fill có trong renderer.
- [x] Duy trì ba hướng sản xuất: Storybook 2D (sprite), Cartoon 3D (KayKit/humanoid) và Nature Low-poly (động vật bốn chân Quaternius), không ép chung bộ pose.
- [x] Trên Dell, chạy Sprite và Hybrid Compatibility cho `lantern` và `tower`, mỗi truyện 30 cảnh ngang/dọc; 240 ảnh đạt kiểm tra kỹ thuật, có sheet trước/sau và sheet 7 cảnh trọng điểm trong `runtime-data/accept42/`. Regression Phase 1/Sprite/Godot/Hybrid đạt 250/250 ảnh trùng byte tại `runtime-data/regression42-9045f47c/summary.json`.
- [ ] RTX 3060 chưa có trên máy hiện tại. `benchmarks/phase42-rtx3060.json` ghi kết quả Dell đã đo và đánh dấu rõ Hybrid Forward+, SDXS CUDA, SDXL-Lightning cùng hai Hybrid AI là chưa chạy. Không mượn benchmark Phase 4.1 để thay thế. Phép đo RTX 3060 cần chạy trên máy có card và runtime/model tương thích.
- [x] Đã chạy `python -B -m unittest discover -s tests -v`: 45/45 đạt; `compileall` và `git diff --check` đạt.
- [ ] Chưa tạo Git checkpoint Phase 4.2; cần hoàn tất cập nhật tài liệu và commit source.

Điều kiện thực địa: Dell OptiPlex 7450 AIO, i5-7500T, Intel HD 630, Windows 10, Python 3.13.6, Godot 4.8; OpenVINO/LCM-IR probe bị giới hạn 20 giây trong lần full doctor này. Các kết quả RTX 3060 Phase 4.2, VRAM và AI CUDA chưa đo. Core đã sẵn sàng mở Phase 5 PySide6; nghiệm thu RTX là kiểm chứng chéo, không chặn khởi động UI.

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

### Core, duyệt cảnh và CLI 4.1

- Project khóa liên tiến trình qua .writer.lock và revision chống ghi đè từ phiên cũ. Khóa từng ảnh chứa phiên bản engine, composer và SHA-256 nội dung model khi sử dụng AI. Mỗi lô có job_id, sự kiện tiến độ, hủy bằng threading.Event hoặc Ctrl+C, timeout, lỗi RenderError.details, trạng thái lưu bền và resume. Job mới chỉ nhận đủ báo cáo và manifest khớp số lượng, thứ tự, ID, caption, engine, tên tệp, kích thước, PNG giải mã được, bố cục Sprite/Hybrid. Job dở dang thiếu manifest phải dựng lại. Duy trì khả năng khôi phục PNG đơn lẻ của project cũ chưa có job_id.
- CLI gồm python -B story.py registry <manifest.json>, create <project> <story> --manifest <manifest.json> --bindings <bindings.json> (ví dụ {"characters.an":"knight"}), render <project> --progress --timeout 900, resume <project>, check <project> [--portrait], mark <project> --ids s01 --issue "Lệch tay", resolve <project> --ids s01, lock <project> --ids s01. Check đối chiếu timeline, tài nguyên, trạng thái, hash, manifest, cache và cảnh báo layout. Bố cục Godot thuần chưa đo. Nghệ thuật do người dùng xem contact sheet, ghi lỗi và duyệt. RGB MAE chỉ giúp tìm cặp gần giống.
- Chạy ngoài sandbox vì Windows chặn TemporaryDirectory. 3/3 test_jobs.py đạt gồm hủy worker Sprite thật, timeout, resume, writer, revision, sửa manifest, hỏng ảnh, đánh dấu rồi duyệt. Đã chạy CLI registry, create, render --progress --timeout 90, mark, resolve, lock trên tower s01 tại runtime-data/core41-94a92f52, xem trực quan hai nhân vật trên bến.
- Hồi quy Dell thật, Python 3.13.6, Intel HD 630 ANGLE, Godot 4.8 Compatibility, không AI, 1920×1080 và 1080×1920. Xác minh 250/250 PNG trùng byte tại runtime-data/regression41-71859046/verified.json. Sprite beacon ngang 50 (6,10 s), production Sprite ngang/dọc mỗi lô 50 (9,48 / 8,36 s), Godot thuần 50 (50,62 s), Hybrid 50 (32,05 s). Có tải khác đồng thời, không dùng số này để so tốc độ tuyệt đối. Báo cáo summary.json ban đầu chọn nhầm bản beacon cho production ngang và dùng Hybrid cũ hơn. Đã đối chiếu đúng bản production Sprite Phase 2 và dựng lại Hybrid bằng source base41 của 48304f3 trên cùng máy. Chưa chạy lại Forward+, CUDA, SDXS và Lightning trong lô này.

### Phase 4.1 · Tạo dáng, bố cục, nền và ánh sáng

- Chuyển Sprite thủ tục sang `story_engine/lite.py`, thêm hình người và fantasy, khuỷu tay và đầu gối, ánh mắt, biểu cảm, điểm gắn. Giữ cách chọn ảnh PNG cho pose cũ. Godot thủ tục có Marker3D bàn tay và đầu, chân sải, khẩu hình và biểu cảm cho các cảnh có direction.
- `story_engine/scenes.py` và `art.py` xử lý bố cục riêng cho ngang/dọc, cận mặt, trao nhận, đặt vật, độ sâu theo chân, bóng sát chân, sắc độ và hướng chiếu sáng, chuyển tọa độ điểm gắn từ lớp RGBA qua crop, resize và viền. Audit có thêm sockets/items. Không ước lượng depth từ nền.
- Location nhận `ground_anchors` theo ID nhân vật, ví dụ `{"mi":[0.32,0.82]}`. Tọa độ x 0.08–0.92, y 0.72–0.97 tính trên khung đầu ra. Không đặt x hoặc depth cùng lúc. `forbidden_zones` chứa các hình chữ nhật [trái,trên,phải,dưới] chuẩn hóa, kiểm tra **điểm chân** khi compile. Trường obstacles cũ tiếp tục cảnh báo theo hộp bao. `palette` là màu #RRGGBB. `backgrounds` ánh xạ tên biến thể sang ảnh PNG dùng chung cho hai hướng khi chọn `scene.background_variant`. Không chọn biến thể sẽ dùng references[view] hoặc image như cũ. Foreground dùng cùng phép crop với nền.
- 12/12/2026, 6/6 test mới `python -B -m unittest discover -s tests -p test_composition.py -v`. Thử 180 khung Sprite 640×360 và 360×640 qua compose trên lantern/garden/letter (đổi species tạm trong RAM cho letter), 0 cảnh báo, xem lantern ngang và letter dọc ở `runtime-data/art41-3a2d4a2d`. Đã chỉnh độ dốc lông mày, tóc và tay ôm sau lần xem này.
- Dell HD 630, Hybrid LITE offline Compatibility, lantern ngang 1920×1080 30/30, 31,952 s theo Project.render, không có cặp gần giống hay cảnh báo layout (`runtime-data/art41-a3dcdf7b`). Xem bảng ảnh rồi sửa chân chạy, vật đặt xuống và bụi cây khi núp. Dựng lại s09/s11/s18/s25/s26 5/5 trong 18,346 s (`runtime-data/art41-5e95e706`), đã xem contact.jpg. Hai phép đo có thể trùng tải công việc khác, không dùng đối chiếu tốc độ.
- Còn hạn chế khi ôm trong Hybrid do xếp lớp theo từng người, tay có thể giống chạm nhau. Ánh sáng là phép hiệu chỉnh RGB và gradient, không mô phỏng ánh sáng phản xạ vật lý. Hình người/fantasy thủ tục dành cho Sprite. Dùng GLB phù hợp cho Hybrid.

### Phase 4.1 • Gói nhân vật và đạo cụ thật

- `PACK41.md` và `examples/pack41.json` ghi nguồn, dung lượng và cách lấy 10 GLB CC0 khóa theo commit (12.859.256 byte). Đã tải và xác minh hash. Kenney chỉ khảo sát.
- Chạy `python -B pack41.py runtime-data/pack41 runtime-data/production41` với Godot 4.8 Compatibility ANGLE Intel HD 630, MSAA 4×. 10/10 ảnh RGBA 512² đạt, worker vẽ 19,622 s và ghi 0,225 s. Xem `runtime-data/production41/preview.jpg`. Đã dùng hai adapter KayKit, Quaternius cho 6 nhân vật và 4 đạo cụ, kiểm tra nạp registry. Godot báo lỗi đọc kho chứng chỉ hệ thống nhưng vẫn dựng offline và trả mã 0.
- Lô `runtime-data/poseprobe41/preview.jpg` gồm 25 ảnh Rogue và Fox 384², 21,50 s toàn lệnh. Phát hiện vương miện chìm tóc rồi chạm biên. Sau chỉnh offset và framing, `runtime-data/sockets41b/preview.jpg` đạt 6/6 ảnh 288×512 không chạm biên, thấy sách theo tay, vương miện theo đầu và đuôi cáo ở góc ngang. Một số tư thế GLB chỉ gần đúng (khom thay quỳ, gói v1 thiếu ôm dùng look). Chưa thử blend shape mặt vì 6 model không có morph target.

### Kiểm thử tích hợp

- 32/32 unittest đạt, gồm 3 test registry, cảnh báo và snapshot file trong project mới. ID cô tiên ở tower đã đổi thành tien_may để tránh trùng thư viện. Đã xem 48 góc xoay GLB tại runtime-data/turn41/turnaround.jpg. Đã thêm cảnh trí offline và hiệu chỉnh điểm mang đồ bốn chân.

# Trạng thái ngày 12/12/2026

## Phase 4 — Dịch vụ sản xuất truyện và nghiệm thu trên RTX 3060 ngày 12/12/2026

- [x] Khởi tạo cơ chế Multi-Agent (`DECISIONS.md`, `HANDOVER.md`) và giữ `AGENTS.md` làm quy tắc chung duy nhất. Sửa lỗi mã hóa tiếng Việt ở dòng 47 trong `DOWNLOADS.json`.
- [x] Sửa lỗi chất lượng hình ảnh và gia cố Phase 4:
  - Sửa `story_engine/art.py:compose()` khi nhân vật quay lưng ở góc `over_shoulder` (`yaw > 100`): đạo cụ cầm tay (`held`) và phụ kiện `belt` được vẽ trước thân nhân vật thay vì dán đè lên sống lưng.
  - Bỏ từ khóa `"diorama"` khỏi `ART["paper-cut"]` và `ART["low-poly"]` trong `story_engine/scenes.py` để tránh khung hộp bìa quanh ảnh; bổ sung posterize nền cho `low-poly` trong `story_engine/art.py`.
  - Giới hạn `actors[:3]` cho từng cảnh trong `story_engine/director.py:draft()` (vẫn lưu đủ toàn bộ nhân vật nhắc tới vào `characters`).
  - Nâng cấp `story.py resume` tự tiếp tục nhánh `portrait` nếu còn cảnh ở trạng thái `pending`/`failed`.
- [x] Bổ sung 3 unit test mới trong `tests/test_story_engine.py`; chạy `python -B -m unittest discover -s tests -v` đạt 20/20 test (`4,354 s`).
- [x] Kiểm thử vòng đời CLI `story.py` (`draft` TXT/SRT, `prompt`, `library`, `compile`, `validate --repair`, `create`, `render --ids s01 s06 s07`, `resume` tự động cả nhánh ngang và dọc sau gián đoạn, `lock`/`unlock`, chặn `update`/`regenerate` cảnh khóa, `update` chọn lọc chỉ dựng lại `s01`, `regenerate --ids s06`, `status`) tại `runtime-data/phase4-acceptance/lifecycle`: đạt toàn bộ (`near = []`, `s02` portrait `recovered = true`).
- [x] Nghiệm thu 3 truyện 30 cảnh (`lantern`, `garden`, `letter`) ngang/dọc với profile `QUALITY` (`Hybrid` + `lightning4` + `gl_compatibility`, 180 PNG Full HD) tại `runtime-data/phase4-acceptance/quality`: đạt 6/6 lô (`30/30` unique ở cả 6 lô, 0 lỗi PNG, `warnings = {}`). Kiểm tra 6 contact sheet xác nhận đạo cụ `over_shoulder` (`lantern s19`, `letter s10`, `s17`) đã bị lưng che tự nhiên, tia nước `garden s18` và thay thế hạt thành hoa `s21` hiển thị đúng, `paper-cut` hết viền hộp bìa `diorama`, và `letter` hết trùng `s07`/`s20`. Ghi nhận 1 cặp gần giống `lantern wide` (`s13`/`s16`, `rgb_mae = 2.9599`).
- [x] Nghiệm thu đa phong cách và câu chuyện dài 30–50 cảnh trên cả 3 profile tại `runtime-data/phase4-acceptance/`: `FAST` `cartoon` 30 cảnh (60 PNG, 30/30 unique), `LITE` Hybrid `low-poly` 30 cảnh (60 PNG, 30/30 unique), `LITE` Sprite 50 cảnh (100 PNG, 50/50 unique) và phép đo độc lập `sdxs-50` trên cache trống (50/50 PNG 512×512 khác nhau, mốc 1 / 5 / 10 / 20 / 50 lần lượt `10,224 / 10,552 / 10,949 / 11,732 / 13,901 s`, đỉnh VRAM PyTorch `1.460,4 MiB`).
- [x] Regression test Phase 1–3.1: `350/350` PNG khớp từng byte (`phase1_sprite_50`, `phase2_sprite_wide_50`, `phase2_sprite_portrait_50`, `hybrid_offline_gl_50`, `hybrid_offline_forward_50`, `hybrid_sdxs_cuda_50`, `hybrid_lightning4_50`) và `20/20` PNG Godot thuần (`gl_compatibility`, `forward_plus` mỗi loại 10 ảnh) hợp lệ. Toàn bộ số liệu lưu trong [benchmark Phase 4](benchmarks/phase4-rtx3060.json).
- [ ] Chạy lại bộ Phase 4 trên máy đích Dell OptiPlex 7450 AIO (`LITE` Sprite, Hybrid Compatibility và OpenVINO `sdxs` CPU) và duyệt mù người xem độc lập trước khi mở giai đoạn Phase 5 PySide6.

| Lô nghiệm thu | Profile / Engine | Số cảnh | Tổng (s) | Render (s) | Unique | Cặp gần giống |
|---|---|---:|---:|---:|---:|---|
| `lantern` ngang | `QUALITY` (`hybrid` + `lightning4`) | 30 | 68,73 | 43,00 | 30/30 | `s13`/`s16` (`2,9599`) |
| `lantern` dọc | `QUALITY` (`hybrid` + `lightning4`) | 30 | 65,43 | 40,55 | 30/30 | — |
| `garden` ngang | `QUALITY` (`hybrid` + `lightning4`) | 30 | 64,81 | 39,28 | 30/30 | — |
| `garden` dọc | `QUALITY` (`hybrid` + `lightning4`) | 30 | 70,96 | 44,30 | 30/30 | — |
| `letter` ngang | `QUALITY` (`hybrid` + `lightning4`) | 30 | 75,88 | 50,57 | 30/30 | — |
| `letter` dọc | `QUALITY` (`hybrid` + `lightning4`) | 30 | 86,59 | 61,97 | 30/30 | — |
| `cartoon` ngang | `FAST` (`hybrid` + `sdxs-cuda`) | 30 | 46,69 | 21,09 | 30/30 | — |
| `cartoon` dọc | `FAST` (`hybrid` + `sdxs-cuda`) | 30 | 37,81 | 13,54 | 30/30 | — |
| `low-poly` ngang | `LITE` (`hybrid` + `offline`) | 30 | 10,60 | 8,35 | 30/30 | — |
| `low-poly` dọc | `LITE` (`hybrid` + `offline`) | 30 | 11,19 | 9,09 | 30/30 | — |
| Truyện 50 cảnh ngang | `LITE` (`sprite` + `offline`) | 50 | 8,17 | 4,64 | 50/50 | — |
| Truyện 50 cảnh dọc | `LITE` (`sprite` + `offline`) | 50 | 9,89 | 6,53 | 50/50 | — |

Điều kiện đo: chạy trên RTX 3060 12 GB, PyTorch `2.8.0+cu128`, Godot `4.8.stable`, mọi lô dùng thư mục mới dưới `runtime-data/phase4-acceptance/` với `0` lỗi PNG và `0` cảnh báo layout (`warnings = {}`). Lưu ý hình ảnh: nhân vật nội bộ vẫn dùng khối hình học cơ bản (chờ rig glTF sản xuất ở giai đoạn nhập tài nguyên), nền sinh theo hướng dọc/ngang có thể khác nhẹ sắc thái hoặc chi tiết phụ khi không khóa cùng tệp `image` tham chiếu.

## Phase 3.1 — Kiểm chứng sản xuất AI trên RTX 3060

- [x] Xác minh 31/31 tệp, tổng 9.626.920.983 byte. Bảy tệp trọng số khớp SHA-256 Git LFS. Hai mươi bốn tệp cấu hình/tokenizer khớp Git blob SHA-1 từ metadata nguồn và đã có SHA-256 trong manifest. `python dependencies.py --verify-gpu` chạy lại phép kiểm tra cục bộ.
- [x] Dependency Manager nhận đúng snapshot SDXS Diffusers và bộ SDXL Base FP16 ghép với UNet Lightning 4 bước. Đã suy luận thật trên venv CUDA hiện có, giữ PyTorch `2.8.0+cu128` và CUDA 12.8.
- [x] Hai model sinh 50 nền khác nhau trên cùng 10 prompt, mỗi prompt có năm seed. So SDXS 512×512 một bước với Lightning 1024×1024 bốn bước. Cả hai dùng CFG 0. Lượt ấm dùng tiến trình mới và đọc đủ 50/50 PNG của từng model.

| Số nền | SDXS lạnh | SDXS ấm | Lightning lạnh | Lightning ấm |
|---:|---:|---:|---:|---:|
| 1 | 12,19 s | 2,47 s | 24,74 s | 6,33 s |
| 5 | 12,60 s | 2,49 s | 41,82 s | 6,42 s |
| 10 | 13,03 s | 2,52 s | 63,09 s | 6,54 s |
| 20 | 13,88 s | 2,59 s | 105,71 s | 6,78 s |
| 50 | 16,23 s | 2,79 s | 235,82 s | 7,49 s |

Mốc là thời gian cộng dồn của một lượt đến khi nền tương ứng đã ghi vào cache, hoặc đã đọc ở lượt ấm. Mốc lạnh gồm đọc và hash snapshot, import, nạp pipeline, suy luận và mã hóa PNG cache. Sao ảnh sang thư mục duyệt và tạo contact sheet là các bước đo riêng. Tổng thời gian suy luận 50 nền lần lượt 3,59 s và 214,53 s. SDXS dùng batch tự chọn tối đa 2, Lightning dùng batch 1.

Các cặp ảnh gốc cho thấy SDXS thiên về màu sáng, bề mặt vẽ và đường nét thô hơn. Lightning có nhiều lớp và chi tiết hơn, thường cho màu dịu nhưng hay tạo khung giấy cắt, nhất là cảnh đêm. Cả hai đôi khi tạo thêm người ở chợ, lặp nguồn sáng hoặc dựng ngoại cảnh ở cảnh phòng đèn. SDXS phù hợp duyệt nhanh. Lightning phù hợp chọn nền chính sau khi duyệt bố cục. Nên giữ một nền đã duyệt cho mỗi bối cảnh liên tiếp để tránh đổi phong cách giữa các cảnh cùng địa điểm.

| Hybrid 50 cảnh, 10 nền | Cache lạnh | Cache ấm |
|---|---:|---:|
| SDXS ngang | 35,54 s | 25,64 s |
| SDXS dọc | 33,15 s | 24,54 s |
| Lightning ngang | 85,31 s | 29,03 s |
| Lightning dọc | 83,37 s | 29,33 s |

Hybrid dùng Compatibility và ghép ánh sáng cho cả hai model. Thời gian tính đến hết xác minh PNG. Cả 12 lô chuẩn, gồm nền riêng và Hybrid, xuất 600 PNG với 0 lỗi. Đỉnh VRAM toàn card trong lượt 50 nền SDXS và Lightning lần lượt là 2.265 và 12.026 MiB. PyTorch báo Lightning vuông cấp phát tối đa 10,49 GiB và dự trữ 13,99 GiB trên Windows WDDM. VAE SDXL chuẩn chỉ cắt tile khi một cạnh vượt ngưỡng 1024 px. Hai độ phân giải Hybrid Lightning 1344×768 và 768×1344 vượt ngưỡng ở cạnh dài.

- [x] Hồi quy so 300 cặp PNG lạnh/ấm của sáu phép đối chứng, tất cả trùng pixel. Cache Hybrid ấm đọc lại 10/10 nền, giữ nguyên thứ tự 50 cảnh. Bảy unit test đạt, gồm hai test mới cho phát hiện hỏng tệp cùng kích thước và mốc thời gian khi cache trộn hit/miss.
- [x] Lỗi OOM thật được tạo bằng giới hạn allocator trong tiến trình thử riêng. SDXS ở giới hạn 15% VRAM giữ mô hình trên GPU, giảm batch 8 xuống 4 và sinh đủ 8 ảnh. Lightning ở giới hạn 58% chuyển sang model CPU offload sau một lần OOM và sinh đủ hai ảnh 1024×1024. Mỗi phép thử có một lần phục hồi. Các lô chuẩn không ghi nhận OOM.
- [x] Thử bộ prompt dành mặt sàn ở tiền cảnh trên Lightning, giữ nguyên cast, seed, 50 cảnh và placement. Hai lô xuất thêm 100 PNG, lượt ngang 88,90 s và dọc 81,72 s. Cầu đá, hầm và phòng đèn rõ hơn. Bến cá vẫn có vị trí chân ngoài cầu gỗ và đầm lau vẫn cần căn lại vị trí trong vài cảnh. Bộ storyboard thử ở `runtime-data/phase31-verification/story-dry-foreground.json`. Các cặp trước/sau nằm trong `runtime-data/phase31-ai/so-sanh-huong-my-thuat-*.jpg`.
- [x] So Lanczos và Real-ESRGAN anime trên hai nền SDXS và hai nền Lightning, cùng đầu ra 2×. Tile 256 thành công, thời gian 0,56 s với Lanczos và 8,40 s với Real-ESRGAN. Real-ESRGAN làm sạch nhiễu và siết viền, đồng thời làm mịn vân giấy và thay đổi một số nét đá. Giữ Lanczos mặc định.
- [x] Thử riêng ngưỡng tile VAE 512 px với năm prompt/seed đầu của Lightning vuông. Suy luận mất 16,77 s so với 23,17 s của năm ảnh chuẩn. Đỉnh cấp phát PyTorch giảm từ khoảng 10,49 xuống 7,69 GiB. Sai lệch tuyệt đối trung bình theo kênh trên năm cặp ảnh là 1,50–2,57 mức trên thang 0–255. Giữ ngưỡng mặc định của checkpoint cho quy trình chuẩn trong khi phép thử 512 px mới có năm ảnh.

Xem [benchmark Phase 3.1](benchmarks/phase31-rtx3060.json), gồm cả bộ prompt/seed, thời gian từng giai đoạn, đỉnh RSS và GPU, hồi quy pixel và các lượt thử bổ sung. Contact sheet và ảnh so sánh nằm ngoài Git trong `runtime-data/phase31-ai`. Bản dựng vẫn cần duyệt vị trí chân, nhân vật phụ do AI thêm và chênh lệch chất liệu giữa lớp 3D và sprite trước khi dùng cho video cuối.

## Phase 3 trên RTX 3060 ngày 12/12/2026

- [x] Workspace bắt đầu sạch trên `master`, commit `cfd928a50d14eba53daea68e8423c137b39332ae` khớp đầu nhánh GitHub. Storyboard 50 cảnh và benchmark Dell đều có trong commit.
- [x] Máy B760M, Core i5-12400, Windows build 26200, 31,84 GiB RAM nhìn thấy và khoảng 442,58 GiB trống ổ D lúc kiểm kê. Driver NVIDIA 610.88, WDDM, 12.288 MiB VRAM. `nvidia-smi` báo CUDA UMD 13.3, PyTorch `2.8.0+cu128` dùng CUDA 12.8. Phép nhân ma trận FP32 và FP16 thành công, compute capability 8.6, profile `NVIDIA_RTX_12GB`.
- [x] Dò Python 3.11, 3.13, các bản uv 3.10/3.12 và môi trường audio ở ổ D. Python 3.11 dùng torch CUDA, Transformers 5.23.0, Accelerate 1.15.0, Safetensors 0.8.0. Cả hai pipeline Diffusers 0.43.0 import trong venv CUDA riêng. Transformers trên môi trường này dùng CLIPImageProcessorPil do thiếu TorchVision. Python 3.13 dùng torch CPU, TorchVision 0.29.0 lỗi khi thiếu NumPy. OpenVINO và snapshot CPU của Dell chưa có trong runtime dự án tại máy RTX. Các lỗi pip check thừa kế liên quan riêng PyMuPDF và ViNeu thiếu ONNX Runtime.
- [x] Metadata hai venv audio đọc được. Một venv có Python 3.10.19, torch 2.7.1+cu128 và Diffusers 0.33.1. Venv kia có Python 3.12.13, torch 2.8.0+cu128 và thiếu Diffusers. Cả hai phép thử import trong sandbox chạm giới hạn 90 giây. Venv CUDA riêng kế thừa Python 3.11 đã vượt qua kiểm tra.
- [x] Godot 4.8 portable đã đối chiếu SHA-256 của ZIP. Compatibility dùng OpenGL 3.3 và Forward+ dùng Vulkan 1.4.341, cả hai báo adapter RTX 3060. Một phép thử vô hiệu hóa Vulkan xác nhận Godot chuyển sang Direct3D 12. Phép thử khác trên bản project cục bộ tắt thêm fallback Direct3D 12, xác nhận CLI phát hiện renderer tự đổi và xuất lại cả lô hai cảnh bằng Compatibility.
- [x] Fixture glTF dùng texture RGB, cùng clip ở frame 0 và 30 và thêm một góc máy khác. Cả hai renderer xuất ba khung Hybrid với MSAA 2× và atlas RGBA. Điểm bao alpha thay đổi giữa frame 0/30 và khi chuyển camera. Ambient và shadow có trong đường dựng scene, bóng tiếp xúc trong module ghép. Shadow/ambient chưa có phép đo chất lượng A/B riêng. Tài nguyên rig sản xuất vẫn cần duyệt.
- [x] Đã xem contact sheet Hybrid ngang và dọc. Màu khăn và hình dáng nhân vật nhất quán. Lớp 3D vẫn có chất liệu khác sprite, nhiều hành động trong caption chưa thể hiện trọn trong mẫu kỹ thuật. Depth và foreground hiện dựa vào placement và PNG RGBA đã căn chỉnh.
- [x] Năm unit test Phase 1/2 đạt. So từng byte với bản source ban đầu và đối chứng Phase 2 tại máy RTX, 50 PNG Sprite Phase 1 và 100 PNG Sprite Phase 2 ngang/dọc đều trùng.
- [x] Phép thử ép Forward+ lỗi khởi tạo và không có renderer thay thế bên trong Godot xác nhận CLI ngắt lượt thử sau 60 giây nếu chưa có ảnh đầu tiên, rồi xuất đủ hai ảnh bằng Compatibility. Fixture foreground RGBA xác nhận phần phủ che đúng vùng và phần trong suốt vẫn giữ nền bên dưới.
- [x] Real-ESRGAN NCNN Vulkan xác nhận dùng RTX 3060 và chạy đủ 1, 5, 10, 20 nền offline. Tile tự động chạy cả bốn lô; tile 128 chạy thêm hai ảnh. Khi so ở 1024×1024, bản anime làm đường cong mượt hơn nhưng đổi độ dày và làm mất một số chi tiết dây mảnh, giữ Lanczos mặc định. Cần duyệt thêm trên nền SDXL sau khi có checkpoint.
- [x] SDXS CUDA, SDXL-Lightning, Hybrid có AI, cache lạnh/ấm và phục hồi OOM được nghiệm thu ở Phase 3.1 trong mục trên.
- [ ] Chạy bản Phase 3 trên Dell để kiểm tra lại iGPU và OpenVINO của máy đích. Số Dell dưới đây lấy nguyên từ benchmark Phase 2.

| Lô 50 cảnh | RTX ngang | RTX dọc | Dell ngang |
|---|---:|---:|---:|
| Sprite | 4,53 s | 3,43 s | 7,62 s |
| Godot Compatibility | 14,68 s | 11,27 s | 30,73 s |
| Godot Forward+ | 14,72 s | 12,13 s | — |
| Hybrid offline Compatibility | 12,95 s | 11,23 s | 24,32 s |
| Hybrid offline Forward+ | 13,82 s | 13,27 s | — |

Mười lô core xuất đủ 500 PNG hợp lệ, mỗi lô có 50 ảnh khác nhau và một contact sheet. Thời gian trong bảng là wall-clock đến hết xác minh PNG. JSON có thêm thời gian toàn tiến trình gồm contact sheet, thời gian Godot dựng/đọc texture, mã hóa PNG và RSS. Đỉnh VRAM toàn card cho Godot Compatibility/Forward+ ngang lần lượt 1.389 và 1.657 MiB theo `nvidia-smi` lấy mẫu 200 ms. Mức nền desktop khoảng 1,3 GiB. Log Godot ghi cảnh báo kho chứng thư Windows trong sandbox; kết quả render offline đã được xác minh.

Real-ESRGAN x4 anime và thu về 1024×1024 mất lần lượt 3,25 / 4,68 / 6,97 / 11,88 giây cho 1 / 5 / 10 / 20 ảnh, gồm tiến trình NCNN và bước thu ảnh. Lanczos mất 0,03 / 0,13 / 0,90 / 0,66 giây trong các lượt tương ứng. Mỗi điểm là một lần đo. Thời gian mã hóa PNG dao động trong hai lượt cuối. Đỉnh VRAM toàn card của các lô Real-ESRGAN từ 2.495 đến 3.453 MiB.

Các số đo, đối chứng và hạng mục chưa đo nằm trong [benchmark Phase 3](benchmarks/phase3-rtx3060.json). Contact sheet ngang 2500×980 được dựng lại từ PNG đã đo, cùng các sheet dọc, fixture và log thử nằm trong `runtime-data/phase3-core`, `runtime-data/phase3-upscale` và `runtime-data/phase3-fixtures`, đều được Git bỏ qua.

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

## Dell Recovery Synchronization & CPU Acceptance — 2026-12-17

- [x] Đã xác minh bundle/ZIP, phục hồi Phase 5.3A.1 vào nhánh nghiệm thu cô lập; backup ref Dell cũ và lịch sử ancestry được ghi trong `DELL_RECOVERY_REPORT.md`.
- [x] Unit suite 132 PASS, 1 SKIPPED; compileall và diff check PASS.
- [x] Storybook Premium offline: 120/120 PNG hợp lệ; Hybrid Compatibility: 120/120 PNG hợp lệ. Lantern Hybrid ghi rõ capability fallback rig.
- [x] Benchmark Sprite CPU fresh 12/30/50 ảnh ngang/dọc; 50 ảnh dưới 60 giây ở hai hướng.
- [ ] GUI live canvas/DPI vật lý và studio thao tác thủ công: NOT_TESTED; GUI launch/close và Qt automated tests PASS.
- [ ] CPU AI chạy lại sau restore: NOT_TESTED; doctor probe OpenVINO/LCM timeout, artifacts Dell cũ chỉ làm tham khảo.
- [ ] Regression live Original/Cartoon/Paper-cut: NOT_TESTED trong lượt này.
- Xem [nghiệm thu Dell](DELL_CPU_ACCEPTANCE.md), [khôi phục Dell](DELL_RECOVERY_REPORT.md) và [JSON benchmark](benchmarks/dell-cpu-acceptance-53a1.json). Chờ người dùng review trước Story Director Lite.

## Dell Final Closure & Workspace Normalization — 17/12/2026

- [x] Đồng bộ an toàn workspace chính sang nhánh `codex/dell-final-closure` kế thừa f7731c8; backup ref Dell cũ và recovery repo giữ nguyên.
- [x] Xác nhận runtime/data dir/Godot hiện có; không tạo venv, sửa Python dùng chung, cài package hay tải model.
- [x] GUI live: Tower JSON → 30 scene hợp lệ → project test riêng → edit caption/save → Preview Sprite; Qt grab 1280×705 trên màn hình 1920×1080.
- [x] Fixture GLB: `test_hybrid_studio.py` 5/5 PASS; Fast Path Sprite exact reuse + forced full fallback đã đo trên project test.
- [ ] GUI Save As/open/reopen, edit studio, lock/orientation, cancel/resume, measured Live RGBA FPS/preview latency/GUI RAM: NOT_TESTED.
- [ ] Fast Path Hybrid L1–L3, corruption, undo/redo và safety khi worker chạy: NOT_TESTED live.
- [ ] CPU AI SDXS/LCM model load/inference/cache miss-hit: BLOCKED trước model load do NumPy metadata/Transformers, không sửa shared env.
- [ ] Live Original/Cartoon/Paper-cut regression: NOT_TESTED; không rerender 240 ảnh đã nghiệm thu.
- [x] Khảo sát Story Director hiện hữu và ghi `STORY_DIRECTOR_NEXT.md`; không triển khai chức năng mới.
- [x] Bàn giao PARTIAL tại `StoryImageStudio_Dell_Final`; kiểm tra package/bundle nằm trong gói xác minh.

Xem `DELL_FINAL_CLOSURE.md` và `benchmarks/dell-final-closure.json`. Dừng chờ review trước Story Director Lite.
