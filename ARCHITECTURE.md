## 5.4A · Story Director Lite

studio_gui.services.parse_story dùng director.segment và draft, hoặc adapter JSON hiện có. story_engine.planning lấy hồ sơ từ characters, registry và ghi chú director. Registry.resolve có thể trì hoãn compile để story_validation.validate trả hai job ngay trong lần kiểm tra. Phân tích continuity, biên ảnh và góc máy đọc job trong bộ nhớ. Không khởi động AI hoặc Godot. Bước tạo dự án vẫn kiểm tài nguyên và fingerprint qua Registry.create trên worker.

StoryEditor dùng PlanningPanel với ba tab, bảng chọn theo hàng và QUndoStack cục bộ. Thay đổi dự án hiện hữu qua Project.stage_update rồi luồng lưu có revision. source tách biệt caption. Khóa áp dụng cả hai khổ và không tạo đề xuất cho cảnh đã đặt bố cục thủ công. Renderer tiếp tục nhận danh sách cảnh theo thứ tự gốc. Không tách cache theo cảnh.

## 5.3A.1 · Ranh giới ghi và tái sử dụng

Project kiểm revision trong khóa writer và kiểm lại ngay trước lưu khi tệp đã tồn tại. Save As ghi mới vào thư mục staging. Trước khi chấp nhận ảnh, kiểm lại asset chính và nhận diện renderer. Dấu renderer của L0 nằm ở từng output, tách khỏi content của ảnh khóa. Cache lớp chỉ theo chuỗi GLB. Chi tiết trong RUNTIME_FASTPATH.md và CACHE_SAFETY_REPORT.md.

## 5.3A · Runtime & Cache-aware Composition Fast Path · 17/12/2026

`story_engine/runtime_cache.py` cache capability vào `<cache>/runtime-capability-v1.json` (khóa `python|profile|backend`, re-validate `_signature()` + `nvidia-smi` mỗi lần tra, bỏ qua khi `bypass_cache=True`). `story_engine/layer_cache.py` giữ `dependency_key()` trừ đúng `dx`/`dy`/`order`/`scale` để khôi phục ZIP RGBA `layers-v1` khi `gl_compatibility`/`forward_plus` giữ nguyên khóa 3D. `studio.py` hỗ trợ `--project-worker` (bỏ `production.contact_sheet()` dư) và `--direct-runtime`, phân loại `extra["execution"]` (`composition`, `layers`, `reused_background`, `full`). `story_engine/project.py` dùng `_REVIEW_THUMBS` (SHA-256 LRU-128) cho `review()`, tự kích hoạt `--project-worker --direct-runtime` cho CUDA runtime hợp lệ và trả về `execution` cho `studio_gui/window.py` hiển thị lên `job_line`. Chi tiết xem `RUNTIME_FASTPATH.md` và `CACHE_DEPENDENCY_MATRIX.md`.

## 5.2A · Storybook Premium · 16/12/2026

art.compose tiếp tục điều phối. premium.actor dùng book_acting cho hình thể, lớp chi và điểm grip. premium.landscape dùng book_places, book_light đi theo tọa độ thực của vật. Không có worker mới. Xem STORYBOOK_PRODUCTION.md để phân biệt khóa render với khóa nội dung.

# Kiến trúc StoryImageStudio

## Phase 5.0.1 · Gia cố GUI

`studio_gui/window.py` vẫn là cửa sổ điều phối, `Controller` và `Services` giữ nguyên ranh giới. Inspector nhóm phân cảnh, nhân vật, diễn xuất, camera, đạo cụ, nền và ánh sáng; cấu hình toàn project nằm trong `ProjectSettingsDialog`. Các nhãn action, pose, camera, ánh sáng và trạng thái được dịch ở lớp trình bày, `currentData()` vẫn giữ identifier schema.

Tìm kiếm lọc theo ID, caption, vai, địa điểm, action và camera. Filmstrip bật/tắt qua **Hiển thị**. Toolbar giữ một hành động chính; dựng lại, từ chối, ghi lỗi, xuất, thư viện và cấu hình nằm trong menu hoặc Inspector. Preview giữ zoom/pan khi nguồn ảnh giữ nguyên. So sánh chỉ hoạt động khi có tệp `before`; không giả định ảnh hiện hành là ảnh trước.

