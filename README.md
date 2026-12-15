# Swarm Anything

Swarm V2 coordinates Codex agents on local projects. The Vietnamese control panel lets you assign tasks, track dependencies, review diffs and verify a combined Git change before applying it.

## Quick start

Install Python 3.9+, Git and the Codex CLI. Sign in with `codex login`. From this repository, run the following commands with your project path.

```powershell
python -X utf8 -B scripts/console.py --doctor
python -X utf8 -B scripts/console.py --launch --workspace "C:\Projects\MyApp"
```

On Windows, you can also drag a project folder onto **Swarm.cmd**. Keep the local panel URL private. Planning, worker and review turns use Codex quota.

Use a clean Git project with a commit for isolated worktrees. Direct editing writes to your project immediately. Run local tests only on code you trust.

## Codex skill

Place this checkout in `~/.codex/skills/swarm` to use `$swarm ui` for the panel or `$swarm <objective>` for a team in chat. Chat teams do not automatically inherit the panel's Git isolation. See [SKILL.md](SKILL.md) for the workflow.

## Tests

```powershell
python -X utf8 -B -m unittest discover -s tests
python -X utf8 -B tests/ui_e2e.py
```

The UI test requires Chrome and Python Playwright. See [benchmark results](docs/benchmark.md) for the measured limits. Reproducing the V1 comparison requires a separate V1 archive. Local experiment logs are excluded.

This release focuses on coding projects. General-purpose team selection and cross-domain tool routing are future work.
