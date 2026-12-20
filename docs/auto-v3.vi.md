# Swarm V3 Auto · Bản thử nghiệm trên panel

Từ thư mục repo, dùng PowerShell để mở panel cho dự án đích.

~~~powershell
python -X utf8 -B scripts/console.py --doctor --tools
python -X utf8 -B scripts/console.py --launch --workspace "C:\Projects\MyApp"
~~~

Nhập mục tiêu rồi chọn **Chạy Auto**. Mặc định chỉ đọc. Chỉ bật **Sửa trong Git cô lập** khi muốn tạo thay đổi trong worktree. Giữ bước áp dụng thủ công. Lựa chọn số agent bên dưới dùng cho lập kế hoạch thủ công hoặc đề xuất kế hoạch. Auto tự chọn theo quy tắc bên dưới.

| Ví dụ | Đường chạy |
| --- | --- |
| git status | Chạy Git cục bộ, không khởi tạo phiên AI |
| Giải thích luồng tính tổng | Một worker, không planner, chờ bạn duyệt báo cáo |
| Thay "old" bằng "new" trong README.md | Khi bật sửa cô lập, so sánh byte với commit nền. Chỉ bỏ reviewer khi đúng một phép thay thế duy nhất và khớp toàn bộ tệp |
| Sửa logic đăng nhập | Worker và reviewer riêng nếu đủ hạn mức |

Để yêu cầu nhiều việc độc lập chỉ đọc, dùng định dạng sau với 2–4 dòng. Tác vụ nhạy cảm, có ngưỡng token hoặc không đủ lượt sẽ giữ một worker.

~~~text
Song song:
- Tìm điểm vào của ứng dụng
- Liệt kê các bộ kiểm thử hiện có
~~~

Việc phân chia này bỏ brief của phần việc kia khỏi prompt từng worker. Các worker chỉ đọc vẫn có thể xem file trong dự án theo quyền sandbox.

## Model và dữ liệu

Auto ưu tiên model đã ghim. Nếu chưa có đủ dữ liệu thì dùng mặc định CLI. Khi bật học cục bộ, các phiên Auto thật đã kết thúc với một nhiệm vụ thông thường được ghi vào auto.sqlite3 ở thư mục dữ liệu Swarm. Bảng lưu ID phiên, mã nhóm băm theo dự án, loại việc, khoảng độ dài yêu cầu và danh mục model, model, effort, tổng token và cờ thành công. Tắt hộp học để bỏ qua việc đọc và ghi bảng trong phiên mới. Muốn xóa thống kê, đóng panel rồi xóa riêng auto.sqlite3. Nhật ký phiên V2 được lưu riêng.

Quy tắc thử nghiệm chỉ xem xét model có ít nhất 20 phiên trong 200 phiên gần nhất cùng nhóm, đã hoàn tất thành công và có số liệu token đầy đủ. Cần ít nhất hai cấu hình đạt, chênh lệch trung bình trên 10%. Đây là thống kê quan sát, chưa kiểm soát khác biệt về độ khó. Không tự gọi model để thu thập mẫu.

## Bằng chứng và giới hạn

Với yêu cầu “Explain where subtotal is calculated and identify the relevant tests.” và cùng bản ghi việc, không có hội thoại trước, session.task_prompt tạo 1.304 ký tự theo V2 và 737 ký tự theo Auto. Đây chỉ là độ dài prompt do Swarm dựng, không phải số token đầu cuối. Số liệu benchmark thật nằm bên dưới.

Đã chạy benchmark thật với model **gpt-6-astra**, effort **max**, cùng đề bài, giới hạn 8 lượt, ghi trong worktree cô lập, reviewer độc lập và bộ chấm 5 kiểm tra riêng:

| Ca | V2 | Auto V3 | Chênh lệch token Auto so với V2 |
| --- | ---: | ---: | ---: |
| Sửa lỗi subtotal | 138.492 token, 5/5 | 123.212 token, 5/5 | −11,0% |
| Hai tệp pricing.py và receipt.py | 302.605 token, 5/5 | 321.275 token, 5/5 | +6,2% |
| Tổng hai ca | 441.097 token | 444.487 token | +0,8% |

