# GUI live evidence — Dell Final Closure

- Cửa sổ: StoryImageStudio 5.0, mở project test Tower ở `runtime-data/path-review/outputs/dell-final-closure-20261217/gui-tower-test`.
- Thao tác Windows accessibility/clipboard automation: New → nạp `examples/stories/tower.json` → đọc 30 cảnh hợp lệ → tạo project test riêng → sửa caption s01 → Apply/Save → Preview Sprite.
- Ảnh `gui-tower-live-qt.png` được chụp bằng `QScreen.grabWindow(window.winId())` bên trong tiến trình Qt sau khi mở project và gọi Preview. Ảnh hiển thị đúng canvas, danh sách cảnh, inspector và filmstrip StoryImageStudio.
- Kích thước cửa sổ 1280×705 px; màn hình thật 1920×1080, available 1920×1050; device pixel ratio 1.0. Qt báo logical DPI 96×96 và physical DPI khoảng 95.6×95.6; con số physical chưa được hiệu chuẩn bằng phép đo vật lý.
- Đây là GUI automation, không phải thử bằng chuột/bàn phím vật lý. Qt panel báo preview worker `0.1 s`; end-to-end latency, cold/warm latency, Live RGBA FPS và GUI RAM peak chưa đo.
- Đã xác nhận GUI Save; Save As, Open project/reopen và editor studio controls vẫn NOT_TESTED.
