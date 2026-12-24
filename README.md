# ORQEN — a skill for your Codex workflow

Give Codex the task. ORQEN selects relevant skills, collects focused code context and checks the result.

Install once, open a new Codex conversation and describe the work. Small tasks stay in that conversation; larger tasks can use focused context and independent agents when the host allows them. The dashboard is optional.

[Tiếng Việt](README.vi.md) · [Original Swarm dashboard documentation](docs/legacy/README.md)

## Quick start on Windows

Requires Python 3.9+, Git and Codex with local skill support. Install Node.js with npm for JavaScript/TypeScript function extraction. A signed-in Codex CLI is also required to run agents through the optional dashboard. Windows is the tested platform; other platforms are not yet validated.

Run in PowerShell. Ensure `python`, `git`, `node` and `npm` are available in your terminal.

~~~powershell
git clone https://github.com/phulee203/Swarm-anything.git
cd Swarm-anything
npm.cmd ci --ignore-scripts --no-audit --no-fund
.\ORQEN.cmd install --dry-run
.\ORQEN.cmd install
.\ORQEN.cmd doctor
~~~

Installation adds a short marked instruction to your global Codex instructions and installs the skill at ~/.agents/skills/orqen. Existing instructions are preserved. A managed Swarm V4 installation is migrated with rollback support. Use --skill-only to install without global activation.

Open a **new Codex chat in your project**, then give it a task such as

> Fix the rounding bug in invoice.py, add a regression test and run the tests. Report which files changed and what passed.

The installer asks Codex to use ORQEN for coding tasks. Discovery depends on the Codex host and project instructions. If automatic selection does not occur, explicitly start your request with `$orqen`. Say “Do not use ORQEN for this task” to opt out. ORQEN follows host permissions and available models; it does not bypass approval or sandbox restrictions.

`doctor` reports installed files and configuration. `activation_verified: false` means it has not observed a fresh model conversation; it is not proof that automatic selection failed.

## Try the included example

From the checkout, create a disposable project and run its tests through the installed skill

~~~powershell
$demo = Join-Path ([IO.Path]::GetTempPath()) ("orqen-demo-" + [guid]::NewGuid())
Copy-Item .\examples\invoice-rounding $demo -Recurse
$orqen = Join-Path $env:USERPROFILE ".agents\skills\orqen\ORQEN.cmd"
& $orqen collect --workspace $demo --goal "Explain total_amount in invoice.py"
& $orqen verify --workspace $demo -- python -m unittest discover -v
~~~

The original example intentionally reports **one failure out of three tests**. Open the folder printed by `$demo` in Codex, use the request above, then rerun the same verification command. All three should pass after a correct fix. This fixture is a functional walkthrough, not a token-savings benchmark.

## Local commands

Inspect Desktop session usage locally with `ORQEN.cmd cost --thread THREAD_UUID --budget 20000`. Replace THREAD_UUID with the UUID in the chat link. The command reads existing local logs and makes no model calls. It reports fresh input, cached input and output through the latest snapshot. Warnings start at 80% of the advisory budget. Missing, malformed or reset counters produce unknown usage. It covers the whole root session, not a per-task allocation or verified child-agent total, and does not stop Codex automatically.

~~~powershell
.\ORQEN.cmd collect --goal "Explain total in app.py"
.\ORQEN.cmd verify -- python -m unittest discover -v
.\ORQEN.cmd profile --name test -- python -m unittest discover -v
.\ORQEN.cmd verify --profile test
~~~

Collection reads bounded local source evidence and Git status. Verification executes only the supplied command or named project check. A passed command describes that check's exit status, not complete product correctness. The profile command writes .orqen.json in the chosen project.

Check and review receipts use `orqen.result.v1`. Results keep `passed`, `failed`, `skipped`, `no_tests`, `timeout`, `unverified` and `not_run` distinct. Recognized unittest and pytest commands include test counts. Panel receipts identify a baseline as `not_run` until a baseline check actually runs.

## Updates and removal

~~~powershell
.\ORQEN.cmd update
.\ORQEN.cmd uninstall
~~~

First run `git pull --ff-only` and `npm.cmd ci --ignore-scripts --no-audit --no-fund` in your checkout to download new source and dependencies, then run `update`. The update command only installs the local checkout; it does not fetch GitHub changes. Open a fresh Codex chat after updating.

Run maintenance commands from your source checkout or extracted distribution. Uninstall restores a migrated V4 registration and its original update receipt. Interrupted changes are recovered by the next install, update or uninstall. Project files are preserved.

## Distribution checks

For a beta archive, compare its SHA-256 with the release checksum before extraction. Run ORQEN.cmd integrity from the extracted folder to check the included file manifest. Internal consistency alone does not authenticate a download. Source checkouts do not contain a distribution manifest.

