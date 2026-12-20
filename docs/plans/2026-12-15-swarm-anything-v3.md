# Swarm Anything V3 · Auto · Giao việc bằng một câu

[Kế hoạch triển khai ưu tiên sau benchmark một worker](v3-token-quality.md)

Cập nhật ngày 16/12/2026. Đây là kế hoạch, chưa phải tính năng đã phát hành.

**Cam kết sản phẩm** — Từ một yêu cầu sửa lỗi đến bản thay đổi có thể duyệt, dev chỉ cần mô tả vấn đề một lần. Khi quay lại, họ thấy ngay điều gì đã đổi, kiểm tra nào đã chạy và việc gì còn vướng.

**Thước đo chính** — Tổng token trên mỗi nhiệm vụ đạt nghiệm thu, tính cả lần thử hỏng. Ưu tiên giữ đúng yêu cầu, bảo toàn tệp và chất lượng trước. Trong các phương án cùng đạt, chọn phương án ít token nhất. Nếu người dùng ưu tiên thời gian, cho phép chạy song song và công khai chi phí tăng thêm.

## Lộ trình sau benchmark ngày 17/12/2026

Giữ V2 Stable và V3 Alpha. Ưu tiên các bước dưới đây trước khi mở rộng tính năng. Dev giao một mục tiêu, Auto tự chọn cách làm và chỉ hỏi khi thiếu quyết định ảnh hưởng kết quả.

Lần đối chứng với V2 cài chính thức trước bản sửa cuối cho thấy bài nhỏ cùng đạt 5/5, V3 dùng 92.322 token so với 90.830. Bài hai tệp ở V3 gặp lỗi Git và chỉ đạt 3/5. Lần xác nhận sau đó bị giới hạn sử dụng trước review ở cả hai bản. Điểm của mã nền không phản ánh chất lượng worker. Chưa xác nhận mức tiết kiệm.

### P0. Khôi phục độ tin cậy

1. Sửa tests/benchmark_v3_live.py trước. Chỉ chấm khi phiên ready và có commit tích hợp hợp lệ. Phân biệt hết quota, lỗi hạ tầng, thiếu usage và kết quả không đạt. Dừng cả đợt khi hết quota, ghi sổ từng lượt trước khi gọi và hỗ trợ chạy tiếp. Không ghi đè lần đo cũ.
2. Trong scripts/isolation.py và scripts/integration.py, tái hiện lỗi update-ref trên Windows với hai worker. Ghi mã lỗi Git đã lọc, ref và commit mong đợi. Kiểm tra tranh chấp ref, khóa và đường dẫn dài. Khi ref thay đổi, giữ kết quả riêng, chặn áp dụng và cho phục hồi. Chạy lại trên repo sạch và xác nhận HEAD gốc nguyên vẹn.
3. Trong scripts/auto_planner.py và scripts/router.py, lập danh sách yêu cầu, giới hạn chung và phụ thuộc trước khi chia. Mỗi yêu cầu có một bên chịu trách nhiệm. Một worker xử lý mặc định. Chỉ song song khi đầu ra độc lập và phạm vi ghi tách biệt. Xử lý tên tệp trùng khác hoa thường, chỉ dẫn tuần tự, nhiều cách diễn đạt Việt và Anh. Nếu không xác định được, giữ nguyên đề cho một worker.
4. Trong scripts/session.py, gắn mỗi tiêu chí với bằng chứng, kiểm tra trên commit đã ghép. Reviewer phải phát hiện bản sửa thiếu một yêu cầu dù test cũ xanh. Dùng kiểm tra cục bộ xác định được kết quả cho việc nhỏ. Giữ review độc lập cho thay đổi rủi ro. Nếu thiếu bằng chứng, báo rõ phần chưa xác minh. Chỉ sửa lại phần lỗi trong ngân sách cho phép.

Điều kiện qua P0 gồm tái hiện được lỗi cũ bằng test, kiểm tra cả hai tệp sau ghép, từ chối bản cố tình bỏ một thay đổi và không báo hoàn tất khi Git hoặc quota chặn phiên.

### P1. Giảm token có đo lường

