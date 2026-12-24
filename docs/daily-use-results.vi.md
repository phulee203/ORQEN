# Kết quả dùng thử hằng ngày

So sánh Stable `68f0a09` với candidate `c627496`, cùng `gpt-6.1-sol / low`. Candidate đạt **306/306 test**, không lỗi hoặc bỏ qua test. UI đã qua kiểm thử Chrome/Playwright, EN/VI và responsive bằng dữ liệu giả lập.

Đã chạy đúng **6 phiên**, một lượt mỗi phiên; không thêm phiên, subagent hay retry được host thông báo. Tất cả dưới ngưỡng tham khảo 10.000 token mới cộng output và qua chấm độc lập, giữ nguyên file được bảo vệ. Retry nội bộ provider không hoàn toàn quan sát được.

| Bài | Stable cũ | Candidate mới | Giảm token mới + output |
|---|---:|---:|---:|
| Python LRU | 3.212 | 3.680 | **-14,57%** — tăng token |
| Sửa README chính xác | 5.387 | 3.399 | 36,90% |
| JavaScript, giữ giá trị falsy | 5.368 | 3.450 | 35,73% |
| Tổng | **13.967** | **10.529** | **24,62%** |

Các phiên mới dùng lệnh verify được hướng dẫn sẵn, không dò help hoặc mã CLI. Tuy nhiên LRU tăng token, tổng thời gian cũng tăng nhẹ: 55,774 → 57,580 giây. Ba bài nhỏ, mỗi bài một cặp, chưa chứng minh tiết kiệm chung hoặc đạt mục tiêu 25–30% trên dự án thực tế.

Tổng token mới cộng output của sáu phiên là **24.496**. Cache cũ/mới là 141.040 / 125.737, báo riêng; không coi cache miễn phí hoặc quy đổi ra tiền khi chưa có giá xác minh.

Chi phí điều phối phải tính riêng và chỉ tính host task một lần. Snapshot ngay trước/sau chạy model là 499.369 → 501.734, chênh **2.365 token**, chỉ là khoảng chạy benchmark. Toàn host task, gồm cả chuẩn bị và phát triển trước đó, đã hơn **503 nghìn token** và chưa chốt. Không cộng ba báo cáo con vì chúng trỏ cùng task; không lấy 2.365 làm toàn bộ chi phí hoặc kết luận tiết kiệm đầu cuối.

Các phiên kế thừa quyền full-access đã được cho phép trên host; không chứng minh sandbox Windows hoạt động. Không thay đổi bảo mật hệ thống. Tự kích hoạt trên mọi máy vẫn cần kiểm chứng. Candidate được cập nhật Stable sau kiểm thử, có rollback; giữ nhãn beta.

Để bạn bè dùng thử, làm theo [hướng dẫn](try-with-a-friend.vi.md), dùng dự án thử và yêu cầu có test rõ ràng. Nếu skill không được chọn, thêm `$orqen`. Xem [báo cáo đầy đủ](daily-use-results.md) để biết phạm vi.
