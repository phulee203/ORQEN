# Optional dashboard

Resolve scripts relative to the installed skill root, one directory above this reference. Only read this guide for an explicit UI request.

## Interactive panel

Use Python 3.9+ and the user's signed-in Codex CLI. On Windows they can also drag a project folder onto `Swarm.cmd` or double-click it. The examples assume the standard user installation. Substitute the real skill path and the requested project as needed. Quote each value as a separate literal argument. Omit `--goal` if empty. Avoid putting sensitive prompts in process arguments.

```powershell
$S = Join-Path $HOME '.agents/skills/orqen/scripts'
python -X utf8 -B "$S/console.py" --launch --workspace (Get-Location).Path --goal 'Tạo ứng dụng ghi việc'
```

Check the startup receipt. If launch fails, use `console.py --doctor` to diagnose. Never paste the private local URL into chat. Opening the panel uses no model turns. The default **Chạy Auto** route keeps a session read-only, answers local Git status questions without a model turn, uses one worker when the request is clear, and adds planning, parallel workers or an independent reviewer only when the request and budget justify them. It keeps one worker when dependencies or write scope are unclear. Auto can use local project history for a model and effort choice; do not treat that history as proof of quality. For explicit control, choose **Tự chia việc** or **Đề xuất kế hoạch**, edit assignments and dependencies, optionally enable **Cho phép sửa tệp**, then select **Duyệt và chạy**. V2 uses isolated Git worktrees for eligible clean repositories. Review and integrate candidates, run verification, then obtain the user’s confirmation before applying to the project. Direct sequential editing requires an explicit choice and preserves edits when stopped. Native chat teams use the board protocol and do not automatically receive panel worktree isolation. The panel controls its own Codex turns. For Auto routing details and benchmark limits, read `docs/auto-v3.md` when that reference is present. For native teams, steer via this chat.