5. Đo riêng từng lượt planner, worker, reviewer và sửa lại. So sánh một worker với hai worker cho cùng yêu cầu. Chỉ mở thêm agent khi chi phí dự kiến có lợi hoặc cần kiểm tra độc lập. Giữ một lượt planner tối đa cho đề phức tạp chưa rõ phụ thuộc.
6. Đưa vào prompt hàm liên quan, chữ ký phụ thuộc và test gần nhất. Mở rộng từng bước nếu thiếu thông tin. Truyền kết quả ngắn kèm đường dẫn và bằng chứng. Đo cả lượt đọc lại. Chỉ nạp hướng dẫn skill và công cụ cần dùng khi runtime hỗ trợ, giữ nguyên thiết lập cá nhân.
7. Đo với model cố định trước khi bật Auto model. Chọn theo lịch sử đạt cùng loại việc, dùng cấu hình ổn định khi thiếu mẫu. Không học từ lượt mô phỏng, bị chặn hay thiếu số đo.

### P2. Kiểm chứng trước phát hành

8. Hoàn thành bộ offline bên dưới rồi chạy thử hai bài cũ với V2 chính thức và V3. Nếu cả hai qua, mở rộng sang đổi yêu cầu, sửa JS/TS, kiểm tra diff và lỗi tích hợp trên dự án thực. Giữ riêng đề chưa dùng để chỉnh router. Đảo thứ tự chạy giữa các lần, ghi phiên bản, model, effort và cache.
9. Đề xuất giảm ít nhất 25% token trên mỗi việc đạt toàn bộ tập so với V2, hướng tới 30%. Giữ mục tiêu 40% riêng cho việc nhỏ đủ điều kiện. Tỷ lệ đạt từng nhóm không giảm, không báo đạt sai hoặc ghi ngoài phạm vi. Nếu thiếu dữ liệu hoặc chất lượng giảm, giữ Alpha và công bố nhóm chưa đạt.

## 0. Trải nghiệm mặc định

**Chọn dự án một lần → nhập yêu cầu → Chạy → xem kết quả.** Cùng một chính sách cho panel và lệnh $swarm trong giới hạn từng môi trường. Khởi tạo phiên mới với một cấu hình duy nhất là Auto. Giữ lựa chọn đã ghim và cách thực thi của phiên V2 khi mở lại.

- Tự quyết định có cần AI, planner, bao nhiêu worker, model, effort, skill, MCP, plugin, phạm vi context, mức kiểm tra và ngân sách dự kiến. Không yêu cầu dev chọn các mục này trước khi chạy. Phần nâng cao cho phép ghim từng lựa chọn và khôi phục Auto.
- Với yêu cầu rõ và đã được phép, tự chạy ngay. Kế hoạch hiển thị khi có ích, không bắt duyệt từng bước. Chỉ hỏi khi thiếu quyết định làm thay đổi đầu ra, cần quyền mới, cần tăng hạn mức đã đặt hoặc xác nhận thao tác có ảnh hưởng như áp dụng bản ghép. Không tự tăng quyền hay gửi dữ liệu ra ngoài.
- Mặc định dự trù lượt theo đường chạy tối thiểu, dành chỗ cho kiểm tra bắt buộc. Không thêm lượt nếu chưa có lý do. Khi dev đặt trần thấp hơn thì tôn trọng trần. Không coi lịch sử 24 lượt benchmark V2 là ngân sách sản phẩm.
- Kết quả ngắn gồm thay đổi, bằng chứng kiểm tra, phần chưa xác minh, thời gian và token thực tế. Mở rộng để xem model, lý do chia việc và các lần thử lại. Chỉ hiện phần trăm tiết kiệm khi có đối chứng tương đương.

**Ví dụ** — Dev nhập “Sửa lỗi tính tiền khi số lượng bằng 0”. Swarm tìm hàm và test liên quan, một worker sửa, chạy test đích và kiểm tra diff. Nếu chỉ thay đổi hàm thuần và test đạt, hiển thị bản sửa để áp dụng. Nếu phát hiện liên quan đến thu tiền thực hoặc thay đổi hợp đồng API, bổ sung kiểm tra độc lập trước khi bàn giao.

## 1. Ba việc khiến dev muốn quay lại

