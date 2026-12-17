# FASTPATH_ACCEPTANCE — Biên bản nghiệm thu kỹ thuật Phase 5.3A

> Ngày nghiệm thu: **17/12/2026**
> Máy đo: **Intel Core i5-12400 · NVIDIA GeForce RTX 3060 12 GB · RAM 32 GB · Windows · Offline**
> Baseline: `64e29894d5fa047bc3d1872f597ce82d822f01c6` (`f582789feb384c6620991d2792c53bb9648fe3be`) · Nhánh `codex/phase53a-runtime-fastpath`
> Máy đích: **DELL_NOT_TESTED** (chưa kiểm thử trên Dell 7450 AIO trong Phase 5.3A)

---

## 1. Tóm tắt kết quả Benchmark Before / After (RTX 3060)

Nguồn số liệu thực đo: `benchmarks/phase53a-rtx3060.json` (tổng hợp từ `runtime-data/fast53/final/benchmarks.json`, `gui_storybook_safety.json`, `gui_shots.json`, `regression.json`). Mỗi phép đo định kỳ lặp tối thiểu 3 lần; thời gian tiến trình cha (`wall_s`), CPU (`cpu_s`) và các chặng worker (`worker_wall_s`, `comp_s`, `png_s`, `commit_s`) được tách riêng, không cộng dồn chặng lồng nhau.

| Hạng mục đo | Đường đi kỳ vọng / Thực tế | Trước 5.3A (`before.json`) | Sau 5.3A — Median (`min–max`) | Mục tiêu 5.3A | Đạt / Ghi chú |
| --- | --- | --- | --- | --- | --- |
| Runtime discovery (cold fresh) | Quét thực tế `doctor` / probe | `9,1685 s` (cold) / `9,9582 s` (`doctor`) | `9,1685 s` cold · `9,9582 s` full doctor (`đã qua smoke test`) | Giữ full doctor kiểm thật | **VERIFIED** |
| Runtime discovery warm (cùng tiến trình) | Cache `runtime-capability-v1.json` + live `nvidia-smi` | ~`9–13 s` | **`0,0505 s`** (`0,0494–0,0561 s`, 5 lần) | `<= 0,200 s` | **ĐẠT (`4x` dưới ngưỡng)** |
| Runtime discovery warm (xuyên tiến trình) | Cache đĩa + xác thực chữ ký + `nvidia-smi` | ~`9–13 s` | **`0,0577 s`** (`0,0557–0,0629 s`, 5 lần) | `<= 0,200 s` | **ĐẠT (`3,5x` dưới ngưỡng)** |
| Tower s11 (`Hybrid SDXS CUDA`) — Unchanged | **L0 (`exact`)** | `0,0887 s` | **`0,0449 s`** (`0,0443–0,0458 s`, 3 lần) · 24/24 ma trận `0,0204–0,0548 s` | `<= 0,100 s` | **ĐẠT** |
| Tower s11 (`Hybrid SDXS CUDA`) — `move` (`dx`/`dy`) | **L1 (`composition`)** | `77,4907 s` | **`0,7059 s`** (`0,7021–0,7382 s`, `cpu=0,125 s`, `godot=0`, `inf=0`) | `<= 1,000 s` | **ĐẠT (`109,8x` nhanh hơn)** |
| Tower s11 (`Hybrid SDXS CUDA`) — `scale` | **L1 (`composition`)** | `29,3026 s` | **`0,7018 s`** (`0,6942–0,7063 s`, `cpu=0,1719 s`, `godot=0`, `inf=0`) | `<= 1,000 s` | **ĐẠT (`41,8x` nhanh hơn)** |
| Tower s11 (`Hybrid SDXS CUDA`) — `animation` | **L2 (`layers`, cached bg)** | `29,4080 s` | **`2,3388 s`** (`2,3230–2,8508 s`, `godot=1`, `inf=0`) | `<= 5,000 s` | **ĐẠT (`12,6x` nhanh hơn)** |
| Tower s11 (`Hybrid SDXS CUDA`) — `camera` | **L2 (`layers`, cached bg)** | `29,2084 s` | **`2,4356 s`** (`2,2965–2,6348 s`, `godot=1`, `inf=0`) | `<= 5,000 s` | **ĐẠT (`12,0x` nhanh hơn)** |
| Tower s11 (`Hybrid SDXS CUDA`) — `attachment` | **L2 (`layers`, cached bg)** | `29,0142 s` | **`2,4296 s`** (`2,2953–2,6400 s`, `godot=1`, `inf=0`) | `<= 5,000 s` | **ĐẠT (`11,9x` nhanh hơn)** |
| Tower s11 (`Hybrid SDXS CUDA`) — `combined` | **L2 (`layers`, cached bg)** | `29,5330 s` | **`2,4666 s`** (`2,4371–2,6498 s`, `godot=1`, `inf=0`) | `<= 5,000 s` | **ĐẠT (`12,0x` nhanh hơn)** |
| Sprite + SDXS CUDA (`reused_background`) | **L2 (`reused_background`)** | — | **`0,6965 s`** (`0,6965–0,9487 s`, `0` inference) | `<= 5,000 s` | **ĐẠT** |
| Live RGBA (`Tower s11` Hybrid `VisualEditor`) | Preview 2D + `layers` | — | Cold `1,7101 s` · Warm median **`0,0889 s`** (`0,0878–0,1164 s`) · Drag **`81,4 FPS`** (`55` frames) | Warm `<= 0,5 s` · Drag `>= 30 FPS` | **ĐẠT** |

