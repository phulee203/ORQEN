// Only marked interface labels are localized. Preserve all task and source content.
window.swarmLocale = (() => {
  const messages = {"Thư mục làm việc": "Choose project", "Đang kết nối": "Connecting", "Lịch sử phiên": "Session history", "Lịch sử": "History", "Hướng dẫn": "Help", "Tắt máy chủ cục bộ": "Stop local server", "Phiên mới": "NEW TASK", "Giao việc cho nhóm": "What would you like to build?", "Mục tiêu": "Your task", "Chạy Auto": "Start task", "Ngân sách và model": "Advanced settings", "Tự chia việc": "Create plan manually", "Đề xuất kế hoạch": "Suggest a plan", "Phiên gần đây": "Recent sessions", "Xem tất cả": "View all", "Phân công": "Tasks", "Thêm việc": "Add task", "Trước khi chạy": "Before you start", "Dừng lập kế hoạch": "Stop planning", "Codex đang lập kế hoạch": "Planning your task", "Đóng": "Close", "Khảo sát dự án": "Explore project", "Rà soát mã nguồn": "Review code", "Lập kế hoạch test": "Plan tests", "Đang kết nối với ORQEN…": "Connecting to ORQEN…", "Mô tả việc bạn muốn nhóm thực hiện…": "Describe what you want to accomplish…", "Tạo phiên mới": "New task", "Cho phép sửa tệp": "Allow file edits", "Chỉ đọc": "Read-only", "Hãy bật JavaScript để điều khiển phiên làm việc.": "Enable JavaScript to use the workspace.", "Sửa trong Git cô lập": "Edit in isolated Git worktrees", "Học từ lịch sử cục bộ": "Learn from local history", "Mẫu công việc": "Start with an example", "Tạo app ghi việc": "Build a task app", "Xây dựng ứng dụng quản lý việc cần làm.": "Build an offline task manager.", "Tìm hiểu dự án": "Explore the project", "Khám phá cấu trúc và luồng xử lý chính.": "Understand the structure and main workflows.", "Tìm lỗi và đề xuất cách cải thiện.": "Find issues and suggest improvements.", "Xác định tình huống và kết quả cần kiểm tra.": "Identify missing cases and expected results.", "Codex tự kiểm tra": "Independent review", "Giao cho agent khác duyệt kết quả. Tắt để tự duyệt từng việc.": "Another agent reviews each result. Turn off to review manually.", "Tự sửa một lần": "Repair once", "Nếu kiểm tra yêu cầu sửa, chạy lại việc đó và kiểm tra lại tối đa một vòng mỗi việc.": "Allow one repair and review cycle per task.", "Nhóm chỉ đọc tệp trong dự án.": "Agents can only read project files.", "Tôi chọn ghi trực tiếp": "Use direct edits", "Ghi lần lượt vào dự án. Dừng phiên vẫn giữ các thay đổi. Không có nút hoàn tác.": "Write directly to the project, one task at a time. Stopping keeps changes. Rollback is unavailable.", "Duyệt và chạy": "Approve and run", "Bỏ bản phân công": "Discard plan", "Công việc": "Tasks", "Mọi trạng thái": "All statuses", "Cần xử lý": "Needs attention", "Đang làm": "In progress", "Đang chờ": "Waiting", "Chờ duyệt": "Awaiting review", "Đã xong": "Completed", "Mọi agent": "All agents", "Xem nhóm": "View team", "Nhiệm vụ": "Tasks", "Sơ đồ": "Dependencies", "Nhóm": "Team", "Tệp": "Files", "Nhật ký": "Activity", "Xem kết quả": "View results", "Yêu cầu và phụ thuộc": "Assignment and dependencies", "Toàn bộ nội dung": "Full content", "Trao đổi nhóm": "Team conversation", "Quyết định": "Decisions", "Đến cuối cuộc trao đổi ↓": "Jump to latest ↓", "Gửi": "Send", "Tải báo cáo": "Download report", "Tải bản phát lại": "Download replay", "Codex đọc thư mục để đề xuất kế hoạch. Bạn có thể sửa từng việc trước khi duyệt chạy. Các lượt gọi Codex dùng hạn mức của bạn.": "Codex inspects the project to suggest a plan. Edit tasks before approving. Model calls use your Codex quota.", "Để nhóm tạo ứng dụng trên máy, bật “Cho phép sửa tệp” ở bước duyệt kế hoạch.": "To make code changes, enable file edits before approving the plan.", "Chờ việc khác": "Waiting for dependencies", "Cần sửa": "Changes requested", "Bị chặn": "Blocked", "Đã dừng": "Stopped", "Đang chạy": "Running", "Tạm dừng": "Pause", "Có thể kết thúc": "Ready to finish", "Đã đóng": "Closed", "Đang lập kế hoạch": "Planning", "Đang trả lời": "Replying", "Điều phối": "Coordinator", "Thực hiện": "Worker", "Kiểm tra": "Reviewer", "Giám sát": "Monitor", "Lập kế hoạch": "Plan", "Trả lời": "Reply", "Bắt đầu": "Start", "Giao việc": "Assign", "Kết thúc": "Finish", "Trạng thái": "Status", "Tin nhắn": "Message", "Bàn giao": "Handoff", "Yêu cầu sửa": "Request changes", "Mở lại": "Reopen", "Đã duyệt": "Accepted", "Nhận việc": "Claim task", "Chưa giao": "Unassigned", "Cả nhóm": "Everyone", "Agent phụ trách": "Assigned agent", "Sao chép": "Copy", "Đã sao chép.": "Copied.", "Quay lại": "Back", "Mất kết nối": "Disconnected", "Đã kết nối": "Connected", "Đang gửi…": "Sending…", "Phiên làm việc": "Session", "Số lượt tối đa": "Maximum turns", "Ngưỡng token": "Token limit", "Model theo vai trò": "Models by role", "Mặc định CLI": "CLI default", "Mặc định": "Default", "Mức suy luận": "Reasoning effort", "Lưu ngân sách": "Save settings", "Bản phân công": "Task plan", "Kiểm tra kế hoạch": "Review the plan", "Đề xuất lại": "Regenerate plan", "Đang chuẩn bị…": "Preparing…", "Chưa đặt tên": "Untitled", "Không phụ thuộc": "No dependencies", "Thử lại": "Retry", "Kiểm tra lại": "Check again", "Hỏi thêm": "Ask a follow-up", "Bạn": "You", "Đã xếp hàng": "Queued", "Lý do bị chặn": "Block reason", "Nhận xét": "Feedback", "Sơ đồ phụ thuộc": "Dependency graph", "Thành viên": "Team members", "Agent báo cáo": "Agent report", "Đã tạo": "Created", "Đã sửa": "Modified", "Đã xóa": "Deleted", "Kiểm tra bản ghép": "Verify combined changes", "Cách kiểm tra": "Verification method", "Chạy unittest": "Run unittest", "Xác nhận đã kiểm tra": "Confirm verification", "Áp dụng bản hoàn tác?": "Apply rollback?", "Áp dụng vào dự án?": "Apply to project?", "Xác nhận áp dụng": "Confirm apply", "Toàn bộ bản ghép": "All combined changes", "Tạo bản hoàn tác?": "Create rollback?", "Phạm vi hoàn tác": "Rollback scope", "Tạo bản hoàn tác": "Create rollback", "Đã áp dụng": "Applied", "Bạn đã kiểm tra": "Manually verified", "unittest đã đạt": "Unittest passed", "Chưa kiểm tra": "Not verified", "Bản ghép của phiên": "Combined session changes", "Áp dụng vào dự án": "Apply to project", "Xem thay đổi": "Review changes", "Đang tải thay đổi…": "Loading changes…", "Sao chép thay đổi": "Copy diff", "Tệp của phiên": "Session files", "Mở thư mục": "Open folder", "Không có hoạt động phù hợp.": "No matching activity.", "Mô tả việc bạn muốn nhóm thực hiện và kết quả mong đợi…": "Describe the task and the result you expect…", "Số agent tối đa chạy song song": "Maximum parallel agents", "Cài đặt phiên": "Session settings", "Xem mục tiêu và thư mục": "View goal and project", "Tiến độ hoàn thành": "Completion progress", "Lọc công việc theo trạng thái": "Filter tasks by status", "Lọc công việc theo agent": "Filter tasks by agent", "Danh sách công việc": "Task list", "Thông tin phiên": "Session information", "Nội dung phiên": "Session content", "Lọc trao đổi trong nhiệm vụ": "Filter task conversation", "Trao đổi và kết quả": "Conversation and results", "Tin nhắn cho agent": "Message the agent", "Tìm trong nhật ký": "Search activity", "Tìm trong nhật ký…": "Search activity…", "Hoạt động mới nhất trước": "Newest activity first", "Model và hạn mức từng lượt": "Models and usage per turn", "Đã tắt": "Stopped", "Hủy phiên": "Cancel session", "Tiếp tục": "Resume", "Dừng phiên": "Stop session", "Tạm dừng phiên": "Pause session", "Kết thúc phiên": "Finish session", "Xem kế hoạch": "View plan", "Chấp nhận": "Accept", "Từ chối": "Reject", "Duyệt": "Accept", "Ngắt lượt": "Interrupt turn", "Đổi thư mục": "Change project", "Không có phiên gần đây.": "No recent sessions.", "Lưu": "Save", "Hủy": "Cancel", "Mở": "Open", "Đang tải…": "Loading…", "Quyền sửa tệp": "File editing permission", "Cô lập Git": "Git isolation", "Bạn duyệt kết quả": "Manual review", "Chưa có kết quả cho việc này.": "No result for this task yet.", "Chưa ghi nhận thay đổi nào.": "No changes recorded yet.", "Chưa có thay đổi tệp nào được ghi nhận.": "No file changes recorded.", "Phiên chỉ đọc. Xem báo cáo trong từng nhiệm vụ.": "Read-only session. Open a task to read its report.", "Chưa có trao đổi của nhóm về việc này.": "No team conversation for this task yet.", "Chưa ghi nhận quyết định cho việc này.": "No decisions recorded for this task.", "Chọn một việc để xem lại trao đổi.": "Select a task to read its conversation.", "Chọn một việc để xem trao đổi và gửi chỉ dẫn.": "Select a task to read the conversation and send instructions.", "Chưa có trao đổi. Bạn có thể bổ sung chỉ dẫn trước khi agent bắt đầu.": "No messages yet. Add instructions before the agent starts.", "Agent đang thực hiện yêu cầu. Bạn có thể gửi thêm chỉ dẫn bên dưới.": "The agent is working. Send additional instructions below.", "Các việc bên trái phải hoàn tất trước việc bên phải. Chọn một việc để mở trao đổi.": "Tasks on the left must finish first. Select a task to open its conversation.", "Bật quyền sửa tệp để kiểm tra và áp dụng bản ghép.": "Enable file edits to verify and apply the combined changes.", "Tôi đã tự kiểm tra bản ghép": "I verified these combined changes", "Chạy unittest trên bản ghép": "Run unittest on combined changes", "Chỉ xác nhận nếu bạn đã kiểm tra đúng commit trên và kết quả đạt yêu cầu.": "Confirm only after checking the exact commit above and its results.", "unittest sẽ chạy mã của dự án trên máy này. Chỉ tiếp tục nếu bạn tin cậy mã trong bản ghép.": "Unittest executes project code on this computer. Continue only if you trust it.", "Git sẽ cập nhật nhánh hiện tại đến commit đã kiểm tra. Thao tác sẽ dừng nếu dự án đã thay đổi.": "Git updates the current branch to the verified commit. It stops if the project changed.", "Ngắt tất cả": "Interrupt all", "Chỉ dẫn được chuyển đến lượt đang chạy.": "Instructions are sent to the active turn.", "Chỉ dẫn được lưu cho lượt thực hiện tiếp theo.": "Instructions are saved for the next turn.", "Chờ kiểm tra xong để nhắn cho agent.": "Wait for review to finish before messaging the agent.", "Hỏi đáp ở chế độ chỉ đọc.": "Follow-up questions are read-only.", "Auto mặc định chỉ đọc. Việc phức tạp có thể dùng thêm một lượt Codex để chia việc. Nhập git status để xem nhanh không tốn lượt AI.": "Auto starts read-only. Complex tasks may use a planning turn. Enter git status for a local check without an AI turn.", "Đường dẫn tuyệt đối": "Absolute project path", "Đường dẫn tuyệt đối trên máy này": "Absolute path on this computer", "Chọn thư mục…": "Browse folders…", "Dùng thư mục này": "Use this folder", "Cách làm việc với ORQEN": "Getting started with ORQEN", "1. Chọn dự án và mục tiêu": "1. Choose a project and task", "2. Chia việc và duyệt chạy": "2. Review the plan", "3. Điều phối từng việc": "3. Follow and guide the work", "4. Duyệt và áp dụng": "4. Review and apply changes", "Nhấn đường dẫn trên thanh công cụ để chọn thư mục. Mô tả kết quả bạn cần và cách kiểm tra. Chọn số agent có thể chạy cùng lúc.": "Choose a project using the path in the toolbar. Describe the result you need and how to verify it. Auto can choose the work plan.", "Hãy để Codex đề xuất kế hoạch hoặc tự giao việc. Với việc cần kết quả từ việc khác, mở “Không phụ thuộc” để chọn việc cần xong trước. Nếu bật sửa tệp, giao mỗi tệp cho một agent.": "Let Codex suggest a plan or assign tasks manually. Set dependencies when one task needs another result. Review file permissions before starting.", "Chọn một việc để nhắn thêm chỉ dẫn, ngắt lượt hoặc xem kết quả. Tạm dừng sẽ ngừng giao việc mới. Ngắt tất cả sẽ dừng các lượt hiện tại. Cả hai đều cho phép tiếp tục.": "Open a task to send instructions, interrupt its turn or read its result. Pause stops new assignments. Interrupt all stops active turns. You can resume either way.", "Mở “Xem thay đổi” để đọc từng bản sửa. Khi chạy cô lập, chọn “Xem bản ghép” sau khi duyệt hết, kiểm tra kết quả rồi mới áp dụng. Để hoàn tác, tạo bản đảo và duyệt lại trước khi kết thúc. Phiên đã đóng chỉ dùng để xem lại.": "Open Review changes to inspect the diff. With Git isolation, verify the combined changes before applying them. Create and verify a rollback before finishing if needed. Closed sessions remain available as history.", "Tab Sơ đồ cho biết việc nào phải xong trước. Dùng phím mũi tên trái hoặc phải để chuyển tab, Ctrl + Enter để gửi và Esc để đóng hộp thoại.": "The Dependencies tab shows which tasks must finish first. Use arrow keys to switch tabs, Ctrl + Enter to send and Esc to close dialogs.", "Các lượt lập kế hoạch, thực hiện, hỏi đáp và kiểm tra đều dùng hạn mức Codex. Đóng thẻ trình duyệt không tắt máy chủ. Dùng nút nguồn để tắt.": "Planning, execution, reviews and follow-ups use Codex quota. Closing the browser does not stop the local server. Use the power button to stop it.", "Đang kiểm tra": "Verifying", "Xung đột": "Conflict", "Chưa ghép": "Not integrated", "Đã ghép": "Integrated", "Chờ ghép": "Pending integration", "Chờ chạy lại": "Retry pending", "Chờ kiểm tra": "Awaiting verification", "Dùng lại kế hoạch": "Reuse plan", "Kết thúc phiên?": "Finish session?", "Cho phép nhóm nhận việc tiếp": "Allow agents to receive more tasks", "Ngừng giao việc mới và để lượt hiện tại chạy xong": "Stop assigning new tasks and let active turns finish", "Ngắt mọi lượt đang chạy?": "Interrupt all active turns?", "Hủy hẳn phiên này?": "Permanently cancel this session?", "Xem đề xuất điều chỉnh": "Review proposed changes", "Tạm ngừng giao việc mới. Lượt hiện tại vẫn có thể chạy.": "New assignments are paused. Active turns can continue.", "Nhóm đã tạm dừng. Chọn Tiếp tục để giao việc mới.": "The session is paused. Select Resume to assign new tasks.", "Bản hoàn tác": "Rollback", "Bản ghép": "Combined changes", "đã áp dụng": "applied", "đã kiểm tra": "verified", "chưa áp dụng": "not applied", "Xem bản ghép": "View combined changes", "Đổi quyền sửa tệp": "Change file permissions", "Hoàn tác": "Rollback", "Đã duyệt mọi việc. Bạn có thể hỏi thêm, yêu cầu sửa hoặc kết thúc phiên.": "All tasks accepted. Ask a follow-up, request changes or finish the session.", "Đang chờ các lượt dừng hẳn…": "Waiting for active turns to stop…", "Không có việc phù hợp.": "No matching tasks.", "Xóa bộ lọc": "Clear filters", "Ghi trực tiếp": "Direct editing", "Quyền của phiên": "Session permissions", "Cài đặt quyền, ngân sách và chế độ kiểm tra": "Configure permissions, budget and review", "Tự kiểm tra và sửa một lần": "Review with one repair cycle", "Nêu rõ điểm cần sửa và cách kiểm tra": "Describe the change and how to verify it", "Việc được xếp hàng tới khi bạn tiếp tục phiên.": "The task is queued until you resume.", "Gửi yêu cầu sửa": "Send change request", "Tệp cần khôi phục": "Files to recover", "Thử lại sẽ chạy lượt mới trên bản riêng khác.": "Retry starts a new turn in another isolated checkout.", "Đưa vào chờ duyệt": "Submit for review", "Tên việc": "Task name", "Phạm vi, đầu ra và cách kiểm tra": "Scope, deliverables and verification", "Yêu cầu": "Assignment", "Việc mới sẽ chờ đến khi bạn tiếp tục phiên.": "New tasks wait until you resume the session.", "Việc mới có thể chạy ngay nếu agent rảnh và các việc phụ thuộc đã được duyệt.": "New tasks can start when an agent is available and dependencies are accepted.", "việc mới": "new task", "Phụ thuộc": "Dependencies", "Xem bản dở": "Inspect saved work", "Thử ghép lại": "Retry integration", "Duyệt kết quả": "Accept result", "Đã xếp hàng. Chọn Tiếp tục để chạy.": "Queued. Select Resume to run.", "Đã yêu cầu thử lại.": "Retry requested.", "Đang kiểm tra độc lập…": "Independent review in progress…", "Đã thêm vào yêu cầu": "Added to the assignment", "Đã chuyển, chờ xác nhận": "Sent, awaiting confirmation", "Codex đã nhận": "Received by Codex", "Đã lưu, chưa xác nhận": "Saved, not confirmed", "Việc cần xong trước và việc phụ thuộc": "Prerequisites and dependent tasks", "Sao chép thủ công": "Copy manually", "Chọn nội dung để sao chép": "Select content to copy", "Nhấn Ctrl + C để sao chép phần đã chọn.": "Press Ctrl + C to copy the selection.", "Chưa thể mở bảng điều khiển": "Unable to open the workspace", "Liên kết hết hiệu lực. Mở lại bằng liên kết do ORQEN cung cấp.": "This link expired. Reopen using the link provided by ORQEN.", "Không kết nối được với máy chủ ORQEN. Bảng sẽ thử lại sau 3 giây.": "Cannot reach the ORQEN server. Retrying in 3 seconds.", "Mất kết nối. Hãy kiểm tra trạng thái trước khi thử lại.": "Disconnected. Check session status before retrying.", "Git status · 0 token AI": "Git status · no AI tokens", "Đã mở phiên đang chạy trong tab khác. Bạn có thể đóng tab này.": "Opened the active session in another tab. You can close this tab.", "Máy chủ ORQEN đã tắt. Bạn có thể đóng thẻ này.": "The ORQEN server stopped. You can close this tab.", "Chưa tìm thấy Codex CLI. Hãy kiểm tra cài đặt và mở lại ORQEN.": "Codex CLI was not found. Check the installation and reopen ORQEN.", "Hãy ngắt các lượt đang chạy trước khi tắt máy chủ": "Interrupt active turns before stopping the server", "Đã khôi phục bản nháp. Kiểm tra quyền sửa tệp trước khi chạy.": "Draft restored. Review file permissions before starting.", "Nhập mục tiêu của phiên làm việc.": "Enter a goal for this session.", "CLI chưa báo danh sách model. Nhóm sẽ dùng cấu hình mặc định của CLI.": "CLI model inventory is unavailable. Using CLI defaults.", "Đặt ngân sách và chọn model cho từng vai trò": "Set usage limits and models for each role", "Mỗi agent làm lần lượt các việc được giao. Chọn việc cần hoàn tất trước nếu có phụ thuộc.": "Each agent runs its tasks sequentially. Set dependencies for tasks that must finish first.", "Giới hạn tệp được ghép": "Limit files included in integration", "Mỗi dòng một tệp hoặc thư mục tương đối. Để trống để xét các tệp agent khai báo.": "Enter one relative file or folder per line. Leave blank to use agent-reported paths.", "Tắt máy chủ ORQEN?": "Stop the ORQEN server?", "Tắt máy chủ": "Stop server", "Còn thay đổi chưa lưu. Xem bản dở trước khi thử lại.": "Unsaved work remains. Inspect it before retrying.", "Chưa thể ghép. Kiểm tra các tệp liên quan.": "Unable to integrate. Inspect the affected files.", "Cần xem lại kết quả.": "Review the result.", "Duyệt điều chỉnh": "Approve revised plan", "Không đủ lượt. Kiểm tra ngân sách trước khi duyệt đề xuất này.": "Insufficient turns. Review the budget before approving.", "Yêu cầu thất bại (": "Request failed (", "Model · ": "Model · ", "Mức suy luận · ": "Reasoning · ", " lượt": " turns", "Chờ ": "Waiting for ", "Phạm vi tệp ": "File scope ", "Phạm vi · ": "Scope · ", " đường dẫn": " paths", "Tên việc ": "Task name ", "Mô tả phạm vi, đầu ra và cách kiểm tra cho ": "Describe scope, deliverables and verification for ", "Xóa việc ": "Delete task ", "Mục tiêu của phiên": "Session goal", "Thư mục dự án": "Project folder", "Sao chép đường dẫn": "Copy path", "Ghi trực tiếp từng lượt": "Direct edits, one turn at a time", "Cho phép sửa trong bản cô lập": "Allow isolated edits", "Ngân sách": "Budget", "Lưu cài đặt": "Save settings", " · giữ ": " · reserved ", " suất": " slots", "chưa rõ số token của ": "usage unavailable for ", "Đổi ngân sách và model": "Change budget and models", "CLI chưa báo tên model": "CLI has not reported the model", "Đang kết nối…": "Connecting…", "Đã yêu cầu ": "Requested ", "Độ dài yêu cầu · ": "Prompt length · ", " ký tự": " characters", "Đã ngắt · ": "Interrupted · ", "Lỗi · ": "Error · ", "Vào ": "Input ", " · Ra ": " · Output ", "Chưa rõ số token": "Token usage unavailable", " lệnh": " commands", " mã thoát khác 0)": " nonzero exit codes)", "Phiên này chưa có thông tin chi tiết từng lượt.": "No per-turn details are available for this session.", "Model và token từng lượt": "Models and tokens per turn", "Kết quả v": "Result v", "Kết quả ": "Result ", "Đổi thư mục sẽ xóa mục tiêu và bản phân công chưa chạy.": "Changing project clears the goal and unstarted plan.", "Xung đột ở ": "Conflict in ", ". Yêu cầu sửa trên bản mới nhất.": ". Request changes against the latest version.", " lượt · thêm ": " turns · additional ", " lượt so với kế hoạch cũ.": " turns compared with the previous plan.", "Điều chỉnh kế hoạch · ": "Revised plan · ", "Tối đa ": "Maximum ", " việc mỗi phiên": " tasks per session", " việc cần duyệt.": " tasks await review.", " tệp": " files", " lượt đang chạy": " active turns", "Xem chi tiết từng lượt. Trong đó ": "View details for each turn. Includes ", " token đầu vào đã được lưu trong bộ nhớ đệm.": " cached input tokens.", "Yêu cầu gửi đến ": "Request sent to ", "Các việc phụ thuộc sẽ phải chạy lại. Kiểm tra ": "Dependent tasks must run again. Check ", " trước khi gửi.": " before sending.", "Yêu cầu sửa ": "Request changes ", "Khôi phục bản dở · ": "Recover saved work · ", "Ngắt lượt ": "Interrupt turn ", "Chỉ ngắt lượt của ": "Interrupt only the turn for ", ". Các việc khác vẫn tiếp tục. Tệp đã sửa được giữ nguyên.": ". Other tasks continue. File changes are preserved.", "Hỏi thêm ": "Ask ", "Nhắn cho ": "Message ", " về ": " about ", " Chọn Yêu cầu sửa để giao lại.": " Select Request changes to reassign.", "Tệp bị loại khỏi bản ghép · ": "Excluded from integration · ", "Đang chờ duyệt ": "Awaiting review ", " lượt đã kết thúc · ": " completed turns · ", "Thay đổi của ": "Changes for ", "Tệp bị loại · ": "Excluded files · ", "Mở lại bằng liên kết đầy đủ do ORQEN cung cấp để kết nối với máy chủ cục bộ.": "Reopen with the full ORQEN link to connect to the local server.", "Mỗi lượt sửa trong một thư mục Git riêng. Chỉ áp dụng vào dự án sau khi bạn xác nhận.": "Each turn edits a separate Git checkout. Changes reach the project only after confirmation.", "Mỗi lần kiểm tra dùng thêm một lượt Codex. Khi bật, các việc đang chờ duyệt có thể được kiểm tra ngay.": "Each review uses another Codex turn. Enabling this can start pending reviews immediately.", "Nếu cần sửa, mỗi việc được thêm tối đa một lượt thực hiện và một lượt kiểm tra.": "Allow at most one additional worker turn and one review for each task needing changes.", "Chờ các lượt đang chạy hoàn tất hoặc chọn Ngắt tất cả trước khi đổi quyền và cách kiểm tra.": "Wait for active turns or select Interrupt all before changing permissions or review settings.", " Mọi sửa đổi đều ghi vào dự án. Dừng phiên vẫn giữ thay đổi. Không có nút hoàn tác.": " All edits go directly to the project. Stopping preserves changes. Rollback is unavailable.", "Bản ghép chưa áp dụng vào dự án. Đóng phiên chỉ lưu kết quả để xem lại. Bạn sẽ không thể áp dụng từ phiên đã đóng.": "Changes have not been applied. Closing stores results as history. Closed sessions cannot apply changes.", "Sau khi đóng phiên, bạn chỉ có thể xem lại kết quả. Nếu cần hoàn tác, hãy thực hiện trước khi kết thúc.": "Closed sessions are read-only. Perform any rollback before finishing.", "ORQEN sẽ tạm dừng. Chọn Tiếp tục để thử lại các việc bị ngắt. Các thay đổi tệp vẫn được giữ.": "ORQEN will pause. Select Resume to retry interrupted tasks. File changes are preserved.", "Các lượt sẽ dừng và phiên sẽ đóng vĩnh viễn. Các thay đổi trên đĩa vẫn được giữ. Để tiếp tục sau, chọn Tạm dừng hoặc Ngắt tất cả.": "Turns stop and the session closes permanently. Files remain on disk. Use Pause or Interrupt all if you want to resume later.", "ORQEN sẽ tạo commit đảo trên nhánh riêng. Bạn cần xem, kiểm tra và áp dụng bản hoàn tác để cập nhật dự án.": "ORQEN creates a reverse commit on a separate branch. Review, verify and apply it to update the project.", "Phiên được giữ trong lịch sử của dự án. Để tiếp tục, mở lại ORQEN và chọn phiên từ lịch sử.": "The session stays in project history. Reopen ORQEN and choose it to continue.", "Mục tiêu và bản phân công chưa chạy sẽ mất khi tắt. Các phiên đã lưu vẫn nằm trong lịch sử.": "The unstarted goal and plan will be lost. Saved sessions remain in history.", "Kiểm tra thư mục được giữ lại. Chọn những tệp cần đưa vào bản chờ duyệt, mỗi dòng một đường dẫn tương đối.": "Inspect the preserved folder. Select files to submit for review, one relative path per line."};
  Object.assign(messages, {
    'Đạt': 'Passed', 'Không đạt': 'Failed', 'Bỏ qua': 'Skipped', 'Không có test': 'No tests found',
    'Hết thời gian': 'Timed out', 'Chưa xác minh': 'Unverified', 'Chưa chạy': 'Not run',
    'Kết quả duyệt': 'Review result', 'Chi tiết kiểm tra': 'Check details', 'Baseline · ': 'Baseline · ',
    'Người duyệt · ': 'Reviewer · ', 'Loại · ': 'Kind · ', 'Exit code · ': 'Exit code · ',
    'Project ID · ': 'Project ID · ', 'Check ID · ': 'Check ID · ', 'Phạm vi · ': 'Scope · ',
    'Thời lượng · ': 'Duration · ', 'Test · ': 'Tests · ', 'đã chạy · ': 'run · ',
    'bỏ qua · ': 'skipped · ', 'thất bại · ': 'failed · ', 'lỗi · ': 'errors · ',
    'Kiểm tra bản ghép · ': 'Integrated check · ', 'bằng chứng · ': 'evidence · ',
    'Chưa có checklist cấu trúc cho lần duyệt cũ.': 'No structured acceptance checklist was saved for this earlier review.',
    'Xóa hồ sơ phiên?': 'Delete this session record?',
    'Thao tác này xóa nội dung trao đổi và báo cáo khỏi lịch sử. Bản code riêng và nhánh Git vẫn còn trên máy.': 'This removes the conversation and report from history. Its code worktree and Git branch remain on this machine.',
    'Xóa hồ sơ': 'Delete record'
  });
  let language = 'en';
  try { language = localStorage.getItem('swarm.language') === 'vi' ? 'vi' : 'en'; } catch {}
  function apply() {
    document.documentElement.lang = language;
    document.querySelectorAll('[data-i18n]').forEach(node => {
      const key = node.dataset.i18n;
      const text = language === 'vi' ? key : (messages[key] || key);
      const direct = [...node.childNodes].find(child => child.nodeType === Node.TEXT_NODE && child.textContent.trim());
      if (direct && ![key, messages[key]].includes(direct.textContent.trim())) {
        delete node.dataset.i18n;
        return;
      }
      if (direct && direct.textContent.trim() !== text) direct.textContent = text + ' ';
      else if (!direct && !node.children.length && node.textContent !== text) node.textContent = text;
    });
    const button = document.getElementById('language');
    const caption = language === 'en' ? 'EN · VI' : 'VI · EN';
    if (button && button.textContent !== caption) button.textContent = caption;
    document.querySelectorAll('button, label, option, h1, h2, span, small, summary, output, .eyebrow, .badge, .hint, [placeholder], [aria-label], #connection').forEach(node => {
      for (const child of node.childNodes) {
        if (child.nodeType !== Node.TEXT_NODE) continue;
        const current = child.textContent.trim();
        const previous = node.dataset.translationKey;
        const key = previous && [previous, messages[previous]].includes(current) ? previous :
          (Object.keys(messages).find(key => messages[key] === current) || current);
        if (!messages[key]) continue;
        node.dataset.translationKey = key;
        const value = language === 'vi' ? key : messages[key];
        if (child.textContent.trim() !== value) child.textContent = value + ' ';
      }
      for (const attribute of ['title', 'aria-label', 'placeholder']) {
        const slot = 'original' + attribute.replaceAll('-', '');
        const key = node.dataset[slot] || node.getAttribute(attribute);
        if (!messages[key]) continue;
        node.dataset[slot] = key;
        node.setAttribute(attribute, language === 'vi' ? key : messages[key]);
      }
    });
  }
  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('language').addEventListener('click', () => {
      language = language === 'en' ? 'vi' : 'en';
      try { localStorage.setItem('swarm.language', language); } catch {}
      apply();
    });
    apply();
    let scheduled = false;
    new MutationObserver(() => {
      if (scheduled) return;
      scheduled = true;
      requestAnimationFrame(() => { scheduled = false; apply(); });
    }).observe(document.body, {childList:true, subtree:true, characterData:true});
  });
  return {apply, text: key => language === 'vi' ? key : (messages[key] || key)};
})();

