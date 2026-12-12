# Gói nhân vật và đạo cụ Phase 4.1

Tệp [pack41.json](examples/pack41.json) ghi URL cố định theo commit, số byte, mã Git blob, giấy phép và tình trạng animation cho từng GLB. Tổng cộng 12.859.256 byte. Trước khi tải đã đối chiếu kích thước qua GitHub Trees và trang tác giả. Dự kiến chạy được trên Intel HD 630 vì đây là mesh low-poly, không cần mô hình AI, dùng Godot Compatibility với một lớp RGBA mỗi khung. Đã thử trên máy này.

- [KayKit Adventurers 1.0](https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/tree/672074b73ba276876a19e8816ecdc5241817ab47) của Kay Lousberg, CC0 1.0. Knight và Rogue là hai vai người, Mage là vai pháp sư. Bộ rig có clip biểu diễn tư thế, không có blend shape mặt.
- [Quaternius Ultimate Animated Animal Pack](https://quaternius.com/packs/ultimateanimatedanimals.html), CC0. Fox, Deer và Husky có clip riêng cho động vật bốn chân. [Ultimate RPG Pack](https://quaternius.com/packs/ultimaterpg.html) của Quaternius, CC0, cung cấp chìa khóa, sách, vương miện và rương tĩnh. Dùng bản GLB từ [kho phân phối có bảng đối chiếu nguồn](https://github.com/trebeljahr/quaternius-showcase/blob/e47a86cdc6a7c57ea8c8e515602953da2e24c50e/LICENSES.md).
- [Kenney Mini Character 1](https://opengameart.org/content/mini-character-1), CC0, 12 nhân vật với 32 animation, khoảng 2,4 MB dạng ZIP. Giữ làm nguồn dự phòng. Chưa tải hoặc xác nhận rig.

## Tải và tạo thư viện ngoại tuyến

Tải từng URL về đúng tên file trong thư mục mới `runtime-data/pack41` hoặc dùng PowerShell sau. Đổi tên đích nếu đã chạy trước đó.

~~~powershell
$ErrorActionPreference = "Stop"
$source = New-Item -ItemType Directory runtime-data/pack41
foreach ($item in (Get-Content -Raw examples/pack41.json | ConvertFrom-Json)) {
    Invoke-WebRequest -Uri $item.url -OutFile (Join-Path $source.FullName $item.file)
}
python -B pack41.py runtime-data/pack41 runtime-data/library41
~~~

Lệnh Python hoạt động offline, kiểm tra số byte và Git blob SHA-1, lưu SHA-256, chạy Godot và chỉ tạo manifest sau khi đủ 10 ảnh có alpha không chạm biên. Mở `preview.jpg` để duyệt. Chọn `manifest.json` cùng thư mục, dùng ID knight, rogue, mage, fox, deer, husky, key1, book1_closed, crown, chest_closed. Bốn đạo cụ giữ ảnh alpha lấy từ mesh. Khi gắn thật vào xương, trỏ tới file GLB.

## Cấu hình rig

Trong profile, `adapter.bones` ánh xạ tên logic tới xương thực, `adapter.poses` ánh xạ dáng tới clip và frame 30 fps. Tên clip được ưu tiên khi chọn animation tường minh. Dáng thiếu ánh xạ dùng look. KayKit dùng handslot.r, handslot.l và head. Quaternius dùng Head, không có tay. Giữ đúng tên gốc GLB KayKit để lọc phụ kiện mặc định theo tiền tố mesh. Không dùng một skeleton cho mọi họ. File *.anchors.json lưu tọa độ pixel chiếu từ xương trước khi cắt alpha. Góc xoay phụ kiện tính bằng độ và offset dùng hệ trục cục bộ đã bỏ scale xương.

Để thử gắn phụ kiện, thêm trường sau vào `profile.adapter` của rogue trước khi tạo project mới.

~~~json
"attachments": [
  {"socket":"hand","model":"Book1_Closed.glb","scale":0.55,"rotation":[0,0,85]},
  {"socket":"head","model":"Crown.glb","scale":0.95,"offset":[0,1.05,0]}
]
~~~

Với GLB có cơ mặt dạng blend shape, `adapter.expressions` nhận ánh xạ tên cảm xúc tới tên blend shape và trọng số. Worker báo lỗi nếu tham chiếu tên không có. Chưa kiểm chứng chức năng này trên model có morph target. Tư thế chỉ là mẫu frame, cần duyệt lại từng góc. Ví dụ PickUp khom người, chưa tạo đủ dáng quỳ một gối. Chưa có clip ôm chuyên dụng.

Bản 1.1 dùng turn trong ánh xạ pose. Cáo núp dùng Idle_2_HeadLow ở góc 38 độ. KayKit ôm dùng khung 8 của Cheer, xoay 65 độ về phía bạn diễn. Đây là tư thế gần đúng. Chìa khóa có viền vàng trong ảnh đạo cụ ghép 2D.