| Tình huống | Hành vi mặc định | Kết quả dev nhận được |
| --- | --- | --- |
| Sửa một lỗi nhỏ | Tìm đúng hàm và test liên quan, một worker sửa và chạy test đích | Diff, kết quả test, giới hạn còn lại |
| Kiểm tra thay đổi trước PR | Đọc git diff, ánh xạ vùng ảnh hưởng, mở rộng sang nơi gọi khi cần | Phát hiện theo mức độ, tệp và dòng, cách tái hiện |
| Tiếp tục việc hôm qua | Đọc bản bàn giao cuối, so commit và tệp đang sửa, chỉ nạp phần thay đổi | Việc đã xong, lỗi còn lại và hành động kế tiếp |

Làm ba mẫu trên ngay trong repo hiện tại, hỗ trợ cả tiếng Việt và tiếng Anh. Khi mở lại, hiển thị một nút tiếp tục, trạng thái test gần nhất và chi phí thực tế. Đo số người tự quay lại dùng lần thứ hai trong 7 ngày qua nhóm thử tự nguyện. Mục tiêu ban đầu là 5/10 dev. Không tự thu mã nguồn hay prompt.

## 2. Chọn đường chạy ít tốn token

1. Xử lý cục bộ các việc xác định được bằng mã như trạng thái, thống kê, danh sách tệp thay đổi, xem diff và chạy lại test đã chọn. Không gọi model nếu đã đáp ứng đủ yêu cầu.
2. Mặc định một worker. Dùng bộ quy tắc cục bộ dựa trên đầu ra, phạm vi ghi, độ rủi ro, test sẵn có và yêu cầu người dùng. Bỏ lượt lập kế hoạch riêng cho việc rõ ràng. Nếu chưa chắc, worker khảo sát hẹp trước khi đề xuất chia việc.
3. Chỉ tách khi có đầu ra độc lập, vùng ghi tương thích và lợi ích định lượng hoặc yêu cầu rõ ràng. So tổng chi phí khởi tạo, đọc trùng, bàn giao, ghép, duyệt và retry với chạy đơn. Chưa có số liệu thì chạy đơn. Không tách nhiều agent chỉ để đọc cùng một repo.
4. Khi cần nhóm, bắt đầu với hai worker. Giữ trần V2 là 4 lượt đồng thời và 16 việc. Một worker có thể làm nhiều bước cùng ngữ cảnh. Không tạo một agent riêng cho từng skill. Dùng kết quả đã được xác minh thay vì gọi thêm model chỉ để tổng hợp.
5. Khi tác vụ lặp lại với cùng đầu vào, cùng cấu hình và cùng phiên bản nguồn, tái dùng kết quả kiểm tra còn hiệu lực. Không tái phát tác vụ ghi hay tác vụ có hiệu ứng bên ngoài.

### Bỏ reviewer cho việc nhỏ

Một việc đủ điều kiện khi yêu cầu rõ, thay đổi cục bộ, không chạm vùng nhạy cảm, không có xung đột và không yêu cầu duyệt riêng. Ví dụ đổi câu chữ hoặc sửa một hàm thuần có test. Không dùng số dòng làm tiêu chí duy nhất. Một dòng đổi quyền truy cập vẫn cần xem xét.

- Trước chạy, chọn chế độ không gọi reviewer. Sau chạy, kiểm tra lại theo diff thực. Nếu phạm vi đúng và kiểm tra cục bộ phù hợp đạt, chuyển thẳng sang sẵn sàng bàn giao. Không phát sinh lượt AI đánh giá hoặc viết lại kết quả.
- Nếu test hỏng, thiếu bằng chứng cần thiết, phạm vi mở rộng, thay đổi API dùng chung, xác thực, thanh toán hoặc migration, dừng đường nhanh. Chuyển kiểm tra phù hợp hoặc chờ dev khi hết ngân sách. Không tự ghi nhận reviewer đã duyệt.
- V2 tắt autoReview vẫn có thể chờ duyệt tay. V3 cần trạng thái riêng cho kiểm tra tự động, lưu phương pháp, revision và commit. Giữ xác nhận áp dụng vào dự án và các yêu cầu duyệt rõ ràng của người dùng.

## 3. Auto chọn model và điều chỉnh theo kết quả

Dev không cần biết model nào mạnh hơn. Swarm chọn cặp model và effort theo dữ liệu của loại việc tương tự. Planner, worker, reviewer có thể dùng cùng hoặc khác model. Không gán cố định model theo vai trò. Không tự đổi nhà cung cấp.

