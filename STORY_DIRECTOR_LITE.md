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

## Tạo truyện đầu tiên

1. Chọn **Dự án → Tạo / nhập truyện…** hoặc Ctrl+N. Mở tệp UTF-8 hoặc chọn TXT, SRT, JSON rồi dán. Để thử ngoại tuyến, dùng `tests/fixtures/tieng_chuong.txt`. Chọn YouTube ngang hoặc TikTok / Shorts dọc, đặt số cảnh và bấm **Tạo nháp / Đọc JSON**. TXT và SRT bắt đầu ở Storybook Premium. Chọn Sprite để dựng trên CPU.
2. Ở **Hồ sơ nhân vật**, đối chiếu tên, loại và mẫu. Thêm vai nếu thiếu, chọn hồ sơ mẫu, sửa tên, ngoại hình, trang phục, tỷ lệ, bí danh phân cách bằng dấu phẩy và quan hệ đã biết. Chọn hàng để xem ID tài nguyên và khả năng của rig. Muốn thay hồ sơ khi nhập, chọn ô gán và asset phù hợp từ thư viện đã nạp. Hồ sơ thư viện thay các đặc điểm tạo hình nội tuyến và giữ tên vai khi có. Chọn lại hồ sơ gốc để hủy gán.
3. **Gán tên và bí danh** chỉ tác động các hàng TXT/SRT chưa nhận diện được nhân vật và chưa đổi danh sách vai. Kiểm tra lại đối tác và thứ tự trao nhận. Danh sách vai có tối đa ba người. Nếu vượt giới hạn, chia lại câu nguồn ở một bản sao. Chọn một hàng để hiện các ô chọn. Cuộn ngang để sửa thời điểm, ánh sáng, nền, chuyển ngày và biểu cảm. Nhấp đúp lời kể để sửa caption, nguồn gốc vẫn được giữ trong `source`.
4. **Kiểm tra truyện** hiển thị lỗi, cảnh báo, gợi ý và cảnh cần xem lại. Bấm dòng để chọn cảnh, rê chuột để đọc ô dài. Nút **Cảnh hiện tại** lọc theo cảnh và giữ lỗi chung. Việc kiểm tra vẫn dùng toàn bộ mạch truyện. Bỏ qua chỉ ẩn cảnh báo trong phiên, tổng số vẫn phản ánh dữ liệu gốc. Ghi chú khi nhập được giữ để đối chiếu cả sau khi chỉnh cảnh.
5. **Xem đề xuất** lọc các đổi góc có thể áp dụng. Chọn một hoặc nhiều dòng bằng Ctrl hoặc Shift rồi bấm **Áp dụng mục đã chọn**. Mỗi lần là một bước hoàn tác trong hộp thoại. Các phát hiện khác cần duyệt thủ công. Góc chung dùng cho hai khổ. Khi cần bố cục riêng, dùng Bố cục, Character & Acting Studio hoặc Hybrid Studio của dự án.
6. **Tạo dự án** tại thư mục mới. Trong dự án đã lưu dùng **Dự án → Kiểm tra truyện**, áp dụng rồi lưu. Không đổi thư viện tại đây. Khóa ảnh được kiểm lại trên cả hai khổ khi ghi vào bản làm việc. Chọn cảnh để dựng thử trước khi dựng cả lô.

## Dữ liệu và giới hạn

* Schema v1 giữ nguyên các trường bắt buộc. `director.target` từ 1 đến 999, `director.orientation` là wide hoặc portrait. Các trường `aliases`, `relationship`, `style` tùy chọn nằm dưới `director.bible.<id>`. Phong cách từng vai là ghi chú cho biên tập và prompt. Renderer vẫn dùng phong cách chung. Character ID, species, rig, variants, asset, pose, clip và biểu cảm lấy từ hồ sơ và adapter hiện có.
* ID TXT/SRT theo thứ tự s001, s002… và ổn định khi nhập lại cùng phân đoạn. Thêm câu ở đầu có thể đổi số ở sau. JSON v1 giữ ID có sẵn. SRT giữ start và duration theo giây. Mục tiêu chỉ cho phép tách thêm mệnh đề độc lập có hành động ở dấu chấm phẩy. Không cắt cue hoặc tự tạo sự kiện để bù số lượng.
* Quy tắc dùng tên, từ khóa và trạng thái compiler. Vai hay địa điểm kế thừa, mẫu động vật mới, hành động chưa biết, lời kể đa nghĩa và thay đổi toàn bộ vai cần người kiểm tra. Không suy ra quan hệ. Từ đồng âm, phủ định phức tạp, đại từ và câu nhiều chủ thể có thể gây sai. Với thao tác vật chưa rõ, nháp giữ cảnh ở look và yêu cầu xác nhận. Không trao quyền sở hữu chỉ vì thay đổi nhân vật trong ảnh.
* Bảng kiểm tra dùng hai lần biên dịch toàn truyện cho hai khổ. Khung nhìn dự kiến dựa trên vị trí, tỷ lệ, độ sâu, độ cao và ghim vật. Tương tác gần có thể tạo cảnh báo chồng hình. Không đo pixel ở bước này. Phản ứng dùng close_up, chi tiết dùng medium để giữ tay và vật. Ưu tiên dọc ảnh hưởng đề xuất và khổ mở dự án. Mỗi khổ có layout riêng. Cảnh khóa, có visual hoặc tọa độ, tỷ lệ hay yaw đặt tay sẽ không nhận đề xuất đổi góc.

## Prompt tùy chọn

Tạo nháp và duyệt hồ sơ trước khi bấm **Sao chép prompt phân cảnh**. Prompt chứa truyện, mục tiêu, khổ, danh sách ID, khả năng, hồ sơ, quy tắc và schema thật. Chỉ chia sẻ nếu bạn muốn gửi nội dung cho bên ngoài. Giữ bản nháp đã lưu trước khi đổi nguồn. Trong cửa sổ tạo dự án mới, chọn JSON, dán phản hồi, đọc JSON và kiểm tra trước khi nhập. Có thể bật tùy chọn sửa hàng rào Markdown và dấu phẩy cuối. Nếu JSON hỏng, yêu cầu công cụ ngoài trả lại JSON hợp lệ. Kiểm tra source, timestamp và caption với bản gốc vì công cụ ngoài có thể thay đổi chúng. Studio không gọi dịch vụ hoặc tải mô hình.
