# Cập nhật 5.1B.2 · Dell · 15/12/2026

VisualEditor sở hữu HybridSession. PreviewController gửi việc nền qua render_adapter. Godot nhận job qua file, dừng theo Windows Job Object khi đóng. Ctrl+E chỉnh cảnh, Ctrl+Shift+E xuất. Xem [hướng dẫn Hybrid](HYBRID_STUDIO.md).

---

# Phase 5.1B.1 · CharacterStudio

VisualEditor mở CharacterStudio với bản nháp hiện tại. Lịch sử QUndoStack dùng LayoutCommand và transformed. Kết quả được gửi về bằng một lệnh, sau đó cửa sổ chính gọi ProjectState.edit. Chỉnh diễn xuất không thay scene.action. Các khóa thuộc visual nằm riêng theo hướng và tham gia scene_key. Không đưa biến đổi diễn xuất vào dấu vân tay nền AI.

character_preview.character_frame chạy qua PreviewController trên executor có sẵn. render_adapter trả lại placement đã biên dịch, audit và lớp RGBA của art.compose. Tách lớp theo role và owner để hiển thị riêng cùng đạo cụ. Pin loại owner nên vật ở lại khi kéo vai trong LiveLayers. Thumbnail dùng sprite_actor và art_finish, cache RAM 512 PNG, loại ảnh trùng theo byte. QPixmap chỉ tạo trên Qt. Xem CHARACTER_STUDIO.md.

# Phase 5.1A · Lớp kéo trực tiếp · 15/12/2026

Mô tả này thay phần kéo khung cũ bên dưới. art.compose có callback capture tùy chọn, phát nền sạch và các lớp trong suốt theo đúng trình tự ghép. apply_contact_shadow cấp mặt nạ thật của bóng. render_adapter chuyển lớp thành byte RGBA trên worker. LiveLayers dựng QGraphicsPixmapItem trên Qt, cắt hiển thị theo khung. Mỗi lớp có khóa và chủ sở hữu để đạo cụ đi cùng vai, hoặc được chỉnh riêng. Trong lúc kéo ẩn ảnh phẳng. Khi thả, tạo một LayoutCommand và giữ proxy đến khi PreviewController trả bản ghép mới. Chỉ bản mới nhất được hiển thị.

VisualEditor.dirty so sánh dữ liệu đang chỉnh với ảnh chụp trạng thái đầu phiên. Giới hạn lịch sử 100 lệnh. Áp dụng mới chuyển sang ProjectState.edit. Camera tạm đi cùng lệnh undo, khi áp dụng được tách về scene.camera dùng chung hai hướng. Không thêm trường vào schema. Xem VISUAL_EDITOR.md.

# Phase 5.1A · Chỉnh bố cục

Chọn cảnh và nhấn **Bố cục** hoặc Ctrl+E. Nếu Inspector đang sửa, các giá trị hợp lệ được áp dụng vào bản làm việc trước khi mở. Hủy trong hộp thoại chỉ bỏ các thao tác trong hộp thoại. Chọn vai hoặc đạo cụ bằng chuột hoặc danh sách. Kéo từ bên trong khung để dịch, kéo góc trên phải để đổi cỡ theo tỷ lệ. Trong lúc kéo chỉ cập nhật khung, thả chuột để ghép lại ảnh. Dùng con lăn để zoom, kéo nền trống để pan, Ctrl+0 để vừa khung, Ctrl+Z/Y để hoàn tác/làm lại. Các phím mũi tên trên canvas dịch 0,1%, giữ Shift dịch 1%. Nút lên đầu/xuống cuối chỉ áp dụng giữa các vai.

VisualEditor dùng lại Canvas và QGraphicsView, không thay Window. Selection chọn theo thứ tự vẽ ngược. coordinates dùng nghịch đảo viewportTransform trên tọa độ logic Qt. Trục giữa và vùng an toàn 5% chỉ để tham khảo. transform_commands tạo bản sao bố cục và undo giữ tối đa 100 thao tác trong phiên chỉnh. PreviewController gửi việc vào executor của JobManager, chỉ nhận ảnh của yêu cầu mới nhất. render_adapter dùng compile_board, prepare_assets và art.compose. Ảnh nháp Sprite không dùng AI và không đại diện chính xác hình dáng của lớp Hybrid GLB.

