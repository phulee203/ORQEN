# Dùng thử ORQEN

Checkpoint mới đạt 306 test và sáu phiên so sánh trên ba bài nhỏ. Cả sáu sửa đúng nhưng token khác nhau theo bài; chưa cam kết tiết kiệm chung. Xem [kết quả và giới hạn](daily-use-results.vi.md).

Làm theo phần cài Windows trong README.vi.md, mở chat Codex mới trong một dự án thử rồi yêu cầu sửa một bug nhỏ có test rõ ràng. Nếu skill chưa được chọn, thêm $orqen vào đầu yêu cầu. Dùng model và effort cố định trong suốt bài thử.

Sau khi hoàn thành, từ thư mục source chạy lệnh sau với UUID trong liên kết chat.

```powershell
.\ORQEN.cmd cost --thread THREAD_UUID --budget 20000
```

Ngưỡng 20.000 là mức tham khảo do nhóm phát triển chọn, không phải hạn mức của tài khoản. Kết quả là số liệu toàn phiên, không phải hóa đơn. Nếu không tìm thấy log hoặc usage thiếu thì giữ kết quả chưa xác định. Không cần gửi log thô, prompt hoặc mã riêng tư cho người giới thiệu.

Phản hồi ngắn gồm cài được hay không, skill có được đọc không, bug sửa đúng không, test nào đã chạy, số token mới cộng output nếu có, và bước nào cần can thiệp. Một bài thử riêng lẻ chưa chứng minh tiết kiệm token. UI và CLI sandbox Windows còn có giới hạn môi trường ghi trong README. Chỉ dùng dự án thử hoặc bản sao khi làm quen.
