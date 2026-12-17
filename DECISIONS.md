## 5.4A · 18/12/2026

Giữ schema v1. Ghi chú hồ sơ, khổ ưu tiên và số cảnh gợi ý là tùy chọn ở cấp storyboard. Không đưa chúng vào fingerprint ảnh. Giữ cue và thứ tự, chấp nhận số cảnh khác mục tiêu. Không xác định quan hệ, chủ vật hoặc rig bằng suy đoán. Kiểm tra giới hạn dựa trên khả năng đã khai báo. Người dùng chọn từng đề xuất và có thể hoàn tác cả nhóm trong hộp thoại. Chỉ hỗ trợ tự áp dụng góc máy chung đủ điều kiện. Không gửi prompt qua mạng.

## 5.3A.1 · 17/12/2026

Không tách layers-v1 theo scene. Phép tráo lớp s12 giữa lô 30 và dựng riêng làm lệch 81 pixel RGB. Giữ thứ tự, giới hạn 12, fallback. Bổ sung xác minh renderer ở L0 ngoài khóa nội dung đã duyệt, kiểm revision lúc ghi và giảm TTL runtime xuống 120 giây. Dịch vụ GPU mới chỉ ở mức thiết kế.

## 5.3A · Runtime & Cache-aware Composition Fast Path · 17/12/2026

Không viết lại renderer hay GUI, không triển khai Persistent AI Worker hay Story Director. Giới hạn danh sách cho phép trong `layer_cache.dependency_key()` ở đúng 4 thuộc tính ghép 2D `("dx", "dy", "order", "scale")`; mọi trường khác (`depth`, `camera`, `facing`, `pose`, `expression`, `animation`, `attachment`, `lighting`, thay đổi `.glb`/asset/driver) đều giữ trong hash để invalidate về Godot (`layers`) hoặc pipeline đầy đủ (`full`). Original Sprite & Storybook Premium chủ đích giữ L0 (`exact`) và L3 (`full`) — trừ L2 `reused_background` cho nền AI khi dùng Sprite+CUDA — vì `local light`, `contact shadow`, `interaction resolver` và `cross-character occlusion` phụ thuộc tọa độ 2D của diễn viên. Lưu cache runtime capability trên đĩa (`runtime-capability-v1.json`) kèm kiểm tra lại toàn bộ `_signature()` + `nvidia-smi` sống mỗi lần `lookup()`, tách biệt khóa theo `python|profile|backend` và không ghi lỗi tạm thời. `layers-v1` tiếp tục khóa theo dãy `job["frames"]` theo thứ tự để bảo đảm determinism; tách key theo từng cảnh độc lập chuyển vào backlog Phase 5.3B.

## 5.2A.1 · Storybook · 17/12/2026

Dừng sau gate2. Giữ schema v1, không sửa truyện. Chỉ đổi khóa render Storybook lên revision 4, khóa nội dung duyệt không đổi. Xếp ba vai theo chiều sâu dọc khi bố cục tự do. Mốc hiển thị vật theo thứ tự trên sàn, ưu tiên neo và transform. Không suy ra tọa độ thế giới từ lời kể. Validator đọc cấu trúc và dùng compiler sẵn có, các nhận xét về ngữ nghĩa do người xem đối chiếu. Không thêm rig, model hoặc backend.

## 5.2A · Storybook Premium · 16/12/2026

Chỉ nâng Storybook Premium theo lựa chọn C. Phiên bản nét vẽ đi vào khóa render có settings, giữ nguyên khóa nội dung và ảnh đã khóa. Chỉ giải tương tác tự động khi đủ dữ liệu. Không lấy lời dẫn làm lệnh sửa cảnh. Hai style thử nghiệm còn lại giữ ID và RGB.

## 5.2A.0 · Thử nghiệm mỹ thuật Sprite · 16/12/2026

