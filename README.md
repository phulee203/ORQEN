# Swarm Anything

**English** · [Tiếng Việt](README.vi.md) | [Codex skill](SKILL.md) · [Benchmark](docs/benchmark.md)

Coordinate Codex agents on a local coding project. Assign tasks, see which agents are waiting for dependencies, and review a combined Git diff before applying it.

![Swarm V2 · Task dashboard](docs/screenshots/working-1280.png)

_The panel is in Vietnamese. Screenshots show a demo project with simulated agents._

## Install on Windows

Install Python 3.9+, Git and the Codex CLI. Run these commands in PowerShell. Skip `codex login` if already signed in.

[Python](https://www.python.org/downloads/windows/) · [Git](https://git-scm.com/downloads/win) · [Codex CLI](https://github.com/openai/codex)

```powershell
$swarm = Join-Path $HOME '.codex/skills/swarm'
git clone https://github.com/phulee203/Swarm-anything.git "$swarm"
codex login
python -X utf8 -B "$swarm/scripts/console.py" --doctor
```

This installs both the panel and the Codex skill. If you already cloned the project elsewhere, point `$swarm` at that folder to run the panel.

## Start a session

Double-click **Swarm.cmd** to pick a project or drag a project folder onto it. To launch from the same PowerShell window, replace the sample path below with your project folder.

```powershell
python -X utf8 -B "$swarm/scripts/console.py" --launch --workspace "C:\Projects\MyApp"
```

> Keep the panel URL private. Opening the panel uses no model turns. Codex planning, execution, reviews and follow-up questions use your quota.

![Swarm V2 · New session](docs/screenshots/idle-1280.png)

## Try a read-only review

Paste this into **Mục tiêu** or select the **Tìm hiểu dự án** template.

> Have one agent trace a request through the project and another find the tests covering it. Return a short report with file paths. Do not edit files.

1. Select **2 agent**. Open **Ngân sách và model** to set limits.
2. Select **Đề xuất kế hoạch** for a Codex proposal or **Tự chia việc** to assign tasks yourself.
3. Review owners and dependencies. Leave **Cho phép sửa tệp** off and select **Duyệt và chạy**.
4. Select a task to message its agent. Open **Sơ đồ** to inspect dependencies or **Nhật ký** to follow progress.

![Swarm V2 · T2 depends on T1](docs/screenshots/graph-1280.png)

<details>
<summary>Mobile layout · Giao diện điện thoại</summary>

<img src="docs/screenshots/working-360.png" width="320" alt="Swarm Anything · 360 px">

</details>

## Review and apply code changes

Start at the root of a clean Git repository with at least one commit. Enable **Cho phép sửa tệp** and check for **Cô lập Git**. Workers edit separate worktrees. Review each diff, verify the combined change and confirm the destination before applying it. Only run project tests you trust.

If isolation is unavailable, stay read-only or explicitly choose sequential direct editing. Direct edits affect your project immediately and remain after you stop the session.

## Use Swarm in Codex chat

Open Codex in your project. Replace `RUN_ID` with the ID shown in the panel.

| Prompt | Action |
| --- | --- |
| `$swarm ui` | Open the local panel |
| `$swarm Review the login flow and identify missing tests` | Run a team in chat |
| `$swarm board RUN_ID` | Check progress |
| `$swarm resume RUN_ID` | Reconnect to a session |

Chat teams do not automatically inherit the panel's Git isolation. See [SKILL.md](SKILL.md) for the full workflow.

## Updates and troubleshooting

```powershell
git -C "$swarm" pull --ff-only
codex login status
python -X utf8 -B "$swarm/scripts/console.py" --doctor
```

If the browser does not open, rerun the launch command without `--launch` and keep the terminal open. To reconnect after closing a tab, open the panel and choose **Lịch sử**.

## Development

Run from the repository root. The UI test uses Chrome and Python Playwright with simulated agents.

```powershell
python -X utf8 -B -m unittest discover -s tests
python -m pip install playwright
python -X utf8 -B tests/ui_e2e.py
```

See [benchmark results](docs/benchmark.md) for measured limits. Reproducing the V1 comparison requires a separate V1 archive. Live benchmarks consume model quota.
