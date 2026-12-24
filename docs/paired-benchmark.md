# One-command paired LRU benchmark

From the source checkout on Windows, prepare both frozen skills and the synthetic case with one local command.

```powershell
python scripts/paired_benchmark.py --out ../orqen-lru-offline
```

The output directory must be new. Defaults compare commits 7d475c0 and 68f0a09 with gpt-6.1-sol and low effort, new first and old second. Override --old and --new to choose other commits. This command exports Git snapshots, writes identical workspaces, freezes hashes and validates the oracle against the buggy source and a reference fix. It starts zero model sessions and requires no Codex login. It does not modify installed Stable or copy credentials. Keep output outside the source checkout.

After an authorized run or when inspecting saved results, grade locally with one command.

```powershell
python scripts/paired_benchmark.py --out ../orqen-lru-offline --grade
```

The independent grader copies only cache.py into a disposable directory with the frozen oracle. Modified smoke tests, skill files or unexpected files invalidate acceptance. It writes summary.json and REPORT.md. Missing usage remains unknown. Observed failed-run costs are retained, while a savings percentage requires two accepted runs with terminal usage. Orchestration token usage remains separate and unknown unless measured independently.

## Later live execution

No live session is authorized by preparing the offline case. Only after the owner approves a budget, the same runner can prepare a fresh directory, audit skill isolation, probe the workspace sandbox, execute the pair and grade it without model-driven orchestration.

```powershell
python scripts/paired_benchmark.py --out ../orqen-lru-approved --live --approved-sessions 2 --token-target 10000
```

These flags declare an already approved budget. Do not run them merely to test setup. The live profile requires Python 3.11+ to parse host configuration. It uses the existing authentication store in place and disables other registered skills, MCP servers, plugins, apps, network search and subagents for both variants. The default profile requires the workspace sandbox. If a sandbox or configuration audit fails, no turn is started. Effective model, effort and workspace sandbox are checked before turn/start.

At most two turns are requested. The marker prevents reusing an experiment as a hidden retry. The token target is advisory. The adapter requests interruption when usage reaches the threshold and on announced host retries, with a 240-second execution timeout. Delayed telemetry can exceed the target. Internal provider retries may not be fully observable. This does not enforce a billing cap or measure the controller's chat token consumption.

Default output is a short numeric summary. Inspect REPORT.md locally before asking the model to interpret results. Keep event logs and prompt audits local. The previous experiment directory and its historical receipts are unchanged. One LRU pair is a screening result, not evidence of general savings. The [daily-use checkpoint](daily-use-results.md) records six authorized real-model sessions on the refactored path and their limitations.


For a host that is already authorized for full access, --host-full-access can inherit that same policy for both variants. The runner verifies the parent turn policy from local session metadata and verifies the effective child policy before turn/start. It does not modify the host policy or system services. This is a distinct permission condition and must be reported with results. It does not establish that workspace sandbox preflight passed.


## Durable offline preflight and cached execution

Prepare and audit one new experiment with one offline command. This never starts a model turn.

```powershell
python scripts/paired_benchmark.py --out ../orqen-ready --preflight
```

For an already full-access host, add --host-full-access explicitly. The workspace mode still requires a successful workspace probe. A failed audit writes readiness.json with failed status and starts no model. A successful receipt freezes CLI version, runner hashes, host configuration fingerprint, permission choice and settings. Changing frozen source, tests, prompt, oracle, CLI or runner invalidates readiness.

Only after a separately approved budget, reuse that exact output directory with --live --approved-sessions 2 --token-target 10000 and the same permission flag. Execution consumes the two-session reservation before starting a turn, never repairs configuration and never retries the experiment. An interruption leaves the reservation marker in place. No live run is included in the local tests for this change.

Preparation, preflight and execution store numeric controller snapshots when a Desktop host task is available. Grading refreshes the original task IDs and generates the pair table, recorded trial subtotal, controller subtotal and combined observed subtotal automatically. Completed controller tasks are distinguished from pending ones. Missing controller usage remains unknown. Whole host-task usage can include setup and repairs outside the script; stage snapshots are not billed per-function allocations. Run --grade later to refresh finalized controller telemetry without calling any model.

The canonical verification example is now in SKILL.md. It avoids inspecting the CLI implementation to discover the command separator or workspace option. Local tests verify the documented command and the scripted benchmark path. Actual model adherence and token savings need a later authorized comparison.


To evaluate the new verify instruction, commit source changes first and prepare with --new HEAD. The default --new 68f0a09 intentionally reproduces the historical comparison and does not include uncommitted edits. A later execution uses the resolved commits in the frozen manifest, not the moving HEAD name.

If a variant loses terminal usage, reports a host retry or fails infrastructure checks, the runner stops before the next variant and still generates a partial report. Reservations remain consumed. Do not repair and restart the same paid experiment. Fix configuration offline and obtain a new authorization for any additional model session.


## Daily-use cases and shared budget

Use --case lru, --case readme or --case javascript when preparing a new experiment. The JavaScript case requires Node. Each has a separate frozen independent evaluator and known reference fix. The README pair runs old first, while LRU and JavaScript run new first. Choose --old and --new explicitly for a new release comparison.

Pass --budget-ledger PATH for a shared session ceiling across pairs. A reservation is written before each variant starts and remains counted after interruption or failure. A whole pair needs at least two remaining reservations at entry. Do not reset the ledger or use a fresh ledger to repeat an unsuccessful authorized trial. Model-token targets remain advisory; session count is the enforced ceiling.
