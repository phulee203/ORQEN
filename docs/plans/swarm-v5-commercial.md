# Swarm Anything V5 — Kế hoạch đưa sản phẩm ra thị trường

> Kế hoạch thương mại này đã được hoãn. Mục tiêu hiện tại là [đưa bản dùng được lên GitHub](github-ready.md).

Bản kế hoạch làm việc cho 8 tuần, giả định một dev chính và có người dùng thử từ tuần đầu. Các mốc là điều kiện ra quyết định. Giá, thời gian và ngưỡng dưới đây là giả thuyết cần kiểm chứng.

## 1. Lời hứa và người mua đầu tiên

Dev freelance và nhóm 2–5 người dùng Codex hằng ngày trên Windows, thường xuyên sửa lỗi và thêm tính năng cho repo Python hoặc JS/TS có test. Ưu tiên người gần đây đã hết hạn mức giữa việc hoặc phải kiểm tra lại nhiều thay đổi do AI tạo. Người mua ban đầu là dev tự trả tiền. Nhóm lớn, đa nền tảng và các công việc ngoài lập trình để sau.

Thông điệp thử nghiệm trên trang giới thiệu

> Give Codex the task. Swarm finds the relevant code, runs the checks, and shows what passed.

Một lần cài, mở chat mới, giao việc bình thường. Đích đến là bản sửa vượt qua kiểm thử với ít lượt điều phối và ít lần người dùng phải can thiệp. Chỉ công bố mức tiết kiệm khi có số liệu tái lập.

## 2. Tình trạng xuất phát và quyết định phiên bản

V3 là bản chính thức đã công bố. Ba commit V4 cục bộ cung cấp bộ cài có khôi phục, định tuyến chung, chọn skill theo quy tắc và trích xuất hàm. Xem [kết quả V4](../v4-auto-results.json) và [thử nghiệm tự kích hoạt](../v4-smoke-results.json). Bốn ca thử CLI chưa chứng minh độ tin cậy trên máy khác. Lần thử sandbox Windows từng thất bại, các ca thành công đã dùng quyền đầy đủ. Chưa có benchmark so sánh V4 với Codex gốc trên công việc thật.

Dùng một nhánh phát triển V5. Các mốc nội bộ dùng tên công việc. Chỉ gắn 5.0.0-beta.N cho bản thử được phân phối, 5.0.0-rc.N khi đóng tính năng và 5.0.0 khi đạt điều kiện phát hành. Dùng một nguồn phiên bản cho bộ cài, doctor, skill, giao diện và báo cáo. Giữ khả năng khôi phục V3/V4. Kiểm kê quyền đối với mã, tài sản và giấy phép phụ thuộc trước khi chọn điều khoản phân phối. Tại thời điểm lập kế hoạch chưa thấy LICENSE ở gốc repo.

## 3. Trải nghiệm cốt lõi và bản demo bán hàng

Dùng repo mẫu có lỗi làm tròn khi tính tổng hóa đơn. Đề bài tự nhiên là “Sửa lỗi làm tròn tổng tiền và bổ sung test hồi quy”. Không gắn từ khóa Swarm vào câu lệnh.

1. Cài bằng một lệnh từ gói phát hành có kiểm tra toàn vẹn. Hiển thị trước thay đổi cấu hình toàn cục và cách gỡ. Doctor kiểm tra khả năng chạy trong môi trường hiện tại.
2. Codex chọn skill ở chat mới. Việc nhỏ đi thẳng. Việc cần đọc nhiều nơi dùng một lần thu thập hàm, caller, test và trạng thái Git. Chỉ lấy thêm khi bằng chứng thiếu.
3. Cho thấy test tái hiện lỗi trước khi sửa. Một người sửa cùng nhóm code và test. Chỉ tách agent cho phần độc lập, hữu ích và được host cho phép.
4. Chạy lại test và kiểm tra phạm vi diff. Trả kết quả trong chat gồm tệp đổi, test trước/sau và điểm chưa xác minh. Bấm xem báo cáo cục bộ nếu muốn. Khi thiếu dữ liệu chi phí, ghi rõ chưa đo được.
5. Demo cả lần test thất bại để chứng minh Swarm báo đúng trạng thái. Quay clip 60–90 giây, công khai repo mẫu và lệnh tái lập.