Mỗi biến thể dùng 2 lượt cho ca một tệp và 4 lượt cho ca hai tệp. Auto V3 đã tách ca hai tệp thành hai phạm vi riêng, chạy hai review độc lập và tích hợp cả hai. Cả sáu verdict đều accept; điểm 5/5 đến từ bộ kiểm tra độc lập. Số token là tổng usage input và output; input gồm token cache. Một lần chạy trên mỗi ca chỉ cho bằng chứng ban đầu, chưa đủ để kết luận tiết kiệm ổn định. Lượt review V3 đầu tiên của ca sửa lỗi chạm giới hạn 300 giây; lần chạy hoàn tất dùng 900 giây cho mỗi lượt. Vì vậy không so sánh thời gian hoàn tất.

Lần thử đầu của ca hai tệp bị V2 giữ ở bước tích hợp do thư mục benchmark quá sâu gây lỗi đường dẫn ref trên Windows. Đã chạy lại cả V2 và V3 với repo tổng hợp trong đường dẫn temp ngắn; chỉ lần chạy lại được tính vào bảng. Các manifest ghi model, effort, nguồn V2/V3, fixture, runner và giới hạn timeout. Bảng tổng hợp và bốn bản ghi thành công nằm ở ../outputs/v3-live-official-final-20261217/summary.json và results.json. Lệnh --tools chỉ đọc danh mục MCP cấp server; không suy ra mức token từ số công cụ. Bản thử nghiệm vô hiệu hóa node_repl ở tiến trình CLI con mặc định.

## Chọn skill và số agent

Bộ chọn skill chạy cục bộ. Auto có thể dùng thêm một lượt lập kế hoạch khi yêu cầu phức tạp. Mỗi nhiệm vụ nhận tối đa một hướng dẫn chính. Sáu nhóm có sẵn gồm kiểm thử, gỡ lỗi, frontend, cơ sở dữ liệu, API và TypeScript. Nếu có SKILL.md tương ứng trong thư mục skills của CODEX_HOME, panel có thể dùng phần hướng dẫn văn bản ngắn. Nhãn builtin/ cho biết panel đang dùng hướng dẫn rút gọn tích hợp. general nghĩa là không có skill phù hợp. Đây là hướng dẫn gửi cho worker, không cấp quyền chạy script hay kích hoạt plugin.

Có thể đăng ký skill văn bản riêng trong thư mục skills của người dùng. Tên thư mục phải khớp name. Dùng cụm từ cụ thể, phân cách bằng dấu phẩy. Ví dụ skills/perf/SKILL.md

~~~markdown
---
name: perf
swarm-auto: slow query, truy vấn chậm
---
Đọc kế hoạch truy vấn, đối chiếu điều kiện lọc với index và nêu bằng chứng.
~~~

Chỉ dùng hướng dẫn đã tin cậy. Giới hạn 4 KiB mỗi tệp và 128 ứng viên tùy chỉnh. Không quét skill trong repo dự án. Các hướng dẫn cần MCP, plugin hay subagent chưa được hỗ trợ tự động.

| Đề bài | Hành vi |
| --- | --- |
| Giải thích hàm subtotal trong pricing.py | Một worker, trích hàm nếu nhận diện duy nhất |
| Phân tích frontend và kiểm tra API | Hai phần việc chỉ đọc theo hai nhóm chuyên môn |
| Fix pricing.py and update receipt.py | Khi bật ghi, hai worktree và hai lượt duyệt độc lập |
| Update pricing.py then update receipt.py | Một worker thực hiện hai bước. Bước sau chờ bản trước được duyệt và ghép |