Inspector chính đọc và ghi độ dịch cùng tỷ lệ riêng theo hướng của từng vai. Inspector trong hộp thoại đồng bộ trực tiếp với đối tượng chọn. Áp dụng gọi ProjectState.edit, sau đó lưu dự án theo quy trình cũ. Cảnh đã khóa không mở trình chỉnh. Godot thuần không áp dụng biến đổi 2D.

# StoryImageStudio 5.0.1 · Kiến trúc desktop

## Current UX hardening

Inspector chia thành các nhóm thu gọn: Phân cảnh, Nhân vật, Đạo cụ, Phông nền, Ánh sáng và Diễn xuất. Thiết lập toàn project mở qua **Dự án → Thiết lập toàn dự án**; dữ liệu scene giữ identifier gốc. Search lọc ID, caption, vai, địa điểm, action và camera. Tooltip giữ nguyên caption đầy đủ. Filmstrip có thể ẩn qua **Hiển thị → Hiện filmstrip** hoặc Ctrl+Shift+F; lựa chọn được lưu trong QSettings.

Toolbar nhấn mạnh Dựng tất cả. Dựng lại, từ chối, ghi lỗi và xuất nằm trong **Sản xuất**. Ctrl+Enter dựng cảnh đã chọn, Ctrl+R cũng dựng cảnh đã chọn, Ctrl+F tìm cảnh, F11 phóng workspace. Các nút review phụ thuộc trạng thái ảnh/khóa; Duyệt chỉ bật khi các ảnh chọn đã render và còn mở khóa.

Background Library duyệt ảnh `image`, `references`, `views` và ảnh file trong `backgrounds` của project hiện có. Ảnh người dùng chỉ được kiểm tra đầy đủ và băm trong `background_import` worker; Qt chỉ xem kích thước/thumbnail đã thu nhỏ. Tệp nhập dùng SHA-256 làm tên, lưu trong `assets/backgrounds/` và được Save As sao chép cùng project. Tỷ lệ khác hướng chỉ hiện cảnh báo, không tự crop.

Canvas giữ transform khi key ảnh không đổi. Before/After bị vô hiệu khi chưa có tệp `before`; ảnh hiện hành không được dùng thay ảnh cũ. Bảng fallback hiển thị scene, nội dung, actor, asset, action/pose yêu cầu, kết quả, nguyên nhân và capability; nhấp đúp mở scene tương ứng.

**Hiển thị:** máy Dell chỉ có màn hình 1920×1080 ở 96 DPI/100%. Đã chụp cửa sổ 1366×768 và 1920×1000 ở 100%; đã chạy Qt scale mô phỏng 125% và 150%, trong đó cửa sổ 910×512 logical mô phỏng vùng 1366×768 vật lý. Đây không phải kiểm thử màn hình vật lý ở 125%/150% hay đổi DPI giữa nhiều màn hình. Ảnh và cấu hình chi tiết ở [GUI_ACCEPTANCE_501.md](GUI_ACCEPTANCE_501.md).

## Khởi động và môi trường

Chạy `python studio.py gui` tại thư mục mã nguồn. Qt dùng Fusion, hỗ trợ scale của Qt 6, lưu theme, cửa sổ, hai splitter và mười dự án gần nhất bằng QSettings. F11 phóng vùng làm việc. Esc trả về bố cục cũ. Bảng nào bị thu gọn có thể mở lại qua **Hiển thị → Hiện lại các bảng**.

Kiểm tra môi trường bằng `python -c "import PySide6, PIL; print(PySide6.__version__, PIL.__version__)"`. Số ở phần Phase 5.0 dưới đây là môi trường RTX cũ; host nghiệm thu Phase 5.0.1 là Dell OptiPlex 7450, Python 3.13.6, PySide6 6.11.0 và Pillow 13.0.0. Không cài hoặc nâng package trong Phase 5.0.1. Khi thiếu Qt, có thể tạo môi trường riêng từ wheel đã kiểm tra.

```powershell
python -m venv .venv-gui
.\.venv-gui\Scripts\python.exe -m pip install --no-index --find-links D:\Wheels PySide6 Pillow psutil
.\.venv-gui\Scripts\python.exe studio.py gui
```

