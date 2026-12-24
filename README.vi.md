# ORQEN — skill hỗ trợ làm việc trong Codex

Cài một lần, mở chat Codex mới và giao việc bình thường. ORQEN giúp chọn skill phù hợp, gom ngữ cảnh mã nguồn cần thiết và kiểm tra kết quả. Việc nhỏ làm ngay trong chat; việc lớn có thể dùng agent độc lập nếu môi trường cho phép. Giao diện là tùy chọn.

[English](README.md) · [Tài liệu giao diện Swarm cũ](docs/legacy/README.vi.md)

## Cài trên Windows

Cần Python 3.9+, Git và Codex hỗ trợ skill cục bộ. Cài Node.js kèm npm để trích xuất hàm JavaScript/TypeScript. Nếu chạy agent qua giao diện tùy chọn, cần thêm Codex CLI đã đăng nhập. Windows là nền tảng đã kiểm thử; các nền tảng khác chưa được xác nhận.

Chạy trong PowerShell, bảo đảm có các lệnh `python`, `git`, `node` và `npm`.

~~~powershell
git clone https://github.com/phulee203/Swarm-anything.git
cd Swarm-anything
npm.cmd ci --ignore-scripts --no-audit --no-fund
.\ORQEN.cmd install --dry-run
.\ORQEN.cmd install
.\ORQEN.cmd doctor
~~~

Bộ cài đặt skill tại ~/.agents/skills/orqen và thêm một đoạn hướng dẫn có đánh dấu vào cấu hình Codex toàn cục. Nó giữ lại nội dung khác và hỗ trợ khôi phục bản Swarm V4 đã chuyển đi. Thêm --skill-only nếu muốn tự gọi skill.

Mở **chat Codex mới trong dự án** rồi giao việc, ví dụ

> Sửa lỗi làm tròn trong invoice.py, thêm test hồi quy và chạy test. Báo các tệp đã sửa và kết quả kiểm tra.

Bộ cài thêm hướng dẫn dùng ORQEN cho việc lập trình. Việc tự chọn còn phụ thuộc Codex và hướng dẫn của dự án. Nếu chưa được chọn, thêm `$orqen` vào đầu yêu cầu. Có thể yêu cầu “Không dùng ORQEN cho việc này” để bỏ qua. Skill tuân thủ quyền và model mà môi trường cung cấp.

`doctor` kiểm tra tệp và cấu hình. Trường `activation_verified: false` có nghĩa là chưa quan sát một cuộc hội thoại model mới, không khẳng định tự kích hoạt bị lỗi.

## Dùng thử với ví dụ có sẵn

Từ thư mục repo, tạo dự án tạm rồi chạy bằng skill đã cài

~~~powershell
$demo = Join-Path ([IO.Path]::GetTempPath()) ("orqen-demo-" + [guid]::NewGuid())
Copy-Item .\examples\invoice-rounding $demo -Recurse
$orqen = Join-Path $env:USERPROFILE ".agents\skills\orqen\ORQEN.cmd"
& $orqen collect --workspace $demo --goal "Explain total_amount in invoice.py"
& $orqen verify --workspace $demo -- python -m unittest discover -v
~~~

Ví dụ gốc cố ý có **1 test lỗi trong 3 test**. Xem đường dẫn bằng `$demo`, mở thư mục đó trong Codex và giao yêu cầu ở trên. Sau khi sửa đúng, chạy lại lệnh verify phải đạt cả 3 test. Đây là bài thử chức năng, chưa phải benchmark tiết kiệm token.

## Lệnh cục bộ

Dùng `ORQEN.cmd cost --thread THREAD_UUID --budget 20000` để đọc usage chat Desktop cục bộ. Thay THREAD_UUID bằng mã UUID trong liên kết chat. Lệnh không gọi model, báo input mới, cache và output đến snapshot gần nhất, cảnh báo từ 80% ngưỡng tham khảo. Dữ liệu thiếu, hỏng hoặc bộ đếm reset sẽ được báo unknown. Phạm vi là toàn phiên gốc, chưa xác minh tổng agent con và không tự dừng Codex.

~~~powershell
.\ORQEN.cmd collect --goal "Explain total in app.py"
.\ORQEN.cmd verify -- python -m unittest discover -v
.\ORQEN.cmd profile --name test -- python -m unittest discover -v
.\ORQEN.cmd verify --profile test
~~~

collect chỉ gom dữ liệu cục bộ có giới hạn. verify chạy lệnh được cung cấp, ghi nhận trạng thái và đầu ra ngắn. profile lưu lệnh theo tên trong .orqen.json của dự án.

Receipt kiểm tra và duyệt dùng định dạng `orqen.result.v1`. Các trạng thái `passed`, `failed`, `skipped`, `no_tests`, `timeout`, `unverified` và `not_run` được giữ riêng. Lệnh unittest và pytest được nhận diện sẽ kèm số lượng test. Receipt trong panel ghi baseline là `not_run` cho đến khi thực sự chạy kiểm tra baseline.

verify lưu lịch sử cục bộ tại $CODEX_HOME/orqen/history.json. Lịch sử ghi mã băm nhận diện dự án và lệnh kiểm tra, trạng thái, thời lượng và trạng thái baseline. Các mã hỗ trợ so sánh lần chạy của cùng dự án và lệnh mà không lưu đường dẫn hoặc đối số. Lịch sử không lưu mã nguồn hay đầu ra lệnh. Dùng ORQEN.cmd history để xem, history-clear để xóa lịch sử kiểm tra và cache-clear để xóa bộ nhớ đệm. Receipt của history-clear báo số bản ghi đã xóa khi đọc được lịch sử. Lệnh này không xóa cache hay dữ liệu ORQEN khác. Số token vẫn là chưa rõ nếu chưa được đo riêng.

