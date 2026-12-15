# Đánh giá Swarm

## Đối chứng V1 ngày 15 tháng 12 năm 2026

Đã chạy Session từ bản xuất Git của thẻ `v1-baseline` (`290fb012d8597ae81c36d73a0b9d07a4f6fd2a14`) trong thư mục tạm trên Windows với Python 3.14.6 và Git 2.55.0. Chỉ thay lượt gọi model bằng hàm Python có điểm dừng. Session, board, hệ thống tệp và Git đều chạy thật. Hàm duyệt đọc lại tệp và luôn trả về chấp nhận, kể cả khi nội dung đã bị ghi đè.

Dự án mẫu có hai mô-đun, một test tích hợp và tệp chưa theo dõi `ghi chú.txt`. Commit đầu là `d307a8bc3184bb6c62296628f50f50d124a4da9c`. T1 đổi phép tính từ `(units or 1) * price` sang `units * price`. Trong hai ca song song, cả hai worker đã nhận việc trước khi T1 ghi. T1 chỉ đọc lại sau khi T2 đã ghi xong.

| Ca mô phỏng, mỗi ca chạy một lần | T2 đọc pricing.py | Nội dung cuối trong dự án | Lượt làm + duyệt |
| --- | --- | --- | --- |
| Cùng sửa một dòng | Sau khi T1 ghi, trước khi T1 nộp | Chỉ còn `max(1, units) * price` của T2. Cả hai lượt duyệt đều thấy bản T2 | 2 + 2 |
| Sửa hai tệp khác nhau | Sau khi T1 ghi, trước khi T1 nộp | Còn cả phép tính của T1 và nhãn `đ` của T2 | 2 + 2 |
| T2 phụ thuộc T1 | Sau khi board ghi nhận T1 đã được duyệt | Còn cả phép tính của T1 và nhãn `đ` của T2 | 2 + 2 |

Cả ba phiên xuất hiện trong lịch sử của đúng dự án, đạt trạng thái `ready` và ghi trực tiếp vào cùng thư mục. HEAD và nội dung tệp chưa theo dõi giữ nguyên. Trong ca cùng dòng, một kết quả bị mất mà phiên vẫn báo đã duyệt.

Bộ kiểm thử V1 có 20 ca đạt, gồm 4 ca kiểm tra dự án mẫu và hành vi Session ở trên. 16 ca board và task chỉ kiểm tra điều phối. Các số liệu này không đo chất lượng câu trả lời, thời gian suy luận, token hay tỷ lệ xung đột của model thật.

Để tái hiện đúng bản đối chứng từ repo phát triển, xuất commit `033f5a6` vào thư mục trống rồi chạy `python -X utf8 -B -m unittest discover -s tests -v` trong đó. Phiên bản `tests/test_session.py` ở commit đó kiểm tra hành vi ghi chung của V1. Tệp ở V2 kiểm tra yêu cầu cô lập.

## Kiểm tra hồi quy V2

Bốn ca trong `test_session.py` đều đạt ngày 15 tháng 12 năm 2026. Để khởi động ở chế độ cô lập, repo ban đầu sạch. Tệp ghi chú của người dùng được tạo ngay khi T1 bắt đầu làm. HEAD, hai tệp mã nguồn của dự án gốc và nội dung ghi chú đều được bảo toàn.

- Cùng dòng, hai lượt duyệt đọc hai commit riêng, mỗi bản giữ nội dung của đúng worker. Git báo xung đột ở `pricing.py` và chặn T3 phụ thuộc cả hai việc.
- Khác tệp, T2 chỉ thấy mã nguồn ban đầu khi T1 chưa nộp. Nhánh tích hợp có cả hai sửa đổi. Test tích hợp yêu cầu `VND` nên không chấp nhận nhãn `đ`. Session từ chối áp dụng dù cả hai lượt duyệt đều đồng ý.
- T2 phụ thuộc T1, commit nền của T2 đúng bằng commit T1 đã được duyệt và tích hợp. Mỗi lượt duyệt đọc đúng commit của việc tương ứng.

## Ba bài so sánh

Mỗi lần chạy dựng lại dự án từ các chuỗi cố định trong `tests/fixtures/project_factory.py` và kiểm tra đúng commit đầu. Đây là dự án tổng hợp, không sao chép tệp, lịch sử hay thông tin đăng nhập của người dùng. Bộ kiểm tra độc lập `tests/fixtures/check_receipts.py` nằm ngoài dự án mà worker thấy. Bộ chấm đọc hai mô-đun từ thư mục làm việc của cấu hình một agent và V1, hoặc từ commit trên nhánh tích hợp của V2. Không áp dụng thay đổi vào dự án gốc.

