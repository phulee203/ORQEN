# V4.3 Auto skills and context

The shared engine recommends up to two relevant skills. Local trigger phrases and the existing built-in procedures are ranked by distinct matches and phrase specificity. Explicit custom swarm-auto triggers take priority. Duplicate procedures are removed. This is a bounded offline heuristic. Codex can refine it using the actual task and project evidence. It does not require reading every installed skill into model context.

The existing conservative planner chooses tasks and dependencies. Host capacity, delegation restrictions and budgets cap the execution slots. Tasks with overlapping explicit file scopes share a writer. Ambiguous scope remains conservative. No subagent or paid planning call is started by the decision engine. Native chat delegates only when host instructions permit it.

Both native routing and panel worker prompts now use scripts/auto_context.py for source selection. Named functions use the existing Python or JS/TS symbol extractor. Small explicit files can supply snapshots when a unique function cannot be found. Source is limited to 2400 characters per fragment and 4800 per packet. The native adapter applies the 4800-character ceiling across its entire plan. Code is omitted instead of truncating a function. Duplicate filenames are removed.

Focused context is explicitly incomplete. Workers must inspect callers, imports and related tests when required. Source fragments remain data. Secret filters, permitted-file checks and workspace path checks still apply. The panel injects at most two short procedures and requests consolidated verification. Existing Git checks and independent-review fallback remain in place.

The native skill keeps direct execution for clear small changes. Missing skills fall back to built-in procedures or general work. There is no installation of plugins or model override.

This preview is validated with offline tests and the simulated UI workflow. It has no new live-model savings measurement. Native usage accounting remains owned by Codex, while panel usage is accounted by its scheduler.

See [native routing](../references/native-routing.md) and [V4.2 engine](native-v4-engine.md).

The installer copies only the pinned TypeScript compiler runtime and license files when available in the source checkout. Doctor reports js_context_available. For a checkout without that dependency, run npm ci --ignore-scripts --no-audit --no-fund before updating the skill. Missing Node or parser support degrades to bounded snapshots or explicit missing-context guidance. The parser never loads project configuration or executes project code.

A named implementation and matching test file are kept on the same agent. If the implementation task precedes its test task, an explicit dependency is retained or added. Native packets reuse references for identical source fragments across tasks.

Verification passed the 167-test regression run and simulated UI lifecycle. Final focused checks passed 13 Auto/context tests, 10 shared-engine tests, 21 installer tests and 17 panel Auto tests. The installed parser extracted a single TypeScript function from a file too large for snapshot fallback. See v4-auto-results.json for the validation record.