### Ma trận 6 Backend × 2 Truyện (`Tower` 2 cảnh, `Lantern` 3 cảnh) × 2 Hướng (`wide`, `portrait`)

Tổng **24 tổ hợp**, mỗi tổ hợp chạy 3× `reuse` + 3× `warm` + 1× `forced`, đối chiếu RGB **24/24 PASS (`rgb_matches_forced=true`)**, **0 Godot & 0 AI inference** ở tất cả lần chạy `warm` của Hybrid:

| Backend | Tower wide (`warm` median) | Tower portrait (`warm` median) | Lantern wide 3 cảnh (`warm` median) | Lantern portrait 3 cảnh (`warm` median) | `reuse` median (4 ô) | RGB vs Forced |
| --- | --- | --- | --- | --- | --- | --- |
| **Hybrid Compatibility** | `0,8024 s` (`composition`) | `0,7770 s` (`composition`) | `1,1423 s` (`composition`) | `0,9539 s` (`composition`) | `0,0311–0,0397 s` | **4/4 PASS** |
| **Hybrid Forward+** | `0,7522 s` (`composition`) | `0,7729 s` (`composition`) | `1,0067 s` (`composition`) | `0,9267 s` (`composition`) | `0,0292–0,0444 s` | **4/4 PASS** |
| **Hybrid SDXS CUDA** | `1,0130 s` (`composition`) | `0,9935 s` (`composition`) | `1,2004 s` (`composition`) | `1,2116 s` (`composition`) | `0,0359–0,0470 s` | **4/4 PASS** |
| **Hybrid Lightning4 CUDA** | `1,0790 s` (`composition`) | `1,1522 s` (`composition`) | `1,3416 s` (`composition`) | `1,2467 s` (`composition`) | `0,0414–0,0548 s` | **4/4 PASS** |
| **Original Sprite** | `0,6682 s` (`full`) | `0,6303 s` (`full`) | `0,9430 s` (`full`) | `0,8753 s` (`full`) | `0,0204–0,0272 s` | **4/4 PASS** |
| **Storybook Premium** | `1,0018 s` (`full`) | `0,9563 s` (`full`) | `1,6832 s` (`full`) | `1,5787 s` (`full`) | `0,0271–0,0320 s` | **4/4 PASS** |

> **Ghi chú trung thực về mục tiêu `<= 1,0 s`**: Đơn cảnh Hybrid (`Tower s11`) đạt `0,702–0,706 s` trên CLI và `0,8748 s` trên GUI thực tế. Khi dựng lô **2–3 cảnh liên tiếp** (ví dụ `Lantern` 3 cảnh với `SDXS`/`Lightning4`), tiến trình worker mất `0,93–1,34 s` cho cả 3 cảnh (~`0,31–0,45 s/cảnh`) do cộng chi phí spawn worker (~`0,2–0,3 s`) + nạp/ghép 6 lớp RGBA + mã hóa nối tiếp 3 PNG Full HD (`~0,065–0,08 s`/ảnh). Không làm giảm chất lượng PNG hay dùng preview proxy để ép dưới 1 giây cho lô đa cảnh.

---

## 2. Correctness Matrix (21 trường hợp Milestone H)

Nguồn kiểm chứng: `benchmarks/phase53a-rtx3060.json`, `runtime-data/fast53/extended/results.json`, `runtime-data/fast53/differences.json`, `runtime-data/fast53/swap.txt`, `runtime-data/fast53/final/gui_storybook_safety.json`, `runtime-data/fast53/final/gui_shots.json`, `runtime-data/fast53/fault.json`.