Trong lịch sử phiên của bảng điều khiển, bạn có thể xóa riêng hồ sơ trao đổi và báo cáo đã hoàn tất. Worktree cục bộ và nhánh Git vẫn được giữ trên máy.

~~~powershell
.\ORQEN.cmd update
.\ORQEN.cmd uninstall
~~~

Để lấy bản mới, chạy `git pull --ff-only` và `npm.cmd ci --ignore-scripts --no-audit --no-fund` trong repo trước khi chạy `update`. Lệnh update chỉ cài mã nguồn hiện có, không tự tải từ GitHub. Mở chat Codex mới sau khi cập nhật.

Chạy các lệnh bảo trì từ bản mã nguồn hoặc thư mục giải nén. Việc gỡ khôi phục đăng ký V4 đã chuyển đi cùng receipt cập nhật trước đó và giữ lại tệp dự án. Nếu muốn kiểm tra gói ZIP, dùng `integrity`; bản clone source không có manifest phân phối. Xem [dependency và license đi kèm](docs/dependency-inventory.json).

## Giao diện tùy chọn

~~~powershell
.\ORQEN.cmd ui --workspace C:/Projects/your-project
~~~

Thay đường dẫn bằng dự án của bạn. Giao diện chạy cục bộ, hỗ trợ EN/VI; luồng skill trong chat không cần mở giao diện.

![Giao diện ORQEN](docs/screenshots/v5-start-en.png)

Ảnh từ bài kiểm tra giao diện cục bộ; dữ liệu nhiệm vụ là giả lập.

## Trạng thái và xử lý lỗi

ORQEN vẫn là bản phát triển và tên nội bộ. Chưa có số liệu xác nhận phần trăm tiết kiệm token. Các lệnh hỗ trợ cục bộ không gọi model; Codex vẫn dùng nhà cung cấp đã cấu hình và có thể tốn token khi làm việc. Không cần dịch vụ đám mây ORQEN riêng.

- **Không tìm thấy python** — cài Python với tùy chọn thêm vào PATH rồi mở lại PowerShell.
- **Thiếu ngữ cảnh JS/TS** — chạy npm.cmd ci như trên, sau đó chạy update và doctor. Dependency cần có trước khi cài skill.
- **Hướng dẫn toàn cục bị chặn** — xem lại `AGENTS.override.md` của bạn hoặc cài với `--skill-only` rồi gọi `$orqen` trực tiếp.
- **Trùng skill chưa được quản lý** — bộ cài giữ nguyên bản đó. Sao lưu và xử lý bản trùng trước khi thử lại.
- **Codex báo lỗi sandbox hoặc runtime provisioning** — đây là giới hạn môi trường Windows có thể chặn agent dù lệnh cục bộ vẫn chạy. Cập nhật/khởi động lại Codex và kiểm tra quyền workspace thông thường. Không tắt sandbox để vượt kiểm tra. Doctor đạt chưa chứng minh runtime hoạt động.

## Giấy phép

Repo được công bố để xem và sử dụng theo quyền chủ sở hữu cho phép. Chưa chọn giấy phép nguồn mở chung; tài liệu này không cấp thêm quyền phân phối lại hoặc giấy phép thương mại. TypeScript giữ license và thông báo riêng.

[Hướng dẫn đầy đủ](README.md)


## Token theo nhiệm vụ

```powershell
.\ORQEN.cmd task-cost report --thread UUID
.\ORQEN.cmd task-cost begin --thread UUID
.\ORQEN.cmd task-cost end --thread UUID --task-id TASK_ID
```

Report tự lấy mốc nhiệm vụ do host cung cấp, không tính cả lịch sử chat. Begin/end dùng để đánh dấu phạm vi thủ công, TASK_ID do begin trả về. Số liệu chỉ gồm snapshot đã ghi, chưa xác minh agent con. Chi tiết ở references/task-cost.md.

## Kiểm tra kích hoạt và giảm điều phối

Từ thư mục source, chạy các kiểm tra local không dùng model:

```powershell
.\ORQEN.cmd activation --workspace C:/Projects/demo --probe-discovery
.\ORQEN.cmd machine-check --workspace C:/Projects/demo --out ../machine-check.json
.\ORQEN.cmd offline --out ../orqen-check
```

`activation` phân biệt cài đúng, có trong prompt và quan sát đọc skill; chưa chứng minh tự áp dụng. `machine-check` xuất trạng thái và phiên bản runtime, không xuất prompt thô hay đường dẫn hướng dẫn. Sandbox lỗi thì giữ chưa xác minh, không chuyển full-access. Nếu Codex chưa chọn skill, thêm `$orqen`.

`offline` dành cho phát triển ORQEN từ source: chạy test tập trung và lưu checkpoint, báo cáo gọn. Dùng `--scope full` với thư mục kết quả mới trước phát hành. `--status` chỉ đọc; `--resume` tiếp tục với đầu vào không đổi và đánh dấu kết quả cũ là lịch sử. Chẩn đoán lỗi trước khi dùng `--resume --retry-step NAME` để chạy lại một bước, giữ kết quả cũ. Không xóa lock chỉ vì chờ lâu; kiểm tra tiến trình gốc trước.

Xem [hướng dẫn và các phần còn chờ xác minh](docs/reliability-hardening.md). Các lệnh này không cấp ngân sách model mới.
