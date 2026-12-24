# Dùng thử ORQEN

## Kiểm tra máy Windows khác

Sau khi cài source theo README.vi.md và mở PowerShell tại thư mục ORQEN, tạo một thư mục dự án thử rồi chạy:

```powershell
New-Item -ItemType Directory -Force "$env:TEMP/orqen-friend-project" | Out-Null
.\ORQEN.cmd machine-check --workspace "$env:TEMP/orqen-friend-project" --out ../orqen-friend-machine.json
```

Lệnh này không gọi model. File kết quả chỉ có trạng thái và phiên bản runtime, không có prompt thô, auth hay đường dẫn hướng dẫn. Nếu sandbox lỗi, gửi file đó; không cần tắt sandbox hoặc cấp full-access. Để xác minh hành vi, mở chat Codex mới trong dự án thử, giao một bug nhỏ có test mà không gõ `$orqen`, ghi nhận skill có được đọc và test có đạt không. Bước chat này tiêu thụ quota của tài khoản đang dùng và chỉ chạy khi người thử đồng ý. Nếu không tự chọn skill, thử lại với `$orqen` như một bước riêng và báo rõ.

Checkpoint mới đạt 306 test và sáu phiên so sánh trên ba bài nhỏ. Cả sáu sửa đúng nhưng token khác nhau theo bài; chưa cam kết tiết kiệm chung. Xem [kết quả và giới hạn](daily-use-results.vi.md).

Làm theo phần cài Windows trong README.vi.md, mở chat Codex mới trong một dự án thử rồi yêu cầu sửa một bug nhỏ có test rõ ràng. Nếu skill chưa được chọn, thêm $orqen vào đầu yêu cầu. Dùng model và effort cố định trong suốt bài thử.

Sau khi hoàn thành, từ thư mục source chạy lệnh sau với UUID trong liên kết chat.

```powershell
.\ORQEN.cmd cost --thread THREAD_UUID --budget 20000
```

Ngưỡng 20.000 là mức tham khảo do nhóm phát triển chọn, không phải hạn mức của tài khoản. Kết quả là số liệu toàn phiên, không phải hóa đơn. Nếu không tìm thấy log hoặc usage thiếu thì giữ kết quả chưa xác định. Không cần gửi log thô, prompt hoặc mã riêng tư cho người giới thiệu.

Phản hồi ngắn gồm cài được hay không, skill có được đọc không, bug sửa đúng không, test nào đã chạy, số token mới cộng output nếu có, và bước nào cần can thiệp. Một bài thử riêng lẻ chưa chứng minh tiết kiệm token. UI và CLI sandbox Windows còn có giới hạn môi trường ghi trong README. Chỉ dùng dự án thử hoặc bản sao khi làm quen.
