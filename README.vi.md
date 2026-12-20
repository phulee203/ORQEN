# ORQEN — bản phát triển V5

ORQEN hiện là tên nội bộ. Tên thương mại sẽ được chọn trước khi phát hành. Bản này chưa mở bán và chưa có số liệu chứng minh phần trăm giảm token.

Cần Python 3.9+, Git và Codex CLI đã đăng nhập. Node hỗ trợ trích xuất hàm JS/TS.

~~~powershell
.\ORQEN.cmd install --dry-run
.\ORQEN.cmd install
.\ORQEN.cmd doctor
~~~

Bộ cài đặt skill tại ~/.agents/skills/orqen và thêm một đoạn hướng dẫn có đánh dấu vào cấu hình Codex toàn cục. Nó giữ lại nội dung khác và hỗ trợ khôi phục bản Swarm V4 đã chuyển đi. Thêm --skill-only nếu muốn tự gọi skill.

Mở chat Codex mới trong dự án và giao việc bình thường. Có thể yêu cầu “Không dùng ORQEN cho việc này” để bỏ qua.

~~~powershell
.\ORQEN.cmd collect --goal "Explain total in app.py"
.\ORQEN.cmd verify -- python -m unittest discover -v
.\ORQEN.cmd profile --name test -- python -m unittest discover -v
.\ORQEN.cmd verify --profile test
~~~

collect chỉ gom dữ liệu cục bộ có giới hạn. verify chạy lệnh được cung cấp, ghi nhận trạng thái và đầu ra ngắn. profile lưu lệnh theo tên trong .orqen.json của dự án.

~~~powershell
.\ORQEN.cmd update
.\ORQEN.cmd uninstall
~~~

Chạy các lệnh bảo trì từ bản mã nguồn hoặc thư mục giải nén. Việc gỡ khôi phục đăng ký V4 đã chuyển đi cùng receipt cập nhật trước đó. Tính ổn định của sandbox Windows và tự kích hoạt trên máy khác vẫn đang được kiểm chứng.

[Hướng dẫn đầy đủ](README.md) · [Tiến độ](docs/plans/orqen-v5-status.md)