| Bài | Điều kiện chấm | Một agent | V1 | V2 |
| --- | --- | ---: | ---: | ---: |
| Sửa lỗi nhỏ, chạy thử trước | Số lượng bằng 0 phải cho tổng bằng 0, giữ kết quả với số lượng dương. 5 phép kiểm tra | 1 | 2 | 2 |
| Tính năng hai tệp | Giảm 5 cho đơn từ 10 món, không để tổng âm. Thêm đơn vị tiền tệ tùy chọn vào biên nhận. 5 phép kiểm tra | 1 | 4 | 4 |
| Đổi yêu cầu giữa phiên | Kiểm tra nhãn `FREE` trước, sau đó đổi sang `0 VND` khi số lượng hoặc giá bằng 0. 5 phép kiểm tra mỗi giai đoạn | 2 | 4 | 4 |
| Tổng số lượt tối đa | Một lần mỗi cấu hình cho mỗi bài | 4 | 10 | 10 |

Cấu hình một agent chỉ có người thực hiện. V1 và V2 dùng Session tương ứng, mỗi việc có một lượt duyệt độc lập. Bài tính năng giao hai tệp cho hai worker song song. Trong bài đổi yêu cầu, công cụ gửi chỉ dẫn mới sau kết quả đầu. Với V1 và V2, T2 chỉ được thêm sau khi duyệt T1. Mọi cấu hình đều dùng cùng yêu cầu, model và mức suy luận. Các phiên dùng kế hoạch cố định, tắt tự sửa và không thử lại khi bị từ chối.

### Chạy mô phỏng

Lệnh dưới đây chạy cả chín trường hợp với hàm ghi và duyệt định trước, không dùng hạn mức Codex. Từ repo có thẻ `v1-baseline`, có thể bỏ `--v1-archive`. Với bản đóng gói, thay đường dẫn bằng vị trí bản sao ZIP của V1. Công cụ xác minh SHA-256 của sáu tệp cần dùng sau khi chuẩn hóa xuống dòng.

~~~powershell
python -X utf8 -B tests/benchmark_swarm.py --simulate --ledger simulated.json --v1-archive ../outputs/swarm-v2-20261215/swarm-v1-verified.zip
~~~

### Kết quả mô phỏng ngày 15 tháng 12 năm 2026

Đã chạy 9 tổ hợp, 24 lượt mô phỏng và 60 phép kiểm tra độc lập. Mỗi ô ghi số phép kiểm tra đạt và thời gian tính bằng giây đến khi chấm xong. Số liệu được lấy từ `simulated.json` trong thư mục phát hành.

| Bài | Một agent | V1 | V2 |
| --- | ---: | ---: | ---: |
| Sửa lỗi nhỏ | 5/5 · 0,186 | 5/5 · 0,379 | 5/5 · 4,893 |
| Tính năng hai tệp | 5/5 · 0,201 | 5/5 · 0,513 | 5/5 · 8,376 |
| Đổi yêu cầu | 10/10 · 0,302 | 10/10 · 0,570 | 10/10 · 7,995 |

Cả ba cấu hình nhận một chỉ dẫn thay thế ở bài cuối và không nhận thêm chỉ dẫn ở hai bài đầu. Không tổ hợp nào phát sinh xung đột hay thay đổi ngoài phạm vi. Tình huống xung đột được kiểm tra riêng trong `test_session.py`. Các lượt mô phỏng dùng sẵn lời giải, chạy song song với kiểm thử khác và không tiêu thụ token. Thời gian trên chỉ phản ánh thao tác cục bộ trong lần đo này.

### Chạy bằng model thật

Hai lệnh ở hai bước dưới đây dùng hạn mức Codex. Chỉ chạy khi có ngân sách. Chọn model và mức suy luận mà CLI đang đăng nhập hỗ trợ, thay `MODEL` và `EFFORT` trong lệnh. Dùng cùng một sổ `live.json` cho toàn bộ phép đo. Khi chạy ngoài repo phát triển, thêm `--v1-archive` như trên vào cả hai lệnh.

1. Chạy bài sửa lỗi cho cả ba cấu hình, tối đa 5 lượt.

~~~powershell
python -X utf8 -B tests/benchmark_swarm.py --live pilot --model MODEL --effort EFFORT --ledger live.json
~~~

2. Đọc kết quả thử trước khi chạy hai bài còn lại, tối đa 19 lượt.

~~~powershell
python -X utf8 -B tests/benchmark_swarm.py --live remaining --model MODEL --effort EFFORT --ledger live.json
~~~

Sổ JSON chỉ lưu thông số, số lượt, kết quả và số đo. Công cụ giữ chỗ từng lượt trước khi gọi CLI, tính cả lượt duyệt và bỏ qua tổ hợp bài cùng cấu hình đã bắt đầu dù bị ngắt. Một sổ giới hạn 24 lượt. Tạo sổ khác là bắt đầu phép đo mới với ngân sách riêng. Các lệnh kiểm thử mặc định không gọi model.