Background Library chỉ đọc thumbnail/reference/variant đang có, không sinh nền. Import PNG/JPEG/WebP được xác minh định dạng, kích thước, SHA-256 và nội dung trong job worker; tệp được sao chép thành `assets/backgrounds/<sha>.<ext>` để Save As đóng gói cùng project. Cảnh báo tỷ lệ cho biết khả năng cắt/kéo giãn. Không có ảnh thật thì giao diện nêu rõ thiếu reference.

JSON `shots` cũ được chuyển qua `adapt_legacy_shots`: văn bản nguồn được giữ nguyên trong `storyboard.source`, trường/action không chuyển được xuất cảnh báo. Adapter không suy đoán thao tác `carry` từ pose; thời gian lùi hoặc cùng đạo cụ xuất hiện ở địa điểm khác được đánh dấu `transition`/tham chiếu riêng và cảnh báo để người biên tập soát lại.

Nhật ký UTF-8 JSONL do `story_engine.eventlog` ghi ở `<runtime>/logs/gui-events.jsonl`; chỉ lưu ID tác vụ, trạng thái, mã lỗi và đường dẫn, không lưu prompt/model content. Khi dừng Godot, event lưu PID/tree, mã thoát và trạng thái thu hồi. Sau lệnh dừng, worker kiểm tra các PID đã ghi nhận trong tối đa 12 giây. Nếu thiếu psutil thì trạng thái thu hồi là null.

## Phase 5.0 · Ứng dụng desktop

`studio.py gui` nạp Qt theo nhu cầu. [GUI_ARCHITECTURE.md](GUI_ARCHITECTURE.md) mô tả luồng điều khiển, dữ liệu và kiểm thử. Engine 4.2 vẫn giữ phiên bản cũ cho đầu vào cũ. Trường tùy chọn `scene.state.<actor>.scale` giới hạn 0,75–1,2 và ưu tiên hơn scale của hồ sơ trong cảnh đó. Không đặt trường này sẽ giữ cách tính cũ.

`Project.stage_update` kiểm tra cả hai hướng trên bản làm việc. `Project.save` ghi nguyên tử dưới writer lock và kiểm tra revision. Mỗi hàng ảnh có thể lưu `before`, `warnings` và `art`. Dựng phiên bản mới sẽ bỏ quyết định mỹ thuật của ảnh trước khỏi hàng hiện hành. Lệnh khóa chung vẫn qua `Project.approve`. Cảnh đang bị từ chối hoặc còn lỗi không khóa được.

RenderService theo dõi Future và Event dưới RLock. Đóng dịch vụ phát tín hiệu hủy, hủy phần chờ và trả về ngay. Windows dùng Job Object để kết thúc cây worker và probe, dự phòng taskkill khi không gắn được. `STORYIMAGESTUDIO_CACHE_DIR` tùy chọn chuyển cache chung sang nơi ghi được, giữ nguyên vị trí model, Python và Godot.

## Bổ sung Phase 4.1

Registry v1 nhận `{"version":1,"assets":[...]}`. Mỗi mục có id, type (human, animal, fantasy, character, prop, environment), version dạng chuỗi, source, license, metadata dạng object, capabilities dạng danh sách và profile theo [schema](story_engine/storyboard.schema.json). Các tệp tính từ thư mục manifest. Registry tính fingerprint SHA-256 gồm metadata, hồ sơ và nội dung tệp, đối chiếu nếu đã khai báo. Nhiều manifest không được trùng ID. Có thể dùng ID chuỗi thay cho hồ sơ trong bản nháp hoặc ánh xạ bằng tệp --bindings như `{"characters.an":"knight","props.key":"key1"}`. Bước create sao chép tệp vào assets trong project và giữ ID vai của storyboard. Legacy vẫn nhận hồ sơ trực tiếp. Prop tùy chỉnh cần ảnh PNG, kể cả khi ảnh được kết xuất từ GLB.