Mục tiêu cài đến kết quả đầu tiên dưới 5 phút trên máy đã có Codex và phụ thuộc. Không cần tài khoản Swarm để dùng lõi miễn phí. Dashboard mở theo yêu cầu.

## 4. Phạm vi kỹ thuật theo thứ tự ưu tiên

| Ưu tiên | Hạng mục | Phần cần làm và cách nghiệm thu |
|---|---|---|
| P0 | Cài đặt và kích hoạt | Kiểm tra scripts/install.py trên máy sạch, quyền tiêu chuẩn, đường dẫn Unicode, V3/V4, cập nhật gián đoạn và gỡ. Kiểm tra phiên mới bằng bằng chứng đọc skill. Chặn phát hành nếu cần quyền đầy đủ để dùng bình thường. |
| P0 | Đo từ đầu đến cuối | Thêm tests/benchmark_native.py và bộ đề cố định. Ghi lượt model, số lệnh, bytes đầu ra, token input/cache/output, thời gian, test, can thiệp. Phân biệt số đo thực, ước tính và thiếu dữ liệu. |
| P0 | Gom thao tác cục bộ | Thêm scripts/collect.py cho tìm file, trích hàm, caller, diff và test liên quan. scripts/verify.py chạy bộ kiểm tra được phép, lọc lỗi trùng và giữ log chi tiết tại máy. Một lần gọi cho mỗi chuỗi thao tác xác định được. |
| P0 | Chất lượng | Dùng scripts/engine.py, auto_context.py và acceptance.py. Không cắt mất điều kiện nghiệm thu. Nếu thiếu context, mở rộng theo caller/import/test. Test lỗi, timeout, bị bỏ qua hay không có test đều phải hiện riêng. |
| P0 | Báo cáo | Một định dạng kết quả chung cho chat và UI. Tách trạng thái đã chạy, đã đạt, chưa kiểm tra. Giữ bằng chứng cục bộ theo phiên và hỗ trợ xóa. Không tự gửi mã, log hoặc prompt sang dịch vụ Swarm. Codex vẫn xử lý dữ liệu theo cấu hình người dùng. |
| P1 | Tính năng trả phí | Bộ quy tắc kiểm tra theo repo, lưu cấu hình cho nhiều dự án, lịch sử kết quả và so sánh các lần chạy tương đương. Chỉ triển khai phần có cam kết trả tiền. |
| P1 | MCP theo nhu cầu | Khi host hỗ trợ, tìm tool cần dùng, gom các lệnh đọc độc lập và lọc dữ liệu trước khi trả về model. Giữ nguyên quyền truy cập từng công cụ. Đo số lượt thực tế, có đường chạy thuần local khi thiếu MCP. |
| Sau V5 | Mở rộng | Marketplace, đồng bộ cloud, nhiều IDE, dashboard đội nhóm, tự thay model, trình thực thi code tùy ý. Chỉ mở khi có bằng chứng nhu cầu và năng lực hỗ trợ. |

### Thiết kế để tiết kiệm token

- Giữ hướng dẫn khởi động ngắn. Việc nhỏ không tạo board, không gọi planner hoặc chạy bộ thu thập nặng.
- Bộ thu thập ban đầu chỉ đọc trong phạm vi dự án. Giới hạn dung lượng theo tác vụ. Chỉ gửi một bản cho mỗi đoạn mã, kèm đường dẫn và dòng. Đánh dấu thông tin bị lược bỏ để model có thể đọc thêm.
- Dùng thao tác định sẵn cho bản đầu. Tránh trao quyền chạy code tùy ý cho một MCP mới. Tách lệnh có tác dụng phụ, giữ nguyên phê duyệt của host. Dữ liệu do tool trả về chỉ được coi là dữ liệu.
- Cache kết quả phân tích theo nội dung file, cấu hình và phiên bản parser. Xóa hiệu lực khi đổi branch, file hoặc cấu hình. Chạy lại test trước khi kết luận.
- So sánh số lượt gọi model với số lần gọi công cụ. Một lệnh gom nhiều thao tác có thể vẫn tốn nhiều token nếu trả log dài. Không quy chi phí thuê bao từ tổng token.

