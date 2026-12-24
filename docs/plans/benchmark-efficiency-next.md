# Next efficiency work after the second LRU pair

## Observed evidence

The old 7d475c0 variant used 4,430 fresh-input-plus-output tokens in 21.488 seconds. The new 68f0a09 variant used 4,158 in 23.463 seconds. Both passed six independent tests. New was 6.14% lower on the chosen token metric and about 9.2% slower. This remains a single stochastic pair.

Old made three shell calls and returned 7,967 command-output characters. New made four calls and returned 6,164 characters, approximately 22.6% less output. New read an extra section of scripts/orqen.py to establish verify syntax. Both used one file edit and no reviewer or subagent. The README-specific local checker was not relevant to this Python LRU task.

Total recorded input plus output including cache grew from 47,560 to 58,586 tokens, about 23.2%. Cache input was 43,130 versus 54,428. Cached traffic is not free by definition, so a 6.14% improvement on fresh-plus-output is not proof of the same billing improvement. Actual provider rates are not in the evidence.

Controller usage is now closed at 24,834 fresh-input-plus-output tokens, comprising 14,245 fresh input and 10,589 output. The two trials used 8,588, making the separately observed subtotal 33,422. Controller duration was 325.934 seconds. Its first request contributed only 443 fresh-plus-output tokens, so a large initial cache miss was not the main explanation here. Fourteen exec calls included diagnosing workspace provisioning, correcting MCP override syntax, removing an unsupported legacy permission profile, testing compatibility and updating evidence. No extra paid trial was started during that diagnosis.

## Work order

### P0 · Freeze the benchmark before another paid run

1. Separate setup/repair usage from execution usage. Save root-controller start/end snapshots, trial usage and pending coverage independently. Summarize from local scripts. Never assign zero to missing orchestration usage.
2. Persist the permission choice and effective model/effort, CLI version, runner hashes, catalog audit and source/test hashes. Keep the verified parent full-access option explicit and equivalent for both variants. Do not present it as a passed workspace-sandbox probe.
3. Add simulated tests for the exact configuration failures seen here, a failed sandbox, unknown built-in profile, MCP override names, dropped transport and missing terminal usage. All failures must occur before a paid turn where detectable. Model budget reservations survive interruption. Do not retry a variant automatically.
4. Make prepare, preflight, execute, grade and report separate durable stages under one command. An offline preflight creates a frozen readiness receipt. A later authorized execution rechecks unchanged inputs and consumes the approved session allowance. No model-driven repair loop in execution mode.
5. Generate the compact table, paired totals, scope, completed controller usage when available and missing-data notices locally. A conversational summary should require one final read, not repeated inspection of event logs.

Acceptance is zero model requests in offline and rejected-budget tests, identical output on repeated local grading, no overwrite of historical evidence, and a simulated full pair without manual file inspection or repeated log polling. Target at most two controller tool interactions for an already-ready run. Measure the controller separately instead of assuming that target guarantees a token cap.

### P0 · Remove the extra verify-discovery turn

1. Give SKILL.md one canonical explicit verify command, with clear workspace and command-separator syntax. Keep uncommon options in references. Inspect help rather than source only when that command is insufficient.
2. For a small one-file bug with a known check, batch reading the supplied scope and local rules. Then edit and execute the focused check. Avoid a planner, reviewer, context collector or usage query unless needed. Do not remove verification.
3. Replay the observed LRU tool sequences offline. Compare returned bytes, shell calls, repeated reads and retained diagnostics. Ensure timeout, failed tests, missing tests and sensitive output remain distinct. Use mock runners to verify that syntax discovery does not add a shell call in the scripted supported path.

Acceptance is a documented path requiring no CLI source inspection and no more shell calls than the old three-call trace for this case. This establishes a supported efficient path, not guaranteed model adherence. A future paid comparison must verify actual behavior.

### P1 · Test the optimization on the right cases

Prepare offline cases for exact README substitution, a small Python bug, JS/TS, and a multi-file task with repeated context. Include incorrect edits and extra-file edits to test rejection. Keep one case aside from tuning. Existing Stable remains available through its saved snapshot.

After a separately approved budget, compare on identical source, model, effort, permissions and tool configuration. Alternate order over multiple repetitions and report each pair, not only the best result. Analyze fresh input, output, cache traffic, total traffic, time, tool calls and quality together. Only compute billing cost with known provider rates. Keep all failed attempts in cost accounting. Do not publish a general savings percentage from the two LRU pairs.

## Scope

This document authorizes no additional model runs. No paid benchmark, provider switch, Stable promotion or GitHub publication is part of this planning step. First improve the runner and the small-task instructions with local tests. Preserve the user's existing untracked completion plan.