Thêm ba giá trị style tự chọn vào schema v1, không migration. Dùng chung lite.sprite_actor, art.compose, dữ liệu neo, cache thumbnail và Project. Chặn kết xuất Premium khi chọn engine khác Sprite. Không thay đổi GLB và quy tắc khóa. Giữ toàn bộ cảnh so sánh ban đầu dù còn điểm yếu.

# RTX 3060 / 16-12-2026

Không tích hợp thử nghiệm nạp trước toàn bộ cast. Cách này đổi nhiều lớp RGBA đã nghiệm thu. Đối chứng và giới hạn nằm trong RTX_ACCEPTANCE_51B2.md.

Giữ lịch sử RTX dcedba6 riêng dù trùng tree 2cf3194. Chọn 2455df0 vì có tổ tiên 02b9cf9 và đúng tree Dell đã công bố. Không merge. Giữ phiên bản cache của dự án cũ, không tự dựng lại ảnh đã khóa. Dự án nghiệm thu được tạo mới.

Thử A/B với cùng khung lặp trong một worker đã cô lập sai lệch ở thao tác gán một thành phần Euler của đèn. Đặt đầy đủ góc (-52, ±32, 0) theo từng khung có chỉ đạo. Ghi thời gian nhập GLB từ inventory vào worker.json, nằm trong thời gian vẽ. Không thay đổi pipeline AI.

# Cập nhật 5.1B.2 · Dell · 15/12/2026

Dùng Godot theo phiên trong editor và lớp RGBA khi kéo. Orbit theo hướng ảnh. Độ sâu bố cục không ghi tọa độ thế giới. Không thay action gốc. Xem [hướng dẫn Hybrid](HYBRID_STUDIO.md).

---

## Chốt Dell 5.1B.1 · 15/12/2026

P0 đạt. Suite 91/91 trong 118,171 giây, compileall đạt. Godot chạy sau khi đã gắn job, 5 lượt hủy và tiếp tục cùng 5 lượt đóng đạt. Character Studio đạt 20 lượt. Đã sửa mapping Deer. CPU AI còn PARTIAL. Xem DELL_ACCEPTANCE_51B1.md và benchmarks/phase51b1-dell.json.


## Lịch sử trước khi chốt Dell

## Dell 5.1B.1 · 15/12/2026 · PARTIAL

Nhánh codex/dell51b1-acceptance từ 2cf3194. Đã khai báo slot Qt cho Character Studio để xử lý lỗi sập khi mở lại. Sprite và Hybrid đạt 240/240 ảnh kỹ thuật. Suite 90/91, đóng khi chạy Godot đạt khi thử riêng. Cần kiểm tra lại shutdown dưới tải, SDXS và mapping Deer. Xem [nghiệm thu Dell](DELL_ACCEPTANCE_51B1.md). Giữ phạm vi 5.1B.1.

## 15/12/2026 · 5.1B.1

Dùng visual riêng theo hướng cho pose, expression và gaze. Áp dụng lên placement sau bước continuity vì ghi expression vào state có thể đổi cảnh sau. Tôn trọng khóa trường. Gắn vật qua điểm 2D có sẵn hoặc ghim riêng trên ảnh, giữ nguyên held. Không tạo rig. Cỏ ở hide có hệ số riêng, mặc định 1. Ảnh nhập tự do chưa có bộ tư thế được xác nhận, không tự thay bằng vai khác. Chỉ cho dựng các chỉnh sửa mới trên Sprite. Thông tin kiểm kê và giới hạn ở CHARACTER_STUDIO.md.

## 15/12/2026 · Hoàn thiện 5.1A

Giữ một bộ ghép Sprite cho nháp và ảnh xuất. Proxy chỉ biến đổi lớp Qt sẵn có. Khi thả, ghép nháp bất đồng bộ, giữ ranh giới Áp dụng và Lưu. Đổi góc máy tác động cả hai hướng theo schema hiện hành. Không ghi camera vào visual. Không cho chỉnh qua Hybrid, Godot, Auto FAST hoặc Auto QUALITY. Auto LITE chọn Sprite. Dữ liệu thử trong bản sao riêng, không ghi lên ví dụ gốc. Camera tự do và điều khiển điểm tập trung độc lập cần bổ sung thiết kế.