| Trường hợp | Hybrid (Compat / Forward+ / SDXS / Lightning4) | Sprite / Storybook Premium | Ghi nhận & Kiểm chứng RGB |
| --- | --- | --- | --- |
| 1. Không đổi input | **L0 `exact`** (`0,029–0,055 s`), `godot=0`, `inf=0` | **L0 `exact`** (`0,020–0,032 s`) | **PASS** (24/24 tổ hợp) |
| 2. Di chuyển actor (`dx`/`dy`) | **L1 `composition`** (`0,7059 s` s11), `godot=0`, `inf=0` | **L3 `full`** (bảo toàn local light & interaction) | **PASS** (`rgb_matches_before` & `forced` = `true`) |
| 3. Đổi `scale` | **L1 `composition`** (`0,7018 s` s11), `godot=0`, `inf=0` | **L3 `full`** | **PASS** (`rgb_matches_before` & `forced` = `true`) |
| 4. Đổi `depth` | **L2 `layers`** (`2,7371 s`), `godot=1`, `inf=0` | **L3 `full`** | **PASS** (khớp `depth-forced`) |
| 5. Đổi `facing` | **L2 `layers`** (`2,7888 s`), `godot=1`, `inf=0` | **L3 `full`** | **PASS** (khớp `facing-forced`) |
| 6. Đổi `pose` | **L2 `layers`** (`3,0020 s`), `godot=1`, `inf=0` | **L3 `full`** | **PASS** (khớp `pose-forced`) |
| 7. Đổi `expression` | **L2 `layers`** (`3,4980 s`), `godot=1`, `inf=0` | **L3 `full`** | **PASS** (khớp `expression-forced`) |
| 8. Đổi `animation` | **L2 `layers`** (`2,3388 s`), `godot=1`, `inf=0` | **L3 `full`** | **PASS** (`rgb_matches_before` & `forced` = `true`) |
| 9. Đổi `camera` | **L2 `layers`** (`2,4356 s`), `godot=1`, `inf=0` | **L3 `full`** | **PASS** (`rgb_matches_before` & `forced` = `true`) |
| 10. Đổi `attachment` | **L2 `layers`** (`2,4296 s`), `godot=1`, `inf=0` | **L3 `full`** | **PASS** (`rgb_matches_before` & `forced` = `true`) |
| 11. Đổi `lighting` | **L2 `layers`** (`2,897 s`, `swap.txt`), `godot=1` | **L3 `full`** (Local light `s13` tested) | **PASS** |
| 12. Đổi `background` | **L2 `layers`** (hoặc tạo nền mới nếu miss: `2,5424 s`) | **L3 `full`** / `reused_background` | **PASS** (khớp `background-forced`) |
| 13. Đổi `orientation` | Độc lập hoàn toàn `wide` ↔ `portrait` (`portrait_isolated=True`) | Độc lập hoàn toàn `wide` ↔ `portrait` | **PASS** (12/12 portrait ma trận + GUI check) |
| 14. Đổi `style` | **L2 `layers`** (`2,681 s`), `bg_hits=0` | **L3 `full`** (giữ 84/84 legacy) | **PASS** |
| 15. Đổi `asset` (`.glb`/file) | **L2 `layers`** (`2,947 s`, `swap.txt`), invalidate theo SHA | **L3 `full`** | **PASS** |
| 16. Cache bị xóa (`missing-layer`) | Tự fallback **L2 `layers`** (`2,8009 s`), tái tạo cache | **L3 `full`** | **PASS** |
| 17. Cache bị hỏng (`corrupt-layer` / `corrupt-output`) | `corrupt-layer` → **L2 `layers`** (`3,1865 s`); `corrupt-output` → **L1 `composition`** (`1,0065 s`) | Unit test `test_fastpath.py` + `LayerTests` | **PASS** |
| 18. Undo / Redo (`VisualEditor`) | Live RGBA `undo_stack_count=4`, Undo/Redo khôi phục bố cục & output | Live RGBA trên Sprite cũng giữ Undo/Redo | **PASS** (`gui_storybook_safety.json`) |
| 19. Save / Reopen & Project switch | `restore-old` từ ZIP cache cũ vẫn **L1 `composition`** (`0,9981 s`); chuyển project bỏ `1` stale result | Tương thích đọc lại project 5.2A.1 | **PASS** (`test_gui.py` + `extended/results.json`) |
| 20. Locked image | **L0** bảo toàn `rgb_sha` và `mtime_ns` tuyệt đối (`locked_preserved=True`) | **L0** bảo toàn `rgb_sha` và `mtime_ns` | **PASS** |
| 21. Cancel / Resume & Close GUI | Cancel ở `composing` (`0,142 s`) → Resume **`composition`**; Cancel ở `rendering_character` (`0,2611 s`) → Resume **`layers`**; Close khi đang dựng (`0,2739 s`) → `0` tiến trình sót (`remaining=[]`); Worker fail `exit=73` giữ ảnh cũ đọc được | Cancel / Close / Job Object dùng chung mọi backend | **PASS** |

