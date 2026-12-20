'use strict';
const targets = [...document.querySelectorAll('[data-i18n]')];
const english = Object.fromEntries(targets.map(node => [node.dataset.i18n,
  [...node.childNodes].map(child => child.nodeName === 'BR' ? '\n' : child.textContent).join('').trim()
]));
const vietnamese = {
skip:'Đến nội dung chính',edition:'BẢN THỬ RIÊNG / V5',for:'DÀNH CHO DEV LÀM VIỆC VỚI CODEX',
headline:'Giao việc rõ ràng.\nGiữ lại bằng chứng.',
lead:'Context mã nguồn phù hợp. Kiểm tra có thể lặp lại. Công việc diễn ra ngay trong cuộc trò chuyện Codex.',
try:'Thử demo tại máy ↗',explore:'Xem quy trình ↓',requirements:'Bản thử Windows · Python 3.9+ · Codex CLI đã đăng nhập',
sample:'VÍ DỤ / LÀM TRÒN HÓA ĐƠN',request:'“Sửa lỗi làm tròn và chạy các test hồi quy.”',
scope:'Xác định phạm vi',reproduce:'Tái hiện lỗi',check:'Kiểm tra thay đổi',
sampleNote:'Minh họa từ demo đi kèm. Đây không phải một lượt agent trực tiếp hay benchmark tiết kiệm token.',
principle1:'CHẠY TẠI MÁY CỦA BẠN',principle2:'VIỆC NHỎ ĐƯỢC XỬ LÝ GỌN',principle3:'KẾT QUẢ KÈM KIỂM TRA',
workflowLabel:'QUY TRÌNH',workflowTitle:'Giảm thao tác quản lý.\nDễ kiểm tra kết quả.',
step1:'Mô tả công việc',step1Body:'Cài một lần, mở chat Codex mới và yêu cầu sửa lỗi. Thay đổi nhỏ, rõ ràng được thực hiện trực tiếp.',
step2:'Lấy đúng phần mã liên quan',step2Body:'Gom các hàm liên quan, trạng thái Git và vị trí gọi hàm Python trong giới hạn. Mở rộng phạm vi khi bằng chứng còn thiếu.',
step3:'Kiểm tra phần đã đổi',step3Body:'Chạy lệnh kiểm tra đã lưu cho dự án. Giữ trạng thái thoát, thời gian và kết quả ngắn trong cuộc trò chuyện.',
setupLabel:'BẮT ĐẦU TẠI MÁY',setupTitle:'Cài đặt một lần.\nGiữ quy trình quen thuộc.',
setupBody:'Từ thư mục đã giải nén, chạy các lệnh sau trong PowerShell. Bộ cài thêm hướng dẫn toàn cục có đánh dấu và giữ bản V4 đã chuyển đi để khôi phục.',
copy:'Sao chép lệnh',setupNote:'Dùng --skill-only nếu không muốn tự kích hoạt toàn cục. Cần Node để trích xuất hàm JS/TS. Có thể cập nhật và gỡ qua cùng CLI.',
demoTitle:'Chạy demo làm tròn đi kèm',demoBody:'Sao chép examples/invoice-rounding vào thư mục thử. Chạy test, yêu cầu Codex sửa lỗi theo mô tả rồi chạy lại cùng bộ test. Bản mẫu ban đầu cố ý có một test thất bại.',
statusLabel:'TRẠNG THÁI BẢN THỬ',statusTitle:'Phần đã có.\nPhần còn cần kiểm chứng.',
available:'Có thể thử',ready1:'Cài tại máy, chuyển bản cũ và khôi phục',ready2:'Context phù hợp, cache tại máy và lệnh kiểm tra dự án',ready3:'Dashboard tùy chọn và tổng hợp usage đã ghi nhận',
pending:'Đang kiểm chứng',pending1:'Runtime sandbox Windows với quyền tiêu chuẩn',pending2:'Tiết kiệm token thực tế và tự kích hoạt trên máy khác',pending3:'Tên thương mại, giấy phép và giá bán',
dataNote:'Các lệnh cục bộ không kết nối tới dịch vụ cloud ORQEN. Codex vẫn theo cấu hình nhà cung cấp hiện tại. Cache mã nguồn nằm tại máy và có thể xóa.',
footer:'Tên nội bộ. Bản phát triển dùng thử riêng. Chưa mở bán hay công bố mức tiết kiệm đã đo.',
guide:'Đọc hướng dẫn cài đặt ↗',testReference:'3 test · bản sửa mẫu đã đạt'
};
english.testReference = '3 tests · reference fix passed';
let language = 'en';
let copyState = null;
function render() {
  const messages = language === 'vi' ? vietnamese : english;
  for (const node of targets) {
    const value = messages[node.dataset.i18n];
    if (value === undefined) throw new Error('Missing translation: ' + node.dataset.i18n);
    const lines = value.split('\n');
    node.replaceChildren(...lines.flatMap((line, i) => i ? [document.createElement('br'), document.createTextNode(line)] : [document.createTextNode(line)]));
  }
  document.documentElement.lang = language;
  document.querySelector("footer>a:last-child").setAttribute("href", language === "vi" ? "../README.vi.md" : "../README.md");
  document.title = language === 'vi' ? 'ORQEN — Bản thử riêng' : 'ORQEN — Private preview';
  const button = document.querySelector('#language');
  button.textContent = language === 'vi' ? 'EN' : 'VI';
  button.setAttribute('aria-label', language === 'vi' ? 'Chuyển sang tiếng Anh' : 'Switch to Vietnamese');
  const status = document.querySelector('#copy-status');
  status.textContent = copyState === null ? '' : copyState
    ? (language === 'vi' ? 'Đã sao chép lệnh.' : 'Commands copied.')
    : (language === 'vi' ? 'Hãy chọn và sao chép lệnh trong khung trên.' : 'Select and copy the commands above.');
}
document.querySelector('#language').addEventListener('click', () => {
  language = language === 'en' ? 'vi' : 'en';
  render();
});
document.querySelector('#copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(document.querySelector('#commands').textContent);
    copyState = true;
  } catch {
    copyState = false;
  }
  render();
});
render();