## 15/12/2026 · Phase 5.1A

Mở nhánh codex/phase51a-visual-editor từ 7fb4cc3 trong kho RTX riêng. Phase 5.0.1 Hybrid GLB vẫn PARTIAL. Không nhập dữ liệu Dell.

Giữ storyboard v1. Mở rộng tùy chọn scenes[].visual có version 1 với wide và portrait độc lập. Các bảng actors và props dùng ID gốc. dx, dy là phần dịch so với bố cục tự động tính theo chiều rộng và chiều cao khung, scale là hệ số đồng nhất. Điểm neo tỷ lệ ở chân vai hoặc tâm đạo cụ. Vai có thêm mirror và order. Không sửa thứ tự actors, hồ sơ, trạng thái cầm đồ hoặc camera để đổi lớp. Biến đổi áp dụng trong art.compose cho Sprite và Hybrid. Đạo cụ cầm tay có thể được dịch khỏi tay, cần duyệt lại.

Migration khi đọc trả về bố cục trống cho cảnh cũ. Không ghi trường khi chỉ mở. Đặt lại hướng cuối cùng loại bỏ visual. Khi biên dịch chỉ đưa biến đổi của hướng hiện tại vào shot để giữ khóa nội dung của hướng còn lại. Bản ứng dụng cũ kiểm schema nghiêm ngặt sẽ không mở được storyboard đã lưu visual. Dùng Lưu thành nếu cần tiếp tục làm việc với phiên bản cũ.

# Quyết định Kiến trúc & Kỹ thuật (DECISIONS.md)

## Ngày 14/12/2026 · Phase 5.0.1

- Giữ `Window`, `Controller` và `Services`; chỉ tách/hide control ở mức nhỏ. Thiết lập style/engine/backend/profile/renderer là cấu hình toàn project, không đặt trong Inspector cảnh. Dịch label hiển thị nhưng `currentData()` giữ nguyên identifier JSON/API.
- Background Library chỉ dùng reference/variant file sẵn có hoặc ảnh do người dùng nhập. Nhập ảnh kiểm tra ở worker, xác minh SHA-256, lưu project-relative để Save As portable; cảnh báo lệch aspect ratio thay vì tự crop.
- Khi chưa có `before`, nút so sánh bị disable và không giả ảnh hiện tại thành ảnh cũ. Canvas giữ zoom/pan khi nguồn ảnh không đổi.
- Legacy `shots` giữ nguyên payload nguồn trong `storyboard.source`; adapter cảnh báo mọi mapping suy giảm và không suy diễn carry/transfer từ pose. Render fallback chỉ hiển thị thông tin/capability và đường dẫn đến scene, không tự đổi diễn xuất.
- Toolbar có một hành động chính. Các hành động hiếm dùng nằm trong menu; disable review theo trạng thái ảnh/khóa. Filmstrip và nhóm Inspector có thể thu gọn.
- Nhật ký GUI dùng JSONL UTF-8 tại runtime, bỏ qua lỗi ghi log và không chứa prompt hay model content. Windows kiểm tra tiến trình worker sau hủy/đóng GUI.

## Ngày 14/12/2026 · Phase 5.0

- Người dùng chấp thuận mở PySide6 sau review dfccdc4. Không có 4.3. Qt chỉ nạp khi chạy GUI. Không thay package AI hoặc tải GLB, model.
- Một thao tác ghi mỗi lúc. Chỉ thay dự án đang hiển thị khi nhập hoặc mở thành công. Bản sửa chưa lưu tách khỏi bản giao cho worker. Khi hủy, dùng chứng cứ của core để tiếp tục và giữ lần xuất cũ trên đĩa.
- Chọn hướng ở toolbar. Duyệt mỹ thuật theo ảnh, khóa theo ID chung. Hiển thị riêng ảnh cũ, nháp, tham chiếu và ảnh hiện hành. Chỉ xuất PNG đã đối chiếu file, nội dung cảnh và tài nguyên.
- Giữ style và engine cấp dự án theo schema hiện hành. Sprite là lựa chọn sản xuất độc lập. Không tự thay vai theo style. Biến thể và hoạt ảnh dựa trên hồ sơ. Cảnh báo Lantern của 4.2 được ghi rõ nguồn Dell khi xem đối chiếu.

