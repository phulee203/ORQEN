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
