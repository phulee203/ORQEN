# Swarm Anything V3 · Kế hoạch giảm chi phí mỗi việc đạt

Ưu tiên thực hiện theo thứ tự dưới đây. Dev vẫn chỉ nhập mục tiêu. Không yêu cầu người dùng chọn cấp review hay số agent.

Bốn bài gần nhất dùng gpt-6.1-sol low. Các lượt hoàn tất giảm 9,06% tổng token. Tính cả hai lượt bị chặn, V2 dùng 496.495 token và V3 dùng 453.963 token, giảm 8,57%. Bài viết test đã được kiểm tra lại riêng. Giữ nguyên dữ liệu gốc. Mục tiêu là giảm ít nhất 25%, hướng tới 30%, tính cả thử lại.

## 1. Sửa phép đo trước khi dùng quota

- [ ] Trong tests/benchmark_expanded.py, chuyển bộ chấm sang tệp Python chạy được độc lập. Bỏ phụ thuộc vào biến cục bộ của hàm gọi. Ghi đúng tên bài, commit nền từng repo và phiên bản bộ chấm vào manifest.
- [ ] Mỗi bản hàm đúng hoặc cố tình sai chạy trong tiến trình Python -B mới. Yêu cầu test chạy được với hàm đúng và bắt được cả ba lỗi bằng assertion. Lỗi import, cú pháp bộ chấm, timeout và không tìm thấy test phải báo riêng. Kiểm tra tệp nguồn bất biến bằng byte từ Git.
- [ ] Kiểm tra bộ chấm bằng lời giải đúng, test luôn xanh, test luôn đỏ và test bỏ sót một lỗi. Chấm lại hai commit đã lưu trong bench-single-tests-final. Cả hai phải qua, mẫu kém phải bị loại. Không gọi model.
- [ ] Trong tests/benchmark_v3_live.py, kiểm tra token từng lượt, ghi cả lượt ngắt, giữ mã lỗi và chặn kết luận khi thiếu usage. Chạy thử resume và tình huống hết quota.

## 2. Bỏ lượt lập kế hoạch dư

- [ ] Trong scripts/auto_planner.py và router.py, xác định đầu ra cần sửa, tệp tham chiếu, tệp cấm sửa và chỉ dẫn báo cáo trước khi đếm mục tiêu. Một đầu ra rõ ràng dùng một worker. Giữ nguyên toàn bộ yêu cầu, ràng buộc và quyền ghi.
- [ ] Thử các đề Việt và Anh tương đương. Viết test_slug.py, giữ nguyên slug.py và báo kết quả phải dùng 0 lượt plan. Hai đầu ra độc lập vẫn có thể song song. Hai bước phụ thuộc phải giữ thứ tự. Tôn trọng yêu cầu chia việc rõ ràng của người dùng.
- [ ] Đo riêng số lượt plan và token worker. Lượt plan cũ tốn 34.666 token. Loại được lượt này vẫn chưa đủ để đạt mục tiêu tổng.

## 3. Chọn mức kiểm tra theo bằng chứng

- [ ] Trong scripts/acceptance.py, delivery.py và session.py, liên kết tiêu chí với kết quả kiểm tra trên đúng commit. L0 chỉ tự duyệt sửa văn bản có diff khớp hoàn toàn. L1 dùng kiểm tra độc lập có sẵn, đáng tin cậy và bao phủ từng tiêu chí. L2 giữ reviewer AI khi thiếu bằng chứng, thay đổi rủi ro hoặc người dùng yêu cầu.
- [ ] Không dùng bộ chấm ẩn để quyết định review. Test do worker vừa viết không thể là bằng chứng duy nhất. Kiểm tra thất bại phải yêu cầu sửa. Khi không đủ lượt duyệt, giữ trạng thái chờ. Vô hiệu hóa bằng chứng khi commit hoặc yêu cầu đổi.
- [ ] Chạy mô phỏng trước khi bật tự duyệt. Thử thiếu một yêu cầu, test cũ vẫn xanh, sửa ngoài phạm vi, bằng chứng cũ, lỗi sau tích hợp và thay đổi rủi ro trong một dòng. Không ca nào được báo đạt sai.

## 4. Đo lại và quyết định phát hành

- [ ] Chạy bộ hồi quy Python và giao diện. Thử trước bằng dữ liệu cũ để xác nhận cách cộng chi phí. Hoãn benchmark thật nếu còn lỗi bộ chấm hoặc có ca duyệt sai.
- [ ] Dùng gpt-6.1-sol low với bản swarm-v2 đã kiểm tra hash và V3 trong Swarm-anything. Giữ cùng đề, commit nền, công cụ, giới hạn và timeout. Đảo thứ tự chạy giữa các bài. Đo trước bài viết test, sau đó phân trang, timeout và giỏ hàng. Dùng lại kết quả thử đầu nếu cùng giao thức. Dừng khi hết quota.
- [ ] Chốt trước hai đề mới chưa dùng để chỉnh thuật toán, một đề một tệp và một đề nhiều tệp. Chỉ chạy xác nhận nếu bốn bài đầu đạt. Báo riêng tập cũ và tập mới. Theo dõi tổng input + output, phần cache, lượt plan/work/review, số lần thử lại và thời gian. Không cộng cache hai lần.
- [ ] Chi phí mỗi việc đạt bằng tổng token mọi lượt chia số việc đạt. Mức giảm bằng 1 trừ tỷ lệ chi phí V3/V2. Chỉ phát hành khi bốn bài cũ và kết quả gộp cùng giảm ít nhất 25%, mọi bài đạt kiểm tra độc lập, không bỏ sót yêu cầu, không ghi ngoài phạm vi và đủ số liệu. Nếu chưa đạt, giữ trạng thái thử nghiệm và phân tích nhóm tốn nhất.
- [ ] Trước khi nâng bản cài đặt, đối chiếu junction và hash vì thư mục swarm đã từng chứa V3. Sao lưu bản đang chạy, đồng bộ đúng bản đã đo, kiểm tra khởi động và khôi phục nếu lỗi. Giữ swarm-v2 làm đối chứng.