Tài liệu này ghi nhận các quyết định kiến trúc cốt lõi của **StoryImageStudio** và lý do lựa chọn, nhằm đảm bảo mọi agent tiếp quản và người phát triển hiểu rõ ranh giới kỹ thuật trước khi chỉnh sửa mã nguồn.

---

## 1. Tách mã nguồn và dữ liệu runtime (`PathManager`)
- **Quyết định**: Tách rạch ròi mã nguồn theo dõi bởi Git (`D:\StoryImageStudio`) khỏi dữ liệu runtime nặng (`D:\StoryImageStudioData` hoặc `STORYIMAGESTUDIO_DATA_DIR` / `config.local.json`).
- **Lý do**: Trọng số AI (~9,6 GB GPU + ~7,2 GB CPU), Godot portable, cache OpenVINO/PNG, tài nguyên nhập và ảnh render không được phép lọt vào Git index hay GitHub. Việc tập trung phân giải đường dẫn tại `paths.py` giúp đồng bộ code nhẹ nhàng giữa máy Dell và máy trạm RTX 3060.

## 2. Một mã nguồn dùng chung cho Dell 7450 AIO và máy trạm RTX 3060
- **Quyết định**: Dùng chung một codebase cho cả hai cấu hình phần cứng; điều phối tự động theo phần cứng qua `doctor.py` và `story_engine/project.py:choose()`.
- **Lý do**: Giữ tương thích offline trên Dell i5-7500T / Intel HD 630 (profile `LITE`: Sprite/Hybrid offline hoặc OpenVINO `sdxs`), đồng thời khai thác RTX 3060 12 GB (`FAST` dùng `sdxs-cuda`, `QUALITY` dùng `lightning4` FP16).

## 3. Cô lập môi trường Python/AI theo backend
- **Quyết định**: Không sửa Python global hay venv của ứng dụng khác; tạo venv CUDA riêng tại `<runtime>/python/cuda/.venv` kế thừa package sẵn có và cài wheel offline với `--no-deps`. `story_engine` không import `torch`.
- **Lý do**: Ngăn xung đột giữa PyTorch CPU, PyTorch CUDA (`2.8.0+cu128`), OpenVINO, Diffusers và Transformers giữa các dự án khác nhau trên cùng máy Windows.

## 4. Biên tập storyboard offline, không tích hợp trực tiếp API LLM trả phí
- **Quyết định**: `story_engine/director.py` cung cấp `draft` theo quy tắc tiếng Việt (TXT/SRT), `prompt` xuất chỉ dẫn kèm JSON Schema Draft 2020-12 để người dùng gửi thủ công cho LLM bất kỳ, và `parse_json(..., repair=True)` chỉ gỡ fence Markdown và dấu phẩy thừa ngoài chuỗi, từ chối khóa trùng.
- **Lý do**: Đảm bảo vận hành hoàn toàn offline, không phát sinh chi phí API ẩn, không lộ API key/token và kiểm soát chặt chất lượng dữ liệu đầu vào trước khi biên dịch cảnh.

## 5. Biên dịch toàn bộ timeline trước khi lọc cảnh (`compile_board`)
- **Quyết định**: `story_engine/scenes.py:compile_board(board, portrait)` luôn duyệt tuần tự toàn bộ `scenes` từ đầu đến cuối để giải quyết trạng thái (`held`, `ground_items`, `replaces`, `water_target`, `variant`, `expression`, `world`, `locks`) rồi mới cho phép `Project.render` lọc tập cảnh cần dựng (`selected`).
- **Lý do**: Render chọn lọc từng cảnh hoặc khôi phục project dở dang không được làm sai lệch tính liên tục về đạo cụ đang cầm, đồ trên sàn, thời điểm trong ngày hay biến thể trang phục.