psutil phục vụ benchmark. Giữ môi trường AI tách biệt. Dùng **Hệ thống → Doctor đầy đủ** để kiểm tra các backend. Chỉ định runtime hiện có bằng STORYIMAGESTUDIO_DATA_DIR khi cần. STORYIMAGESTUDIO_CACHE_DIR dành cho cache chung nếu runtime chỉ đọc. Cache nền từng project ở thư mục riêng của project. **Lưu trữ cache dự án** đổi tên sau khi xác nhận và giữ bản dự phòng.

## Ranh giới các lớp

| Thành phần | Trách nhiệm |
|---|---|
| studio.py | Chọn lệnh CLI hoặc nạp Qt khi chạy gui |
| studio_gui/window.py, widgets.py, dialogs.py, theme.py | Trình bày, nhận thao tác, lựa chọn, xác nhận, so trước/sau và lưu giao diện |
| studio_gui/controller.py · Controller và ProjectState | Giữ bản làm việc, hướng, trạng thái chưa lưu, điều phối tạo, mở, dựng và duyệt |
| studio_gui/controller.py · JobManager | Một tác vụ chính mỗi lúc, phát tín hiệu trạng thái, đọc Future và queue theo nhịp 50 ms |
| studio_gui/services.py | Mở/đối chiếu nội dung, Save As, ảnh nháp, thumbnail, xuất PNG, xác minh model, chẩn đoán và xác minh/lưu ảnh nền |
| story_engine | Registry staging, schema, continuity, quyết định pose theo rig, phiên bản, writer lock và RenderService |

Mỗi lần dựng dùng bản sao Project đã lưu. Worker gửi sự kiện có job ID, stage, completed và total. Khi chưa biết tổng, chỉ hiện stage và thời gian. Màn hình ghi riêng số ảnh mới và số ảnh sẵn dùng, bao gồm ảnh đã khóa. Nhật ký có cấu hình, cảnh báo, đường dẫn và 32 KiB cuối worker.log. Mọi lô gọi cùng Project.render và biên dịch toàn truyện trước khi lọc ID. Việc đọc ảnh hàng loạt chạy ở worker. Qt chỉ tạo QPixmap và QIcon cho giao diện. Xem nhanh dùng compose Sprite offline 800×450 hoặc 450×800, không ghi vào outputs. Không gọi inference khi nhập liệu. Inspector gom cập nhật mô tả trong 220 ms và chỉ áp dụng thay đổi khi người dùng yêu cầu hoặc chuyển cảnh.

## Từ truyện đến dự án

1. Mở TXT, SRT, JSON hoặc dán văn bản. Nút xuất prompt ghi nguyên văn đầu vào cùng schema cho LLM bên ngoài. Dùng chế độ JSON để nhập kết quả. Tùy chọn sửa chỉ xử lý BOM, hàng rào Markdown và dấu phẩy cuối theo parser của core. Khóa JSON lặp vẫn bị từ chối.
2. Director giữ văn bản nguồn. Vai và địa điểm chưa nhận diện có thể bổ sung từ mẫu. Gán người, địa điểm, góc máy, hành động và đạo cụ trong bảng. Cảnh báo của bản nháp là lịch sử nhận diện và có thể còn sau khi sửa. Vượt ba vai cần chia lại cảnh. Quy tắc trao vật, mốc thời gian và khóa continuity vẫn có hiệu lực. Nhân bản hoặc đổi thứ tự vi phạm ràng buộc sẽ bị từ chối.
3. Nạp registry ở menu Tài nguyên trước khi nhập. Thư viện nạp theo phiên. Asset có nguồn, giấy phép, fingerprint và capability. Khi có PNG xem trước của pack41, ứng dụng đọc ảnh tương ứng. GLB thiếu ảnh đại diện có thể để trống. Nút Kiểm tra phân giải hồ sơ và kiểm tra hai hướng. Registry.create chạy nền, sao chép vào staging và đổi tên sau khi xác minh. Nếu lỗi, dự án đang mở được giữ lại.
4. Ví dụ Lantern GLB dùng mi → deer, bac → husky, nau → fox. Tower dùng an → knight, linh → rogue, tien_may → mage, key → key1. Phải có manifest và asset cục bộ. Chọn Cartoon 3D hoặc Nature Low-poly và Hybrid khi cần dựng rig. Style và engine ở cấp dự án, schema chưa có override từng cảnh. Biểu cảm là trạng thái đạo diễn, GLB không có blend shape không được đảm bảo đổi nét mặt. Animation chỉ hiện clip được khai báo.
5. Project.stage_update kiểm tra hai hướng và khóa. Lưu dùng revision, khóa ghi và thay thế nguyên tử. Khi xung đột, mở lại bản trên đĩa sau khi kiểm tra thay đổi ở phiên khác. Lưu thành yêu cầu thư mục mới bên ngoài dự án gốc. Sao chép ảnh, lô liên quan và asset trong dự án, bỏ cache và tệp khóa. Asset tham chiếu runtime vẫn cần runtime tương ứng.