The [dependency inventory](docs/dependency-inventory.json) records the pinned TypeScript runtime and its notices. No ready-made release archive is required for the source installation above.

## Status and troubleshooting

ORQEN remains a development build and an internal working name. No comparative token-savings percentage has been established. Local helpers do not call a model; Codex still uses its configured provider and may consume tokens while doing your work. No separate ORQEN cloud service is required.

- **`python` is not found** — install Python and enable its PATH option, then reopen PowerShell.
- **JS/TS context is unavailable** — run `npm.cmd ci --ignore-scripts --no-audit --no-fund` in the checkout, then `update` and `doctor`. The parser must be present before installation.
- **Global activation is blocked** — an `AGENTS.override.md` can override global instructions. Review your own instructions or install with `--skill-only` and explicitly use `$orqen`.
- **An existing unmanaged skill is detected** — the installer leaves it untouched. Back it up and resolve the duplicate before retrying.
- **Codex reports a sandbox/runtime provisioning error** — this Windows host limitation can prevent agent execution even when local helpers work. Update/restart Codex and verify its normal workspace permissions. Do not disable sandbox protections to pass this check. A passing `doctor` alone does not validate that runtime.

## Activation and offline checks

From the source checkout, diagnose without changing project rules or calling a model:

```powershell
.\ORQEN.cmd activation --workspace C:/Projects/demo --probe-discovery
.\ORQEN.cmd machine-check --workspace C:/Projects/demo --out ../machine-check.json
.\ORQEN.cmd offline --out ../orqen-check
```

Configuration, prompt discovery and actual automatic application are different evidence levels. Explicit `$orqen` remains the fallback. `machine-check` exports status and runtime versions without raw prompts or instruction paths. Sandbox failures remain unverified and never trigger a full-access fallback.

`offline` is for ORQEN development from source. It writes compact reports and durable checkpoints. Use `--scope full` in a new directory before release; `--status` reads a checkpoint; `--resume` continues unchanged inputs and labels previous outcomes historical. Diagnose failures before `--resume --retry-step NAME`, which preserves the earlier attempt. Inspect the original process before resolving an ownership lock.

See [the hardening guide](docs/reliability-hardening.md) for comparison reporting and remaining live verification gates.

## License

This repository is published for inspection and use according to the permissions granted by its owner. A project-wide open-source license has not yet been selected; no additional redistribution or commercial license is granted here. TypeScript retains its own license and notices.

[Vietnamese](README.vi.md)

## Local source cache

Collection stores filtered source fragments under $CODEX_HOME/orqen/cache. It is local to the machine. Use collect --no-cache to avoid reading or writing this cache. File content, project check configuration, branch, parser and implementation changes invalidate entries. Test outcomes are never cached.

## Demo

Copy examples/invoice-rounding into a disposable project, run its tests and ask Codex to fix the specified rounding bug. The original fixture intentionally has one failing regression test.

Doctor --probe-sandbox checks the local Codex workspace sandbox without using a model. A failed probe is a limitation of that environment and must be resolved before claiming standard-permission validation.

Run ORQEN.cmd cache-clear to delete cached source packets. Verification retains local history under $CODEX_HOME/orqen/history.json, including hashed project and check identifiers, status, duration and baseline status. The identifiers support comparisons for the same project and command without storing their path or arguments. History omits source and command output. Run ORQEN.cmd history to inspect it. Token counts remain unknown unless separately measured.

Run ORQEN.cmd history-clear to delete saved verification history. Its receipt reports the removed record count for valid history. It leaves cached source packets and other ORQEN data untouched.

ORQEN.cmd stats --log path/to/codex-events.jsonl summarizes recorded input, cached input and output usage. It marks missing child-agent usage as incomplete and does not infer model-call counts or billing savings. Cached input is already part of total input.

## Optional dashboard

Run ORQEN.cmd ui --workspace C:/Projects/your-project or ask Codex for $orqen ui. The native chat workflow does not require a dashboard.

The dashboard session history lets you delete completed conversation and report records individually. Their local worktree and Git branch remain on the machine.

![Optional ORQEN beta dashboard](docs/screenshots/v5-start-en.png)

Screenshot from the local UI test. Sample task data is simulated and retains its original language.

Run ORQEN.cmd preview to view the bilingual private-preview page at your machine. It opens a local HTML file and starts no server.


## Task usage

```powershell
.\ORQEN.cmd task-cost report --thread UUID
.\ORQEN.cmd task-cost begin --thread UUID
.\ORQEN.cmd task-cost end --thread UUID --task-id TASK_ID
```

Report uses host task boundaries, while begin/end define a manual scope. TASK_ID is returned by begin. Values cover recorded snapshots, with independent child usage unverified. See references/task-cost.md.
