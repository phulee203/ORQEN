# Native benchmark preparation

From the source checkout, scripts/benchmark_plan.py prepares six synthetic maintenance cases across baseline, V4 and V5. It rotates variant order and hashes the initial source and oracle programs. It does not start Codex or consume model turns.

~~~powershell
python -X utf8 scripts/benchmark_plan.py --out D:/Temp/orqen-screening
~~~

The initial screening contains 18 English-language jobs. The larger EN/VI corpus and live variant runner remain unfinished. Plan metadata explicitly marks isolation as unverified.

Tests establish that each initial case fails its oracle and that known reference fixes pass. Oracle evaluation runs in a disposable copy so mutation checks cannot alter the candidate files.

Before starting live work, verify independent Codex profiles and skill instructions for every variant, resolve the workspace sandbox failure, freeze the evaluators and obtain the agreed spending ceiling. The job plan is not itself evidence of fair model execution.

scripts/benchmark_report.py consumes a JSON list of recorded attempts. Each entry supplies case, variant, events and check_receipt paths relative to the manifest. Events must be actual CLI JSONL and check receipts must come from the independent evaluator. Use the variants baseline, v4 and v5.

The report rejects unequal case and attempt counts. All recorded attempts contribute token cost, including failures. Cached input is not added twice. Missing usage or observed agent delegation makes usage incomplete. Acceptance is calculated from supplied checks, not model self-reports. Isolation, oracle independence and statistical confidence still require separate verification.

The current offline tests and generated job plan do not demonstrate V5 token savings.

## Offline profile audit

scripts/benchmark_profiles.py freezes V4 and V5 from Git commits and prepares separate CODEX_HOME configurations. It disables the user's installed Swarm/ORQEN registrations, adds the expected local skill and global trigger per variant, and inspects Codex debug prompt-input without model execution. The audit resolves skill-root aliases before comparing paths. It fingerprints configuration and skill files, copies no authentication and stores raw prompt audits only in the chosen local output folder.

The actual local audit passed for baseline, V4 commit f15a28f and V5 commit 97029ef. This proves initial catalog and trigger separation for that CLI, not live activation or oracle access isolation.

## Complete synthetic corpus

scripts/benchmark_corpus.py prepares 24 coding cases and 12 negative controls split evenly across EN/VI. One repetition produces 108 jobs across three variants. Three repetitions produce 324 jobs. Two JS cases require Node. This remains a synthetic corpus and does not replace testing on real user repositories.

## Explicit live runner

scripts/benchmark_run.py requires --live and an explicit job ceiling. The default ceiling is 18. It checks profile fingerprints and each profile's workspace sandbox before paid requests, stops on timeouts, failed CLI execution or incomplete usage, and retains failed-attempt cost.

The current runner disables delegation consistently across variants. It measures a single-executor condition and cannot establish multi-agent savings. Activation observations come from returned skill text, with unknown model-call counts kept unknown. Negative controls check the supplied file oracle and record skill reads, not semantic answer quality.

Live execution has not been performed. The spending ceiling remains undecided and the current Windows sandbox probe fails.

## Windows launch-context finding

The workspace sandbox probe failed under the desktop agent but passed when launched by the existing Explorer desktop shell, using the same normal user and workspace permission profile. No service or security setting was changed.

Upstream reports describe the same distinction at https://github.com/openai/codex/issues/69167 and package-identity loss at https://github.com/openai/codex/issues/60633. These are reports, not a guaranteed recovery procedure.

The owner approved official sign-in for three isolated profiles. Authentication is being prepared under the user's private Codex directory. No auth.json copy is used. Only normal-shell profile probes that pass may proceed to the authorized 18-session batch.
