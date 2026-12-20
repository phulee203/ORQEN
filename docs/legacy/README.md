# Swarm Anything

[V4.3 Auto skills and context](docs/native-v4-auto.md)

[V4.2 shared routing engine](docs/native-v4-engine.md)

Install the V4 native preview once, then give Codex coding tasks in ordinary language. Swarm keeps small changes local, loads relevant context and coordinates larger work when the host permits it.

## Native V4 preview

Requires Python 3.9+, Git and a signed-in Codex CLI. Windows installation and fresh CLI sessions are the initial validation target.

~~~powershell
git clone https://github.com/phulee203/Swarm-anything.git
cd Swarm-anything
python -X utf8 scripts/install.py install --dry-run
python -X utf8 scripts/install.py install
python -X utf8 scripts/install.py doctor
~~~

Installation copies the skill to `~/.agents/skills/swarm` and adds a short marked instruction to your global Codex instructions. It preserves existing text and moves a recognized V3 registration into a backup outside skill discovery. Use `--skill-only` to skip global activation.

Start a new Codex chat in your project and ask for work, for example, “Fix pagination and run the relevant tests.” No dashboard or invocation keyword is required in the normal flow. For an individual task, say “Do not use Swarm for this task” to opt out.

Run these commands from the source checkout to maintain the installation.

~~~powershell
git pull
python -X utf8 scripts/install.py update
python -X utf8 scripts/install.py uninstall
~~~

Uninstall removes Swarm's marked instruction while retaining other edits and restores a migrated V3 registration. An interrupted install is rolled back on the next install, update or uninstall. Backups stay under `$CODEX_HOME/swarm-install-v4`. Doctor reports configuration health, not proof of model activation.

See [V4 behavior and verification](docs/native-v4.md). Implicit selection depends on Codex and project instructions. This preview has no measured token-savings guarantee and retains V3 as the official dashboard release.

## Optional V3 dashboard

Give your coding task to Auto. Follow the work, review the combined diff, and decide when changes reach your project.

[Quick start](#quick-start) · [First task](#your-first-task) · [Tiếng Việt](README.vi.md)

![Swarm Anything V3 workspace](docs/screenshots/v3-start-en.png)

## Why Swarm Anything?

- Auto selects a plan and avoids unnecessary planning turns for focused tasks.
- Related changes can share a worker. Independent tasks can run in separate agents.
- Isolated Git worktrees keep edits separate from your original checkout.
- Task reports, dependencies and review feedback stay visible.
- English and Vietnamese interface options are available.
- Advanced settings expose model choices, reasoning effort and usage limits.

The browser panel and native Codex chat have different capabilities. The isolated workflow below belongs to the panel. See [SKILL.md](SKILL.md) for native chat instructions.

## Quick start

The documented launcher targets Windows. Install Python 3.9+, Git and the Codex CLI. Your Codex account needs available usage.

~~~powershell
git clone https://github.com/phulee203/Swarm-anything.git
cd Swarm-anything
codex login
python -X utf8 -B scripts/console.py --doctor
.\Swarm.cmd
~~~

Choose a project folder when prompted. Keep the private panel URL to yourself.

You can also drag a project folder onto Swarm.cmd, or launch explicitly.

~~~powershell
python -X utf8 -B scripts/console.py --launch --workspace "C:\Projects\MyApp"
~~~

Opening the panel does not start a model turn. Planning, execution, reviews and follow-up questions use your existing Codex account quota.

For JavaScript and TypeScript function extraction, install Node.js and run this optional command in the Swarm Anything folder.

~~~powershell
npm ci --ignore-scripts
~~~

## Your first task

Keep file editing disabled and enter this goal.

> Find where this project starts and explain how to run its tests. Cite the relevant files. Do not edit anything.

Select Start task. Open a task to inspect its report, supporting file references or send a follow-up. Auto keeps project permissions and the available budget in effect.

## Review and apply code changes

Use a clean Git repository with at least one commit.

1. Enable isolated file editing and describe the expected behavior.
2. Start Auto, or request a plan and edit the assignments.
3. Read worker reports and reviewer feedback.
4. Inspect the combined diff and verify the integrated changes.
5. Confirm the destination branch before applying.

An accepted task and an applied change are separate states. Verification may execute project code on your computer. Only run tests you trust.

![Swarm Anything V3 tasks](docs/screenshots/v3-running-en.png)

Direct editing writes to the project immediately and has no isolated apply/rollback workflow. See [the Auto guide](docs/auto-v3.md) for current capabilities.

## How Auto works

Auto reduces repeated planning and reading, groups closely related work and uses dependencies to order tasks. It can extract relevant Python, JavaScript and TypeScript functions. Most code changes still receive independent AI review.

Exact edits with sufficient independent evidence can use local verification. Existing passing tests alone do not prove every new requirement. Auto does not guarantee lower usage for every project.

## Performance evidence

A local experiment used gpt-6.1-sol with low reasoning effort on six small synthetic Python maintenance tasks.

| Metric | V2 | V3 Auto |
| --- | ---: | ---: |
| Input + output tokens, including cached input | 621,760 | 419,585 |
| Accepted tasks | 5/6 | 6/6 |

Observed reduction was 32.52%. Each case ran once. The V2 timeout task requested changes and its usage remains included. Four early cases preceded final reviewer changes. The two held-out cases matched the final runtime revision. This experiment does not establish universal savings or billing reductions.

See [release notes](docs/release-v3.md) and [benchmark methodology](docs/benchmark.md).

## Troubleshooting

| Problem | Next step |
| --- | --- |
| Command not found | Install Python, Git or Codex CLI, reopen PowerShell and run the doctor command. |
| Not signed in | Run codex login and reopen Swarm. |
| Usage limit reached | Wait for reset or adjust your account. Avoid repeated retries. |
| Isolated editing unavailable | Check for a clean repository and an initial commit. |
| Windows access or Git path error | Inspect the error and try a shorter local project path. |
| Changes requested | Read reviewer feedback and retry within your budget. |
| Apply blocked | Check local changes and the destination branch. |
| Usage unavailable | CLI did not report sufficient usage. This does not mean zero tokens. |

Update a clean checkout with git pull. Run npm ci --ignore-scripts again if using JS/TS extraction. Back up local modifications first. Stop the local server before removing the installation.

## Development

Default Python tests simulate agents. Live benchmarks explicitly consume model quota.

~~~powershell
python -X utf8 -B -m unittest discover -s tests -v
python -X utf8 -B tests/ui_e2e.py
~~~

UI tests require Playwright and Chrome. README screenshots show synthetic sessions with simulated agents.

Contributions should include a reproduction or use case and relevant checks. Keep private projects, session URLs and account data out of commits.
