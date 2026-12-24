# Controller cost and activation hardening

Local commands start no model session. Tests execute repository code; use a source checkout you trust. Keep receipts outside the checkout.

## Local checks

`ORQEN.cmd offline --out ../check` runs an explicitly limited focused scope. `--scope full` runs the full regression. The runner blocks on each existing subprocess, stops on a non-passed receipt and writes checkpoint.json, summary.json and REPORT.md. Failed diagnostics are bounded and filtered by the verifier. An empty or skipped suite does not become a pass.

`--status` executes no checks. `--resume` requires identical source, tests, relevant configuration, TypeScript runtime and Python identity. Completed steps are historical evidence, not fresh outcomes. Failed/interrupted steps require diagnosis; explicit `--retry-step NAME` retains the previous attempt. Changed inputs need a new directory. A lock is not proof of process liveness and cannot justify starting a second runner. Inspect the original process first.

## Comparison reports

```powershell
.\ORQEN.cmd benchmark-report --runs ../pairs/lru ../pairs/readme ../pairs/javascript --out ../comparison
```

This regrades saved pairs locally, requires matching revisions/model/effort and rejects duplicate cases. Reports include trial tokens, cache, time, quality, observed commands and retries, and deduplicated controller tasks. Missing telemetry stays unknown. Whole controller tasks and live-execution intervals are separate scopes, not per-function billing.

Refreshing the prior six-session evidence finalized its controller task at **531,748** fresh-input-plus-output tokens. The live interval was 2,365 and trial tokens were 24,496. The whole-task value includes earlier development. These numbers do not prove end-to-end savings. Current development usage is not a matched baseline.

## Activation and Windows

`activation --workspace PROJECT --probe-discovery` diagnoses installation and local prompt discovery without editing user rules. It reports missing/invalid skill, modified trigger, duplicates and global/project overrides. It cannot infer the meaning of arbitrary project instructions. Optional `--thread UUID` reports matching host skill-read evidence when available, which does not prove automatic selection or correct application.

`machine-check --workspace PROJECT --out RECEIPT.json` exports portable no-model evidence with no raw prompt, instruction path or error text. It checks standard sandbox read/write/test and never falls back to full access. This host still fails Codex provisioning. Windows/Linux hosted offline CI tests the software, not a signed-in Codex runtime. A second machine's successful runtime receipt and fresh-chat behavior remain required.

## Practical cases and remaining gates

The paired runner adds `--case invoice` (two editable modules) and `--case write-tests` (immutable implementation, tests must reject three mutants). Offline evaluators reject the starting fixtures and accept reference fixes. These are project-shaped fixtures, not proof on real projects. Multi-file work retains frozen hashes, protected-file checks and independent grading. Default mode remains offline; no additional live authorization is implied.

Remaining gates: owner-selected real-project tasks with fixed acceptance checks; separately approved model budget for matched comparisons and fresh-chat observations; standard sandbox success on another Windows environment. Keep the Goal active until verified. Publish only evidence actually obtained.
