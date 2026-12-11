# Tải runtime và model

Thư mục đích trong bảng tính từ runtime data do `python studio.py doctor` hiển thị. Trên máy gốc, mặc định là `D:\StoryImageStudioData`. Dung lượng dùng số làm tròn mà nhà phát hành công bố. Các mục tùy chọn chỉ cần khi chạy backend tương ứng. Metadata dành cho chương trình nằm trong [DOWNLOADS.json](DOWNLOADS.json).

| Thành phần | Tệp hoặc snapshot | Dung lượng công bố | Thư mục đích | Nguồn |
|---|---|---:|---|---|
| Godot 4.8 Windows x64 | `Godot_v4.8-stable_win64.exe.zip` | 66,8 MB | Tải vào `downloads`, giải nén vào `tools/godot` | [ZIP chính thức](https://github.com/godotengine/godot-builds/releases/download/4.8-stable/Godot_v4.8-stable_win64.exe.zip) |
| SDXS OpenVINO | Snapshot `rupeshs/sdxs-512-0.9-openvino`, revision `f6cacf7` | 3,01 GB | `models/cpu/sdxs-512-0.9-openvino` | [Danh sách tệp](https://huggingface.co/rupeshs/sdxs-512-0.9-openvino/tree/f6cacf7) |
| SD15-LCM INT8 | Snapshot IR phẳng `rupeshs/sd15-lcm-square-openvino-int8`, revision `2601cbe` | 4,17 GB | `models/cpu/sd15-lcm-square-openvino-int8` | [Danh sách tệp](https://huggingface.co/rupeshs/sd15-lcm-square-openvino-int8/tree/2601cbe) |
| SDXL-Lightning GPU, tùy chọn | `sdxl_lightning_4step_unet.safetensors` | 5,14 GB | `models/gpu/SDXL-Lightning` | [Tệp chính thức](https://huggingface.co/ByteDance/SDXL-Lightning/resolve/main/sdxl_lightning_4step_unet.safetensors) |

## Cài và kiểm tra

1. Chạy `python studio.py doctor` để tạo thư mục và kiểm kê dữ liệu. Nếu thư mục mặc định bị giới hạn quyền, đặt `STORYIMAGESTUDIO_DATA_DIR` tới nơi có quyền ghi.
2. Với Godot, đối chiếu SHA-256 trong DOWNLOADS.json bằng `Get-FileHash -Algorithm SHA256` trước khi giải nén. Giữ `Godot_v4.8-stable_win64.exe` và `Godot_v4.8-stable_win64_console.exe` cùng thư mục. Bản portable cũ trong source được dò tự động.
3. Snapshot Hugging Face gồm nhiều tệp. Giữ nguyên cấu trúc thư mục, không cần giải nén. Dùng `hf download REPO --revision REV --local-dir "ĐÍCH"`. Chạy lại cùng lệnh sau khi kết nối phục hồi để tận dụng dữ liệu đã tải. Với SDXS, `model_index.json` đặt ở gốc snapshot cùng `unet`, `text_encoder`, `vae_decoder`, `tokenizer` và `scheduler`. SD15-LCM dạng IR phẳng giữ các cặp `.xml` và `.bin` cùng bộ tokenizer ở gốc model. Chế độ `--ai lcm` nạp trực tiếp các tệp đó bằng OpenVINO Runtime.
4. Chạy `python studio.py runtime` để kiểm kê package đã cài. Khi cần bổ sung wheel, dùng `python studio.py runtime --prepare` để tạo venv kế thừa Python gốc. Sprite cần Pillow; CPU AI cần runtime OpenVINO, Optimum Intel và Diffusers tương thích. Trên RTX 3060 giữ bản PyTorch CUDA phù hợp driver. Tệp UNet Lightning cần SDXL Base và bước ghép thành pipeline Diffusers cục bộ trước khi chạy `make_plates.py --profile lightning4`. Dung lượng 5,14 GB chỉ tính tệp UNet. [Optimum Intel](https://huggingface.co/docs/optimum-intel/openvino/inference) · [PyTorch](https://pytorch.org/get-started/locally/) · [Hướng dẫn SDXL-Lightning](https://huggingface.co/ByteDance/SDXL-Lightning)
