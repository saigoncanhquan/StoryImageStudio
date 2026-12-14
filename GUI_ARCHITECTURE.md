# StoryImageStudio 5.0 · Kiến trúc desktop

## Khởi động và môi trường

Chạy `python studio.py gui` tại thư mục mã nguồn. Qt dùng Fusion, hỗ trợ scale của Qt 6, lưu theme, cửa sổ, hai splitter và mười dự án gần nhất bằng QSettings. F11 phóng vùng làm việc. Esc trả về bố cục cũ. Bảng nào bị thu gọn có thể mở lại qua **Hiển thị → Hiện lại các bảng**.

Trước tiên kiểm tra `python -c "import PySide6, PIL; print(PySide6.__version__, PIL.__version__)"`. Máy đo có sẵn PySide6 6.11.2, Pillow 12.3.0, psutil 7.2.2 và Python 3.11.7. Phiên này không cài gói. Khi thiếu Qt, có thể tạo môi trường riêng dùng các wheel đã có, ví dụ trên Windows với Python 3.11 x64 và kho wheel tương thích ở D:\Wheels.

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
| studio_gui/services.py | Mở và đối chiếu nội dung, lưu bản sao, tạo ảnh nháp, thumbnail, xuất PNG, xác minh model và chẩn đoán |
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
