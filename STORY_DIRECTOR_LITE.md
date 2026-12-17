# Story Director Lite · 5.4A

## Kiểm kê tại Dell Final

HEAD, nhánh Dell Final và ref trong bundle trùng 6b3b5fcb1f14e9bb7466e3cd580a4ccea578965a, tree 2743df76549d8e0e3034814a3b41aa7c264a3506. Cha trực tiếp f7731c8, tree 55331ab4. Hai thư mục giao hàng chưa theo dõi, không có sửa đổi tracked.

| Phạm vi | Trước 5.4A | Điểm dùng lại |
|---|---|---|
| TXT, SRT, JSON, clipboard | ALREADY_IMPLEMENTED | StoryEditor, services.parse_story, director.cues, parse_json, adapter shots |
| Phân đoạn theo mục tiêu | NEEDS_EXTENSION | cues giữ timestamp, draft tách câu |
| Nhận diện vai và địa điểm | NEEDS_EXTENSION | character_library, PLACES, Registry.resolve, mẫu thỏ, cáo, gấu |
| Hành động, vật, góc | NEEDS_EXTENSION | ACTIONS, ITEMS, camera trong draft, schema v1 |
| Quyền sở hữu, thời gian, khóa | ALREADY_IMPLEMENTED | compile_board toàn truyện, story_validation.validate cả hai khổ |
| Hồ sơ chung | NEEDS_EXTENSION | characters, variants, adapter, asset và bindings có sẵn |
| Kiểm tra theo cảnh, đề xuất có hoàn tác | MISSING | đưa findings vào StoryEditor, giữ Project.stage_update |
| Prompt ngoại tuyến | NEEDS_EXTENSION | director.prompt đã có schema và nguồn |
| Hiểu ngữ nghĩa tự do, tải model, dựng hình mới | OUT_OF_SCOPE | người viết quyết định phần chưa rõ |