### Thứ tự quyết định

1. Lọc theo quyền, khả năng công cụ, độ dài đầu vào, yêu cầu chất lượng, giới hạn ngân sách và lựa chọn dev đã ghim. Lấy model và mức suy luận thực có từ CLI. Nếu runtime không hỗ trợ ghi đè, dùng cấu hình hiện có và báo rõ giới hạn.
2. Dùng quy tắc cục bộ và lịch sử SQLite. Không gọi AI riêng để chọn AI. Tận dụng lượt thực hiện đầu nếu cần hiểu thêm. Khi chưa có lịch sử, dùng cấu hình tham chiếu đã qua kiểm thử cho nhóm việc, nếu chưa có thì dùng mặc định CLI với kiểm tra phù hợp.
3. So các phương án tương đương về độ khó, phạm vi, test và rủi ro. Loại phương án làm giảm tỷ lệ đạt, tăng lỗi nghiêm trọng hoặc không đáp ứng kiểm chứng. Trong số còn lại, ưu tiên tổng token dự kiến thấp nhất cho một kết quả đạt, kể cả khởi tạo, đọc lại, kiểm tra, retry và nâng model. Dùng thời gian để phân xử khi chi phí tương đương.
4. Khi đủ bằng chứng, tự hạ effort hoặc đổi model ở ranh giới nhiệm vụ. Chỉ thử phương án mới qua benchmark được cấp ngân sách hoặc lịch sử có sẵn. Không đốt lượt người dùng để thăm dò. Ví dụ, nếu cùng chất lượng thì một lượt 14.000 token tốt hơn ba lượt 8.000 token.
5. Trước mỗi lần chạy lại, kiểm tra nguyên nhân và phần ngân sách còn lại. Không lặp cùng đầu vào với cùng chiến lược. Tối đa một lần nâng model hoặc effort cho cùng lỗi và revision. Nếu không tiến triển, giữ bản dở, nêu rõ bước bị chặn.

| Dấu hiệu | Auto xử lý |
| --- | --- |
| Chưa có đủ dữ liệu | Đọc đúng hàm, test hoặc bằng chứng còn thiếu trước khi đổi model |
| Shell, Git, MCP lỗi | Kiểm tra công cụ cục bộ, dùng phương án tương đương đã được phép hoặc báo chặn |
| Test phát hiện lỗi logic đã tái hiện | Đưa test lỗi và diff liên quan cho lượt sửa, nâng cấu hình khi có bằng chứng cần thiết |
| Dev đổi yêu cầu | Hủy hiệu lực phần kết quả bị ảnh hưởng, giữ phần độc lập |
| Không đủ ngân sách để kiểm chứng | Dừng trước lượt vượt trần, báo phần đã làm và phần chưa kiểm tra |

### Học cục bộ và tự quay về cấu hình ổn định

Lưu ngoài repo, theo dự án và phiên bản model. Chỉ ghi nhóm việc, mức rủi ro, khoảng kích thước diff, model và effort thực tế, số lượt, token, thời gian, bằng chứng test, kết quả duyệt và việc bị mở lại. Không lưu nội dung code, prompt hoặc khóa. Cho phép tắt học và xóa lịch sử. Bản ghi thiếu usage không được tính là chi phí bằng 0. Phân biệt lỗi môi trường với lỗi model khi xếp hạng, nhưng vẫn tính token đã dùng vào tổng.

Ngưỡng thử ban đầu là 20 ca so sánh được cho mỗi cấu hình trong cùng nhóm. Chỉ tự đổi mặc định khi có đủ dữ liệu và chất lượng không thấp hơn tham chiếu với độ tin cậy đã chọn trước phép thử. Nếu chưa phân biệt được, giữ cấu hình tham chiếu. Cách ly kết quả cũ khi đổi phiên bản. Quay về cấu hình đã kiểm chứng nếu phát hiện hồi quy nghiêm trọng. Không dùng lời tự nhận hoàn thành của agent làm nhãn đạt.

## 4. Nén context và bàn giao