### Phân biệt sai khác Godot đã biết (`Known Nondeterminism`)

Trong `runtime-data/fast53/differences.json`: khi chạy lặp 2 lần dựng GLB trực tiếp qua Godot trên **Tower `s12`** (`002.png`, khung váy/áo Mage ở góc phải):
- `001.png` (`s11`) và `003.png` khác biệt **0 pixel**; `002.png` (`s12`) ghi nhận **1 pixel** sai khác ở `(1187, 349)` với `alpha=0` khi chạy Godot hai lần liên tiếp trên chính bản gốc trước 5.3A.
- Ngược lại, trong toàn bộ 24 tổ hợp `warm` (Composition only) so với `forced` ở cùng lần chạy cache trong `benchmarks/phase53a-rtx3060.json`, tỉ lệ khớp RGB là **24/24 (`100%`)** — Fast Path **không** phát sinh regression sai lệch pixel nào mới.

---

## 3. Kiểm chứng GUI, An toàn Windows & Hồi quy Production (Milestone G & J)

- **GUI thực tế (`Window` PySide6 + `VisualEditor` + `PreviewController`)**:
  - `gui_rebuilt_layers.png`: `9cb34ea14 · Reused background · Rebuilt character layer · 1 ảnh mới · 2 dùng lại · 2.6 s` (`2,6464 s`).
  - `gui_composition_only.png`: `fc7dc84c1 · Composition only · 1 ảnh mới · 2 dùng lại · 0.9 s` (`0,8748 s`, hiển thị rõ `s11` đã dịch/thu phóng `an`).
  - `gui_reused_output.png`: `bd733b253 · Reused output · 0 ảnh mới · 3 dùng lại · 0.1 s` (`0,0938 s`).
  - `visual_editor_hybrid.png`: Live RGBA kéo mượt `81,4 FPS`, warm preview median `0,0889 s`, `undo_stack_count=4`.
- **Unit tests & Mã nguồn** (sau toàn bộ chỉnh sửa code):
  - `python -B -X utf8 -m unittest discover -s tests -v`: **124/124 tests PASS** (`71,848 s`), gồm 9/9 test trong `tests/test_fastpath.py`.
  - `compileall`: **PASS (`exit=0`)**.
  - `git --git-dir=runtime-data/rtx501git --work-tree=. diff --check`: **PASS (`exit=0`)**.
- **Production Regression (`runtime-data/fast53/final/regression.json`)**:
  - **84/84 legacy keys** (`60` Original/Cartoon/Paper-cut/3D-Cartoon/Low-poly + `24` Cartoon-Premium/Paper-cut-Premium): **84/84 khớp SHA-256 RGB (`14,3022 s`)**.
  - **120/120 Storybook Phase 5.2A.1** (`runtime-data/polish521/production/manifest.json`): **120/120 PNG hợp lệ & khớp SHA-256 RGB** + **12/12 ảnh trọng tâm dựng lại trực tiếp** (`tower s07,s11,s12`, `lantern s03,s13,s20` × wide/portrait) khớp **100%**.
  - **480/480 Hybrid production** (`runtime-data/rtx52check/prod/{0..3}` đối chiếu `manifest-review.json`): **480/480 PNG Full HD hợp lệ & khớp SHA-256**.

## 4. Kết luận nghiệm thu Phase 5.3A

- **VERIFIED** trên RTX 3060 (Windows): mọi tiêu chí hiệu năng, an toàn cache, bảo toàn Windows Job Object, GUI Live RGBA & status, ma trận đúng đắn 6 backend và regression 84 + 120 + 480 + 124 unit tests đều đạt.
- **DELL_NOT_TESTED**: Chưa chuyển giao và chưa chạy nghiệm thu trên Dell 7450 AIO (chờ quyết định **Phase 5.3B** sau khi người dùng review gói `StoryImageStudio_Review53A`).
