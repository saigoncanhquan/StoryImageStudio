## 5.3A.1 · Bằng chứng bổ sung

| Đầu vào | Phạm vi | Kiểm tra |
|---|---|---|
| Renderer, bản executable, driver, Godot project, biến môi trường | Dấu riêng L0, khóa chuỗi lớp | test_l0_rechecks_godot_identity và hai renderer thật |
| Profile, model hash, phiên bản engine/composer, asset, style | L0. Nền dùng fingerprint riêng. Lớp GLB không đọc trọng số AI | test_renderer_and_background_inputs, test_dependency_boundary và gpu/cuda.json |
| Prompt, seed, negative_prompt | Khóa cảnh chứa môi trường. GPU hiện chỉ tiêu thụ prompt và seed. Không có negative prompt riêng cho pipeline này | dependencies.json kiểm đột biến dữ liệu, không coi là capability |
| Pose, animation, gaze, hướng, interaction, orbit, attachment, camera, scale 3D, chiều sâu, ánh sáng, đạo cụ, bóng | Chuỗi sau direct_rigs và bước ghép | 34 phép thay đổi/kiểm soát trên job thật trong dependencies.json và test_fastpath.py. Trường giả định chỉ kiểm biên khóa |
| dx/dy/order/scale hiển thị | Chỉ loại khỏi khóa lớp, vẫn ghép lại ở độ phân giải cuối | time1/raw.json, RGBA và forced trên hai hướng |
| Project, revision, kích thước, alpha | Khóa theo root, cấm writer cũ, kiểm PNG và anchor | repro2, test_alpha_anchor_and_corruption, cancel, broken |
| Thứ tự và số frame | Giữ toàn chuỗi tối đa 12 lớp | last/delta.json, last/cross.json. Không suy rộng lớp lẻ |

# CACHE_DEPENDENCY_MATRIX — Phase 5.3A Dependency Graph & Invalidation Matrix

> Trạng thái: **VERIFIED** trên RTX 3060 · Bảo toàn 100% quy tắc mỹ thuật Storybook Phase 5.2A.1 & determinism Phase 5.1/5.2

## 1. Đồ thị phụ thuộc & Invalidation cho Hybrid (Compatibility, Forward+, SDXS CUDA, Lightning4)

Nguồn sự thật: `story_engine/layer_cache.py::dependency_key()`, `story_engine/project.py`, `story_engine/scenes.py`, `story_engine/model_cache.py`.

| STT | Nhóm phụ thuộc | Tham số / Thành phần cụ thể | Ảnh hưởng đến tầng | Mức Fast Path an toàn | Ghi chú & Cơ chế khóa |
| --- | --- | --- | --- | --- | --- |
| 1 | **Background** | `setting`, prompt/nền AI, seed/profile nền, ảnh nền thư viện (`library41`) | Background cache + Final PNG | **L2** (`reused_background` → `layers` nếu Godot cần dựng; nếu cache nền miss sẽ chạy inference lại → `full`) | Background cache tách riêng khỏi `layers-v1`; đổi nền hoặc xóa cache nền giữ `layers-v1` nhưng phải sinh/nạp nền mới (`bg_hits=0`). |
| 2 | **Character identity** | `cast[role]` (tên, mô hình `.glb`, bảng màu/biến thể nhân vật) | Godot Layer + Final PNG | **L2** (nếu nền cache) / **L3** | Đầy đủ `cast` + `hash_file` của mọi asset nằm trong `dependency_key()`. |
| 3 | **Character geometry** | File `.glb`, texture đi kèm, `batch.gd`, `batch.tscn`, `project.godot`, Godot binary metadata, adapter GPU registry Windows | Godot Layer + Final PNG | **L2** (nếu nền cache) / **L3** | `asset` swap được kiểm chứng thực tế (`runtime-data/fast53/swap.txt` → `layers`, RGB khớp forced). |
| 4 | **Pose** | `pose` của nhân vật trong cảnh | Godot Layer + Final PNG | **L2** (`layers`) | Không bị loại khỏi `shots` trong `dependency_key()` (`extended/results.json`: `pose` → `layers`). |
| 5 | **Expression** | `expression` / sắc thái khuôn mặt | Godot Layer + Final PNG | **L2** (`layers`) | Không bị loại khỏi `shots` trong `dependency_key()` (`extended/results.json`: `expression` → `layers`). |
| 6 | **Animation** | `action`, `motion`, `animation`, `turn` (góc xoay 3D) | Godot Layer + Final PNG | **L2** (`layers`) | Kiểm chứng thực tế (`benchmarks.json` + `extended/results.json` → `layers`, `godot=1`, `inference=0`). |
| 7 | **Facing** | `facing` (hướng nhìn 3D / chiếu sáng 3D; phân biệt với `flip` 2D nếu có) | Godot Layer + Final PNG | **L2** (`layers`) | Nằm nguyên trong `shot`, invalidate lớp Godot (`extended/results.json`: `facing` → `layers`). |
| 8 | **Camera** | `camera` (`wide`, `medium`, `close_up`, `overhead`, `over_shoulder`) & góc máy 3D | Godot Layer + Final PNG | **L2** (`layers`) | **Không** giả định camera chỉ ảnh hưởng 2D composition vì Godot render lại phối cảnh & tỷ lệ 3D (`benchmarks.json`: `camera` → `layers`). |
| 9 | **Character layer** | Lớp RGBA + anchor của từng nhân vật xuất bởi Godot | Composition + Final PNG | **L1** nếu còn hợp lệ; **L2** nếu thiếu/hỏng (`missing-layer`, `corrupt-layer`) | Kiểm tra PNG RGBA chuẩn, alpha có vùng trong suốt (`low == 0` & `high > 0`), anchor hữu hạn (`layer_cache.decode`). |
| 10 | **Prop layer** | `props`, vị trí/khung đạo cụ độc lập hoặc cầm tay (`prop_hand`, v.v.) | Godot Layer + Final PNG | **L2** nếu đổi prop/asset; **L1** nếu chỉ đổi thuộc tính ghép 2D | Toàn bộ `job["props"]` và asset hash thuộc `dependency_key()`. |
| 11 | **Attachment** | `attachment` / trang bị gắn socket (mũ, chìa khóa, đèn, túi…) | Godot Layer + Final PNG | **L2** (`layers`) | Kiểm chứng thực tế (`benchmarks.json`: `attachment` → `layers`). |
| 12 | **Lighting** | `match_light`, `lighting` môi trường 3D, hướng sáng | Godot Layer + Final PNG | **L2** (`layers`) | Kiểm chứng thực tế (`runtime-data/fast53/swap.txt`: `lighting` → `layers`, `missing/force` khớp RGB). |
| 13 | **Composition transform** | `visual.actors[role]` chỉ gồm **`dx`, `dy`, `order`, `scale`** (Và `depth` tách riêng khỏi `order`: `depth` nằm ở nhóm scene/3D → invalidate `layers`) | Bước ghép 2D + Final PNG | **L1** (`composition`) | Chỉ đúng 4 trường `("dx", "dy", "order", "scale")` được `pop()` trước khi băm `dependency_key()`. `depth` vẫn invalidate về `layers` (`extended/results.json`). |
| 14 | **Output orientation** | `portrait` (`1080×1920`) vs `wide` (`1920×1080`), `job["size_px"]` | Độc lập hoàn toàn cả Output, Cache nền & `layers-v1` | **L0** cho hướng không đổi; riêng từng hướng không chạm nhau | Xác nhận `portrait_isolated=True` trong `gui_storybook_safety.json` và 24/24 tổ hợp wide/portrait trong `benchmarks.json`. |
| 15 | **Final PNG** | Kết quả PNG cuối trong `outputs/<side>/<sid>.png` | Output scene | **L0** (`exact`) | Khóa bằng `project.py` input hash; giữ nguyên `mtime_ns` khi `locked` hoặc unchanged (`corrupt-output` tự tái tạo từ L1 mà không cần Godot). |