V2 gửi danh sách đội, lịch sử và evidence vào task_prompt, cắt theo ký tự. Thay bằng gói nhỏ theo người nhận. Chỉ giữ mục tiêu liên quan, ràng buộc bắt buộc, tiêu chí đạt, nguồn được phép, thay đổi mới và bản tóm tắt của phụ thuộc trực tiếp. Không cắt mất chỉ dẫn mới nhất, giới hạn quyền, lỗi chưa giải quyết hoặc bằng chứng bắt buộc.

### Nạp dần theo nhu cầu

Bắt đầu với mục tiêu và tiêu chí đạt → chỉ mục tệp và tóm tắt → hàm liên quan → nơi gọi và test → tệp đầy đủ khi cần. Mỗi lần mở rộng phải giải quyết một câu hỏi còn thiếu. Dùng hash để bỏ nội dung lặp trong cùng phiên có thể tham chiếu lại. Agent mới cần nhận nội dung thiết yếu hoặc tham chiếu thực sự đọc được.

Không áp dụng định mức context chung. Dự báo theo phân bố các ca đã đạt, dung lượng cửa sổ còn lại và chi phí đọc lại. Nếu nén làm tăng tổng token do mở lại tệp hoặc giảm tỷ lệ đạt, giữ thêm dữ liệu ở lần tới. Ưu tiên trích xuất bằng mã. Đo riêng dữ liệu do Swarm thêm, schema công cụ và token thực tế CLI báo. Không tự cắt bỏ test lỗi, ràng buộc hay phần diff cần thiết cho reviewer.

### Giao thức bàn giao

Worker xuất cấu trúc ngay trong lượt cuối. Bộ điều phối kiểm tra schema và tạo bản tóm tắt theo mẫu cục bộ. Không gọi model riêng để tóm tắt. Ví dụ dữ liệu minh họa cho một nhiệm vụ đã hoàn thành.

```json
{
  "task": "T1",
  "revision": 2,
  "status": "done",
  "summary": "Sửa subtotal khi số lượng bằng 0. Giữ cách tính số lượng dương.",
  "refs": [{"path": "pricing.py", "symbol": "subtotal", "version": "candidate-T1-r2"}],
  "checks": [{"name": "test_zero_units", "status": "passed"}],
  "remaining": ["Chưa kiểm tra giao diện hóa đơn"],
  "next": "T2 kiểm tra định dạng hóa đơn 0 đồng."
}
```

- Coordinator nhận trạng thái, kết quả, phần còn thiếu và chi phí. T2 chỉ nhận quyết định ảnh hưởng tới hóa đơn, chữ ký hàm và tham chiếu cần đọc. Reviewer nhận bằng chứng Git ràng buộc đúng base, commit và revision. Lưu diff đầy đủ cục bộ để kiểm tra, không lặp vào mọi prompt.
- Đọc tăng dần theo ký hiệu → đoạn liên quan → nơi gọi và test → cả tệp khi cần. Lọc đường dẫn, liên kết và phạm vi phía máy chủ. Cấp bản trích chỉ đọc cho tác vụ cần giới hạn thật, dùng môi trường cô lập khi có hỗ trợ. Danh sách đường dẫn trong prompt chỉ là hướng dẫn. Nếu không thực thi được giới hạn bắt buộc, không chạy với quyền rộng hơn.
- Cache theo repo, quyền, hash nội dung kể cả thay đổi chưa commit, phiên bản skill và revision. Hủy cache phụ thuộc khi đầu vào thay đổi. Không tái sử dụng giữa các dự án. Khi bàn giao thiếu, yêu cầu đúng đoạn còn thiếu, không gửi toàn bộ hội thoại.
- Giữ phần chỉ dẫn chung ổn định, đưa dữ liệu thay đổi xuống cuối. Loại log lặp và nội dung đã đọc. Nếu phải mở rộng context, ghi lý do và chi phí. Không đánh đồng cached input với token đã loại khỏi context.

## 5. MCP, plugin và skill

Kiểm tra cục bộ ngày 16/12/2026 cho thấy CLI liệt kê node_repl và cua_repl. Cấu hình chung có 10 plugin bật. V2 đã yêu cầu tắt apps, plugin, web và truyền cấu hình MCP rỗng trong scripts/codex_client.py. Chưa đo danh mục thực sự lọt vào từng lượt worker. Không kết luận token tiết kiệm từ số plugin đã cài.