Bộ tách dựa trên mẫu động từ và liên từ Anh–Việt, nhận 2–4 phần việc. Tên tệp khác nhau chỉ là tín hiệu, không chứng minh các module độc lập. Dùng “sau đó” để chỉ định thứ tự hoặc dùng bản phân công thủ công khi có điều kiện chung phức tạp. Auto ưu tiên một việc khi nhận ra rủi ro, phạm vi ghi trùng, có ngưỡng token hoặc thiếu lượt. Việc ghi đã tách giới hạn đầu ra theo đường dẫn từng nhiệm vụ.

## Context theo hàm

Python dùng AST để nhận diện hàm, phương thức, decorator và async. Ví dụ “Explain method Session._start in scripts/session.py”. Khi chỉ nêu tên hàm, bộ tìm kiếm giới hạn ở cây nhỏ tối đa 1.500 mục và 2 MB tệp Python phù hợp. Nếu tên trùng, không tự chọn bừa. JS, JSX, TS và TSX dùng TypeScript AST để lấy đúng khai báo và thân hàm, kể cả async, arrow function, method, getter và setter. Nếu nhiều hàm trùng tên, dùng dạng Class.method. Khi có nhiều kết quả, lỗi cú pháp hay thiếu parser, worker tự tìm mã liên quan. Đoạn mã trên 2.400 ký tự hoặc khớp bộ lọc nhạy cảm chỉ kèm vị trí. Worker có thể đọc thêm nơi gọi và test khi cần. Đây là tối ưu prompt, không phải cơ chế giới hạn quyền truy cập.

Đo trên repo hiện tại, trích riêng validate_plan được 1.016 ký tự từ tệp session.py dài 47.877 ký tự. So sánh này không đo tổng token. Chat native vẫn theo SKILL.md của V2.

## Khi nào Auto dùng planner ngữ nghĩa?

1. Lệnh cục bộ và việc nhỏ không cần thêm lượt lập kế hoạch. Bộ tách cục bộ xử lý danh sách yêu cầu rõ ràng trước.
2. Khi chưa chia được, bộ định tuyến nhận diện yêu cầu chia việc rõ ràng hoặc đề bài dài có nhiều mục tiêu. Ví dụ “Phân tích hiệu năng API đồng thời tìm khoảng trống kiểm thử rồi tổng hợp báo cáo.” Các tín hiệu Việt–Anh quyết định có gọi planner hay không. Đây là bộ lọc gần đúng, có thể bỏ sót hoặc phân loại nhầm.
3. Nếu đủ lượt cho planner và tối thiểu hai việc, kể cả reviewer khi cần, Auto dùng một lượt Codex chỉ đọc để nhận diện sản phẩm và phụ thuộc. Khi có ngưỡng token, Auto bỏ lượt này vì không dự đoán được chi phí chính xác.
4. Kiểm tra kế hoạch trên máy. Chỉ nhận tối đa bốn phần việc, phụ thuộc phải trỏ về bước trước. Với việc ghi, mỗi mô tả cần nêu một tệp đích riêng. Kế hoạch không đạt điều kiện quay về một worker với yêu cầu gốc. Lỗi CLI được báo cho người dùng.
5. Các việc cùng tầng có thể chạy song song. Bước tổng hợp chỉ nhận kết quả của những bước phụ thuộc đã duyệt. Trong chế độ đọc có thể cần người dùng duyệt từng bước. Mục tiêu gốc được giữ trong luồng ngữ nghĩa để tránh mất ràng buộc chung.

## Cài parser JavaScript và TypeScript

Cài Node.js và npm rồi chạy từ gốc bản V3. Parser chỉ đọc văn bản được gửi qua stdin. Không tải cấu hình hay thực thi mã của dự án đích.

~~~powershell
npm ci --ignore-scripts
python -X utf8 -B -m unittest discover -s tests -p test_semantic.py -v
~~~

Ví dụ “Explain function validGoal in assets/console.js”. Trên bản phát triển, hàm này chiếm 182 ký tự. Nếu đã biết đường dẫn hãy nêu rõ để tránh tìm kiếm và nhầm tên. Phần trích là dữ liệu bổ sung cho worker, không đảm bảo giảm số token nếu worker tiếp tục đọc toàn tệp.