## 6. Điều phối Hybrid 2.5D tuần tự: Godot tách lớp RGBA trước, AI CUDA sau
- **Quyết định**: Ở chế độ Hybrid Phase 4 (`story_version == 1`), `studio.py` gọi một tiến trình Godot worker dựng riêng từng cặp `(cảnh, diễn viên)` thành lớp RGBA nền trong suốt, **đợi Godot thoát hẳn giải phóng VRAM**, rồi mới nạp pipeline Diffusers CUDA (`gpu_ai.py`) và ghép cuối bằng Pillow (`story_engine/art.py:compose`).
- **Lý do**: Tránh xung đột VRAM giữa Godot (OpenGL/Vulkan) và SDXL-Lightning (~10,25–12,0 GB đỉnh VRAM trên card 12 GB), đồng thời cho phép `art.py` kiểm soát chính xác thứ tự chiều sâu, bóng tiếp xúc, match light, đạo cụ cầm tay, tia nước và kiểm tra va chạm/biên lớp (`boxes`, `feet`, `warnings`).

## 7. Lưu trữ Project nguyên tử, khóa băm theo nội dung và phục hồi gián đoạn
- **Quyết định**:
  - `Project.save()` ghi ra tệp `.tmp` rồi `replace()` nguyên tử vào `project.json`.
  - Mỗi cảnh có `key` (gồm cả hash cài đặt engine/AI + SHA-256 asset) và `content` (hash nội dung thuần không phụ thuộc backend).
  - Cảnh đã `locked` bị chặn ghi đè khi `regenerate` hoặc khi `update` làm thay đổi `content`.
  - `recover_frame` xác minh PNG hợp lệ của đúng `attempt` và đúng khung hình trước khi đánh dấu `done` (`recovered=True`).
- **Lý do**: Chống mất dữ liệu khi worker bị ngắt giữa chừng (cúp điện, OOM, hết quota), cho phép `resume` tiếp tục chính xác phần còn thiếu mà không dựng lại các cảnh hợp lệ.

## 8. Sàng lọc bảng ảnh không chữ và khóa chất lượng hình ảnh Phase 4
- **Quyết định**:
  - `Project.render()` xuất `contact.jpg` không chữ và ghi danh sách cặp gần giống (`rgb_mae < 3` trên thumbnail 48×48) vào `summary.json`.
  - Bỏ từ khóa `"diorama"` khỏi `ART["paper-cut"]` và `ART["low-poly"]` để tránh SDXL-Lightning sinh khung hộp bìa bao quanh cảnh; áp dụng posterize nền nhẹ cho `low-poly`.
  - Ở góc `over_shoulder` (`yaw > 100`), vẽ đạo cụ cầm tay (`held`) và phụ kiện `belt` **trước** thân nhân vật để tránh dán đạo cụ đè lên sống lưng.
- **Lý do**: Khắc phục các lỗi trực quan thực tế phát hiện trong quá trình kiểm tra contact sheet 30 cảnh của Phase 4 mà không cần thêm dependency hay model nặng.

## 9. Lịch sử trước 14/12/2026 · Điều kiện mở Phase 5 đã được thay thế bằng quyết định ở đầu tài liệu
- **Quyết định**: Chỉ triển khai giao diện desktop PySide6 sau khi core Phase 4 đạt đầy đủ tiêu chí nghiệm thu. MVP không dùng ComfyUI.
- **Lý do**: Giữ lõi ổn định, dễ kiểm thử tự động trên CLI/JSON và tránh kéo theo hệ sinh thái node nặng ngoài phạm vi kiểm soát offline.

