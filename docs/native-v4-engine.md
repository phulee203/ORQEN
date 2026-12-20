# V4.2 shared engine

The native skill and optional panel now use scripts/engine.py for offline routing and planner limits. The panel retains router.route as a compatibility adapter. Native chat calls scripts/native_route.py when a task needs routing assistance.

The shared decisions include conservative task decomposition, risk detection, owner assignment, host concurrency caps and whether extra planning is justified. Existing context extraction and skill-selection helpers are reused. Small native tasks continue directly without a helper call.

Native output omits duplicate task titles and acceptance text, inherits the host model and contains no source text unless --workspace is supplied. Context extraction is bounded to 2400 characters per fragment and 4800 characters total. The helper spends no AI turns.

Execution remains specific to the host. Native chat uses its existing conversation and native agent tools. The panel uses its scheduler, CLI turns, Git isolation and persistent budget ledger. Native budget accounting is not yet a shared ledger. A native one-executor route uses no extra agent.

Review continues to depend on actual changes and verification. The engine does not claim a patch is safe merely because routing succeeded. Existing panel review exemptions require Git evidence.

See [native routing instructions](../references/native-routing.md) and [installation](native-v4.md). V4 remains a native preview. Routing parity and offline tests do not establish a measured token-saving percentage.

Validation results are recorded in v4-engine-results.json. The initial V4.0/4.1 smoke evidence remains a historical snapshot in v4-smoke-results.json.

The regression run passed 156 tests. Final focused verification passed 10 engine tests, including 30 native/panel parity combinations, modern skill discovery, compact output, opt-in context and no process calls from decision-making. Twenty installer checks, six semantic checks and seventeen panel Auto checks passed. UI lifecycle tests passed at 320, 360, 768 and 1280 pixel widths. The installed core and skill files were byte-compared with the checkout. No live model benchmark was run for this change.
