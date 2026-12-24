# Source installation validation

These checks exercise the GitHub source workflow. They are not a token benchmark or a claim of universal Codex host compatibility.

## Installation and first task

`python -m unittest discover -s tests -p test_source_install.py -v` exercises the actual Windows command launcher from a source path containing spaces and Vietnamese characters. It uses disposable user and Codex configuration directories, not the owner's login or installed skill.

The test checks a no-write dry run, install, doctor, installed Python and TypeScript function extraction, an intentionally failing invoice test, a known correct fix, a saved project check, update and uninstall. The fixed example passes all three tests. User instructions added before and after installation, project files and project check configuration survive removal.

The host used for validation has Windows, Python 3.14.6 and Node.js 24.18.0. `npm ci --ignore-scripts --no-audit --no-fund` installs the pinned TypeScript parser before installation. The source install test is Windows-only. Other Python versions and operating systems are not established by this run.

## Native Codex workflow

The current Codex conversation read the installed ORQEN skill and used its installed `collect` and `verify` commands on this project. Collection returned the requested function. Verification returned an `orqen.result.v1` passed receipt for five focused result-contract tests.

A no-model `codex debug prompt-input` check from a new disposable workspace found the installed skill in the fresh prompt catalog and the global activation instruction. This proves discovery and trigger configuration, not an autonomous model's skill choice. Explicit `$orqen` invocation is documented as a fallback; cross-machine automatic selection remains unverified.

## Verification and dashboard

The full regression checkpoint passed **246 tests in 507.463 seconds** with `python -X utf8 -m unittest discover -s tests -p "test_*.py" -v`. After the final result-classification fixes, the five result-contract tests and four verifier tests passed again. No tests were skipped in these local runs.

Focused result-contract checks cover empty and fully skipped suites, expected failures, failed subtests, subtest errors and unexpected successes. The last three must not be reported as passed. The CLI verifier also has targeted exit-status, output-bound and timeout checks.

`python -X utf8 tests/ui_e2e.py` passed the Chrome/Playwright lifecycle, EN/VI switching and responsive layouts, including session-history deletion while preserving the worktree and Git branch. Model responses in this UI test are simulated. It does not prove live dashboard model execution.

The PowerShell snippets in both READMEs parse successfully, and their local links resolve to tracked files. Python compilation, JavaScript syntax checks and the staged whitespace check pass.

## Known limits

- The final no-model `doctor --probe-sandbox` check still failed with `app runtime provisioning service is unavailable; refusing helper fallback`, exit code 1 and no verified workspace write. Native helpers use the permissions of the current host. No sandbox restriction was bypassed or disabled by these checks.
- There is no valid comparative token-savings result. No paid benchmark or additional model session is part of this milestone.
- Owner-specific development records are ignored and removed from the current tracked tree while retained locally. Existing Git history is preserved; this is not a history purge.
- The product remains a development build. A project-wide open-source license and commercial release are deferred.

## GitHub source recheck

After pushing implementation commit `ef0f136ffa824a01b61b224d22538ad8151eedf1`, a fresh shallow clone from GitHub passed locked dependency installation, the Windows source-install/first-task integration test and all five result-contract tests. This check used disposable profiles, made zero model calls and did not modify the owner's configuration. Owner-specific development records were absent from the cloned source tree. Subsequent publication changes only this validation record.


## Latest Stable validation

The 5.0.0-beta.1 candidate with payload SHA-256 5b72244b3cc050594cbc8c09ea97422cdd5fefcd2cd235e60268d2cbe4c89d9b passed the full isolated candidate suite, 290 tests in 307.617 seconds with zero skips, failures or errors. Chrome/Playwright lifecycle and responsive EN/VI checks passed separately with simulated model responses. It was promoted to Stable with a saved rollback. Doctor confirms one registration, global activation and no pending recovery.

Recovery subprocesses now have a bounded 180-second lifecycle deadline instead of 60 seconds, plus process-tree cleanup on timeout. The former outer bound could expire before a single Git operation's own 90-second bound. The seven recovery tests passed separately before the full candidate validation. The timeout cleanup and rethrow branch passed a mocked-process check. No recovery correctness assertions were weakened.

Installed Stable session-cost inspection reproduced the prior session's counters without model calls. Savings and fresh-chat autonomous selection remain unverified. Existing Windows CLI sandbox limitations remain documented. See try-with-a-friend.vi.md for the trial workflow.

## Daily-use checkpoint after c627496

Candidate payload `7b105efdd0de970d58c0add1d558d2cc9fe58c9bf0800d63f34b7414ead592e7` passed 306 isolated tests in 964.787 seconds, with zero failures, errors or skips. The separate Chrome/Playwright UI lifecycle, EN/VI and responsive checks passed using simulated responses. The exact verified payload was promoted to Stable with rollback available. Doctor found one skill registration, global activation, JS context and no pending recovery; autonomous activation remains unverified.

Six authorized real-model sessions compared it with installed-Stable source `68f0a09`. All passed independent checks. The aggregate fresh-input-plus-output reduction was 24.62% on these three synthetic pairs, while LRU increased 14.57% and total elapsed time increased slightly. This does not establish general or end-to-end savings. Controller usage remains separate and pending. These trials inherited already-authorized host full access and did not validate Windows workspace sandbox provisioning. See [full results and limitations](daily-use-results.md).
