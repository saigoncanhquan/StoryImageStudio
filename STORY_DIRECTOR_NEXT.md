# Story Director Lite — khảo sát cho giai đoạn kế tiếp

Trạng thái: đề xuất, chưa triển khai. Căn cứ source checkpoint `f7731c8d6b1eb0c629723c2899e2c90cad41f066`.

## Hiện trạng

- `story_engine/storyboard.schema.json`: Storyboard schema v1 với nhân vật, địa điểm, đạo cụ và danh sách scene; scene có caption, actor IDs, location, action, camera, prop, time/lighting/state và visual riêng theo orientation.
- `story_engine/director.py`: `parse_json`, `read`, `prompt`, `cues`, `draft` và `import_board` hỗ trợ TXT/SRT/JSON. Draft dùng cue/heuristic cục bộ; không gọi LLM.
- `story_engine/scenes.py::compile_board`: biên dịch story thành cùng một thứ tự scene và kiểm tra tham chiếu, giới hạn vai/camera, thời gian/địa điểm, cầm/đặt/trao đạo cụ, transition và orientation-specific visual. Đây là continuity tĩnh theo dữ liệu khai báo, không hiểu đầy đủ ngữ nghĩa tự do của câu chuyện.
- `story_engine/registry.py`: registry và binding ID cho character/location/prop; `Project.create/load/save` giữ board cùng trạng thái project và output.
- `studio_gui/dialogs.py::StoryEditor`: import TXT/SRT/JSON, sửa bảng scene (caption, actors, location, action, camera, prop), binding tài nguyên, validate, warning và tạo project. `studio_gui/window.py` mở/lưu project và cập nhật scene qua Project API.
- Đã có chức năng “director draft → edit → validate → project”. Khoảng trống chính là UX rõ ràng cho lỗi continuity, chỉnh sửa chuỗi scene dài, xác nhận đầu ra heuristic, nhập bản nháp mơ hồ và vòng xem trước–sửa–lưu thuận tiện. Không nên viết parser/schema/project model thứ hai.

## Kiến trúc đề xuất tối thiểu

Tái sử dụng `director.import_board/draft`, schema v1, `compile_board`, `Registry` và `Project`. Story Director Lite chỉ là lớp điều hướng biên tập hiện có: nhập nguồn → xem cảnh nháp → hiển thị cảnh báo cạnh scene → người dùng xác nhận/chỉnh → compile cả story cho landscape và portrait → tạo project qua `Project.create`. Giữ nguyên caption nguồn, không tự sửa continuity không đủ chứng cứ; cảnh báo tách khỏi lỗi chặn lưu. Không thêm LLM, API, worker thường trú, schema migration hoặc renderer mới.

## Phạm vi triển khai nhỏ nhất

1. Chuẩn hóa trạng thái validate theo scene ID, severity, field và lý do bằng các kết quả compiler hiện có.
2. Trong StoryEditor, điều hướng từ cảnh báo đến ô dữ liệu tương ứng; giữ selection và nguồn nhập khi người dùng sửa.
3. Compile cả hai orientation trước create/save, phân biệt lỗi chặn và cảnh báo cần tác giả review.
4. Lưu project qua Project API hiện có; kiểm tra open/save/reopen để giữ storyboard và orientation isolation.
5. Không tự sinh nhân vật/đạo cụ mới nếu registry không khớp; trình bày mapping hiện có để người viết xác nhận.

## Test matrix đề xuất

| Nhóm | Ca kiểm tra |
|---|---|
| Nhập | TXT, SRT, Storyboard JSON; tệp hỏng; JSON trùng key; Unicode tiếng Việt; repair chỉ khi bật rõ |
| Draft | 1/30/50 câu; cue thiếu chủ thể/địa điểm; draft rỗng; ID ổn định theo thứ tự |
| Schema/validation | actor/location/prop thiếu; camera đôi một vai; scene ID trùng; trường lạ; visual cho hai orientation |
| Continuity | take/give/carry/put; prop chưa cầm; chuyển địa điểm; actor ngoài frame; chuyển scene và cảnh báo thiếu điểm neo |
| Registry | character/location/prop binding đúng, sai ID, hồ sơ đã đăng ký và registry thiếu |
| GUI | import → validate → sửa cảnh báo → create → save → open/reopen; selection scene giữ đúng ID; cancel create |
| Regression | dùng lại cùng board cho Sprite/Hybrid; thứ tự scene bất biến; test Project revision/locked output hiện có |

## Acceptance criteria đề xuất

- Chỉ dùng schema v1 và API Project/Registry hiện hữu; không nhân đôi pipeline import hoặc compile.
- TXT/SRT/JSON Unicode được nhập và lỗi có scene/field cụ thể.
- Board hợp lệ compile được cả landscape và portrait; lỗi cấu trúc chặn tạo, cảnh báo liên tục không bị biến thành PASS giả.
- Project tạo ra mở/lưu/mở lại được, scene ID/thứ tự/caption/actor/prop giữ nguyên.
- Hủy luồng import/create không sửa source storyboard hoặc project khác.
- Full unit suite và focused GUI/continuity tests PASS; GUI automation và thao tác người dùng được ghi tách biệt.

Chỉ triển khai sau khi người dùng review và yêu cầu tiếp tục.