Xem [cấu hình adapter](PACK41.md). Trường turn của từng pose ghi góc quay tuyệt đối theo hướng nhìn. state.yaw ghi đè khi cần xoay mẫu. Góc qua vai ưu tiên xoay lưng. Phụ kiện 3D theo xương và đạo cụ 2D theo socket chiếu có đường xử lý riêng. Điểm mõm thú bốn chân ước lượng theo xương đầu. LITE nhận species human và fantasy, các loài khác có thể cung cấp PNG theo pose. Nền offline mẫu trong landmarks.py. Trường backgrounds ánh xạ tên biến thể sang PNG, chọn bằng background_variant. ground_anchors và forbidden_zones kiểm tra điểm chân chuẩn hóa. obstacles cảnh báo hộp bao. Không có ước lượng độ sâu tự động.

## Phase 4.2 — Doctor, transaction và cache

`doctor.py` phân loại storyboard, registry (có profile), asset manifest (có assets nhưng không profile) và download manifest. `--quick` chỉ kiểm kê; `--full` probe backend trong tiến trình riêng với `--probe-timeout`. JSON UTF-8 có trường riêng cho sự hiện diện file model, runtime probe và bằng chứng inference gần nhất. Các manifest thư viện ngoài runtime được lưu trong `assets/registries.json` và hiện theo danh mục asset đã đăng ký.

`Registry.create` sao chép vào staging cạnh thư mục project, đối chiếu hash nguồn và bản sao, kiểm tra định dạng file, tạo project rồi mới rename staging thành project đích. Khi có lỗi hoặc cancellation, staging bị dọn. `model_cache.py` ghi SHA-256 và metadata (đường dẫn, kích thước, mtime/ctime, inode) để render thường không đọc lại toàn bộ model; metadata đổi làm băm lại. `full_verify=True` đọc lại toàn bộ trọng số để phát hiện hỏng giữ nguyên metadata.

## API nền cho GUI

`RenderService` đưa `Project.render` vào một worker thread duy nhất và gửi event qua queue. Các stage chuẩn: preparing, validating, loading_runtime, loading_model, compiling_model, generating_background, rendering_character, composing, verifying, saving, done, cancelled, failed. Hủy và timeout được chuyển thành `RenderError.details`; project ghi trạng thái để resume. Tiến trình Godot/Python được kết thúc theo process tree trên Windows. Giới hạn hiện tại là ba diễn viên trong một cảnh, theo schema và renderer.

Capability của asset quyết định hành động có thể dựng. Rig bốn chân thiếu hug dùng áp đầu/cọ má và có cảnh báo. Không sinh giả blend shape. Ba hướng sản xuất là Storybook 2D với sprite biểu cảm, Cartoon 3D với KayKit/humanoid và Nature Low-poly với động vật bốn chân Quaternius.

Project.render chạy đồng bộ trong worker của ứng dụng gọi, nhận hàm gọi lại progress, cancel (threading.Event), timeout (giây). Lỗi RenderError.details có mã. Khóa hệ điều hành và revision bảo vệ các lần ghi. Khóa cache bao gồm phiên bản engine, composer và fingerprint tệp model khi cần AI. Kiểm tra manifest, thứ tự, ảnh, kích thước và layout trước khi nhận cả lô. Resume dựng lại lô mới nếu thiếu bằng chứng. Chỉ project cũ thiếu job_id mới dùng phục hồi từng PNG. Project.technical kiểm tra kỹ thuật. Project.mark và approve quản lý duyệt tay theo ID chung hai hướng. Không suy luận chất lượng mỹ thuật từ hash hay RGB MAE.

## Phase 4 · Dịch vụ sản xuất

Luồng biên tập đi từ văn bản đến storyboard phiên bản 1, sau đó đến job tương thích với `studio.py`. Chỉ job có `story_version=1` dùng bố cục mới. Các lệnh Phase 1–3.1 vẫn dùng đường xử lý trước đây. Không nhập torch trong editor. Máy Dell và RTX nhận cùng danh sách cảnh theo thứ tự.

### Story Director và Character Studio