> **Cơ chế phòng vệ của `layer_cache.dependency_key()`**: Mọi trường mới chưa liệt kê mặc định **ở lại** trong payload băm — chỉ danh sách cho phép tường minh `("dx", "dy", "order", "scale")` được loại ra khỏi key Godot. Nếu không phải `.glb` tuyệt đối hoặc thiếu registry driver Windows (`device_key()`) hoặc renderer không thuộc `("gl_compatibility", "forward_plus")`, hàm trả `None` để fallback an toàn.

## 2. Tương thích Original Sprite & Storybook Premium (`sprite` / `storybook-premium`)

Với Original Sprite và Storybook Premium (Phase 5.2A.1), `story_engine/art.py::compose()` kết hợp nền, nhân vật 2D/phần mềm, **nguồn sáng cục bộ (`local light`)**, **đổ bóng tiếp xúc (`contact shadow`)**, **tương tác chồng tay (`interaction resolver`)**, **che khuất liên nhân vật (`cross-character occlusion`)**, **prop continuity**, **bố cục portrait (`portrait composition`)**, **texture Storybook**, và **ghi đè thị giác thủ công (`manual visual override`)**.

Do các hiệu ứng ánh sáng cục bộ, đổ bóng và che khuất phụ thuộc trực tiếp vào vị trí/tỉ lệ 2D của từng diễn viên:

| Đặc tính Storybook Premium / Sprite | Chiến lược Fast Path 5.3A | Trạng thái kiểm chứng (`VERIFIED`) |
| --- | --- | --- |
| Không thay đổi input / `locked` | **L0 (`exact`)** tái sử dụng PNG trong `0,020–0,037 s` | **VERIFIED** (`benchmarks.json` + `gui_storybook_safety.json`) |
| Nền AI CUDA tái dùng khi dựng Sprite + SDXS (`reused_background`) | **L2 (`reused_background`)** không chạy lại inference nền (`0` inference, `~0,70 s`) | **VERIFIED** (`benchmarks.json::sprite_sdxs_reused_bg`) |
| Đổi `dx` / `scale` / tương tác trên **Local light** (`Lantern s13`) | Không tách lớp tĩnh sai sáng — chạy **L3 (`full`)** `0,63–0,65 s`, cho RGB khác sau khi dịch và khớp **100%** với `art.compose()` trực tiếp | **VERIFIED** (`gui_storybook_safety.json::local_light_s13_*`) |
| Đổi `dx` / `order` trên **Tương tác 2 nhân vật + che khuất** (`Lantern s20`) | Chạy **L3 (`full`)** `0,72–0,77 s`, bảo toàn `interaction resolver` & tay ôm dưới mặt, khớp **100%** `art.compose()` | **VERIFIED** (`gui_storybook_safety.json::interaction_hug_s20_*`) |
| Portrait / Texture / Manual visual override (`Original` + `Storybook Premium`) | Bảo toàn từng bit theo `regression.json` (**84/84 legacy**) & **12/12 live** / **120/120 archive Storybook 5.2A.1** | **VERIFIED** (`runtime-data/fast53/final/regression.json`) |