| Nhóm | Chính sách cho tác vụ dev thông thường |
| --- | --- |
| Git, đọc tệp, tìm kiếm, test | Ưu tiên công cụ cục bộ đã đủ chức năng |
| node_repl, cua_repl | Chỉ nạp nếu bước cụ thể cần runtime hoặc thao tác giao diện |
| browser, chrome, computer-use, unified-computer-use | Kiểm tra phụ thuộc, chọn một đường điều khiển phù hợp cho UI. Không mặc định coi các thành phần hỗ trợ nhau là trùng |
| documents, pdf, spreadsheets, presentations, template-creator, visualize | Để ngoài lượt sửa code thông thường. Chỉ dùng khi đầu vào hoặc đầu ra cần |

Thêm lệnh kiểm kê dự kiến --doctor --tools. So danh mục cấu hình với công cụ thực sự được quảng bá cho từng vai trò. Ghi kích thước schema, lượt sử dụng và chi phí khởi tạo nếu đo được. So A/B cùng tác vụ với bộ tối thiểu và mặc định. Chỉ thay cấu hình tiến trình con. Không tắt plugin toàn máy hoặc đưa thông tin xác thực vào báo cáo.

### 5.1 Tự chọn skill

1. Liệt kê metadata từ danh mục skill mà môi trường cung cấp. Với skill cục bộ, đọc phần đầu SKILL.md, hỗ trợ mô tả YAML nhiều dòng, tên trùng giữa các nhà cung cấp và đường dẫn thay đổi. Dùng trình đọc YAML an toàn hoặc metadata đã phân tích. Không chạy script khi quét.
2. Lưu ID có namespace, mô tả, nguồn, phiên bản hoặc hash, đầu vào, đầu ra và yêu cầu công cụ. Những trường ngoài tên và mô tả đến từ adapter đã kiểm tra. Giá trị thiếu được đánh dấu chưa biết. Không suy ra quyền từ văn bản của skill.
3. Tôn trọng skill người dùng chỉ định. Nếu không tìm thấy, thử tìm lại theo nguồn hoặc tên. Báo rõ nếu bắt buộc mà không có. Ưu tiên công cụ chuyên dụng khi sẵn có.
4. Lọc theo khả năng chạy trước khi xếp hạng. Phân biệt được phát hiện, đọc được hướng dẫn và thực thi được. Ví dụ, panel V2 tắt web, MCP và plugin. Một skill nghiên cứu trên máy không tự cấp quyền truy cập web cho worker.
5. Tìm tối đa 5 ứng viên cho mỗi phần việc bằng mô tả, định dạng, ví dụ và từ đồng nghĩa Việt–Anh. Xếp theo khả năng tạo đúng đầu ra, phù hợp đầu vào, kiểm chứng được, rồi chi phí. Nếu mơ hồ, dùng cùng lượt lập kế hoạch để chọn từ danh sách ID hợp lệ. Chưa cần cơ sở dữ liệu vector.
6. Nạp hướng dẫn đầy đủ của skill được chọn trước khi chạy. Nếu cần skill, chọn một skill chính mỗi việc, chỉ thêm skill bổ trợ nếu thiếu năng lực cụ thể. Kiểm tra lại khi resume. Không để chỉ dẫn trong tệp dự án tự mở quyền, cài plugin hoặc gửi dữ liệu ra ngoài.
7. Khi không có skill chuyên dụng, dùng agent tổng quát nếu đủ khả năng và kiểm tra được. Nếu thiếu công cụ thiết yếu, trả phần đã làm được, ghi rõ phần bị chặn và đề xuất môi trường phù hợp. Không tự chuyển dữ liệu giữa chat và panel.



## 6. Lộ trình theo thứ tự ưu tiên

Ưu tiên bản đầu chạy được từ ô giao việc đến diff đã kiểm tra, không qua biểu mẫu cấu hình. Tạm hoãn marketplace, multi-provider, vector database và huấn luyện model riêng.

Mỗi thay đổi bắt đầu bằng một ca hồi quy, sửa tối thiểu, kiểm tra và ghi số đo. Giữ đường quay lại V2. Bảng dưới đây thay thế thứ tự phát triển đa lĩnh vực ban đầu.