## 10. Quy tắc Multi-Agent thống nhất qua `AGENTS.md`
- **Quyết định**: `AGENTS.md` ở gốc repo là nguồn quy tắc chung duy nhất cho mọi coding agent; các tài liệu bàn giao (`HANDOVER.md`, `DECISIONS.md`, `TASKS.md`) bổ trợ ngữ cảnh thực thi và trạng thái kiểm thử, không tạo bộ quy tắc mâu thuẫn.
- **Lý do**: Cho phép bất kỳ agent nào tiếp quản ngay lập tức sau gián đoạn mà không lệch hướng kiến trúc hay làm hỏng runtime hiện có.

## 11. Giao dịch tạo project registry qua staging
- **Quyết định**: Registry xác minh nguồn, bản sao, định dạng asset và project trong thư mục staging; chỉ rename thành đích sau khi hoàn tất. Lỗi, thiếu file, thay đổi trong lúc chép và hủy đều dọn staging.
- **Lý do**: Không để project được coi là hợp lệ trong khi tài nguyên bị thiếu hoặc hỏng.

## 12. Fingerprint model qua metadata có xác minh đầy đủ tùy chọn
- **Quyết định**: Render thường tái dùng SHA đã lưu nếu metadata file không đổi; metadata thay đổi sẽ băm lại. Người dùng có thể yêu cầu `full_verify` để đọc và xác minh lại mọi byte.
- **Lý do**: Tránh đọc nhiều GB mỗi lượt mà vẫn cho phép kiểm tra toàn vẹn đầy đủ và phát hiện model đổi tại cùng đường dẫn.

## 13. Chuẩn dịch vụ GUI và capability theo asset
- **Quyết định**: Project render được gọi qua worker thread và phát stage có cấu trúc, hỗ trợ cancel, timeout, resume. Asset mô tả capability; rig thiếu hành động dùng fallback tương thích kèm cảnh báo. Giới hạn 3 nhân vật mỗi cảnh được hiển thị.
- **Lý do**: Giữ UI phản hồi, không làm rơi vai âm thầm và tránh buộc sprite, humanoid 3D, động vật bốn chân thực hiện chung một bộ pose.

## 14. Đồng bộ phục hồi Dell và nghiệm thu CPU 5.3A.1
- **Quyết định**: Tạo nhánh nghiệm thu trong checkout riêng từ bundle đã xác minh, lưu ref backup trỏ đến HEAD Dell trước đồng bộ; không sửa/reset workspace Dell gốc.
- **Lý do**: Giữ nguyên dữ liệu và lịch sử Dell, đồng thời chứng minh đúng commit/tree checkpoint trước các phép đo CPU.
- **Trạng thái**: Bundle checksum, refs, restore, commit/tree và fsck PASS; nhánh Dell trước là ancestor. Xem `DELL_RECOVERY_REPORT.md`.

## 15. Phân loại bằng chứng CPU
- **Quyết định**: Tách fresh render khỏi exact reuse; số liệu tải benchmark tổng hợp không đại diện storyboard production. Số liệu AI Dell cũ không được tính là lần chạy sau checkpoint.
- **Lý do**: Tránh coi cache hit là render mới và tránh gán bằng chứng lịch sử cho source vừa khôi phục.

## Dell Final Closure · 17/12/2026

- Chọn workspace normalization qua Git bundle vào nhánh mới; giữ checkpoint Dell cũ bằng backup ref và giữ repository recovery độc lập. Không reset, clean, merge hoặc push.
- Không đổi renderer/GUI/cache. Bằng chứng Fast Path hiện live chỉ xác nhận Sprite exact và forced full; không mở cache độc lập hoặc thay quy tắc thứ tự batch.
- CPU AI giữ optional cho tới khi metadata NumPy và dải phiên bản Transformers/tokenizers tương thích trong môi trường tách riêng được chủ động xác minh; không sửa Python chung trong closure.
- Story Director Lite chỉ được khảo sát, không triển khai. Tiếp tục tái dùng director/schema/compile/Registry/Project hiện hành.
- Trạng thái bàn giao PARTIAL vì thiếu live GUI studios/safety và OpenVINO inference; không suy diễn PASS từ ảnh baseline hoặc preview time UI.