### Đọc kết quả

- Tỷ lệ qua kiểm tra bằng `testsPassed / testsTotal`. Bài đổi yêu cầu ghi thêm `initialPassed` để phân biệt hai giai đoạn.
- `secondsToReady` tính tới khi người thực hiện xong hoặc nhóm duyệt xong. `secondsToAcceptance` tính thêm thời gian kiểm tra độc lập và chỉ có giá trị khi mọi kiểm tra đạt, không còn xung đột hay tệp ngoài phạm vi. `elapsed` bao gồm thời gian của cả lần đo thất bại.
- `tokens` cộng đầu vào và đầu ra của mọi lượt, gồm reviewer, không cộng lại phần đã lưu đệm. Nếu có lượt thiếu dữ liệu hoặc CLI chỉ báo số 0 không xác định thì tổng là `null`.
- `interventions` đếm số lần gửi chỉ dẫn thay thế theo kịch bản. `conflicts` đếm số việc được Git báo xung đột. Cấu hình ghi chung có thể ghi đè mà không báo xung đột. `outsideScope` đếm các đường dẫn ngoài phạm vi phát hiện khi kiểm tra Git, gồm tệp mới. Với V2, công cụ kiểm tra cả thư mục worker trước khi lọc thay đổi.

### Giới hạn

Một lần chạy mỗi cấu hình chỉ cho kết quả thăm dò. Các bài nhỏ giới hạn mã vào hàm Python đơn giản, điều kiện, phép tính và chuỗi định dạng. Bộ chấm ghi 0 điểm cho bài nộp vượt giới hạn đó. Chưa có số liệu model thật để khuyến nghị nhiều agent cho một loại việc cụ thể.


## Benchmark thật trên Windows ngày 15 tháng 12 năm 2026

Model gpt-6.3-astra, effort medium. Sổ live-ledger.json ghi nhận tổng 23/24 lượt, gồm 8 lượt đã dành trước lần sửa môi trường và 15 lượt mới. Một lượt còn lại chưa sử dụng. Các lượt bị ngắt vẫn tính vào ngân sách.

Đã loại biến môi trường runtime của phiên Codex Desktop khỏi CLI con. Sau thay đổi, worker thực sự ghi tệp và chạy unittest thành công trong sandbox. Giữ nguyên chính sách read-only/workspace-write và approval never.

| Bài/cấu hình | Kiểm tra | Được chấp nhận | Giây | Token |
| --- | --- | --- | --- | --- |
| bug/single | 5/5 | True | 43.133 | 80939 |
| bug/v2 | 5/5 | True | 96.732 | 190127 |
| feature/single | 5/5 | True | 59.303 | 121226 |
| feature/v2 | 3/5 | False | 117.105 | 363907 |
| change/single | 10/10 | True | 107.529 | 229476 |
| change/v2 | 10/10 | True | 187.853 | 399660 |

V2 đạt bài sửa lỗi và thay đổi yêu cầu. Bài tính năng bị reviewer chặn vì không xác nhận được hành vi gốc khi Git metadata không truy cập được từ sandbox. Worker đã sửa hai tệp, nhưng nhánh tích hợp chưa nhận đầy đủ kết quả nên phép chấm đầu cuối chỉ đạt 3/5. Không coi đây là bài đạt.

V1 lưu trữ còn mang môi trường khởi chạy cũ, nên kết quả của V1 không dùng để so sánh hiệu năng. Mỗi bài chỉ chạy một lần. Chưa chứng minh lợi ích tốc độ hoặc chi phí của nhiều agent.

Nghiệm thu chưa đạt. Giữ skill chính thức ở V1. Bước kỹ thuật còn lại là cung cấp bằng chứng baseline và diff giới hạn phạm vi cho reviewer, rồi kiểm tra lại bài tính năng. Không tự dùng thêm quota.

Kiểm thử trước đó đạt 94 bài tổng và Chrome. Sau sửa môi trường, 7 bài phục hồi gồm test chuyển quyền đều đạt, cùng các lượt worker/reviewer thật. Chưa chạy lại toàn bộ 94 bài sau thay đổi môi trường.


## Nghiệm thu bản chính thức

Đã bổ sung bằng chứng Git cho reviewer, ràng buộc theo revision và commit. Lượt thật cuối cùng chấp nhận bản tính năng sau 198 kiểm tra số và test tích hợp. Ca xác nhận dùng worker cố định và reviewer thật, không chạy lại toàn bộ benchmark tính năng. Tổng ngân sách 24/24 lượt. Bộ 95 test và Chrome đều đạt. Nâng V2 thành bản chính thức cho panel, giữ giới hạn native chat đã ghi trong SKILL.md. Chưa có bằng chứng V2 nhanh hoặc tiết kiệm hơn một agent.
