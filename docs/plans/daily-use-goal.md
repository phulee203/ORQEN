# ORQEN daily-use Goal

## Owner decisions

Complete a reliable daily-use build and check efficiency on several task types. At most six additional gpt-6.1-sol / low root sessions are authorized, with an advisory target of 10,000 fresh-input-plus-output tokens each. No subagents, automatic retries or replacement trials. Controller usage is separate. After verification, update Stable and push GitHub. Existing reservations are never reset after interruption.

## Execution

1. Keep the installed build and its rollback snapshot available as a baseline. Reconcile current commits and readiness receipts. Use the short verify command without reading CLI implementation. Work sequentially and keep detailed logs local.
2. Extend the local paired runner to three frozen cases, using the existing LRU Python bug, an exact README substitution and a small JavaScript bug. Validate each buggy fixture and known reference fix offline. Preserve independent evaluators and restrict editable files. Use a single shared six-session ledger. Default mode stays offline.
3. Test task usage boundaries, missing receipts, log rollover, wrong edits, unexpected files, preflight failures, stale readiness and budget exhaustion. Run focused checks while editing and one full candidate regression after code is frozen. Check isolated install/update/uninstall and rollback. Resolve actual failures before releasing.
4. Freeze the candidate commit and installed-Stable baseline 68f0a09. Run one pair per case with identical model, effort, source, prompt, tool configuration and permission policy. Alternate pair order. Preflight every case locally before consuming any model reservation. Stop further trials on infrastructure or telemetry failure. Do not spend unused reservations on replacement runs without new approval.
5. Produce one local report with per-case quality, fresh input, output, cache, time, tool calls, failures, retries and controller coverage. One pair per case is exploratory. A 25% savings target is a hypothesis, not a release promise. Release functional improvements that pass checks and disclose uncertain savings. Disable a demonstrated harmful optimization rather than hiding its failed trial.
6. Promote only the verified candidate, retain rollback, update EN/VI setup and trial documentation, push the reviewed commits, verify remote SHA and recheck source installation from a clean clone. Do not rename the product, add commerce or change providers in this Goal.

## Completion evidence

No critical correctness, permission or user-file preservation failure remains. Required tests pass on the final candidate. Installed Stable matches its validated payload and can be rolled back. GitHub matches the reviewed source. All model reservations and observed costs are accounted for, with unknown or pending usage explicit. Publish limitations for host-dependent activation and Windows sandbox behavior. No general savings claim without sufficient matched evidence.