## Hủy, duyệt và xuất

- Lệnh Hủy lô đặt Event. Khi worker con đang chạy, core dừng cây tiến trình, ghi trạng thái và trả lỗi có mã. Khi đóng cửa sổ, Qt hỏi, tiếp tục xử lý sự kiện và chờ bất đồng bộ. Sau 15 giây vẫn bận, giữ cửa sổ mở để bảo vệ dữ liệu. Timeout dựng là 1.800 giây. Một probe đang chạy có thể phải chờ kết thúc. Dịch vụ dọn Future bằng callback và thu exception ở JobManager.
- Tiếp tục dùng hướng hiện tại và các hàng pending, failed, cancelled hoặc yêu cầu bị hủy sớm. Core chỉ tái sử dụng bằng chứng đầy đủ. Hủy giữa một lô có thể phải dựng lại tất cả ảnh chưa xác minh của lô đó.
- Technical phụ thuộc nội dung, ảnh và bằng chứng worker. **Kiểm tra ảnh hướng hiện tại** chạy Project.technical riêng. Duyệt, từ chối và ghi lỗi gắn với hàng ảnh theo hướng. Phiên bản mới cần duyệt lại. Khóa chung theo ID ngăn thay đổi kể cả do kế thừa từ cảnh trước. Một hướng chưa có ảnh vẫn có thể dựng lần đầu. Mở khóa trước khi thay đổi hoặc từ chối. Ghi chú CLI cũ giải quyết riêng qua menu Sản xuất.
- Xuất theo thứ tự storyboard. Ảnh thiếu hoặc cũ bị loại và ảnh chưa duyệt cần xác nhận. Worker kiểm tra revision, kích thước, SHA-256, nội dung và asset rồi ghi manifest trong thư mục tạm. Mỗi lần xuất vào thư mục mới, không thay thế tệp có sẵn.

## Nghiệm thu có thể lặp lại

```powershell
python -B -X utf8 -m compileall -q studio_gui story_engine tests studio.py benchmark50.py
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 benchmark50.py
python -B -X utf8 benchmark50.py --manifest runtime-data/library41/manifest.json
```

Chỉ dùng lệnh cuối trên máy có library41 đã xác minh. Không truyền manifest sẽ kiểm tra đường dựng hình học thủ tục. Tham số --gallery nhận đường dẫn dự án đã có ảnh để chụp hai theme. Mỗi lần tạo runtime-data/accept50-<id> riêng, gồm benchmark.json, events.jsonl, ảnh chụp cửa sổ và project thật. Benchmark tự đóng thông báo cuối thao tác và dùng Qt Windows, không thay engine. Bài 50 cảnh lặp s01 với ba góc máy để đo tải. Hai truyện 30 cảnh mới là bài kiểm tra nội dung.

Thời gian mở đo từ đầu script đến lần xử lý sự kiện đầu tiên, gồm import phụ trợ benchmark, không gồm khởi tạo interpreter. RSS lấy mẫu GUI và tổng cây bằng psutil, có thể đếm lặp trang chia sẻ. p95_tick_ms và max_tick_ms là khoảng thời gian giữa các lần lấy mẫu QTimer đặt 50 ms, gồm cả chuyển trạng thái giao diện. Các số này không phải phép đo độ trễ chuột. Xem số liệu từng lô tại [báo cáo RTX](benchmarks/phase50-rtx3060.json). Chưa chạy GUI trên Dell hoặc xác nhận hiển thị trên màn hình vật lý DPI hỗn hợp.