'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const all = selector => [...document.querySelectorAll(selector)];
  const dialog = $('dialog');
  const states = {
    queued: window.swarmLocale.text('Đang chờ'), working: window.swarmLocale.text('Đang làm'), waiting: window.swarmLocale.text('Chờ việc khác'), review: window.swarmLocale.text('Chờ duyệt'),
    changes: window.swarmLocale.text('Cần sửa'), done: window.swarmLocale.text('Đã xong'), blocked: window.swarmLocale.text('Bị chặn'), stopped: window.swarmLocale.text('Đã dừng'),
    active: window.swarmLocale.text('Đang chạy'), running: window.swarmLocale.text('Đang chạy'), paused: window.swarmLocale.text('Tạm dừng'), ready: window.swarmLocale.text('Có thể kết thúc'),
    closed: window.swarmLocale.text('Đã đóng'), planning: window.swarmLocale.text('Đang lập kế hoạch'), chat: window.swarmLocale.text('Đang trả lời'),
  };
  const roles = {coordinator: window.swarmLocale.text('Điều phối'), worker: window.swarmLocale.text('Thực hiện'), verifier: window.swarmLocale.text('Kiểm tra'), monitor: window.swarmLocale.text('Giám sát')};
  const modes = {plan: window.swarmLocale.text('Lập kế hoạch'), work: window.swarmLocale.text('Thực hiện'), review: window.swarmLocale.text('Kiểm tra'), chat: window.swarmLocale.text('Trả lời')};
  const resultStatusKeys = {passed: 'Đạt', failed: 'Không đạt', skipped: 'Bỏ qua', no_tests: 'Không có test',
    timeout: 'Hết thời gian', unverified: 'Chưa xác minh', not_run: 'Chưa chạy'};
  const resultStatus = status => window.swarmLocale.text(resultStatusKeys[status] || 'Chưa xác minh');
  const labels = {start: window.swarmLocale.text('Bắt đầu'), brief: window.swarmLocale.text('Giao việc'), finish: window.swarmLocale.text('Kết thúc'), state: window.swarmLocale.text('Trạng thái'),
    task: window.swarmLocale.text('Công việc'), message: window.swarmLocale.text('Tin nhắn'), submit: window.swarmLocale.text('Bàn giao'), changes: window.swarmLocale.text('Yêu cầu sửa'),
    reopen: window.swarmLocale.text('Mở lại'), accept: window.swarmLocale.text('Đã duyệt'), claim: window.swarmLocale.text('Nhận việc'), block: window.swarmLocale.text('Bị chặn'), add: window.swarmLocale.text('Thêm việc')};
  const examples = [
    'Khảo sát dự án này ở chế độ chỉ đọc. Chia nhóm tìm hiểu kiến trúc, cách chạy và các phần chính. Bàn giao hướng dẫn cho người mới, kèm đường dẫn tới tệp liên quan.',
    'Rà soát mã nguồn ở chế độ chỉ đọc. Chia phạm vi theo từng mô-đun. Nêu lỗi logic hoặc nguy cơ hồi quy theo mức ảnh hưởng, dẫn đường dẫn, số dòng và đề xuất cách kiểm tra.',
    'Khảo sát chức năng chính và các bài kiểm thử hiện có. Lập kế hoạch kiểm thử, ưu tiên các trường hợp biên chưa được bao phủ. Với mỗi trường hợp, nêu đầu vào và kết quả mong đợi.',
    'Tạo ứng dụng quản lý việc cần làm chạy ngoại tuyến trong thư mục mới swarm-todo. Giao một agent viết HTML và CSS, một agent viết JavaScript. Thống nhất cấu trúc trước khi làm. Kiểm tra thêm, xóa, đánh dấu hoàn thành và lưu dữ liệu khi tải lại. Hướng dẫn cách mở. Không ghi đè tệp đã có.',
  ];
  // Templates need no planning turn. Share HTML/JS conventions before either writer starts.
  function samplePlan(index) {
    const todo = 'Dùng form#new-task, input#task-name, ul#tasks, p#empty và span#count. Mỗi mục là một li với checkbox, span, button. Dùng lớp .done cho mục đã xong.';
    const presets = [
      [
        ['Kiến trúc và luồng chính', 'Chỉ đọc. Xác định các thành phần, điểm vào và luồng xử lý một yêu cầu cụ thể. Dẫn đường dẫn tệp và nêu phần chưa xác minh.'],
        ['Chạy dự án trên máy', 'Chỉ đọc. Đối chiếu hướng dẫn với cấu hình và lệnh kiểm thử. Viết các bước khởi động cho người mới và dấu hiệu chạy thành công.'],
      ],
      [
        ['Kiểm tra luồng dữ liệu', 'Chỉ đọc. Theo dõi dữ liệu từ điểm vào tới đầu ra. Chỉ ra lỗi logic có bằng chứng, đường dẫn, dòng và bước tái hiện.'],
        ['Kiểm tra hồi quy', 'Chỉ đọc. Đối chiếu hành vi kỳ vọng với các bài kiểm thử. Nêu trường hợp biên chưa được kiểm tra và cách tái hiện cụ thể.'],
      ],
      [
        ['Hành vi chính', 'Chỉ đọc. Liệt kê tình huống quan trọng nhất của người dùng và các kiểm thử đã bao phủ. Nêu rõ điều kiện và kết quả cần kiểm tra.'],
        ['Tình huống biên', 'Chỉ đọc. Tìm các trường hợp dữ liệu trống, sai hoặc thay đổi bất ngờ. Đề xuất ca kiểm thử với đầu vào, kết quả và mức ưu tiên.'],
      ],
      [
        ['Dựng giao diện tiếng Việt', 'Chỉ tạo swarm-todo/index.html và swarm-todo/style.css. Không ghi đè tệp có sẵn. Liên kết style.css và app.js với defer. ' + todo + ' Kiểm tra liên kết, nhãn và bố cục trên điện thoại. Hướng dẫn mở index.html.'],
        ['Thêm, xóa và lưu việc', 'Chỉ tạo swarm-todo/app.js bằng JavaScript thuần. Không ghi đè tệp có sẵn. ' + todo + ' Chặn việc trống, dùng textContent, hỗ trợ thêm, xóa, đánh dấu, đếm việc còn lại, lưu localStorage và khôi phục khi tải lại. Kiểm tra cú pháp và luồng dữ liệu.'],
      ],
    ];
    const names = workers(Number($('parallel').value));
    return presets[index].map(([title, brief], i) => ({title, brief, owner: names[i % names.length], deps: []}));
  }
  const compact = matchMedia('(max-width: 760px), (max-height: 620px)');
  const num = new Intl.NumberFormat('vi-VN');
  const timeFormat = new Intl.DateTimeFormat('vi-VN', {hour: '2-digit', minute: '2-digit', second: '2-digit'});
  const limit = 16;
  let state, draft = [], limits = {}, selected = '', tab = 'thread', sending = false, stopped = false;
  let generation = 0, pollTimer, noticeTimer, previousData = '', modalGeneration = 0;
  const drafts = new Map();
  const renders = new Map();
  const changed = (id, data) => {
    const key = JSON.stringify(data);
    if (renders.get(id) === key) return false;
    renders.set(id, key);
    return true;
  };
  const workers = n => Array.from({length: n}, (_, i) => 'agent-' + (i + 1));
  const tasks = () => state?.run?.tasks || [];
  const getTask = id => tasks().find(t => t.id === id);
  const getJob = id => state.jobs.find(job => job.task === id);
  const params = t => ({runId: state.run.id, task: t.id, revision: t.revision, commit: t.commit});
  const locked = () => state.integration?.applied || state.integration?.rollback;
  const nameOf = name => !name ? window.swarmLocale.text('Chưa giao') : name === '@all' ? window.swarmLocale.text('Cả nhóm') : '@' + name;
  const label = (map, key) => Object.hasOwn(map, key) ? map[key] : key;
  const normalize = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd');
  const selectedDeps = box => [...box.querySelectorAll('input:checked')].map(input => input.value);

  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  const paragraph = (text, cls) => el('p', text, cls);
  const line = (...items) => { const div = el('div', null, 'inline'); div.append(...items); return div; };
  function icon(key) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    const use = document.createElementNS(ns, 'use');
    use.setAttribute('href', '#icon-' + key);
    svg.setAttribute('class', 'icon');
    svg.setAttribute('aria-hidden', 'true');
    svg.append(use);
    return svg;
  }
  function button(text, click, cls = '', symbol = '') {
    const b = el('button', text, cls);
    b.type = 'button';
    if (symbol) b.prepend(icon(symbol));
    if (click) b.addEventListener('click', click);
    return b;
  }
  function command(id, ...args) {
    const node = button(...args);
    node.id = id;
    return node;
  }
  function badge(key, custom) {
    const b = el('span', custom || label(states, key), 'state');
    b.dataset.state = key;
    return b;
  }
  function textField(tag, value, name, maxLength = 8000) {
    const input = el(tag);
    input.value = value || '';
    input.setAttribute('aria-label', name);
    input.placeholder = name;
    input.required = true;
    input.maxLength = maxLength;
    if (tag === 'textarea') input.rows = 3;
    return input;
  }
  function labeled(text, field) {
    const l = el('label', text);
    l.append(field);
    return l;
  }
  function selectOwner(names, current) {
    const control = el('select');
    control.setAttribute('aria-label', window.swarmLocale.text('Agent phụ trách'));
    names.forEach(name => control.add(new Option(nameOf(name), name)));
    if (names.includes(current)) control.value = current;
    return control;
  }
  function announce(text, error = false) {
    const box = $(error && dialog.open ? 'dialog-error' : 'toast');
    box.textContent = text;
    box.hidden = false;
    if (box === $('toast')) {
      box.classList.toggle('error', error);
      clearTimeout(noticeTimer);
      noticeTimer = setTimeout(() => { box.hidden = true; }, error ? 8500 : 3200);
    }
  }
  function copyButton(text, caption = window.swarmLocale.text('Sao chép')) {
    return button(caption, async () => {
      try {
        await navigator.clipboard.writeText(text);
        if (dialog.open) {
          $('dialog-error').hidden = false;
          $('dialog-error').textContent = window.swarmLocale.text('Đã sao chép.');
        } else announce(window.swarmLocale.text('Đã sao chép.'));
      } catch {
        const area = textField('textarea', text, window.swarmLocale.text('Chọn nội dung để sao chép'));
        area.readOnly = true;
        modal(window.swarmLocale.text('Sao chép thủ công'), [paragraph(window.swarmLocale.text('Nhấn Ctrl + C để sao chép phần đã chọn.')), area]);
        area.select();
      }
    }, 'compact', 'copy');
  }
  function modal(title, children, submitText, submit, type = 'primary', extras = []) {
    modalGeneration++;
    $('dialog-title').textContent = title;
    $('dialog-body').replaceChildren(...children);
    $('dialog-error').hidden = true;
    const actions = $('dialog-actions');
    actions.replaceChildren(...extras);
    if (submit) {
      const confirm = button(submitText, null, type);
      confirm.type = 'submit';
      actions.append(button(window.swarmLocale.text('Quay lại'), () => dialog.close(), 'quiet'), confirm);
    }
    $('dialog-form').onsubmit = async event => {
      event.preventDefault();
      if (sending || !submit) return;
      $('dialog-error').hidden = true;
      const key = modalGeneration;
      if (await submit() && key === modalGeneration) dialog.close();
    };
    dialog.classList.remove('wide');
    if (!dialog.open) dialog.showModal();
    dialog.scrollTop = 0;
    (dialog.querySelector('input:not([type=checkbox]), textarea') || $('dismiss')).focus();
  }
  function confirmAction(title, detail, caption, apply, type = 'danger') {
    modal(title, [paragraph(detail)], caption, apply, type);
  }
  $('dismiss').onclick = () => dialog.close();
  dialog.addEventListener('close', () => { modalGeneration++; });

  let token = location.hash.slice(1);
  const draftKey = 'swarm-setup-v1';
  function clearDraft() {
    try { sessionStorage.removeItem(draftKey); } catch {}
  }
  try {
    if (token && sessionStorage.getItem('swarm-token') !== token) clearDraft();
    if (token) sessionStorage.setItem('swarm-token', token);
    else token = sessionStorage.getItem('swarm-token');
  } catch { /* The tab can still use the initial link without browser storage. */ }
  if (location.hash) history.replaceState(null, '', location.pathname);

  // A tab can outlive a proposal or a workspace change. Restore edits only against
  // the same server proposal, and always require fresh permission to write files.
  const baseline = data => JSON.stringify([data.workspace, data.goal, data.parallel, data.plan]);
  function saveDraft() {
    if (!state || state.run || stopped) return;
    try {
      sessionStorage.setItem(draftKey, JSON.stringify({base: baseline(state), goal: $('goal').value,
        parallel: Number($('parallel').value), plan: draft, limits, autoReview: $('auto-review').checked}));
    } catch { /* Storage can be disabled or full. Keep the live editor usable. */ }
  }
  function savedDraft(data) {
    try {
      const stored = JSON.parse(sessionStorage.getItem(draftKey));
      if (!stored || baseline(data) !== stored.base || !Number.isInteger(stored.parallel) ||
        stored.parallel < 1 || stored.parallel > 4 || typeof stored.goal !== 'string' || stored.goal.length > 8000 ||
        !Array.isArray(stored.plan) || stored.plan.length > limit || typeof stored.autoReview !== 'boolean') return;
      const validRow = t => t && typeof t.title === 'string' && t.title.length <= 180 &&
        typeof t.brief === 'string' && t.brief.length <= 8000 && workers(stored.parallel).includes(t.owner) &&
        Array.isArray(t.deps) && t.deps.length < limit && t.deps.every(Number.isInteger) &&
        (!t.scope || (Array.isArray(t.scope) && t.scope.every(path => typeof path === 'string')));
      if (stored.plan.every(validRow)) return stored;
    } catch { /* Ignore invalid or unavailable session data. */ }
  }

  async function request(url, payload) {
    const options = {cache: 'no-store', headers: {'X-Swarm': token}, redirect: 'error'};
    if (payload) {
      options.headers['Content-Type'] = 'application/json';
      options.method = 'POST';
      options.body = JSON.stringify(payload);
    }
    if (url === '/api/state') options.signal = AbortSignal.timeout(10000);
    const result = await fetch(url, options);
    if (result.ok && ['/api/viewer', '/api/report'].includes(url)) return result.blob();
    const data = await result.json().catch(() => ({}));
    if (!result.ok) {
      const error = new Error(data.error || window.swarmLocale.text('Yêu cầu thất bại (') + result.status + ').');
      error.status = result.status;
      throw error;
    }
    return data;
  }
  function connection(text, online) {
    const node = $('connection');
    if (node.textContent !== text) node.textContent = window.swarmLocale.text(text);
    node.title = text;
    node.className = 'connection ' + (online ? 'online' : 'offline');
  }
  function schedule(ms = 1200) {
    clearTimeout(pollTimer);
    if (!stopped) pollTimer = setTimeout(poll, ms);
  }
  function disconnected(message, terminal) {
    connection(window.swarmLocale.text('Mất kết nối'), false);
    $('alert').textContent = message;
    $('alert').hidden = false;
    if (!state) $('splash').textContent = window.swarmLocale.text('Chưa thể mở bảng điều khiển');
    if (terminal) stopped = true;
  }
  async function poll() {
    if (sending || stopped) return;
    const key = generation;
    let data;
    try { data = await request('/api/state'); }
    catch (error) {
      if (key !== generation) return;
      const unauthorized = [401, 403].includes(error.status);
      disconnected(unauthorized ? window.swarmLocale.text('Liên kết hết hiệu lực. Mở lại bằng liên kết do ORQEN cung cấp.') :
        window.swarmLocale.text('Không kết nối được với máy chủ ORQEN. Bảng sẽ thử lại sau 3 giây.'), unauthorized);
      schedule(3000);
      return;
    }
    if (key !== generation) return;
    try { applyState(data); } finally { schedule(); }
  }
  async function action(actionName, fields = {}) {
    if (sending || stopped) return false;
    sending = true;
    generation++;
    clearTimeout(pollTimer);
    document.body.setAttribute('aria-busy', 'true');
    $('decisions').inert = true;
    $('dialog-actions').inert = true;
    connection(window.swarmLocale.text('Đang gửi…'), true);
    let next;
    try {
      const run = state?.run ? {runId: state.run.id} : {};
      next = await request('/api/action', {action: actionName, expectedWorkspace: state?.workspace, ...run, ...fields});
    } catch (err) {
      announce(err.status ? err.message : window.swarmLocale.text('Mất kết nối. Hãy kiểm tra trạng thái trước khi thử lại.'), true);
      if (!err.status) connection(window.swarmLocale.text('Mất kết nối'), false);
      return false;
    } finally {
      sending = false;
      document.body.removeAttribute('aria-busy');
      $('decisions').inert = false;
      $('dialog-actions').inert = false;
      schedule(next ? 1200 : 150);
    }
    if (typeof next.localResult === 'string') {
      modal(window.swarmLocale.text('Git status · 0 token AI'), [paragraph(next.localResult, 'mono prose')]);
      connection(window.swarmLocale.text('Đã kết nối'), true);
      return true;
    }
    if (next.reconnected) {
      announce(window.swarmLocale.text('Đã mở phiên đang chạy trong tab khác. Bạn có thể đóng tab này.'));
      return true;
    }
    if (actionName === 'quit') {
      stopped = true;
      clearTimeout(pollTimer);
      clearDraft();
      try { sessionStorage.removeItem('swarm-token'); } catch {}
      token = '';
      document.body.classList.remove('in-run');
      $('setup').hidden = $('run').hidden = $('alert').hidden = true;
      $('welcome').hidden = false;
      $('splash').textContent = window.swarmLocale.text('Máy chủ ORQEN đã tắt. Bạn có thể đóng thẻ này.');
      $('history').disabled = $('quit').disabled = $('workspace').disabled = true;
      connection(window.swarmLocale.text('Đã tắt'), false);
    } else applyState(next, actionName);
    return true;
  }
  function applyState(data, source = '') {
    const old = state;
    state = data;
    connection(window.swarmLocale.text('Đã kết nối'), true);
    const issue = [data.error, data.codex === false && window.swarmLocale.text('Chưa tìm thấy Codex CLI. Hãy kiểm tra cài đặt và mở lại ORQEN.')].filter(Boolean).join(' ');
    $('alert').hidden = !issue;
    if ($('alert').textContent !== issue) $('alert').textContent = issue;
    const snapshot = JSON.stringify(data);
    if (!source && snapshot === previousData) return;
    previousData = snapshot;
    const runChanged = old?.run?.id !== data.run?.id;
    const switched = old && (old.workspace !== data.workspace || source === 'workspace' ||
      (source === 'pick' && old.phase === 'draft' && data.phase === 'idle'));
    if (data.run || switched || source === 'reset') clearDraft();
    if (switched && dialog.open) dialog.close();
    if (runChanged) {
      if (dialog.open) dialog.close();
      renders.clear();
      drafts.clear();
      selected = '';
      tab = 'thread';
      $('status-filter').value = $('search').value = $('message').value = $('feed-filter').value = '';
      $('owner-filter').value = '';
      window.scrollTo(0, 0);
    }
    $('welcome').hidden = true;
    $('setup').hidden = !!data.run;
    $('run').hidden = !data.run;
    document.body.classList.toggle('in-run', !!data.run);
    $('path').textContent = data.workspace;
    $('workspace').title = data.workspace;
    $('workspace').disabled = data.phase === 'planning';
    $('history').disabled = false;
    $('quit').disabled = !!data.jobs.length || data.phase === 'planning';
    $('quit').title = $('quit').disabled ? window.swarmLocale.text('Hãy ngắt các lượt đang chạy trước khi tắt máy chủ') : window.swarmLocale.text('Tắt máy chủ cục bộ');
    if (data.run) {
      draft = [];
      document.title = (data.run.title || window.swarmLocale.text('Phiên làm việc')).slice(0, 70) + ' · ORQEN';
      if (source === 'add') {
        selected = tasks().at(-1)?.id || '';
        tab = 'thread';
        clearFilters();
      }
      renderRun();
    } else {
      document.title = 'ORQEN';
      const keepEdits = old?.phase === 'planning' && draft.length &&
        (data.error || JSON.stringify(old.plan) === JSON.stringify(data.plan));
      const hydrate = !old || runChanged || source === 'reset' || switched ||
        (data.phase === 'draft' && !keepEdits && (old.phase !== 'draft' || changedPlan(old, data)));
      if (hydrate) {
        const local = !old && savedDraft(data);
        const sourcePlan = local || data;
        limits = local?.limits || data.budget || {};
        $('goal').value = sourcePlan.goal || '';
        $('parallel').value = String(sourcePlan.parallel || 2);
        $('auto-write').checked = $('write').checked = $('direct').checked = false;
        $('auto-review').checked = sourcePlan.autoReview === true;
        $('repair').checked = false;
        draft = (sourcePlan.plan || []).map(t => ({...t, deps: [...t.deps]}));
        renderRows();
        if (local && draft.length) announce(window.swarmLocale.text('Đã khôi phục bản nháp. Kiểm tra quyền sửa tệp trước khi chạy.'));
      }
      renderSetup();
      saveDraft();
    }
  }
  function changedPlan(a, b) {
    return JSON.stringify(a.plan) !== JSON.stringify(b.plan) || a.goal !== b.goal;
  }

  function countGoal() {
    $('length').textContent = num.format($('goal').value.length) + ' / 8.000';
    $('goal').setCustomValidity('');
    writeTip();
  }
  function writeTip() { $('write-tip').hidden = $('write').checked || !$('goal').value.includes('swarm-todo'); }
  function validGoal() {
    const field = $('goal');
    field.setCustomValidity(field.value.trim() ? '' : window.swarmLocale.text('Nhập mục tiêu của phiên làm việc.'));
    return field.reportValidity();
  }
  function limitFields(budget) {
    const root = el('div', null, 'limit-fields');
    const number = (id, value) => {
      const field = el('input');
      Object.assign(field, {id, type: 'number', min: 0, required: true, value: value || 0});
      return field;
    };
    const turns = number('max-turns', budget.maxTurns), tokens = number('token-limit', budget.tokenLimit);
    const row = line(labeled(window.swarmLocale.text('Số lượt tối đa'), turns), labeled(window.swarmLocale.text('Ngưỡng token'), tokens));
    row.classList.add('limit-row');
    root.append(row, paragraph('Đặt 0 để bỏ giới hạn. Mỗi lượt lập kế hoạch, thực hiện, kiểm tra hay hỏi đáp đều chiếm một suất. Các lượt đang chạy có thể vượt ngưỡng token.', 'small'));
    if (state.budget?.usedTurns) root.append(paragraph(usageText(), 'mono'));
    const controls = {};
    const models = Object.keys(state.models || {});
    root.append(el('h3', window.swarmLocale.text('Model theo vai trò')));
    if (!models.length) root.append(paragraph(window.swarmLocale.text('CLI chưa báo danh sách model. Nhóm sẽ dùng cấu hình mặc định của CLI.'), 'hint'));
    for (const key of ['plan', 'work', 'review']) {
      const current = budget.roles?.[key] || {};
      const model = el('select'), effort = el('select');
      model.id = 'model-' + key;
      effort.id = 'effort-' + key;
      model.setAttribute('aria-label', window.swarmLocale.text('Model · ') + modes[key]);
      effort.setAttribute('aria-label', window.swarmLocale.text('Mức suy luận · ') + modes[key]);
      model.add(new Option(window.swarmLocale.text('Mặc định CLI'), ''));
      for (const name of models) model.add(new Option(name, name));
      if (models.includes(current.model)) model.value = current.model;
      model.onchange = () => {
        const choices = model.value ? state.models[model.value] : [];
        effort.replaceChildren(new Option(window.swarmLocale.text('Mặc định'), ''), ...choices.map(v => new Option(v, v)));
        effort.disabled = !choices.length;
      };
      model.onchange();
      if (model.value && [...effort.options].some(o => o.value === current.effort)) effort.value = current.effort;
      if (models.length) {
        const role = line(labeled(modes[key], model), labeled(window.swarmLocale.text('Mức suy luận'), effort));
        role.classList.add('limit-row');
        root.append(role);
      }
      controls[key] = {model, effort};
    }
    function read() {
      const roles = {};
      for (const [key, pair] of Object.entries(controls)) roles[key] = {model: pair.model.value, effort: pair.effort.value};
      return {maxTurns: turns.valueAsNumber, tokenLimit: tokens.valueAsNumber, roles};
    }
    return {root, read};
  }
  $('limits').onclick = () => {
    const editor = limitFields(limits);
    modal(window.swarmLocale.text('Ngân sách và model'), [editor.root], window.swarmLocale.text('Lưu ngân sách'), () => {
      limits = editor.read();
      renderSetup();
      saveDraft();
      return true;
    });
  };
  function renderSetup() {
    const planning = state.phase === 'planning';
    const editing = !planning && !!draft.length;
    $('setup').classList.toggle('editing', editing);
    $('stage').textContent = window.swarmLocale.text(editing ? window.swarmLocale.text('Bản phân công') : window.swarmLocale.text('Phiên mới'));
    $('headline').textContent = window.swarmLocale.text(editing ? window.swarmLocale.text('Kiểm tra kế hoạch') : window.swarmLocale.text('Giao việc cho nhóm'));
    $('goal').disabled = $('parallel').disabled = planning;
    $('limits').hidden = planning;
    const summary = [limits.maxTurns && num.format(limits.maxTurns) + window.swarmLocale.text(' lượt'), limits.tokenLimit && num.format(limits.tokenLimit) + ' token'].filter(Boolean);
    $('limits').textContent = summary.join(' · ') || window.swarmLocale.text('Ngân sách và model');
    $('limits').title = window.swarmLocale.text('Đặt ngân sách và chọn model cho từng vai trò');
    $('goal').rows = editing ? 2 : 4;
    $('suggestions').hidden = planning || editing;
    $('planning').hidden = !planning;
    $('auto-controls').hidden = planning || editing;
    $('auto-write').disabled = !state.probe?.eligible;
    if (!state.probe?.eligible) $('auto-write').checked = false;
    $('manual').hidden = planning || editing;
    $('plan').hidden = planning;
    $('plan').disabled = !state.codex;
    $('plan').querySelector('span').textContent = editing ? window.swarmLocale.text('Đề xuất lại') : window.swarmLocale.text('Đề xuất kế hoạch');
    $('draft').hidden = !editing;
    $('usage-hint').textContent = editing ?
      window.swarmLocale.text('Mỗi agent làm lần lượt các việc được giao. Chọn việc cần hoàn tất trước nếu có phụ thuộc.') :
      window.swarmLocale.text('Auto mặc định chỉ đọc. Việc phức tạp có thể dùng thêm một lượt Codex để chia việc. Nhập git status để xem nhanh không tốn lượt AI.');
    const planner = state.jobs.find(j => j.mode === 'plan');
    $('planning-activity').textContent = (planner?.activity || window.swarmLocale.text('Đang chuẩn bị…')) + (planner?.model ? ' · ' + planner.model : '');
    $('recent').hidden = editing || planning || !state.history?.length;
    if (!$('recent').hidden && changed('recent', state.history)) {
      $('recent-list').replaceChildren(...state.history.slice(0, 4).map(historyRow));
    }
    countGoal();
    if (editing) updatePlan();
  }
  function dependencyPicker(options, selectedValues, onChange) {
    const wrap = el('details', null, 'deps');
    const summary = el('summary');
    wrap.append(summary);
    for (const entry of options) {
      const field = el('input');
      field.type = 'checkbox';
      field.value = entry.id;
      field.checked = selectedValues.includes(entry.id);
      const l = el('label');
      l.append(field, el('span', entry.id + ' · ' + (entry.title || window.swarmLocale.text('Chưa đặt tên'))));
      wrap.append(l);
    }
    function describe() {
      const ids = selectedDeps(wrap);
      summary.textContent = ids.length ? window.swarmLocale.text('Chờ ') + ids.join(', ') : window.swarmLocale.text('Không phụ thuộc');
      return ids;
    }
    describe();
    wrap.onchange = () => onChange?.(describe());
    wrap.hidden = !options.length;
    return wrap;
  }
  function removeRow(i) {
    draft.splice(i, 1);
    for (const row of draft) {
      row.deps = row.deps.filter(d => d !== i + 1).map(d => d > i + 1 ? d - 1 : d);
    }
    renderRows();
    $('rows').children[Math.min(i, draft.length - 1)].querySelector('input').focus();
  }
  const paths = input => [...new Set(input.value.split('\n').map(s => s.trim()).filter(Boolean))];
  function scopeField(row, id, onChange) {
    const box = el('details', null, 'scope');
    const field = textField('textarea', (row.scope || []).join('\n'), window.swarmLocale.text('Phạm vi tệp ') + id);
    field.placeholder = 'src\ntests/test_app.py';
    field.required = false;
    field.rows = 2;
    const summary = el('summary');
    function describe() {
      summary.textContent = row.scope?.length ? window.swarmLocale.text('Phạm vi · ') + row.scope.length + window.swarmLocale.text(' đường dẫn') : window.swarmLocale.text('Giới hạn tệp được ghép');
    }
    describe();
    field.oninput = () => { row.scope = paths(field); describe(); onChange?.(); };
    box.append(summary, paragraph(window.swarmLocale.text('Mỗi dòng một tệp hoặc thư mục tương đối. Để trống để xét các tệp agent khai báo.'), 'small'), field);
    return box;
  }
  function renderRows() {
    const names = workers(Number($('parallel').value));
    const rows = draft.map((t, i) => {
      const card = el('article', null, 'panel draft-row');
      const id = 'T' + (i + 1);
      const title = textField('input', t.title, window.swarmLocale.text('Tên việc ') + id, 180);
      const brief = textField('textarea', t.brief, window.swarmLocale.text('Mô tả phạm vi, đầu ra và cách kiểm tra cho ') + id);
      const remove = button('', () => removeRow(i), 'quiet icon-btn danger', 'close');
      remove.title = window.swarmLocale.text('Xóa việc ') + id;
      remove.setAttribute('aria-label', remove.title);
      remove.disabled = draft.length === 1;
      const header = el('div', null, 'row-title');
      header.append(el('span', id, 'mono'), title, remove);
      const owner = selectOwner(names, t.owner);
      t.owner = owner.value;
      const options = draft.map((row, j) => ({title: row.title, id: 'T' + (j + 1)})).filter(row => row.id !== id);
      const deps = dependencyPicker(options, t.deps.map(d => 'T' + d), ids => {
        t.deps = ids.map(value => Number(value.slice(1)));
        updatePlan();
      });
      const info = line(labeled('Giao cho', owner), deps);
      info.classList.add('row-meta');
      card.append(header, brief, info, t.readOnly ? badge('review', window.swarmLocale.text('Chỉ đọc')) : scopeField(t, id, updatePlan));
      title.oninput = () => {
        t.title = title.value;
        for (const input of all('#rows .deps input')) {
          if (input.value === id) input.nextElementSibling.textContent = id + ' · ' + (t.title || window.swarmLocale.text('Chưa đặt tên'));
        }
        updatePlan();
      };
      owner.onchange = () => { t.owner = owner.value; updatePlan(); };
      brief.oninput = () => { t.brief = brief.value; updatePlan(); };
      return card;
    });
    $('rows').replaceChildren(...rows);
    updatePlan();
  }
  function planIssue() {
    const seen = new Set(), done = new Set();
    function check(n) {
      if (done.has(n)) return '';
      if (seen.has(n)) return 'Phụ thuộc tạo vòng lặp tại T' + n + '. Hãy bỏ một phụ thuộc.';
      const row = draft[n - 1];
      if (!row) return 'T' + n + ' không có trong kế hoạch.';
      seen.add(n);
      for (const d of row.deps) {
        const issue = check(d);
        if (issue) return issue;
      }
      done.add(n);
      return '';
    }
    for (let i = 0; i < draft.length; i++) {
      const issue = check(i + 1);
      if (issue) return issue;
      const t = draft[i];
      if ($('write').checked && state.probe?.eligible && t.scope?.some(p => /^(?:[A-Za-z]:|[\/\\])|(?:^|[\/\\])\.\.(?:[\/\\]|$)/.test(p))) {
        return 'Phạm vi T' + (i + 1) + ' phải dùng đường dẫn tương đối trong dự án.';
      }
      if (t.title.length > 180 || t.brief.length > 8000) return 'Hãy rút gọn tiêu đề hoặc mô tả T' + (i + 1) + '.';
    }
    return '';
  }
  function updatePlan() {
    writeTip();
    saveDraft();
    $('task-count').textContent = draft.length + ' / ' + limit;
    $('add-row').disabled = draft.length >= limit;
    const canIsolate = state.probe?.eligible;
    const write = $('write').checked;
    $('direct-option').hidden = !write || canIsolate;
    if ($('direct-option').hidden) $('direct').checked = false;
    $('access-note').textContent = !write ? window.swarmLocale.text('Nhóm chỉ đọc tệp trong dự án.') : canIsolate ?
      'Git cô lập từng lượt. Bạn sẽ xem và áp dụng bản ghép sau khi duyệt các việc.' :
      (state.probe?.reason || 'Chưa thể cô lập bằng Git.') + ' Bỏ chọn để tiếp tục ở chế độ chỉ đọc.';
    $('rows').classList.toggle('can-scope', !!(write && canIsolate));
    $('allocation').replaceChildren(...workers(Number($('parallel').value)).map(name => {
      const n = draft.filter(row => row.owner === name).length;
      const row = line(el('span', nameOf(name), 'mono'), el('span', n + ' việc'));
      row.classList.add('between');
      return row;
    }));
    const auto = $('auto-review').checked;
    $('repair-option').hidden = !auto;
    if (!auto) $('repair').checked = false;
    const turns = draft.length * (auto ? 2 : 1);
    $('turn-count').textContent = 'Dự kiến ' + turns + ' lượt Codex' + ($('repair').checked ? ', tối đa ' + (2 * turns) + ' nếu cần tự sửa' : '') + '. Hỏi thêm và chạy lại sẽ dùng thêm hạn mức.';
    const issue = planIssue();
    $('plan-error').textContent = issue;
    $('plan-error').hidden = !issue;
    $('start').disabled = !state.codex || !!issue || (write && !canIsolate && !$('direct').checked);
  }
  $('goal').oninput = () => { countGoal(); saveDraft(); };
  $('auto-review').onchange = updatePlan;
  $('repair').onchange = updatePlan;
  $('write').onchange = $('direct').onchange = updatePlan;
  $('parallel').onchange = () => {
    if (!draft.length) return saveDraft();
    const names = workers(Number($('parallel').value));
    const moved = draft.filter(t => !names.includes(t.owner));
    moved.forEach((t, i) => { t.owner = names[i % names.length]; });
    renderRows();
    if (moved.length) announce('Đã phân lại ' + moved.length + ' việc. Kiểm tra agent trước khi chạy.');
  };
  $('goal-form').onsubmit = event => {
    event.preventDefault();
    if (!validGoal() || sending || state.phase === 'planning') return;
    const payload = {goal: $('goal').value.trim(), parallel: Number($('parallel').value), budget: limits};
    if (!draft.length && event.submitter !== $('plan')) {
      return action('auto', {goal: payload.goal, budget: limits, learn: $('auto-learn').checked, write: $('auto-write').checked});
    }
    const propose = () => action('plan', payload);
    if (draft.length) confirmAction('Đề xuất kế hoạch mới?', 'Kế hoạch mới của Codex sẽ thay thế bản phân công hiện tại.', window.swarmLocale.text('Đề xuất lại'), propose, 'primary');
    else propose();
  };
  $('manual').onclick = () => {
    if (!validGoal() || sending) return;
    const goal = $('goal').value.trim();
    draft = [{title: goal.split('\n')[0].slice(0, 180), brief: goal, owner: 'agent-1', deps: []}];
    renderRows();
    renderSetup();
    $('rows').querySelector('input').select();
  };
  $('add-row').onclick = () => {
    if (draft.length >= limit) return;
    const names = workers(Number($('parallel').value));
    const count = name => draft.filter(t => t.owner === name).length;
    names.sort((a, b) => count(a) - count(b));
    draft.push({title: '', brief: '', owner: names[0], deps: []});
    renderRows();
    $('rows').lastElementChild.querySelector('input').focus();
  };
  $('draft').onsubmit = event => {
    event.preventDefault();
    if (!validGoal() || !draft.length || planIssue() || $('start').disabled) return;
    const mode = !$('write').checked ? 'readonly' : $('direct').checked ? 'direct' : 'isolated';
    const plan = draft.map(t => ({title: t.title.trim(), brief: t.brief.trim(), owner: t.owner, deps: t.deps,
      scope: mode === 'isolated' ? t.scope : undefined, readOnly: t.readOnly === true}));
    const i = plan.findIndex(t => !t.title || !t.brief);
    if (i !== -1) {
      $('rows').children[i].querySelector(plan[i].title ? 'textarea' : 'input').focus();
      return announce('Hãy điền tên và mô tả cho T' + (i + 1) + '.', true);
    }
    action('start', {goal: $('goal').value.trim(), parallel: Number($('parallel').value), plan,
      mode, budget: limits, write: $('write').checked, autoReview: $('auto-review').checked, autoRepair: $('repair').checked});
  };
  $('discard').onclick = () => confirmAction('Bỏ bản phân công?', 'Mục tiêu vẫn được giữ trong ô nhập.', 'Bỏ phân công', async () => {
    const goal = $('goal').value;
    if (state.phase === 'draft' && !await action('reset')) return false;
    draft = [];
    $('goal').value = goal;
    $('write').checked = false;
    renderSetup();
    saveDraft();
    return true;
  });
  $('stop-plan').onclick = () => action('stop');
  for (const trigger of all('[data-example]')) trigger.onclick = () => {
    const insert = () => {
      const index = Number(trigger.dataset.example);
      $('goal').value = examples[index];
      draft = samplePlan(index);
      $('write').checked = false;
      $('auto-review').checked = $('repair').checked = false;
      renderRows();
      renderSetup();
      $('draft').scrollIntoView({block: 'nearest'});
      if (index === 3) $('write').focus({preventScroll: true});
      return true;
    };
    if ($('goal').value.trim() && !examples.includes($('goal').value)) {
      confirmAction('Thay mục tiêu đang nhập?', 'Bạn có thể chỉnh sửa gợi ý trước khi lập kế hoạch.', 'Dùng gợi ý', insert, 'primary');
    } else insert();
  };


  const canSwitch = () => !state.jobs.length && ['idle', 'closed', 'draft'].includes(state.phase);
  function historyRow(item) {
    const current = item.id === state.run?.id;
    const row = button('', () => {
      const openRun = () => action('open', {id: item.id});
      if (!state.run && (draft.length || $('goal').value.trim())) {
        confirmAction('Mở phiên đã lưu?', 'Mục tiêu và bản phân công chưa chạy sẽ bị xóa.', 'Mở phiên', openRun);
      } else openRun();
    }, 'history-item');
    row.disabled = !canSwitch() || current || state.phase === 'draft';
    row.title = item.title;
    row.append(el('span', item.title), el('span', item.id, 'mono'),
      badge(item.status, current ? 'Đang mở' : item.status === 'active' ? 'Chưa xong' : ''), icon('next'));
    return row;
  }
  function showHistory() {
    const items = state.history || [];
    const children = [];
    if (!canSwitch() || state.phase === 'draft') children.push(paragraph('Hãy kết thúc phiên hoặc bỏ bản phân công trước khi mở phiên khác.', 'hint'));
    if (draft.length && state.phase === 'idle') children.push(paragraph('Mở phiên khác sẽ bỏ bản phân công đang soạn.', 'warning'));
    if (!items.length) children.push(paragraph('Chưa có phiên nào trong thư mục này.', 'hint'));
    const list = el('div');
    for (const item of items) {
      const entry=el('div','history-entry');
      entry.append(historyRow(item));
      const current=item.id===state.run?.id;
      if (item.status!=='active' && !current && canSwitch()) {
        entry.append(button(window.swarmLocale.text('Xóa hồ sơ'),() => confirmAction(
          window.swarmLocale.text('Xóa hồ sơ phiên?'),
          window.swarmLocale.text('Thao tác này xóa nội dung trao đổi và báo cáo khỏi lịch sử. Bản code riêng và nhánh Git vẫn còn trên máy.'),
          window.swarmLocale.text('Xóa hồ sơ'),() => action('delete-history',{id:item.id}).then(deleted => {
            if (deleted) showHistory();
            return deleted;
          })),
          'compact history-delete'));
      }
      list.append(entry);
    }
    modal(window.swarmLocale.text('Lịch sử phiên'), [...children, list]);
  }
  $('history').onclick = $('all-history').onclick = showHistory;
  function showGoal() {
    modal(window.swarmLocale.text('Mục tiêu của phiên'), [paragraph(state.goal || state.run.title, 'prose'),
      el('h3', window.swarmLocale.text('Thư mục dự án')), paragraph(state.workspace, 'mono'), copyButton(state.workspace, window.swarmLocale.text('Sao chép đường dẫn')),
      paragraph($('policy').textContent, 'hint')]);
  }
  $('show-goal').onclick = showGoal;
  function settings() {
    if (state.jobs.length) {
      modal(window.swarmLocale.text('Cài đặt phiên'), [paragraph(window.swarmLocale.text('Chờ các lượt đang chạy hoàn tất hoặc chọn Ngắt tất cả trước khi đổi quyền và cách kiểm tra.')), paragraph($('policy').textContent, 'hint')]);
      return;
    }
    const id = state.run.id;
    const fields = {};
    const toggle = (key, text, detail) => {
      const box = el('label', null, 'toggle');
      const field = fields[key] = el('input');
      field.type = 'checkbox';
      field.checked = !!state[key];
      const label = el('span', text);
      label.append(el('small', detail));
      box.append(field, label);
      return box;
    };
    const direct = state.mode === 'direct' || (!state.integration && !state.probe?.eligible);
    const write = toggle('write', direct ? window.swarmLocale.text('Ghi trực tiếp từng lượt') : window.swarmLocale.text('Cho phép sửa trong bản cô lập'), direct ?
      (state.probe?.reason || '') + window.swarmLocale.text(' Mọi sửa đổi đều ghi vào dự án. Dừng phiên vẫn giữ thay đổi. Không có nút hoàn tác.') :
      window.swarmLocale.text('Mỗi lượt sửa trong một thư mục Git riêng. Chỉ áp dụng vào dự án sau khi bạn xác nhận.'));
    const review = toggle('autoReview', window.swarmLocale.text('Codex tự kiểm tra'), window.swarmLocale.text('Mỗi lần kiểm tra dùng thêm một lượt Codex. Khi bật, các việc đang chờ duyệt có thể được kiểm tra ngay.'));
    const repair = toggle('autoRepair', window.swarmLocale.text('Tự sửa một lần'), window.swarmLocale.text('Nếu cần sửa, mỗi việc được thêm tối đa một lượt thực hiện và một lượt kiểm tra.'));
    fields.autoReview.onchange = () => {
      repair.hidden = !fields.autoReview.checked;
      if (repair.hidden) fields.autoRepair.checked = false;
    };
    fields.autoReview.onchange();
    const budget = limitFields(state.budget || {});
    for (const field of Object.values(fields)) field.disabled = !!locked();
    modal(window.swarmLocale.text('Cài đặt phiên'), [paragraph(state.workspace, 'mono'), write, review, repair,
      el('h3', window.swarmLocale.text('Ngân sách')), budget.root], window.swarmLocale.text('Lưu cài đặt'),
      () => action('settings', {runId: id, write: fields.write.checked, budget: budget.read(),
        mode: !fields.write.checked ? 'readonly' : direct ? 'direct' : 'isolated',
        autoReview: fields.autoReview.checked, autoRepair: fields.autoRepair.checked}));
  }
  $('access').onclick = settings;
  const modelName = job => job.model ? job.model + (job.effort ? ' · ' + job.effort : '') : '';
  const usageKnown = turn => turn.usageKnown ?? !!(turn.usage?.input || turn.usage?.output);
  function usageText() {
    const budget = state.budget || {};
    const count = budget.usedTurns ?? state.turns.length;
    const reserved = budget.reserved ? window.swarmLocale.text(' · giữ ') + budget.reserved + window.swarmLocale.text(' suất') : '';
    const tokens = budget.tokens ?? (state.usage.input + state.usage.output);
    const missing = budget.unknown ?? state.turns.filter(t => !usageKnown(t)).length;
    const amount = (n, max) => num.format(n) + (max ? '/' + num.format(max) : '');
    return amount(count, budget.maxTurns) + window.swarmLocale.text(' lượt') + reserved + ' · ' + tokenText(tokens, missing, budget.tokenLimit);
  }
  function tokenText(tokens, missing, max) {
    const total = tokens || !missing ? num.format(tokens) + (max ? '/' + num.format(max) : '') + ' token' : '';
    const unknown = missing ? window.swarmLocale.text('chưa rõ số token của ') + missing + window.swarmLocale.text(' lượt') : '';
    return [total, unknown].filter(Boolean).join(' · ');
  }
  function turnDetails() {
    const nodes = [paragraph(usageText(), 'mono'), paragraph('Số liệu do CLI báo, gồm ' + num.format(state.usage.cached || 0) + ' token đã lưu trong bộ nhớ đệm. Tổng token không tính các lượt chưa rõ mức dùng.', 'hint')];
    if (state.phase !== 'closed') nodes.push(button(window.swarmLocale.text('Đổi ngân sách và model'), settings, 'compact'));
    for (const job of [...state.jobs, ...[...state.turns].reverse()]) {
      const box = el('article', null, 'turn-record');
      const task = job.mode === 'plan' ? '' : ' · ' + job.task;
      box.append(el('strong', nameOf(job.agent) + task + ' · ' + label(modes, job.mode)),
        paragraph(modelName(job) || (job.ended ? window.swarmLocale.text('CLI chưa báo tên model') : window.swarmLocale.text('Đang kết nối…')), 'mono'));
      if (job.requestedModel) box.append(paragraph(window.swarmLocale.text('Đã yêu cầu ') + modelName({model: job.requestedModel, effort: job.requestedEffort}), 'small'));
      if (job.promptChars) box.append(paragraph(window.swarmLocale.text('Độ dài yêu cầu · ') + num.format(job.promptChars) + window.swarmLocale.text(' ký tự'), 'small'));
      if (job.ended) {
        const result = job.interrupted ? window.swarmLocale.text('Đã ngắt · ') : job.error ? window.swarmLocale.text('Lỗi · ') : '';
        const usage = usageKnown(job) ? window.swarmLocale.text('Vào ') + num.format(job.usage.input) + window.swarmLocale.text(' · Ra ') + num.format(job.usage.output) : window.swarmLocale.text('Chưa rõ số token');
        box.append(paragraph(result + usage + ' · ' + job.commands + window.swarmLocale.text(' lệnh') + (job.failedCommands ? ' (' + job.failedCommands + window.swarmLocale.text(' mã thoát khác 0)') : ''), 'small'));
      } else box.append(paragraph(job.activity, 'hint'));
      nodes.push(box);
    }
    if (state.route) nodes.unshift(paragraph(state.route.reason, 'hint'));
    if (!state.turns.length && !state.jobs.length) nodes.push(paragraph(window.swarmLocale.text('Phiên này chưa có thông tin chi tiết từng lượt.')));
    modal(window.swarmLocale.text('Model và token từng lượt'), nodes);
  }
  $('usage').onclick = turnDetails;
  $('read-result').onclick = () => {
    const t = getTask(selected);
    if (!t?.evidence) return;
    const children = [paragraph(t.title), resultBox(window.swarmLocale.text('Kết quả v') + t.revision + ' · ' + nameOf(t.owner), t.evidence)];
    if (t.feedback) children.push(feedbackBox(t));
    modal(window.swarmLocale.text('Kết quả ') + t.id, children);
    dialog.classList.add('wide');
  };
  $('workspace').onclick = () => {
    if (state.run) return showGoal();
    const path = textField('input', state.workspace, window.swarmLocale.text('Đường dẫn tuyệt đối'), 4096);
    const picker = button(window.swarmLocale.text('Chọn thư mục…'), async () => {
      picker.disabled = true;
      if (await action('pick')) dialog.close();
      picker.disabled = false;
    }, 'compact', 'folder');
    const children = [labeled(window.swarmLocale.text('Đường dẫn tuyệt đối trên máy này'), path), picker];
    if (draft.length || $('goal').value.trim()) children.push(paragraph(window.swarmLocale.text('Đổi thư mục sẽ xóa mục tiêu và bản phân công chưa chạy.'), 'warning'));
    modal(window.swarmLocale.text('Thư mục làm việc'), children, window.swarmLocale.text('Dùng thư mục này'), () => path.value.trim() === state.workspace || action('workspace', {path: path.value.trim()}));
  };
  $('help').onclick = () => modal(window.swarmLocale.text('Cách làm việc với ORQEN'), [
    el('h3', window.swarmLocale.text("1. Chọn dự án và mục tiêu")),
    paragraph(window.swarmLocale.text("Nhấn đường dẫn trên thanh công cụ để chọn thư mục. Mô tả kết quả bạn cần và cách kiểm tra. Chọn số agent có thể chạy cùng lúc.")),
    el('h3', window.swarmLocale.text("2. Chia việc và duyệt chạy")),
    paragraph(window.swarmLocale.text("Hãy để Codex đề xuất kế hoạch hoặc tự giao việc. Với việc cần kết quả từ việc khác, mở “Không phụ thuộc” để chọn việc cần xong trước. Nếu bật sửa tệp, giao mỗi tệp cho một agent.")),
    el('h3', window.swarmLocale.text("3. Điều phối từng việc")),
    paragraph(window.swarmLocale.text("Chọn một việc để nhắn thêm chỉ dẫn, ngắt lượt hoặc xem kết quả. Tạm dừng sẽ ngừng giao việc mới. Ngắt tất cả sẽ dừng các lượt hiện tại. Cả hai đều cho phép tiếp tục.")),
    el('h3', window.swarmLocale.text("4. Duyệt và áp dụng")),
    paragraph(window.swarmLocale.text("Mở “Xem thay đổi” để đọc từng bản sửa. Khi chạy cô lập, chọn “Xem bản ghép” sau khi duyệt hết, kiểm tra kết quả rồi mới áp dụng. Để hoàn tác, tạo bản đảo và duyệt lại trước khi kết thúc. Phiên đã đóng chỉ dùng để xem lại.")),
    paragraph(window.swarmLocale.text("Tab Sơ đồ cho biết việc nào phải xong trước. Dùng phím mũi tên trái hoặc phải để chuyển tab, Ctrl + Enter để gửi và Esc để đóng hộp thoại.")),
    paragraph(window.swarmLocale.text("Các lượt lập kế hoạch, thực hiện, hỏi đáp và kiểm tra đều dùng hạn mức Codex. Đóng thẻ trình duyệt không tắt máy chủ. Dùng nút nguồn để tắt."), 'hint'),
  ]);
  $('quit').onclick = () => confirmAction(window.swarmLocale.text('Tắt máy chủ ORQEN?'), state.run ?
    window.swarmLocale.text('Phiên được giữ trong lịch sử của dự án. Để tiếp tục, mở lại ORQEN và chọn phiên từ lịch sử.') :
    window.swarmLocale.text('Mục tiêu và bản phân công chưa chạy sẽ mất khi tắt. Các phiên đã lưu vẫn nằm trong lịch sử.'), window.swarmLocale.text('Tắt máy chủ'), () => action('quit'));

  const held = t => ['conflict', 'held'].includes(t.integration);
  const blocked = t => held(t) || t.recoverable || ['changes', 'blocked'].includes(t.state) || t.manualReview;
  const needsAction = t => !getJob(t.id) && !t.retryPending && (blocked(t) || (t.state === 'review' && !state.autoReview));
  const complete = t => t?.state === 'done' && (!t.integration || t.integration === 'integrated');
  function priority() { return tasks().find(t => needsAction(t) && blocked(t)) || tasks().find(needsAction) || tasks().find(t => getJob(t.id)) || tasks().at(0); }
  function waiting(t) { return t.deps.filter(id => !complete(getTask(id))); }
  function obstacle(t) {
    if (t.conflicts?.length) return window.swarmLocale.text('Xung đột ở ') + t.conflicts.join(', ') + window.swarmLocale.text('. Yêu cầu sửa trên bản mới nhất.');
    if (t.recoverable) return window.swarmLocale.text('Còn thay đổi chưa lưu. Xem bản dở trước khi thử lại.');
    if (held(t)) return t.feedback || window.swarmLocale.text('Chưa thể ghép. Kiểm tra các tệp liên quan.');
    return t.feedback || t.reason || window.swarmLocale.text('Cần xem lại kết quả.');
  }
  function replan() {
    const proposal = state.proposal;
    const target = {runId: state.run.id, proposalId: proposal.id};
    const reject = button(window.swarmLocale.text('Từ chối'), async () => { if (await action('rejectReplan', target)) dialog.close(); }, 'danger');
    const cost = 'Dự kiến ' + proposal.estimatedTurns + window.swarmLocale.text(' lượt · thêm ') + proposal.additionalTurns + window.swarmLocale.text(' lượt so với kế hoạch cũ.');
    modal(window.swarmLocale.text('Điều chỉnh kế hoạch · ') + proposal.task + ' v' + proposal.revision, [
      paragraph(proposal.reason, 'warning'), paragraph(proposal.diff, 'prose'), paragraph(cost, 'hint'), paragraph(usageText(), 'mono')
    ], window.swarmLocale.text('Duyệt điều chỉnh'), () => action('approveReplan', target), 'primary', [reject]);
    const remaining = state.budget?.remainingTurns;
    if (remaining != null && remaining < proposal.estimatedTurns) {
      $('dialog-body').append(paragraph(window.swarmLocale.text('Không đủ lượt. Kiểm tra ngân sách trước khi duyệt đề xuất này.'), 'warning'));
      $('dialog-actions').querySelector('[type=submit]').disabled = true;
    }
  }
  function taskBadge(t) {
    const job = getJob(t.id);
    if (state.phase === 'closed' && t.state !== 'done') return badge('stopped');
    if (job?.mode === 'chat') return badge('chat');
    if (job?.mode === 'review') return badge('review', window.swarmLocale.text('Đang kiểm tra'));
    if (held(t)) return badge('blocked', t.integration === 'conflict' ? window.swarmLocale.text('Xung đột') : window.swarmLocale.text('Chưa ghép'));
    if (t.integration === 'integrated') return badge('done', window.swarmLocale.text('Đã ghép'));
    if (t.integration === 'pending' && t.state === 'done') return badge('review', window.swarmLocale.text('Chờ ghép'));
    if (t.retryPending && !job) return badge('queued', window.swarmLocale.text('Chờ chạy lại'));
    if (t.state === 'review' && state.autoReview && !t.manualReview) return badge('queued', window.swarmLocale.text('Chờ kiểm tra'));
    return badge(t.state);
  }
  function renderControls() {
    const {phase, jobs, run, integration, budget, proposal} = state;
    const closed = phase === 'closed';
    const paused = phase === 'paused';
    const actionable = tasks().filter(needsAction).sort((a,b) => Number(!!blocked(b)) - Number(!!blocked(a)));
    const id = {runId: run.id};
    $('add-task').hidden = closed || !!locked();
    $('add-task').disabled = tasks().length >= limit;
    $('add-task').title = window.swarmLocale.text('Tối đa ') + limit + window.swarmLocale.text(' việc mỗi phiên');
    if (!changed('controls', [phase, run.status, jobs.length, actionable, integration, state.write, budget?.reason, proposal])) return;
    const controls = $('controls');
    controls.replaceChildren();
    const phaseKey = closed ? run.status : phase;
    $('phase').textContent = label(states, phaseKey);
    $('phase').dataset.state = phaseKey;
    if (closed || phase === 'ready') controls.append(button(window.swarmLocale.text('Tải báo cáo'), report, '', 'download'));
    if (closed) {
      const fresh = button(window.swarmLocale.text('Phiên mới'), () => action('reset', id), 'primary', 'plus');
      fresh.disabled = !!jobs.length;
      const reuse = button(window.swarmLocale.text('Dùng lại kế hoạch'), () => action('reuse', id), '', 'copy');
      reuse.disabled = !!jobs.length;
      controls.append(button(window.swarmLocale.text('Tải bản phát lại'), replay, '', 'download'), reuse, fresh);
    } else if (phase === 'ready') {
      const pending = integration && !integration.applied && integration.base !== integration.tip;
      controls.append(button(window.swarmLocale.text('Kết thúc phiên'), () => confirmAction(window.swarmLocale.text('Kết thúc phiên?'), pending ?
        window.swarmLocale.text('Bản ghép chưa áp dụng vào dự án. Đóng phiên chỉ lưu kết quả để xem lại. Bạn sẽ không thể áp dụng từ phiên đã đóng.') :
        window.swarmLocale.text('Sau khi đóng phiên, bạn chỉ có thể xem lại kết quả. Nếu cần hoàn tác, hãy thực hiện trước khi kết thúc.'),
        window.swarmLocale.text('Kết thúc phiên'), () => action('finish', id), pending ? 'danger' : 'primary'), pending ? '' : 'primary', 'check'));
    } else {
      const pause = paused ? button(window.swarmLocale.text('Tiếp tục'), () => action('resume', id), 'primary', 'play') :
        button(window.swarmLocale.text('Tạm dừng'), () => action('pause', id), '', 'pause');
      pause.title = paused ? window.swarmLocale.text('Cho phép nhóm nhận việc tiếp') : window.swarmLocale.text('Ngừng giao việc mới và để lượt hiện tại chạy xong');
      controls.append(pause);
      if (jobs.length) controls.append(button(window.swarmLocale.text('Ngắt tất cả'), () => confirmAction(window.swarmLocale.text('Ngắt mọi lượt đang chạy?'),
        window.swarmLocale.text('ORQEN sẽ tạm dừng. Chọn Tiếp tục để thử lại các việc bị ngắt. Các thay đổi tệp vẫn được giữ.'),
        window.swarmLocale.text('Ngắt tất cả'), () => action('stop', id)), '', 'stop'));
      controls.append(button(window.swarmLocale.text('Hủy phiên'), () => confirmAction(window.swarmLocale.text('Hủy hẳn phiên này?'),
        window.swarmLocale.text('Các lượt sẽ dừng và phiên sẽ đóng vĩnh viễn. Các thay đổi trên đĩa vẫn được giữ. Để tiếp tục sau, chọn Tạm dừng hoặc Ngắt tất cả.'),
        window.swarmLocale.text('Hủy phiên'), () => action('cancel', id)), 'danger'));
    }
    const note = $('run-note');
    note.replaceChildren();
    const first = actionable[0];
    note.classList.toggle('attention', !!(budget?.reason || integration?.error || (first && blocked(first))));
    if (!closed && budget?.reason) note.append(el('strong', budget.reason), button(window.swarmLocale.text('Ngân sách'), settings, 'compact'));
    if (!closed && integration?.error) note.append(el('strong', integration.error));
    if (!closed && first) {
      const reason = blocked(first) ? first.id + ' · ' + obstacle(first) : actionable.length + window.swarmLocale.text(' việc cần duyệt.');
      const summary = el('span', reason, 'reason');
      summary.title = reason;
      note.append(summary, button('Xem ' + first.id, () => chooseTask(first.id, true), 'compact', 'next'));
    }
    if (!closed && proposal) note.append(command('proposal', window.swarmLocale.text('Xem đề xuất điều chỉnh'), replan, 'compact', 'branch'));
    if (paused) note.append(el('span', jobs.length ? window.swarmLocale.text('Tạm ngừng giao việc mới. Lượt hiện tại vẫn có thể chạy.') : window.swarmLocale.text('Nhóm đã tạm dừng. Chọn Tiếp tục để giao việc mới.')));
    if (phase === 'ready' && integration) {
      const noun = integration.rollback ? window.swarmLocale.text('Bản hoàn tác') : window.swarmLocale.text('Bản ghép');
      const status = integration.applied ? window.swarmLocale.text('đã áp dụng') : integration.verified ? window.swarmLocale.text('đã kiểm tra') : window.swarmLocale.text('chưa áp dụng');
      note.append(el('strong', noun + ' ' + status + ' · ' + Object.keys(integration.files || {}).length + window.swarmLocale.text(' tệp')),
        command('merge-preview', window.swarmLocale.text('Xem bản ghép'), preview, 'compact', 'code'));
      if (!state.write && !closed) note.append(button(window.swarmLocale.text('Đổi quyền sửa tệp'), settings, 'compact'));
      if (state.write && integration.applied && !integration.rollback) note.append(command('rollback', window.swarmLocale.text('Hoàn tác'), rollback, 'compact', 'history'));
    } else if (phase === 'ready') {
      note.append(el('span', window.swarmLocale.text('Đã duyệt mọi việc. Bạn có thể hỏi thêm, yêu cầu sửa hoặc kết thúc phiên.')));
    }
    if (closed && jobs.length) note.append(el('span', window.swarmLocale.text('Đang chờ các lượt dừng hẳn…')));
    note.hidden = !note.childElementCount;
  }
  function clearFilters() { $('status-filter').value = $('owner-filter').value = ''; }
  function filteredTasks() {
    const status = $('status-filter').value, owner = $('owner-filter').value;
    return tasks().filter(t => (!owner || t.owner === owner) &&
      (!status || (status === 'action' ? needsAction(t) : status === t.state)));
  }
  function taskButton(t) {
    const b = button('', () => chooseTask(t.id), 'task');
    b.value = t.id;
    b.setAttribute('aria-pressed', String(selected === t.id));
    b.append(line(el('span', t.id, 'mono'), taskBadge(t), el('span', nameOf(t.owner), 'owner mono')),
      el('span', t.title, 'title'));
    const deps = waiting(t);
    if (deps.length) b.append(el('span', window.swarmLocale.text('Chờ ') + deps.join(', '), 'waiting'));
    const item = el('li');
    item.append(b);
    return item;
  }
  function renderQueue() {
    const names = state.run.members.filter(m => m.role === 'worker').map(m => m.name);
    if (changed('owners', names)) {
      $('owner-filter').replaceChildren(new Option(window.swarmLocale.text('Mọi agent'), ''), ...names.map(n => new Option(nameOf(n), n)));
    }
    const list = $('task-list');
    const shown = filteredTasks();
    if (changed('queue', [state.phase, state.autoReview, shown.map(t => [t.id, t.title, t.state, t.integration, t.retryPending, t.manualReview, t.owner, waiting(t), getJob(t.id)?.mode])])) {
      const focus = list.contains(document.activeElement) ? document.activeElement.value : null;
      list.replaceChildren(...shown.map(taskButton));
      if (!shown.length) {
        const none = el('li', window.swarmLocale.text('Không có việc phù hợp.'), 'empty');
        none.append(button(window.swarmLocale.text('Xóa bộ lọc'), () => { clearFilters(); renderQueue(); }, 'compact'));
        list.append(none);
      }
      if (focus) all('.task').find(b => b.value === focus)?.focus({preventScroll: true});
    }
    for (const b of all('.task')) b.setAttribute('aria-pressed', String(selected === b.value));
  }
  function chooseTask(id, clear = false) {
    if (!getTask(id)) return;
    selected = id;
    $('feed-filter').value = '';
    if (clear) clearFilters();
    renderQueue();
    switchTab('thread', true);
    if (clear) $('task-list').querySelector('[aria-pressed=true]')?.scrollIntoView({block: 'nearest'});
    if (clear) $('task-title').focus({preventScroll: true});
    if (compact.matches) $('detail').scrollIntoView({block: 'start'});
  }
  function switchTab(next, jump = false) {
    tab = next;
    for (const b of all('[data-tab]')) {
      const active = b.dataset.tab === tab;
      b.setAttribute('aria-pressed', String(active));
      $(b.dataset.tab).hidden = !active;
    }
    if (tab === 'thread') renderThread(jump);
    if (tab === 'graph') renderGraph();
    if (tab === 'people') renderPeople();
    if (tab === 'files') renderFiles();
    if (tab === 'log') renderLog();
  }
  function filterQueue() {
    const list = filteredTasks();
    if (list.length && !list.some(t => t.id === selected)) {
      selected = list[0].id;
      switchTab('thread', true);
    }
    renderQueue();
  }
  $('status-filter').onchange = $('owner-filter').onchange = filterQueue;
  $('team-link').onclick = () => {
    switchTab('people');
    if (compact.matches) $('detail').scrollIntoView({block: 'start'});
  };
  for (const trigger of all('[data-tab]')) trigger.onclick = () => switchTab(trigger.dataset.tab);
  $('tabs').onkeydown = event => {
    const tabs = all('[data-tab]'), i = tabs.indexOf(event.target);
    const dest = {ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: -1}[event.key];
    if (dest == null) return;
    event.preventDefault();
    const next = tabs.at(dest % tabs.length);
    next.focus();
    switchTab(next.dataset.tab);
  };
  function renderRun() {
    const {goal, run, parallel, jobs, files, usage, write, autoReview} = state;
    if (!getTask(selected)) selected = priority()?.id || '';
    $('objective').textContent = goal || run.title;
    $('run-id').textContent = '#' + run.id;
    $('access').textContent = write ? state.mode === 'isolated' ? window.swarmLocale.text('Cô lập Git') : window.swarmLocale.text('Ghi trực tiếp') : window.swarmLocale.text('Chỉ đọc');
    $('access').disabled = state.phase === 'closed';
    $('access').title = state.phase === 'closed' ? window.swarmLocale.text('Quyền của phiên') : window.swarmLocale.text('Cài đặt quyền, ngân sách và chế độ kiểm tra');
    const n = tasks().filter(complete).length;
    $('completion').max = tasks().length || 1;
    $('completion').value = n;
    $('progress').textContent = n + '/' + tasks().length;
    $('active-count').textContent = jobs.length + '/' + parallel + window.swarmLocale.text(' lượt đang chạy');
    $('file-count').textContent = files.length;
    $('policy').textContent = (state.route ? 'Auto · ' : '') + (autoReview ? (state.autoRepair ? window.swarmLocale.text('Tự kiểm tra và sửa một lần') : window.swarmLocale.text('Codex tự kiểm tra')) : window.swarmLocale.text('Bạn duyệt kết quả')) + ' · ' + $('access').textContent;
    $('usage').textContent = usageText();
    $('usage').title = window.swarmLocale.text('Xem chi tiết từng lượt. Trong đó ') + num.format(usage.cached || 0) + window.swarmLocale.text(' token đầu vào đã được lưu trong bộ nhớ đệm.');
    renderControls();
    renderQueue();
    switchTab(tab);
  }


  function taskLink(id, text = id) {
    const link = button(text, () => chooseTask(id, true), 'compact link');
    link.title = getTask(id)?.title || id;
    return link;
  }
  function editTask(t) {
    const target = params(t);
    const notes = textField('textarea', '', window.swarmLocale.text('Nêu rõ điểm cần sửa và cách kiểm tra'));
    notes.rows = 5;
    const children = [paragraph(t.title), labeled(window.swarmLocale.text('Yêu cầu gửi đến ') + nameOf(t.owner), notes)];
    if (held(t)) children.push(paragraph(obstacle(t), 'warning'));
    const affected = new Set([t.id]);
    if (t.state === 'done') {
      for (let step = 0; step < tasks().length; step++) {
        for (const row of tasks()) if (row.deps.some(id => affected.has(id))) affected.add(row.id);
      }
      affected.delete(t.id);
      if (affected.size) children.push(paragraph(window.swarmLocale.text('Các việc phụ thuộc sẽ phải chạy lại. Kiểm tra ') + [...affected].join(', ') + window.swarmLocale.text(' trước khi gửi.'), 'warning'));
    }
    if (state.phase === 'paused') children.push(paragraph(window.swarmLocale.text('Việc được xếp hàng tới khi bạn tiếp tục phiên.'), 'hint'));
    modal(window.swarmLocale.text('Yêu cầu sửa ') + t.id + ' · v' + t.revision, children, window.swarmLocale.text('Gửi yêu cầu sửa'), () => action('changes', {...target, text: notes.value.trim()}));
  }
  function recover(t) {
    const target = params(t);
    const files = textField('textarea', (t.scope || []).join('\n'), window.swarmLocale.text('Tệp cần khôi phục'));
    modal(window.swarmLocale.text('Khôi phục bản dở · ') + t.id, [
      paragraph(window.swarmLocale.text('Kiểm tra thư mục được giữ lại. Chọn những tệp cần đưa vào bản chờ duyệt, mỗi dòng một đường dẫn tương đối.')),
      paragraph(t.recoveryPath, 'mono'), copyButton(t.recoveryPath, window.swarmLocale.text('Sao chép đường dẫn')),
      labeled(window.swarmLocale.text('Tệp cần khôi phục'), files), paragraph(window.swarmLocale.text('Thử lại sẽ chạy lượt mới trên bản riêng khác.'), 'hint')
    ], window.swarmLocale.text('Đưa vào chờ duyệt'), () => action('recover', {...target, files: paths(files)}));
  }
  $('add-task').onclick = () => {
    const options = state.run.members.filter(m => m.role === 'worker').map(m => m.name);
    const owner = selectOwner(options, options.find(name => !state.jobs.some(job => job.agent === name)));
    const title = textField('input', '', window.swarmLocale.text('Tên việc'), 180);
    const brief = textField('textarea', '', window.swarmLocale.text('Phạm vi, đầu ra và cách kiểm tra'));
    const deps = dependencyPicker(tasks(), []);
    const runId = state.run.id;
    const children = [labeled(window.swarmLocale.text('Tên việc'), title), labeled(window.swarmLocale.text('Yêu cầu'), brief), labeled('Giao cho', owner), deps,
      paragraph(state.phase === 'paused' ? window.swarmLocale.text('Việc mới sẽ chờ đến khi bạn tiếp tục phiên.') :
        window.swarmLocale.text('Việc mới có thể chạy ngay nếu agent rảnh và các việc phụ thuộc đã được duyệt.'), 'hint')];
    const row = {};
    if (state.integration) children.push(scopeField(row, window.swarmLocale.text('việc mới')));
    modal(window.swarmLocale.text('Thêm việc'), children, window.swarmLocale.text('Giao việc'), () => action('add', {runId, title: title.value.trim(),
      brief: brief.value.trim(), owner: owner.value, deps: selectedDeps(deps), scope: row.scope}));
  };
  function renderThread(jump) {
    const t = getTask(selected);
    if (!t) return;
    const job = getJob(t.id);
    const closed = state.phase === 'closed';
    const target = params(t);
    const newTask = changed('selection', t.id);
    $('read-result').hidden = !t.evidence;
    if (newTask) {
      $('assignment').open = false;
      $('message').value = drafts.get(t.id) || '';
    }
    if (changed('identity', [t.id, t.skill, t.focus, t.title, t.brief, t.deps, waiting(t), t.owner, t.revision, t.state, t.integration, t.scope, t.retryPending, t.manualReview, job?.mode, closed, state.autoReview])) {
      const deps = $('dependencies');
      $('task-title').textContent = t.title;
      $('identity').replaceChildren(el('span', t.id, 'mono'), taskBadge(t), el('span', nameOf(t.owner), 'mono'));
      if (t.readOnly) $('identity').append(badge('review', window.swarmLocale.text('Chỉ đọc')));
      if (t.skill) $('identity').append(el('span', t.skill, 'mono'));
      if (t.focus) $('identity').append(el('span', t.focus, 'mono'));
      if (t.revision) $('identity').append(el('span', 'v' + t.revision, 'mono'));
      $('brief').textContent = t.brief + (t.scope?.length ? '\n\nPhạm vi · ' + t.scope.join(', ') : '');
      deps.replaceChildren();
      if (t.deps.length) {
        deps.append(el('span', window.swarmLocale.text('Phụ thuộc'), 'small'));
        for (const id of t.deps) deps.append(taskLink(id, id + (complete(getTask(id)) ? ' ✓' : '')));
      }
    }
    const active = $('activity');
    if (changed('activity', [t.id, job, closed])) {
      active.hidden = !job;
      active.replaceChildren();
      if (job) {
        const text = el('span', job.activity, 'activity-text');
        text.title = job.activity;
        active.append(el('strong', nameOf(job.agent) + ' · ' + label(modes, job.mode) + (job.model ? ' · ' + job.model : ''), 'busy'), text);
        if (!closed) active.append(button(window.swarmLocale.text('Ngắt lượt'), () => confirmAction(window.swarmLocale.text('Ngắt lượt ') + t.id + '?',
          window.swarmLocale.text('Chỉ ngắt lượt của ') + nameOf(job.agent) + window.swarmLocale.text('. Các việc khác vẫn tiếp tục. Tệp đã sửa được giữ nguyên.'),
          window.swarmLocale.text('Ngắt lượt'), () => action('interrupt', target)), 'compact', 'stop'));
      }
    }
    const actions = $('decisions');
    if (changed('decisions', [target, job?.mode, t.state, t.integration, t.recoverable, t.recoveryPath, t.retryPending, t.manualReview, closed, state.write, state.autoReview, state.phase, locked()])) {
      actions.replaceChildren();
      if ((state.write && !t.readOnly) || t.commit || t.excluded?.length || state.files.some(f => f.task === t.id)) actions.append(diffButton(t));
      if (!job && !closed && !locked()) {
        if (t.recoverable) actions.append(command('recover', window.swarmLocale.text('Xem bản dở'), () => recover(t), 'compact', 'history'));
        if (t.integration === 'held') actions.append(button(window.swarmLocale.text('Thử ghép lại'), () => action('integrate', target), 'primary', 'branch'));
        if (!state.write && !t.readOnly && t.state === 'blocked') actions.append(button(window.swarmLocale.text('Đổi quyền sửa tệp'), settings, 'compact'));
        if (t.state === 'review' || t.state === 'done' || held(t)) {
          actions.append(button(window.swarmLocale.text('Yêu cầu sửa'), () => editTask(t), '', 'edit'));
          if (t.state === 'review' && !held(t)) actions.append(button(window.swarmLocale.text('Duyệt kết quả'), () => action('accept', target), 'primary', 'check'));
        }
        if (!held(t) && ((!t.retryPending && ['changes', 'blocked'].includes(t.state)) || (t.state === 'review' && t.manualReview && state.autoReview))) {
          actions.append(button(t.state === 'review' ? window.swarmLocale.text('Kiểm tra lại') : window.swarmLocale.text('Thử lại'), async () => {
            if (await action('retry', target)) announce(state.phase === 'paused' ? window.swarmLocale.text('Đã xếp hàng. Chọn Tiếp tục để chạy.') : window.swarmLocale.text('Đã yêu cầu thử lại.'));
          }, t.state === 'review' ? '' : 'primary', 'play'));
        }
      }
      actions.hidden = !actions.childElementCount;
    }
    $('message-form').hidden = closed;
    const question = ['done', 'review'].includes(t.state);
    const reviewer = job?.mode === 'review';
    $('message').disabled = reviewer;
    $('message').placeholder = reviewer ? window.swarmLocale.text('Đang kiểm tra độc lập…') : (question ? window.swarmLocale.text('Hỏi thêm ') : window.swarmLocale.text('Nhắn cho ')) + nameOf(t.owner) + window.swarmLocale.text(' về ') + t.id + '…';
    $('message-note').textContent = reviewer ? window.swarmLocale.text('Chờ kiểm tra xong để nhắn cho agent.') :
      question ? window.swarmLocale.text('Hỏi đáp ở chế độ chỉ đọc.') + (locked() ? '' : window.swarmLocale.text(' Chọn Yêu cầu sửa để giao lại.')) : job ?
      window.swarmLocale.text('Chỉ dẫn được chuyển đến lượt đang chạy.') : window.swarmLocale.text('Chỉ dẫn được lưu cho lượt thực hiện tiếp theo.');
    updateSend();
    renderFeed(t, newTask || jump);
  }
  function updateSend() { $('send').disabled = !$('message').value.trim() || $('message').disabled || sending; }
  $('message').oninput = () => {
    drafts.set(selected, $('message').value);
    updateSend();
  };
  $('message').onkeydown = e => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'Enter' && !e.isComposing) {
      e.preventDefault();
      if (!$('send').disabled) $('message-form').requestSubmit();
    }
  };
  $('message-form').onsubmit = async e => {
    e.preventDefault();
    const t = getTask(selected), input = $('message'), value = input.value;
    if (!t || !value.trim() || input.disabled || sending) return;
    const target = params(t);
    $('send').disabled = true;
    if (await action('message', {...target, text: value.trim()})) {
      if (drafts.get(t.id) === value) drafts.delete(t.id);
      if (selected === t.id && input.value === value) {
        input.value = '';
        input.focus({preventScroll: true});
        jumpToEnd();
      }
    }
    updateSend();
  };
  function eventNode(post, log = false) {
    const who = post.author;
    const own = who === 'coordinator' && post.kind === 'message' && !post.system;
    const node = el('article', null, own ? 'entry mine' : 'entry');
    const date = new Date(post.time);
    const stamp = el('time', isNaN(+date) ? post.time : timeFormat.format(date));
    stamp.dateTime = post.time;
    stamp.title = date.toLocaleString('vi-VN');
    const meta = line(el('strong', own ? window.swarmLocale.text('Bạn') : nameOf(who)));
    meta.classList.add('meta');
    if (post.to?.length && (log || post.peer || own)) meta.append(el('span', '→ ' + post.to.map(nameOf).join(', ')));
    if (log && post.task) meta.append(taskLink(post.task));
    if (log) meta.append(el('span', label(labels, post.op || post.kind)), el('span', '#' + post.seq, 'mono'));
    if (post.delivery) meta.append(el('span', label({queued: window.swarmLocale.text('Đã xếp hàng'), included: window.swarmLocale.text('Đã thêm vào yêu cầu'), pending: window.swarmLocale.text('Đã chuyển, chờ xác nhận'),
      sent: window.swarmLocale.text('Codex đã nhận'), saved: window.swarmLocale.text('Đã lưu, chưa xác nhận')}, post.delivery)));
    if (post.question) meta.append(el('span', window.swarmLocale.text('Hỏi thêm')));
    meta.append(stamp);
    node.append(meta, paragraph(post.text, 'prose'));
    return node;
  }
  function resultBox(heading, text, kind = '') {
    const box = el('article', null, 'result ' + kind);
    const head = line(el('h3', heading), copyButton(text));
    head.classList.add('between');
    box.append(head, paragraph(text, 'prose'));
    return box;
  }
  $('feed-filter').onchange = () => renderFeed(getTask(selected), true);
  function filteredFeed(t, filter, posts) {
    if (filter === 'group') {
      return posts.filter(p => p.kind === 'message' && (!p.system || p.peer)).map(post => eventNode(post));
    }
    return (state.decisions || []).filter(d => [t.id, t.owner, 'project'].includes(d.scope)).map(d => {
      const meta = ['#' + d.seq, nameOf(d.source), d.scope, 'v' + d.revision];
      if (d.supersedes) meta.push('thay #' + d.supersedes);
      const row = el('article', null, 'entry');
      row.append(paragraph(meta.join(' · '), 'meta'), paragraph(d.text, 'prose'));
      return row;
    });
  }
  function renderFeed(t, jump) {
    const feed = $('feed');
    const posts = state.run.posts.filter(p => (p.task === t.id || p.target_task === t.id));
    const filter = $('feed-filter').value;
    const dirty = changed('feed', [t, posts, waiting(t), state.phase, filter, filter && state.decisions]);
    if (!dirty && !jump) return;
    const oldTop = feed.scrollTop, follow = feed.scrollHeight - oldTop - feed.clientHeight < 42;
    if (filter) {
      const rows = filteredFeed(t, filter, posts);
      const empty = filter === 'group' ? window.swarmLocale.text('Chưa có trao đổi của nhóm về việc này.') : window.swarmLocale.text('Chưa ghi nhận quyết định cho việc này.');
      feed.replaceChildren(...(rows.length ? rows : [paragraph(empty, 'empty')]));
      feed.scrollTop = jump || follow ? feed.scrollHeight : oldTop;
      return updateJump();
    }
    const parts = [];
    let evidenceShown = false, feedbackShown = false;
    for (const p of posts) {
      if (p.op === 'submit' && p.revision === t.revision && t.evidence) {
        parts.push(resultBox(window.swarmLocale.text('Kết quả v') + t.revision + ' · ' + nameOf(t.owner), t.evidence));
        evidenceShown = true;
      } else if (t.feedback && (p.text === t.feedback || p.text === t.id + ' · ' + t.feedback) && !feedbackShown) {
        parts.push(feedbackBox(t));
        feedbackShown = true;
      } else if (p.kind === 'message' || ['submit', 'changes', 'reopen', 'block'].includes(p.op)) {
        parts.push(eventNode(p));
      }
    }
    if (t.evidence && !evidenceShown) parts.push(resultBox(window.swarmLocale.text('Kết quả v') + t.revision + ' · ' + nameOf(t.owner), t.evidence));
    if (t.reviewResult) {
      const review = t.reviewResult;
      const details = [window.swarmLocale.text('Trạng thái') + ' · ' + resultStatus(review.status)];
      if (review.reviewer) details.push(window.swarmLocale.text('Người duyệt · ') + nameOf(review.reviewer));
      if (review.reason) details.push(window.swarmLocale.text(review.reason));
      for (const criterion of review.criteria || []) {
        details.push(criterion.id + ' · ' + resultStatus(criterion.status) + ' · ' + criterion.text);
        if (criterion.evidence) details.push(window.swarmLocale.text('bằng chứng · ') + criterion.evidence);
      }
      parts.push(resultBox(window.swarmLocale.text('Kết quả duyệt'), details.join('\n'),
        review.status === 'failed' ? 'issue' : review.status === 'unverified' ? 'feedback' : ''));
    }
    if (t.feedback && !feedbackShown) parts.push(feedbackBox(t));
    if (held(t) || t.recoverable) parts.push(paragraph(obstacle(t), 'warning'));
    if (t.excluded?.length) parts.push(paragraph(window.swarmLocale.text('Tệp bị loại khỏi bản ghép · ') + t.excluded.join(', '), 'warning'));
    if (!parts.length) {
      const deps = waiting(t);
      const text = state.phase === 'closed' ? window.swarmLocale.text('Chưa có kết quả cho việc này.') :
        deps.length ? window.swarmLocale.text('Đang chờ duyệt ') + deps.join(', ') + '.' : t.state === 'working' ?
        window.swarmLocale.text('Agent đang thực hiện yêu cầu. Bạn có thể gửi thêm chỉ dẫn bên dưới.') : window.swarmLocale.text('Chưa có trao đổi. Bạn có thể bổ sung chỉ dẫn trước khi agent bắt đầu.');
      parts.push(paragraph(text, 'empty'));
    }
    feed.replaceChildren(...parts);
    if (jump || follow) {
      const report = feed.querySelector('.result');
      if (report && (jump || report.clientHeight > feed.clientHeight) && parts.at(-1) === report) {
        feed.scrollTop = report.offsetTop - feed.offsetTop;
      } else feed.scrollTop = feed.scrollHeight;
    } else feed.scrollTop = oldTop;
    updateJump();
  }
  function feedbackBox(t) {
    const heading = t.state === 'blocked' ? window.swarmLocale.text('Lý do bị chặn') : t.state === 'changes' ? window.swarmLocale.text('Cần sửa') : window.swarmLocale.text('Nhận xét');
    return resultBox(heading, t.feedback, ['blocked', 'changes'].includes(t.state) ? 'issue' : 'feedback');
  }
  function updateJump() {
    const f = $('feed');
    $('jump').hidden = f.scrollHeight - f.scrollTop - f.clientHeight < 58;
  }
  function jumpToEnd() { $('feed').scrollTop = $('feed').scrollHeight; updateJump(); }
  $('jump').onclick = jumpToEnd;
  $('feed').onscroll = updateJump;


  function renderGraph() {
    const rows = tasks();
    if (!changed('graph', [state.phase, state.autoReview, rows, state.jobs.map(j => [j.task, j.mode])])) return;
    const pane = $('graph');
    const chart = el('ol', null, 'routes');
    chart.setAttribute('aria-label', window.swarmLocale.text('Việc cần xong trước và việc phụ thuộc'));
    for (const t of rows) {
      const route = el('li');
      route.dataset.task = t.id;
      const parents = line(...t.deps.map(id => taskLink(id, id + (complete(getTask(id)) ? ' ✓' : ''))));
      if (!t.deps.length) parents.append(el('span', window.swarmLocale.text('Bắt đầu'), 'small'));
      const node = button('', () => chooseTask(t.id, true), 'route-node');
      node.append(line(el('span', t.id, 'mono'), taskBadge(t)), el('span', t.title));
      if (blocked(t)) node.append(el('span', obstacle(t), 'small'));
      route.append(parents, icon('next'), node);
      chart.append(route);
    }
    pane.replaceChildren(el('h2', window.swarmLocale.text('Sơ đồ phụ thuộc')), paragraph(window.swarmLocale.text('Các việc bên trái phải hoàn tất trước việc bên phải. Chọn một việc để mở trao đổi.'), 'hint'), chart);
  }
  function renderPeople() {
    const {run, jobs} = state;
    if (!changed('people', [run.members, jobs, state.turns, tasks().map(t => [t.owner, t.state, t.title])])) return;
    const pane = $('people');
    pane.replaceChildren(el('h2', window.swarmLocale.text('Thành viên')), paragraph(state.phase === 'closed' ? window.swarmLocale.text('Chọn một việc để xem lại trao đổi.') : window.swarmLocale.text('Chọn một việc để xem trao đổi và gửi chỉ dẫn.'), 'hint'));
    for (const member of run.members) {
      const box = el('article', null, 'person');
      const job = jobs.find(j => j.agent === member.name);
      const work = tasks().filter(t => t.owner === member.name || t.reviewer === member.name);
      const body = el('div');
      const status = job ? badge('working', label(modes, job.mode) + ' ' + job.task) : badge(member.state);
      const initial = member.name.startsWith('agent-') ? 'A' + member.name.slice(6) : member.name.slice(0, 2).toUpperCase();
      body.append(line(el('strong', nameOf(member.name)), el('span', label(roles, member.role), 'small'), status));
      const recent = job || [...state.turns].reverse().find(turn => turn.agent === member.name);
      if (recent?.model) body.append(paragraph(modelName(recent), 'mono'));
      const turns = state.turns.filter(turn => turn.agent === member.name);
      const known = turns.filter(usageKnown);
      const tokens = known.reduce((total, turn) => total + turn.usage.input + turn.usage.output, 0);
      const unknown = turns.length - known.length;
      body.append(paragraph(turns.length + window.swarmLocale.text(' lượt đã kết thúc · ') + tokenText(tokens, unknown), 'small'));
      if (job || !work.length || member.role !== 'worker') body.append(paragraph(job?.activity || member.brief, 'hint'));
      if (work.length) body.append(line(...work.map(t => taskLink(t.id, t.id + ' · ' + t.title))));
      box.append(el('div', initial, 'avatar'), body);
      pane.append(box);
    }
  }
  const changeKinds = {reported: window.swarmLocale.text('Agent báo cáo'), add: window.swarmLocale.text('Đã tạo'), update: window.swarmLocale.text('Đã sửa'), delete: window.swarmLocale.text('Đã xóa')};
  function branchInfo(info) {
    return paragraph(info.branch + ' · ' + info.tip, 'mono');
  }
  function verify(info) {
    const method = el('select');
    method.add(new Option(window.swarmLocale.text('Chạy unittest trên bản ghép'), 'unittest'));
    method.add(new Option(window.swarmLocale.text('Tôi đã tự kiểm tra bản ghép'), 'manual'));
    const hint = paragraph('', 'warning');
    const target = {runId: state.run.id, tip: info.tip};
    modal(window.swarmLocale.text('Kiểm tra bản ghép'), [branchInfo(info), labeled(window.swarmLocale.text('Cách kiểm tra'), method), hint], window.swarmLocale.text('Chạy unittest'),
      () => action('verify', {...target, check: method.value, confirmed: true}));
    method.onchange = () => {
      const manual = method.value === 'manual';
      hint.textContent = manual ? window.swarmLocale.text('Chỉ xác nhận nếu bạn đã kiểm tra đúng commit trên và kết quả đạt yêu cầu.') :
        window.swarmLocale.text('unittest sẽ chạy mã của dự án trên máy này. Chỉ tiếp tục nếu bạn tin cậy mã trong bản ghép.');
      $('dialog-actions').querySelector('[type=submit]').textContent = manual ? window.swarmLocale.text('Xác nhận đã kiểm tra') : window.swarmLocale.text('Chạy unittest');
    };
    method.onchange();
  }
  function apply(info) {
    const target = {runId: state.run.id, tip: info.tip, confirmed: true};
    const title = info.rollback ? window.swarmLocale.text('Áp dụng bản hoàn tác?') : window.swarmLocale.text('Áp dụng vào dự án?');
    modal(title, [paragraph(state.workspace, 'mono'),
      paragraph(window.swarmLocale.text('Git sẽ cập nhật nhánh hiện tại đến commit đã kiểm tra. Thao tác sẽ dừng nếu dự án đã thay đổi.')),
      branchInfo(info)], window.swarmLocale.text('Xác nhận áp dụng'), () => action('apply', target));
  }
  function rollback() {
    const info = state.integration;
    const target = {runId: state.run.id, tip: info.tip};
    const choice = el('select');
    choice.add(new Option(window.swarmLocale.text('Toàn bộ bản ghép'), ''));
    for (const id of info.undoable || []) choice.add(new Option(id + ' · ' + getTask(id)?.title, id));
    modal(window.swarmLocale.text('Tạo bản hoàn tác?'), [branchInfo(info), labeled(window.swarmLocale.text('Phạm vi hoàn tác'), choice),
      paragraph(window.swarmLocale.text('ORQEN sẽ tạo commit đảo trên nhánh riêng. Bạn cần xem, kiểm tra và áp dụng bản hoàn tác để cập nhật dự án.'))],
      window.swarmLocale.text('Tạo bản hoàn tác'), () => action('rollback', {...target, task: choice.value || undefined}));
  }
  function preview() {
    const info = state.integration;
    const list = el('ul', null, 'change-list');
    for (const [path, kind] of Object.entries(info.files || {})) {
      const row = el('li');
      row.append(el('span', label(changeKinds, kind), 'small'), el('span', path, 'mono'));
      list.append(row);
    }
    const verification = info.verification || {status: info.verified ? 'passed' : 'not_run'};
    const status = info.applied ? window.swarmLocale.text('Đã áp dụng') :
      info.check === 'manual' && info.verified ? window.swarmLocale.text('Bạn đã kiểm tra') :
      resultStatus(verification.status);
    const children = [branchInfo(info), paragraph(status + ' · ' + list.childElementCount + window.swarmLocale.text(' tệp')), list];
    const details = [window.swarmLocale.text('Baseline · ') + resultStatus(verification.baseline?.status || 'not_run')];
    if (verification.kind) details.push(window.swarmLocale.text('Loại · ') + verification.kind);
    if (verification.project_id) details.push(window.swarmLocale.text('Project ID · ') + verification.project_id);
    if (verification.check_id) details.push(window.swarmLocale.text('Check ID · ') + verification.check_id);
    if (verification.scope) details.push(window.swarmLocale.text('Phạm vi · ') + verification.scope);
    if (verification.exit_code !== null && verification.exit_code !== undefined) details.push(window.swarmLocale.text('Exit code · ') + verification.exit_code);
    if (verification.elapsed_seconds !== null && verification.elapsed_seconds !== undefined) details.push(window.swarmLocale.text('Thời lượng · ') + verification.elapsed_seconds + ' s');
    if (verification.counts) {
      const counts = verification.counts;
      details.push(window.swarmLocale.text('Test · ') + window.swarmLocale.text('đã chạy · ') + (counts.tests_run || 0) +
        ' · ' + window.swarmLocale.text('bỏ qua · ') + (counts.tests_skipped || 0) +
        ' · ' + window.swarmLocale.text('thất bại · ') + (counts.failures || 0) +
        ' · ' + window.swarmLocale.text('lỗi · ') + (counts.errors || 0));
    }
    children.push(resultBox(window.swarmLocale.text('Chi tiết kiểm tra'), details.join('\n'),
      verification.status === 'failed' || verification.status === 'timeout' ? 'issue' : ''));
    if (!state.write && state.phase === 'ready') children.push(paragraph(window.swarmLocale.text('Bật quyền sửa tệp để kiểm tra và áp dụng bản ghép.'), 'warning'));
    if (info.error) children.push(paragraph(info.error, 'warning'));
    const title = info.rollback ? window.swarmLocale.text('Bản hoàn tác') : window.swarmLocale.text('Bản ghép của phiên');
    openDiff('combined', title, children, () => {
      if (!state.write || state.phase !== 'ready' || info.applied || state.integration?.tip !== info.tip) return;
      const next = info.verified ? command('apply', window.swarmLocale.text('Áp dụng vào dự án'), () => apply(info), 'primary', 'check') :
        command('verify', window.swarmLocale.text('Kiểm tra bản ghép'), () => verify(info), 'primary', 'check');
      $('dialog-actions').append(next);
    });
  }
  function diffButton(t) {
    return button(window.swarmLocale.text('Xem thay đổi'), () => {
      const children = [paragraph(t.title)];
      if (t.commit) children.push(paragraph('v' + t.revision + ' · ' + t.commit, 'mono'));
      if (held(t)) children.push(paragraph(obstacle(t), 'warning'));
      if (t.excluded?.length) children.push(paragraph(window.swarmLocale.text('Tệp bị loại khỏi bản ghép · ') + t.excluded.join(', '), 'warning'));
      openDiff(t.id, window.swarmLocale.text('Thay đổi của ') + t.id, children);
    }, 'compact', 'code');
  }
  async function openDiff(task, title, children, onLoaded) {
    const runId = state.run.id;
    const pre = el('pre', window.swarmLocale.text('Đang tải thay đổi…'), 'diff');
    pre.tabIndex = 0;
    modal(title, [...children, pre]);
    dialog.classList.add('wide');
    const key = modalGeneration;
    try {
      const result = await request('/api/diff?' + new URLSearchParams({task, runId}));
      if (key !== modalGeneration) return;
      if (!result.diff) {
        pre.textContent = window.swarmLocale.text('Chưa ghi nhận thay đổi nào.');
        return;
      }
      const lines = result.diff.split('\n');
      if (lines.length > 5000) pre.textContent = result.diff;
      else pre.replaceChildren(...lines.map(s => el('span', s || ' ', s[0] === '+' ? 'added' : s[0] === '-' ? 'removed' : '')));
      $('dialog-actions').append(copyButton(result.diff, window.swarmLocale.text('Sao chép thay đổi')));
      onLoaded?.();
    } catch (error) {
      if (key === modalGeneration) pre.textContent = error.message;
    }
  }
  function renderFiles() {
    const pane = $('files');
    if (!changed('files', [state.write, state.files, state.integration, tasks().map(t => [t.commit, t.excluded, t.conflicts])])) return;
    pane.replaceChildren(el('h2', window.swarmLocale.text('Tệp của phiên')), paragraph(state.workspace, 'mono'));
    if (state.integration) {
      pane.append(branchInfo(state.integration), button(window.swarmLocale.text('Xem bản ghép'), preview, 'compact', 'code'));
      for (const task of tasks()) {
        if (held(task)) pane.append(line(taskLink(task.id), paragraph(obstacle(task), 'warning')));
        if (task.excluded?.length) pane.append(line(taskLink(task.id), paragraph(window.swarmLocale.text('Tệp bị loại · ') + task.excluded.join(', '), 'warning')));
      }
    }
    if (!state.files.length) pane.append(paragraph(state.write ? window.swarmLocale.text('Chưa có thay đổi tệp nào được ghi nhận.') :
      window.swarmLocale.text('Phiên chỉ đọc. Xem báo cáo trong từng nhiệm vụ.'), 'empty'));
    for (const file of state.files) {
      const box = el('article', null, 'file-item');
      const content = el('div');
      const group = line(taskLink(file.task), el('span', label(changeKinds, file.kind), 'small'),
        copyButton(file.path, window.swarmLocale.text('Sao chép đường dẫn')));
      const t = getTask(file.task);
      if (t) group.append(diffButton(t));
      if (state.canReveal && (!state.integration || state.integration.applied)) group.append(button(window.swarmLocale.text('Mở thư mục'), () => action('reveal', {file: file.path}), 'compact', 'folder'));
      content.append(paragraph(file.path, 'mono'), group);
      box.append(icon('file'), content);
      pane.append(box);
    }
  }
  function renderLog() {
    const query = normalize($('search').value.trim());
    const list = $('events');
    const posts = state.run.posts;
    if (!changed('events', [posts, query])) return;
    const top = list.scrollTop, bottom = list.scrollHeight - top;
    const shown = posts.filter(p => !query || normalize([p.author, ...p.to, p.text, p.task, '#' + p.seq,
      label(labels, p.op || p.kind)].join(' ')).includes(query));
    list.replaceChildren(...shown.reverse().map(p => eventNode(p, true)));
    if (!shown.length) list.append(paragraph(window.swarmLocale.text('Không có hoạt động phù hợp.'), 'empty'));
    if (top > 40) list.scrollTop = list.scrollHeight - bottom;
  }
  $('search').oninput = () => { $('events').scrollTop = 0; renderLog(); };
  async function download(url, extension) {
    const runId = state.run.id;
    try {
      const blob = await request(url);
      if (runId !== state.run?.id) return;
      const link = el('a');
      link.href = URL.createObjectURL(blob);
      link.download = 'swarm-' + runId + extension;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    } catch (error) { announce(error.message, true); }
  }
  function replay() { return download('/api/viewer', '.html'); }
  function report() { return download('/api/report', '.md'); }
  $('replay').onclick = replay;
  $('report').onclick = report;
  if (!token) disconnected(window.swarmLocale.text('Mở lại bằng liên kết đầy đủ do ORQEN cung cấp để kết nối với máy chủ cục bộ.'), true);
  else poll();
})();



// A field of points tracing the paths of parallel workers.
{
  const art = document.querySelector('.swarm-art');
  if (art) {
    const dots = document.createDocumentFragment();
    for (let row = 0; row < 15; row++) {
      for (let col = 1; col < 72; col++) {
        const t = col / 72, k = row / 14, fade = Math.sin(t * Math.PI);
        const point = document.createElementNS(art.namespaceURI, 'circle');
        point.setAttribute('cx', t * 420);
        point.setAttribute('cy', 58 + (k - .5) * 34 + 33 * Math.sin(7.9*t + 2.8*k - 2) * fade);
        point.setAttribute('r', .55 + 1.1 * fade);
        point.setAttribute('fill', k < .35 ? '#129eaf' : k < .7 ? '#5542dc' : '#9762e5');
        point.setAttribute('opacity', fade * (.45 + .54 * Math.abs(Math.cos(4*t + k))));
        dots.append(point);
      }
    }
    art.append(dots);
  }
}
