# Swarm Anything V3 — English UI and README rollout

## Success criteria

A Windows developer unfamiliar with Swarm can install it, open a repository, finish a read-only task and explain when changes reach their working branch without help. English is the default. Retain Vietnamese through a language switch and README.vi.md. Scope this release to the Windows workflow verified in this repository.

## 1. Build the first-run experience

Start with the project name, a single goal field, a visible Read-only indicator and one primary action, **Start task**. Keep Auto selected. Put agent count, model, reasoning effort, budget and manual planning under **Advanced**. Keep write permission visible beside the action. Never change permissions when selecting a template.

Suggested first task: “Find where this project starts and explain how to run its tests. Cite the relevant files. Do not edit anything.”

Show a short preflight for missing Python, Git, Codex CLI or sign-in. Explain what is missing and provide the next action. Distinguish optional Node.js support for JS/TS context extraction from required setup. Explain that the panel runs locally and model calls use the signed-in Codex account.

## 2. Make progress and decisions easy to read

| Screen | What the user needs | Primary action |
| --- | --- | --- |
| Start | Project, goal, permissions, examples | Start task |
| Running | Current task, why Auto chose this plan, dependencies, elapsed time and reported tokens | Pause |
| Needs input | Which task stopped, reason, saved work, next step | Resume or retry when available |
| Review | Summary, files changed, combined diff, checks passed or missing, destination branch | Verify changes |
| Verified | Exact destination and change summary | Apply changes |
| History | Project, goal, date and outcome | Open session |

Keep the dependency graph optional. Separate reviewer acceptance from changes applied. Show unavailable token data as “Unavailable”. Do not display estimated savings as measured savings. Use text and icons alongside status colors. Test keyboard navigation, visible focus, long paths and narrow layouts.

## 3. Deliver consistent English

Inventory assets/console.html, assets/console.js, assets/console.css, Swarm.cmd and user-facing messages in scripts/. Use stable message keys with English and Vietnamese resources. Set the document language and remember the choice locally. Translate tooltips, labels for screen readers, confirmations, notifications and recovery instructions. Preserve user prompts, source code, command output and existing session identifiers. Test both languages on the same saved session.

Use the same wording everywhere: **Choose project**, **Read-only**, **Allow file edits**, **Start task**, **Review changes**, **Verify changes**, **Apply changes**. For a conflict, identify the affected file and explain how to inspect the pending change.

## 4. Rewrite README.md around the first successful task

Opening copy:

> Give Swarm Anything a coding task in plain English. Auto decides whether one worker can handle it or several should work together. Review the combined Git diff before applying changes to your project.

1. Show the V3 panel with a real English screenshot and links to Quick start, Troubleshooting and Tiếng Việt.
2. List prerequisites, supported Windows environment and account usage. Verify minimum versions on a clean install. Give copyable PowerShell commands to clone the public repository, sign in and launch Swarm.cmd. Offer a ZIP alternative. Keep personal paths out of all examples.
3. Walk through the read-only example above, show an example result and explain what to do if the task pauses.
4. Walk through one edit in a disposable clean Git repo with a first commit. Explain isolated worktrees, review, verification, apply and recovery. Distinguish panel permissions from native Codex chat.
5. Show optional npm ci --ignore-scripts for JS/TS extraction. Explain Auto, manual overrides and limits in a linked English guide.
6. Add symptom-based troubleshooting for missing commands, login, quota, dirty Git state, Windows access errors and conflicts. Link to updates, uninstall, development tests and contribution guidance.
7. Put performance evidence below usage. State six synthetic tasks, one run each, model and effort, V2 5/6 and V3 6/6, counted failed attempt and mixed V3 revisions. Separate total tokens from billing. Remove machine-specific links and avoid general savings guarantees.

## 5. Validate and publish

- Capture English V3 screenshots of start, running and review from a synthetic project at 1280 px, plus one 360 px preview. Use descriptive alt text and relative paths. Remove private paths, session URLs and credentials. Label simulated runs.
- Exercise both languages at 360, 768 and 1280 px in tests/ui_e2e.py. Cover read-only, edit, blocked, retry, apply and rollback. Confirm language switching never starts a new run.
- Run Python regression tests, check README links and execute every setup command against a fresh checkout. Confirm the public revision includes all files shown in screenshots before announcing availability.
- Ask three first-time users to follow only the README. Target three successful read-only runs and three correct explanations of when files change. Record setup time separately from model latency. Revise confusing steps before release.
- Ship UI, matching documentation, screenshots and release notes together. Keep the prior installer available for rollback.

Deliver in order: first-run English prototype, complete bilingual workflow, English quick start and screenshots, clean-install verification, public release.
