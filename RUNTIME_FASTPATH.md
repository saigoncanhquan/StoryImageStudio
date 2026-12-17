## Hiệu chỉnh 5.3A.1 · ưu tiên hơn mô tả lịch sử

TTL gợi ý runtime dương 120 giây. Bản ghi đĩa gắn checksum với khóa, stamp, signature và info. Dữ liệu thiếu checksum chuyển sang probe lại. Probe thật thất bại thu hồi gợi ý theo interpreter/profile. Doctor vẫn fresh. Không giữ torch hay model sống. Không xóa cache cũ hàng loạt.

L0 của Godot/Hybrid cần renderer_signature trùng, renderer tường minh và SHA hợp lệ. Nếu thiếu dấu, đổi driver/binary/script hay chạy fallback khác yêu cầu, lần kế sẽ kiểm lại bằng dựng. Ảnh khóa được bảo toàn. Không thêm schema bắt buộc. Manifest ZIP lớp phải stored và ≤1 MiB, lỗi mở tạm thời Windows thử lại ba lần rồi miss. Ghi nhớ thumbnail có khóa riêng. Báo cáo phân biệt cold key, cold process và cache nền. Xem FASTPATH_CLOSURE.md.

# RUNTIME_FASTPATH — Phase 5.3A Runtime & Cache-aware Composition Fast Path

> Trạng thái: **VERIFIED** trên RTX 3060 12 GB (Windows, Core i5-12400, RAM 32 GB) · `DELL_NOT_TESTED`
> Baseline: `64e29894d5fa047bc3d1872f597ce82d822f01c6` (Tree `f582789feb384c6620991d2792c53bb9648fe3be`, nhánh `codex/phase52a1-storybook-polish`)
> Nhánh thực thi: `codex/phase53a-runtime-fastpath` (repo riêng `runtime-data/rtx501git`)

## 1. Kiểm toán đường đi thực thi & Nguyên nhân gốc

Trước Phase 5.3A, dù nền AI hay lớp GLB đã tồn tại trong cache, luồng `Project.render()` → `studio.py` vẫn chịu overhead lớn ở bốn khâu:

1. **Runtime discovery & probe lặp lại qua tiến trình**: `python_runtime.select_runtime()` không có cache bền vững trên đĩa nên mỗi tiến trình con hoặc lần dựng mới phải quét lại `runtime_probe.py` (~9,17–13 s ở trạng thái lạnh); đồng thời `Project._render()` chưa tự truyền `--direct-runtime` khi runtime CUDA đã được chọn từ cache/registry.
2. **Chi phí `contact-sheet.jpg` dư thừa trong worker**: Mỗi lần `studio.py` được gọi bởi `Project._render()`, `production.contact_sheet()` luôn dựng lại `contact-sheet.jpg` (~150–210 ms/lần) dù GUI `Project.review()` tự dựng thumbnail riêng.
3. **`Project.review()` giải mã lại toàn bộ PNG cũ**: Khi chỉ 1 cảnh thay đổi trong project 30 cảnh, `review()` vẫn giải mã và thu nhỏ toàn bộ 30 PNG Full HD thay vì tái sử dụng thumbnail của các file có `sha256` không đổi.
4. **Hạ tầng lớp 2.5D (`layers-v1`) trước Phase 5.3A chưa khôi phục Composition-only dưới 1 giây ở luồng dự án thật**: Cần tách rõ khóa phụ thuộc `layer_cache.dependency_key()` (`dx`, `dy`, `order`, `scale` ra khỏi key Godot) với pipeline `studio.py` / `project.py` và hiển thị rõ trạng thái đường đi trên GUI.

## 2. Kiến trúc thực tế đã triển khai

### 2.1 Runtime Discovery Cache (`story_engine/runtime_cache.py`)

- Cache nhẹ trên tiến trình và trên đĩa (`<cache>/runtime-capability-v1.json`, TTL danh định `3600 s`), phân khóa theo `f"{Path(python).resolve()}|{profile}|{backend!r}"`.
- Mỗi lần `lookup()` đều tính lại `_signature()` đầy đủ và chạy `nvidia-smi` trực tiếp để kiểm tra GPU sống:
  - Không bao giờ dùng cache stale để khẳng định CUDA khả dụng.
  - Tự invalidate ngay khi thay đổi: đường dẫn Python executable, `python_runtime.py`, `runtime_probe.py`, `dependencies.py`, `DOWNLOADS.json`, `registries.json`, thư mục `models` / `models/gpu`, các module CUDA/AI liên quan, `.dist-info/{METADATA,RECORD}`, biến môi trường `STORYIMAGESTUDIO_*` / `CUDA_*`, hoặc kết quả `nvidia-smi`.
  - Lỗi tạm thời không được ghi vĩnh viễn (`save()` chỉ ghi bền vững khi `probe["ok"]` là đúng và chỉ khi thư mục cache đã tồn tại).
  - `python_runtime.py --doctor` giữ khả năng bỏ qua cache để kiểm tra thực tế (`9,9582 s` đã qua smoke test).
- Kết quả đo thực tế (`benchmarks/phase53a-rtx3060.json`):
  - Cold fresh: `9,1685 s`
  - Warm trong cùng tiến trình: median `0,0505 s` (`0,0494–0,0561 s`) <= mục tiêu `200 ms`
  - Warm xuyên tiến trình: median `0,0577 s` (`0,0557–0,0629 s`) <= mục tiêu `200 ms`

### 2.2 Fast Path 4 cấp (`Level 0` → `Level 3`)