## 5. Kiểm chứng nhu cầu và giá

Tuần 1 phỏng vấn 10 dev phù hợp. Hỏi về lần gần nhất họ phải dừng vì quota, mất thời gian sửa lại hoặc không tin kết quả kiểm thử. Xin ví dụ đã ẩn dữ liệu riêng, ghi tần suất và giải pháp hiện tại. Mời họ tự cài trên dự án của mình. Không lấy lượt thích hoặc ý định chung làm đơn đặt hàng.

| Gói thử | Giá giả định | Giá trị |
|---|---|---|
| Free | 0 USD | Native Auto, context theo hàm, kiểm tra cơ bản, báo cáo phiên hiện tại và gỡ sạch |
| Pro pilot | 9 USD cho 30 ngày | Cấu hình kiểm tra tái sử dụng theo repo, lịch sử nhiều dự án, báo cáo so sánh và hỗ trợ cài |
| Team | Chưa định giá | Chỉ thử sau khi ít nhất ba nhóm cùng yêu cầu chia sẻ quy tắc kiểm tra |

Cho 10 người đã kích hoạt dùng thử Pro. Báo trước tính năng đang thử, thời hạn, giá, hỗ trợ và điều kiện hoàn tiền. Thu tiền qua đường thanh toán được thiết lập khi chủ dự án duyệt mở bán. Giai đoạn đầu cấp quyền thủ công, không tự gia hạn. Khi hết hạn, giữ dữ liệu người dùng và quyền dùng Free. Chưa đầu tư hệ thống thuê bao phức tạp trước khi có nhu cầu thật.

Tiếp cận qua demo GitHub có thể chạy lại, cộng đồng dev Việt Nam và nhóm đang dùng Codex. Mỗi kênh có đường dẫn riêng để đo số người cài thành công. Chỉ liên hệ và công bố khi chủ dự án cho phép. Lưu số liệu pilot theo đồng ý, không thu nội dung repo.

## 6. Kế hoạch thực hiện

| Tuần | Đầu ra | Điều kiện tiếp tục |
|---|---|---|
| 1 | 10 phỏng vấn, repo demo, bộ đo tối thiểu và kết quả gốc | Ít nhất 5 người có vấn đề lặp lại và 3 người đồng ý cài thử. Nếu thiếu, điều chỉnh nhóm khách hàng trước khi viết Pro. |
| 2 | Gói cài Windows, sửa lỗi sandbox, tự kích hoạt và khôi phục | 4/5 dev cài và hoàn thành bài đầu trong 5 phút mà không cần người hướng dẫn. |
| 3 | Bộ thu thập local, context ngắn, kiểm tra lỗi và cache | So sánh từng bước với V4. Không tăng lỗi do thiếu dữ liệu. |
| 4 | Kiểm tra kết quả, báo cáo và demo công khai được chuẩn bị | Sáu bài thử đại diện chạy được, bao gồm trường hợp lỗi. Phỏng vấn lại và đưa giá thử. |
| 5 | Beta riêng, 10 người kích hoạt, đo dùng lại | Ít nhất 5 người dùng lại trong 7 ngày. Nếu thấp, sửa điểm bỏ cuộc trước. |
| 6 | Một tính năng Pro được yêu cầu nhiều nhất, hỗ trợ pilot | Có ít nhất 3 khách hàng độc lập trả tiền cho pilot. Nếu thiếu, giữ beta và kiểm tra lại giá trị. |
| 7 | Kiểm thử đối chứng, xử lý lỗi, tài liệu hỗ trợ, thanh toán và khôi phục | Đạt tiêu chí kỹ thuật và có quy trình hỗ trợ, hoàn tiền, gỡ cài, thông báo dữ liệu. |
| 8 | Bản phát hành thử cuối, trang bán hàng, clip và quyết định phát hành | Chỉ phát hành khi đủ điều kiện. Kiểm tra gia hạn sau 30 ngày trước khi coi nhu cầu là bền vững. |

