# Swarm Anything

Giao diện V3 hỗ trợ EN/VI. Dùng nút ngôn ngữ trên thanh đầu trang để chuyển đổi. [English quick start](README.md).

[English](README.md) · **Tiếng Việt** | [Codex skill](SKILL.md) · [Benchmark](docs/benchmark.md)

Điều phối nhiều agent Codex trên dự án lập trình của bạn. Chia việc, theo dõi nhiệm vụ nào đang chờ và duyệt bản thay đổi Git trước khi áp dụng.

![Swarm V3 · Task dashboard](docs/screenshots/v3-running-en.png)

_Ảnh chụp giao diện tiếng Việt trên dự án mẫu với agent mô phỏng._

## Cài đặt trên Windows

Cài Python 3.9 trở lên, Git và Codex CLI. Chạy các lệnh sau trong PowerShell. Bỏ qua `codex login` nếu đã đăng nhập.

[Python](https://www.python.org/downloads/windows/) · [Git](https://git-scm.com/downloads/win) · [Codex CLI](https://github.com/openai/codex)

```powershell
$swarm = Join-Path $HOME '.codex/skills/swarm'
git clone https://github.com/phulee203/Swarm-anything.git "$swarm"
codex login
python -X utf8 -B "$swarm/scripts/console.py" --doctor
```

Lệnh trên cài cả bảng điều khiển và skill Codex. Nếu đã clone repo ở nơi khác, đặt `$swarm` thành đường dẫn tới thư mục đó để chạy bảng điều khiển.

## Mở phiên làm việc

Nhấp đúp **Swarm.cmd** để chọn dự án hoặc kéo thư mục dự án vào tệp này. Để mở từ cùng cửa sổ PowerShell, thay đường dẫn mẫu bằng thư mục dự án của bạn.

```powershell
python -X utf8 -B "$swarm/scripts/console.py" --launch --workspace "C:\Projects\MyApp"
```

> Giữ riêng liên kết mở bảng điều khiển. Mở bảng không tốn lượt model. Lập kế hoạch với Codex, chạy agent, duyệt tự động và hỏi tiếp đều dùng hạn mức Codex.

![Swarm V3 · New session](docs/screenshots/v3-start-en.png)

## Thử phân tích dự án ở chế độ chỉ đọc

Dán yêu cầu sau vào **Mục tiêu** hoặc chọn mẫu **Tìm hiểu dự án**.

> Giao một agent lần theo luồng xử lý yêu cầu, agent còn lại tìm các test liên quan. Trả về báo cáo ngắn kèm đường dẫn tệp. Không sửa tệp.

1. Chọn **2 agent**. Mở **Ngân sách và model** để đặt giới hạn.
2. Chọn **Đề xuất kế hoạch** để Codex chia việc hoặc **Tự chia việc** để tự tạo nhiệm vụ.
3. Kiểm tra người phụ trách và thứ tự phụ thuộc. Giữ **Cho phép sửa tệp** ở trạng thái tắt rồi chọn **Duyệt và chạy**.
4. Chọn nhiệm vụ để nhắn cho agent phụ trách. Mở **Sơ đồ** để xem quan hệ phụ thuộc hoặc **Nhật ký** để theo dõi tiến độ.

![Swarm V3 · T2 depends on T1](docs/screenshots/graph-1280.png)

<details>
<summary>Mobile layout · Giao diện điện thoại</summary>

<img src="docs/screenshots/working-360.png" width="320" alt="Swarm Anything · 360 px">

</details>

## Duyệt và áp dụng thay đổi

Chọn thư mục gốc của kho Git có ít nhất một commit và không có thay đổi đang chờ. Bật **Cho phép sửa tệp** và kiểm tra bảng hiển thị **Cô lập Git**. Mỗi worker sửa trên worktree riêng. Duyệt từng diff, kiểm tra bản ghép rồi xác nhận thư mục đích trước khi áp dụng. Chỉ chạy mã kiểm thử mà bạn tin cậy.

Nếu không thể cô lập, giữ chế độ chỉ đọc hoặc chọn ghi trực tiếp tuần tự. Ghi trực tiếp thay đổi dự án ngay và giữ các thay đổi khi bạn dừng phiên.

## Dùng Swarm trong chat Codex

Mở Codex trong dự án của bạn. Thay `RUN_ID` bằng mã phiên trên bảng điều khiển.

| Lệnh | Tác dụng |
| --- | --- |
| `$swarm ui` | Mở bảng điều khiển |
| `$swarm Rà soát đăng nhập và tìm test còn thiếu` | Điều phối nhóm trong chat |
| `$swarm board RUN_ID` | Xem tiến độ |
| `$swarm resume RUN_ID` | Mở lại phiên |

Nhóm trong chat chưa tự động được cô lập bằng Git worktree như trên bảng điều khiển. Xem quy trình trong [SKILL.md](SKILL.md).

## Cập nhật và xử lý sự cố

```powershell
git -C "$swarm" pull --ff-only
codex login status
python -X utf8 -B "$swarm/scripts/console.py" --doctor
```

Nếu trình duyệt không mở, chạy lại lệnh khởi động sau khi bỏ `--launch` và giữ cửa sổ terminal mở. Nếu lỡ đóng tab, mở bảng điều khiển và chọn **Lịch sử**.

## Phát triển

Chạy tại thư mục gốc của repo. Kiểm thử giao diện dùng Chrome, Python Playwright và agent mô phỏng.

```powershell
python -X utf8 -B -m unittest discover -s tests
python -m pip install playwright
python -X utf8 -B tests/ui_e2e.py
```

Xem [kết quả benchmark](docs/benchmark.md) để biết giới hạn đã đo. Cần bản lưu V1 riêng để chạy lại phép so sánh với V1. Benchmark thật sử dụng hạn mức model.