- `story_engine.director.draft` nhận chuỗi tiếng Việt hoặc SRT. `import_board` đọc TXT, SRT, JSON. `prompt` xuất chỉ dẫn kèm schema và nguyên văn đầu vào. Ứng dụng không kết nối LLM. `parse_json` từ chối khóa trùng và chỉ sửa cú pháp trong phạm vi cho phép. Bản nháp chưa gán đủ vai hoặc địa điểm cần người viết bổ sung.
- `story_engine.schema.check` duyệt tập từ khóa JSON Schema dùng trong dự án. Chạy `python -m story_engine.schema` sau khi sửa cấu trúc để đồng bộ [schema JSON](story_engine/storyboard.schema.json). Kiểm tra tham chiếu, thời gian, quyền sở hữu và khóa nằm ở bước biên dịch.
- `character_library` gộp hồ sơ theo ID, từ chối ghi đè hồ sơ khác cùng ID. Project chụp bản sao hồ sơ lúc tạo để thư viện cập nhật không tự làm đổi truyện cũ. Tám nhân vật trong `characters.json` dùng tạo hình nội bộ thỏ, gấu, cáo. `scale` quy định chiều cao tương đối, `build` quy định độ rộng, `coat` và `scarf` định màu. Trang phục mặc định là khăn. Ngoại hình khác cần khai báo `variants` hoặc tài nguyên riêng. `attachments` ánh xạ ID đạo cụ sang head hoặc belt.
- Sprite đọc PNG theo pose hoặc pose:expression. Hybrid dựng từng vai bằng mesh Godot nội bộ hoặc GLB/glTF của hồ sơ. `animations` ánh xạ ID sang clip thật, `animation_frame` tính ở 30 FPS. Thuộc tính rig là tên hồ sơ rig. Chưa có tự động gắn xương hay chuyển chuyển động giữa các bộ xương. Điểm gắn phụ kiện dùng tọa độ lớp ảnh.

### Scene Director và continuity

`story_engine.scenes.compile_board(board, portrait)` luôn giải quyết cả truyện trước khi lọc ID. Mỗi cảnh có tối đa ba vai đồng thời, vai đầu là chủ thể, vai thứ hai là đối tác. Bố cục theo hành động và góc máy có thể bị ghi đè trong state. Tọa độ x chuẩn hóa theo chiều ngang. Độ sâu tăng đưa chân lên cao và giảm kích thước. Góc qua vai quay chủ thể về phía đối tác. Góc cao và thấp điều chỉnh camera Godot, vị trí chân trời và tỷ lệ nhân vật.

Biểu cảm, variant, vật đang cầm, thời điểm, ánh sáng, thời tiết và góc nhìn theo địa điểm được kế thừa đến khi có thay đổi. Vị trí, hướng nhìn, chuyển động và pose được tính theo hành động của từng cảnh. Dùng `locks` như `["mi.variant","bac.motion","weather"]` để ràng buộc qua các lần xuất hiện. Sự kiện take, give và put chuyển quyền sở hữu, kể cả khi người cầm ra ngoài khung. `replaces` đánh dấu vật cũ biến thành prop mới tại cùng nơi. `water_target` yêu cầu bình tưới và một vật tại mặt đất. Dùng `transition` khi qua ngày hoặc hồi tưởng. Các ràng buộc kiểm tra dữ liệu có cấu trúc, phần văn xuôi vẫn cần người biên tập đối chiếu.

### Background Studio và các lớp ảnh

Giữ một prompt và seed cho từng tổ hợp địa điểm, view, thời điểm, ánh sáng và thời tiết. Với `pin_view`, chỉ dùng nền của lần đầu nhìn thấy góc đó và điều chỉnh sắc độ sau khi ghép. Ảnh tham chiếu `references[view]` được ưu tiên trước `image`, cả hai đều bỏ qua suy luận. Giá trị `views` là mô tả các góc. Hai tỷ lệ có thể dùng hai ảnh sinh khác nhau. Muốn giữ chính xác kiến trúc giữa cả hai, dùng cùng ảnh tham chiếu. Không có công đoạn dựng lại hình học từ ảnh.