| Cấp | Tên (`execution`) | Điều kiện kích hoạt | Chi phí né được | Nhãn GUI (`studio_gui/window.py`) |
| --- | --- | --- | --- | --- |
| **L0** | `exact` | Input fingerprint `key` của cảnh trùng output PNG hợp lệ hiện có (hoặc cảnh đang `locked`) | Không spawn worker, không Godot, không AI, không ghi đè file (`mtime` bảo toàn) | `Reused output` |
| **L1** | `composition` | `layer_cache.restore()` khớp khóa `layers-v1` (cả Background cache hoặc nền thủ tục) và chỉ có delta ghép 2D (`dx`, `dy`, `order`, `scale`) | 0 Godot, 0 AI model load, 0 AI inference | `Composition only` |
| **L2** | `layers` / `reused_background` | Background cache hợp lệ (`bg_hits > 0` và `ai_stages == []`), nhưng phải gọi Godot tái tạo lớp nhân vật/đạo cụ (đổi animation, camera, attachment, facing, pose, expression, lighting, asset, v.v.) | 0 AI model load, 0 AI inference | `Reused background` / `Reused background · Rebuilt character layer` / `Rebuilt character layer` |
| **L3** | `full` | Cache nền/lớp thiếu, hỏng, sai schema/fingerprint, `force=True`, hoặc backend là Original Sprite / Storybook Premium | Chạy pipeline chính thức và ghi lại cache hợp lệ | `Full render` |

### 2.3 Tối ưu worker & Project (`studio.py`, `story_engine/project.py`)

- `studio.py`: thêm cờ ẩn `--project-worker` (bỏ `production.contact_sheet()` dư thừa khi chạy từ `Project`) và `--direct-runtime`; gắn `extra["execution"]` chính xác theo từng đường chạy (`composition`, `layers`, `reused_background`, `full`).
- `story_engine/project.py`:
  - Thêm cache `_REVIEW_THUMBS` (`OrderedDict`, giới hạn `128` mục theo `sha256` của PNG) trong `review(..., shas=None)` và truyền `verified_shas` từ `_render()`.
  - Khi `--ai` là `sdxs-cuda` hoặc `lightning4` và runtime cache/registry tìm được Python CUDA hợp lệ, `_render()` tự truyền `--project-worker --direct-runtime` với `PYTHONPATH` phù hợp mà không cần người dùng export thủ công.
  - Phản hồi `execution` ở cấp cao nhất của dict trả về để GUI/CLI phân biệt đường chạy.

### 2.4 Cache Safety & Nguyên tử (`story_engine/layer_cache.py`, `story_engine/project.py`)

- Tên file tạm riêng tiến trình/UUID + kiểm tra định dạng PNG/RGBA (`mode == "RGBA"`, kích thước khớp `(1920,1080)` hoặc `(1080,1920)`, kênh alpha hợp lệ `low == 0 and high > 0`, anchor hữu hạn) trước khi commit `os.replace()`.
- Lỗi đọc/hỏng file ZIP cache hoặc PNG output tự động fallback về tái tạo lớp/nền hoặc L3 (`corrupt-layer` → `layers`, `corrupt-output` → `composition`/`full`, `missing-layer` → `layers`), không crash và không ghi đè ảnh hợp lệ trước đó khi worker thất bại (`worker_exit=73` giữ nguyên `previous_sha` & `previous_png_readable=true`).

## 3. Giới hạn & Backlog Phase 5.3B

1. **`layers-v1` khóa theo dãy `job["frames"]` theo thứ tự**: Khi một cảnh thuộc dãy `[s11, s12]` bị sửa đơn lẻ làm `s12` tái sử dụng ở L0, `job["frames"]` gửi xuống worker chỉ còn `[s11]` (chưa có entry riêng cho `[s11]` trong `layers-v1` trừ khi `[s11]` đã từng dựng riêng hoặc tách cache theo từng `(scene, shot_hash)`). Đây là lý do lần sửa đầu tiên trên dãy 2 cảnh tạo lại cache `[s11]` một lần (`layers`) rồi các lần chỉnh 2D tiếp theo đều đạt `composition` (`0,70 s`). Việc tách `layers-v1` từ mức batch sang từng cảnh độc lập là ứng viên **Phase 5.3B**.
2. **Đích tiêu chuẩn Composition only <= 1,0 s**: Đạt tốt cho đơn cảnh Hybrid (`Tower s11`: median `0,7059 s` move / `0,7018 s` scale; GUI `0,8748 s`). Với lô **3 cảnh Lantern cùng lúc**, L1 `Composition only` mất `0,93–1,34 s` tổng cộng (`0,31–0,45 s/cảnh`) do chi phí khởi động tiến trình worker + giải mã/ghép 6 lớp RGBA + nén 3 PNG Full HD nối tiếp.
3. **Storybook Premium & Original Sprite giữ L0 (`exact`) + L3 (`full`)**: Theo thiết kế chủ đích (`CACHE_DEPENDENCY_MATRIX.md`), Storybook có nguồn sáng cục bộ, đổ bóng tiếp xúc và tương tác chồng tay hai nhân vật phụ thuộc trực tiếp tọa độ 2D nên mọi biến đổi vị trí/tỉ lệ trên Storybook đều tái tổng hợp đầy đủ (`0,63–0,77 s/cảnh`) để bảo toàn 100% mỹ thuật Phase 5.2A.1.
4. **Chưa triển khai trong 5.3A**: Persistent AI Worker, Story Director mới, Hybrid Premium, và nghiệm thu trên máy đích Dell 7450 (`DELL_NOT_TESTED`).
