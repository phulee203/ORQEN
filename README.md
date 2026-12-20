# ORQEN — V5 development preview

Give Codex the task. ORQEN selects relevant skills, collects focused code context and checks the result.

ORQEN is an internal working name. This development preview is not a commercial release. The original Swarm dashboard and session storage remain compatible.

## Install on Windows

Requires Python 3.9+, Git and a signed-in Codex CLI. Node is needed for JS/TS function extraction.

~~~powershell
.\ORQEN.cmd install --dry-run
.\ORQEN.cmd install
.\ORQEN.cmd doctor
~~~

Installation adds a short marked instruction to your global Codex instructions and installs the skill at ~/.agents/skills/orqen. Existing instructions are preserved. A managed Swarm V4 installation is migrated with rollback support. Use --skill-only to install without global activation.

Open a new Codex chat in a project and describe the work normally. Say “Do not use ORQEN for this task” to opt out. The host controls permissions and model selection. Windows standard-permission behavior and cross-machine activation are still being validated.

## Local commands

~~~powershell
.\ORQEN.cmd collect --goal "Explain total in app.py"
.\ORQEN.cmd verify -- python -m unittest discover -v
.\ORQEN.cmd profile --name test -- python -m unittest discover -v
.\ORQEN.cmd verify --profile test
~~~

Collection reads bounded local source evidence and Git status. Verification executes only the supplied command or named project check. A passed command describes that check's exit status, not complete product correctness. The profile command writes .orqen.json in the chosen project.

## Updates and removal

~~~powershell
.\ORQEN.cmd update
.\ORQEN.cmd uninstall
~~~

Run maintenance commands from your source checkout or extracted distribution. Uninstall restores a migrated V4 registration and its original update receipt. Interrupted changes are recovered by the next install, update or uninstall.

## Distribution checks

For a beta archive, compare its SHA-256 with the release checksum before extraction. Run ORQEN.cmd integrity from the extracted folder to check the included file manifest. Internal consistency alone does not authenticate a download. Source checkouts do not contain a distribution manifest.

## Development status

No comparative V5 token savings or customer adoption has been established. Local tools reduce data sent to the model, while Codex still follows its own data handling and configuration. No separate ORQEN cloud service is contacted by these commands.

[Delivery status](docs/plans/orqen-v5-status.md) · [Commercial plan](docs/plans/swarm-v5-commercial.md) · [Vietnamese](README.vi.md)

## Local source cache

Collection stores filtered source fragments under $CODEX_HOME/orqen/cache. It is local to the machine. Use collect --no-cache to avoid reading or writing this cache. File content, project check configuration, branch, parser and implementation changes invalidate entries. Test outcomes are never cached.

## Demo

Copy examples/invoice-rounding into a disposable project, run its tests and ask Codex to fix the specified rounding bug. The original fixture intentionally has one failing regression test.

Doctor --probe-sandbox checks the local Codex workspace sandbox without using a model. A failed probe is a limitation of that environment and must be resolved before claiming standard-permission validation.

Run ORQEN.cmd cache-clear to delete cached source packets. Verification retains a local history of check status and duration under $CODEX_HOME/orqen/history.json. It stores neither source, command arguments nor output. Run ORQEN.cmd history to inspect it. Token counts remain unknown unless separately measured.

ORQEN.cmd stats --log path/to/codex-events.jsonl summarizes recorded input, cached input and output usage. It marks missing child-agent usage as incomplete and does not infer model-call counts or billing savings. Cached input is already part of total input.

## Optional dashboard

Run ORQEN.cmd ui --workspace C:/Projects/your-project or ask Codex for $orqen ui. The native chat workflow does not require a dashboard.

![Optional ORQEN beta dashboard](docs/screenshots/v5-start-en.png)

Screenshot from the local UI test. Sample task data is simulated and retains its original language.

Run ORQEN.cmd preview to view the bilingual private-preview page at your machine. It opens a local HTML file and starts no server.