## 7. Cách đo và điều kiện phát hành

**Đối chứng.** Chạy Codex gốc, V4.3 đã cố định và V5 trên cùng commit dự án, model, effort, quyền, plugin và điều kiện cache. Dùng cấu hình tách biệt và phiên mới, xác nhận bản gốc không nhận hướng dẫn Swarm. Xoay thứ tự, dùng test độc lập và đánh giá diff ẩn tên phiên bản. Tính cả retry, reviewer, agent phụ, lỗi và timeout. Nếu thiếu số liệu agent phụ thì ghi chưa đủ dữ liệu.

**Ngân sách.** Ưu tiên test offline, sau đó 6 đề × 3 bản = 18 phiên sàng lọc. Chỉ mở rộng khi tín hiệu đủ tốt và có trần chi phí được duyệt. Bộ đầy đủ gồm 24 đề lập trình và 12 đối chứng EN/VI, 3 bản × 3 lần = 324 phiên, chưa tính lượt con. Dừng nếu chạm trần, thiếu đo lường hoặc gặp lỗi nghiêm trọng. Đây là dự toán, chưa cho phép tiêu quota.

**Ngưỡng kỹ thuật đề xuất**

- ≥95% kích hoạt đúng, ≤5% kích hoạt nhầm. Không vi phạm yêu cầu bỏ qua, không tự mở UI hay tạo agent cho việc đơn giản. Báo cáo riêng EN/VI và số mẫu.
- Tỷ lệ nghiệm thu không thấp hơn cả hai đối chứng. Không có lỗi nghiêm trọng, thay đổi ngoài phạm vi hoặc báo đạt giả. So sánh số test độc lập, lần sửa lại và thời gian trung vị.
- Mục tiêu giảm ≥25% tổng token trên mỗi việc phức tạp đạt nghiệm thu so với Codex gốc. Tính tổng token của mọi lần thử chia cho số bài đạt, kèm tỷ lệ đạt và số liệu riêng theo đề. Token cache là một phần của input, không cộng hai lần. Việc nhỏ tăng tối đa 5%. Nếu không đạt, chưa quảng cáo tiết kiệm token và xem lại thiết kế.
- Công bố cách đo, số mẫu, phiên bản, chênh lệch từng bài và giới hạn. Nếu kết quả dao động lớn, tiếp tục beta. Không dùng dữ liệu V3 làm bằng chứng V5.

**Ngưỡng kinh doanh đề xuất.** 10 người kích hoạt, 5 người quay lại trong tuần, 3 người trả tiền độc lập. Theo dõi số phút hỗ trợ mỗi khách, phí thanh toán và hoàn tiền để tính phần còn lại trên mỗi gói. Ba khách là tín hiệu pilot, chưa chứng minh khả năng mở rộng.

## 8. Việc bắt đầu ngay sau khi duyệt kế hoạch

1. Cố định mốc V4.3 tại f15a28f và tạo kho bài mẫu có test độc lập. Chốt schema số liệu trước khi thay engine.
2. Tái hiện lỗi sandbox trên máy Windows sạch. Kiểm tra cài, chạy, cập nhật, gỡ và khôi phục với quyền tiêu chuẩn.
3. Tạo bản demo một lỗi thật và một ca test thất bại. Chuẩn bị phỏng vấn 10 dev bằng demo này.
4. Chỉ xây bộ thu thập cho chuỗi thao tác có chi phí cao nhất đã đo được. Đo lại trước khi thêm MCP, agent hoặc màn hình mới.