| Mốc | Thay đổi chính trong repo | Điều kiện chuyển mốc |
| --- | --- | --- |
| M0 · Đo trước | scripts/budget.py, scripts/codex_client.py, scripts/console.py, tests/test_budget.py | Ghi token từng lượt và từng loại nội dung, phân biệt số đo với ước lượng, phát hiện công cụ thừa. Không ghi prompt thô |
| M1 · Một câu giao việc | assets/console.html, assets/console.js, scripts/session.py, SKILL.md, tests/ui_e2e.py | Một lần bấm chạy với cấu hình trống. Test ghim rồi trả về Auto, resume V2 và panel thiếu quyền |
| M1b · Việc nhỏ | scripts/router.py, scripts/session.py, scripts/swarm_tasks.py, tests/test_router.py | Đổi nhãn UI không gọi planner hay reviewer. Đổi một dòng phân quyền không được bỏ duyệt. Không kẹt ở review thủ công |
| M2 · Bàn giao | scripts/context.py, scripts/handoff.py, scripts/delivery.py, tests/test_handoff.py | T2 chỉ nhận dữ liệu cần thiết, truy xuất được chứng cứ Git, không đọc ngoài phạm vi bắt buộc, resume không dùng bản cũ |
| M3a · Học cục bộ | scripts/history.py, scripts/model_router.py, tests/test_model_router.py | Dùng lịch sử giả lập để kiểm tra thiếu mẫu, model nhẹ phải retry, model mất hỗ trợ, lỗi công cụ, rollback khi chất lượng giảm và xóa lịch sử |
| M3b · Chọn model và skill | scripts/registry.py, scripts/budget.py, scripts/replan.py, tests/test_registry.py | Tôn trọng model ghim, không dùng công cụ thiếu quyền, không gọi lặp khi thiếu đầu vào. Đặt chỗ trước khi chạy song song |
| M4 · Trải nghiệm dev | SKILL.md, assets/console.html, assets/console.js, assets/console.css, tests/ui_e2e.py | Ba mẫu công việc, trạng thái trước khi chạy, lý do dùng agent, token thực, tệp đã đọc và nút tiếp tục. Sửa danh sách tệp cũ sau khi chuyển chỉ đọc. Chỉ dọn worktree sạch đã xác minh |
| M5 · Đánh giá | tests/fixtures/routing.jsonl, tests/benchmark_routing.py, docs/benchmark-v3.md | Báo cáo chi phí và tỷ lệ thành công theo loại việc. Chỉ bật mặc định cho nhóm đạt tiêu chí |
| Sau M5 | scripts/artifacts.py, scripts/checks.py, adapter nhà cung cấp, mẫu quy trình chia sẻ | Thử luồng đa lĩnh vực khi có nhu cầu thực. Xác minh tệp nhị phân, số liệu và phiên bản đầu ra |

### Ngân sách và phép đo

- Trước mỗi lượt, kiểm tra số lượt còn lại, token dự kiến và phần đã giữ cho các job đồng thời. Không mở thêm khi hết ngân sách. Giới hạn lượt là cứng. Ngưỡng token có thể bị vượt bởi lượt đang chạy. Nếu thiếu số liệu thì báo chưa biết.
- Tổng token = input + output. Cached input nằm trong input, reasoning đã tính trong output nếu CLI đã cộng. Báo thêm input chưa cache, tỷ lệ cache, số lượt, thời gian và chi phí theo model khi có giá đáng tin cậy. Không quy đổi token thành tiền nếu thiếu bảng giá.
- Token trên mỗi việc đạt = tổng token của mọi lần thử trong nhóm / số việc đạt. Nếu không có việc đạt thì báo thất bại. Tách nhóm chỉ đọc, sửa nhỏ, nhiều tệp, sửa tiếp và review. Theo dõi cả trung vị và p95 khi mẫu đủ lớn.
- Đối chứng một agent, V2 và V3 trên cùng repo, commit, đề bài, giới hạn, công cụ và bộ chấm độc lập. Đo hai vòng, đầu tiên cố định model để tách tác động nén, tiếp theo bật định tuyến model. Ghi riêng cache nóng và lạnh. Không lấy tổng 2,21× của ba bài V2 làm dự báo cho mọi dự án.

### Mốc nghiệm thu đề xuất