Hybrid mở rộng danh sách vai thành các lớp RGBA trong một worker, rồi trả lại đúng thứ tự theo cặp cảnh và vai. Worker kết thúc trước khi AI chiếm VRAM. `story_engine.art.compose` crop nền và foreground cùng khung, vẽ mặt sàn theo chân trời, ghép từng vai từ xa đến gần, bóng tiếp xúc và bóng lệch hướng sáng. `anchors` ánh xạ đạo cụ đặt xuống sang vị trí ngang. `obstacles` là danh sách hình chữ nhật trái, trên, phải, dưới chuẩn hóa theo nền trước khi zoom. Báo cáo layout ghi khung bao, chân và cảnh báo biên lớp, chồng khung hoặc chạm vật cản đã khai báo. Không tự suy ra vật cản, mặt nước hay độ sâu từ ảnh AI.

### Project và giao diện Phase 5

`story_engine.project.Project` cung cấp create, load, save, update, approve, render. Các lệnh tốn thời gian là đồng bộ, nên gọi từ worker ngoài luồng giao diện. Mỗi project có một tiến trình ghi tại một thời điểm. `choose` chọn cấu hình cục bộ trước khi gọi tiến trình studio. Cả hai hướng có danh mục kết quả riêng. Các trạng thái gồm pending, done, stale, failed, cảnh chưa dựng chưa có mục. Khóa duyệt áp dụng theo ID, mỗi hướng có thể xuất lần đầu. Không ghi đè ảnh cũ. Thay đổi ảnh hưởng nội dung đã khóa bị từ chối khi update.

Khóa từng cảnh gồm cảnh đã giải quyết, hồ sơ, môi trường, đạo cụ liên quan, băm nội dung asset và cấu hình renderer. Khi đổi checkpoint tại chỗ với cùng tên backend, dùng regenerate để buộc gọi lại engine và kiểm tra hash checkpoint trong cache nền. Đầu ra dùng SHA-256 tệp PNG và đường dẫn tương đối. Project lưu bằng tệp tạm và thay thế nguyên tử. Nếu worker bị ngắt, resume xác minh PNG hoàn chỉnh đúng lần chạy và đúng khung trước khi tái sử dụng. Job chẩn đoán, log, cache và đường dẫn máy nằm trong thư mục lượt chạy cục bộ. Bảng duyệt không chữ so mọi cặp thumbnail RGB 48×48 với ngưỡng sai lệch tuyệt đối trung bình dưới 3 mức trên 255. Chỉ số này phục vụ sàng lọc.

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

Từ Phase 2, Engine C đã ghép RGBA theo thứ tự sâu trong placement. Phase 4 tách từng nhân vật thành lớp riêng. Chưa xuất depth buffer vật lý.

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

## Phase 3 CUDA và điều phối GPU

Dependency Manager phân giải snapshot GPU, biến thể trọng số và UNet Lightning rời. Runtime Manager kiểm tra import cả hai pipeline Diffusers và chạy phép tính CUDA trước khi chọn Python. `gpu_ai.py` giữ một pipeline cho cả lô nền và lưu nền ở độ phân giải sinh. Cache dựa trên hàm băm nội dung các tệp được nạp, cấu hình lô, phiên bản package, prompt và seed. SDXL Lightning đọc cấu hình UNet từ SDXL Base và nạp trực tiếp trọng số Lightning. Khi VRAM thiếu, engine giảm batch và có thể dùng model CPU offload.

Godot ghi log và ảnh từng renderer vào thư mục thử riêng. CLI xác minh chế độ renderer thực tế, số ảnh và ảnh thử đầu tiên trước khi nhận kết quả. Lô Hybrid kết thúc worker Godot trước khi sinh nền CUDA. Bố cục Pillow dùng điểm neo chân, thứ tự theo depth và lớp foreground tùy chọn. Tùy chọn ghép ánh sáng chỉ áp dụng sau khi chọn nền và khung crop cuối.

Real-ESRGAN chạy qua chương trình Vulkan riêng. Công cụ đối chiếu đưa ảnh Lanczos và ảnh Real-ESRGAN về cùng độ phân giải để duyệt chi tiết. Tiến trình Godot, CUDA và upscale chạy nối tiếp trong công cụ benchmark.
