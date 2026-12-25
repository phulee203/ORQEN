# Hardening checkpoint

## Cross-platform follow-up

Commit `1c2d913a64582cc3591ba17f0267203d25a2df36` passed the configured full offline CI on Windows/Python 3.14 and Linux/Python 3.12: [run 51801560664](https://github.com/phulee203/ORQEN/actions/runs/51801560664). An isolated candidate additionally passed 87 focused tests with zero skips, failures or errors in 65.411 seconds. Payload `82a64daa546a2b1063cbb82e188cbb28549d607bcb1943b496941db543aa5d6c` was promoted with rollback.

CI uncovered Windows root-junction mismatches in board, history, workspace checks and benchmark grading. Comparisons now use canonical roots; a real junction regression test preserves rejection of traversal and internal links escaping the workspace. CI also requires historical benchmark commits, so checkout fetches the full history. Failure diagnostics are bounded and encoding-safe.

Passing hosted tests is not proof of a signed-in Codex sandbox or automatic activation on a friend's machine. Those external observations and the interrupted trial's missing telemetry remain unresolved. No new model sessions were used for these fixes.

Source `824654c`, candidate payload `917963f2e6f8b2a31f61dfad17ef9fb80973ec3542351555307cbab11b012ea9`, passed 322 isolated tests in 845.839 seconds with zero failures, errors or skips.

The newly authorized eight-session ledger reserved two automatic-use observations and six practical comparison sessions. An interruption left one automatic observation without terminal telemetry. It was not retried or replaced. The other completed using 5,428 fresh-input-plus-output tokens and visibly read ORQEN and ran its verifier without an explicit skill request. This is one successful observation, not cross-machine proof.

Three practical pairs used disposable snapshots of the owner's actual Todo project, comparing installed-Stable source `900bfcf` with `824654c`, gpt-6.1-sol / low, no subagents or requested retries. The original project's recorded source hashes remain unchanged.

| Task | Old fresh + output | New fresh + output | Reduction |
|---|---:|---:|---:|
| Null-query bug | 4,138 | 3,876 | 6.33% |
| Regression tests | 4,496 | 4,365 | 2.91% |
| Accent-insensitive search plus tests | 4,849 | 5,060 | -4.35% |
| Total | 13,483 | 13,301 | 1.35% |

All six practical outputs passed independent grading and protected-file checks. Test-writing checks rejected independent mutants. This is three tasks on one small real project, not evidence across many projects. These results do not establish substantial general savings.

Observed completed trial usage totals 32,212 fresh-input-plus-output tokens, including the completed automatic observation. The interrupted observation is unknown, not zero. Controller coverage for this interrupted experiment is incomplete, so no verified combined cost is claimed. The earlier 531,748-token controller task belongs to the previous checkpoint and must not be added as this run's cost.

Trials inherited the host's already-authorized full-access policy. Standard Windows sandbox provisioning still fails; no fallback or security change was performed. The owner has no second Windows machine available. The friend guide and `machine-check` receipt are ready, but external runtime evidence remains pending.

Functional hardening is releasable with rollback; the full Goal remains open for the missing automatic observation, external Windows evidence and reliable controller-cost measurement. No further model sessions are authorized by this report.