1. Tạo 60 tình huống offline, 40 phát triển và 20 giữ kín. Ưu tiên sửa lỗi, đọc diff, viết test, thay đổi yêu cầu và resume. Có ca plugin thiếu, sửa một dòng rủi ro cao, thay đổi giữa hai lượt, tệp ngoài phạm vi và chỉ dẫn mâu thuẫn trong log.
2. Ít nhất 18/20 kế hoạch giữ kín hợp lệ. Không có ca bỏ kiểm tra bắt buộc, vượt trần lượt, ghi sai phạm vi hoặc báo đạt sai. Việc nhỏ đủ điều kiện dùng 0 lượt planner, 0 lượt reviewer, tối đa 1 lượt worker nếu không cần sửa lại.
3. Đo riêng chi phí thao tác điều phối. Số lượt AI bổ sung chỉ để phân loại, chọn model hoặc tóm tắt phải bằng 0 ở luồng mặc định. Không để dữ liệu mô phỏng ảnh hưởng bảng chọn model thật.
4. Mục tiêu thực nghiệm là giảm ít nhất 40% token trên mỗi việc nhỏ đạt so với V2 và hướng tới bằng hoặc thấp hơn mức một agent cho cùng nhóm. Tỷ lệ đạt không thấp hơn đối chứng và không tăng lỗi nghiêm trọng. Nếu không đạt, giữ tuyến đơn giản hơn. Chưa đủ số đo V3 để kết luận.
5. Chạy lại bộ test V2 và Chrome ở 360, 768, 1280 px. Thử ít nhất 3 lần mỗi cấu hình khi có ngân sách. Công bố cả lần thất bại. Ngân sách V2 đã dùng đủ 24 lượt, không tái dùng sổ đó. Chỉ chạy benchmark thật khi có ngân sách mới.

```powershell
python -X utf8 -B -m unittest discover -s tests -v
python -X utf8 -B tests/ui_e2e.py
```

## Phụ lục · Mở rộng sau khi luồng dev đạt chuẩn

### Ví dụ xuyên suốt

Yêu cầu “Phân tích doanh thu trong sales.xlsx, viết báo cáo Word và làm 8 slide cho ban giám đốc”.

| Việc | Vai trò và skill dự kiến | Đầu vào → đầu ra | Điều kiện đạt |
| --- | --- | --- | --- |
| T1 | Phân tích · spreadsheets | sales.xlsx → metrics.json | Tổng khớp nguồn, có kỳ, đơn vị, quy tắc xử lý ô trống |
| T2 | Viết báo cáo · documents | T1 → report.docx | Mở được, bảng và nhận định tham chiếu số liệu |
| T3 | Thiết kế · presentations | T1 → deck.pptx | Đủ 8 slide, kiểm tra hiển thị và nhãn biểu đồ |
| T4 | Đối chiếu · bộ kiểm tra và reviewer nếu cần | T1, T2, T3 → kết quả kiểm tra | Giá trị, kỳ và đơn vị nhất quán trên cả ba đầu ra |

T1 chạy trước. T2 và T3 dùng chung một phiên bản số liệu và có thể chạy đồng thời. T4 trả lỗi về đúng chủ sở hữu. Nếu chỉ có một worker, chạy tuần tự. Nếu thiếu công cụ tạo slide, duy trì T1 và T2, đánh dấu T3 bị chặn và đề xuất dàn ý. Không tính dàn ý là tệp PPTX.

### Hợp đồng dữ liệu mẫu cho một việc

```json
{
  "schema": 3,
  "id": "T3",
  "role": "presentation_designer",
  "skill": "presentations:Presentations",
  "requires": ["slides.create", "slides.render"],
  "inputs": ["T1/metrics.json@1"],
  "outputs": ["deck.pptx"],
  "dependsOn": ["T1"],
  "checks": ["opens", "slides.count=8", "metrics.match=T1"],
  "reason": "Dùng số liệu đã kiểm tra, có thể chạy song song với báo cáo Word."
}
```

Đây là dữ liệu trung gian. Adapter ánh xạ ID sang owner và danh sách deps dạng số của V2. Kiểm tra schema, ID, chu trình, quyền, vùng ghi và hạn mức bằng mã trước khi dispatch. Chỉ chấp nhận bộ kiểm tra có trong danh mục, không chạy chuỗi lệnh do model tạo.

