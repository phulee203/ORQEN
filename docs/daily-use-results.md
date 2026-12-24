# Daily-use checkpoint

Installed Stable source `68f0a09` was compared with candidate `c627496`. This is a small functional screening exercise, not a general savings claim or billing estimate. The version remains `5.0.0-beta.1`.

The isolated candidate passed **306 tests**, zero failures, errors or skips, in 964.787 seconds. Offline evaluators rejected all buggy fixtures and accepted known fixes. Chrome/Playwright UI lifecycle, EN/VI switching and responsive checks passed separately using simulated model responses.

Exactly six root sessions ran, one turn each, using `gpt-6.1-sol / low`. Per-case prompts, source, tools and permission policy matched. LRU and JavaScript ran new first; README ran old first. No additional session, subagent, announced retry or reroute occurred. Every run completed below the advisory 10,000-token target, passed independent grading and preserved protected files. Provider-internal retries are not fully observable.

| Case | Old fresh + output | New fresh + output | Reduction | Old/new seconds | Independent check |
|---|---:|---:|---:|---|---|
| Python LRU | 3,212 | 3,680 | -14.57% | 15.439 / 18.301 | 6/6 each |
| Exact README edit | 5,387 | 3,399 | 36.90% | 23.256 / 20.924 | Exact bytes, both pass |
| JavaScript falsy values | 5,368 | 3,450 | 35.73% | 17.079 / 18.355 | 6 assertions each |
| Total | **13,967** | **10,529** | **24.62%** | **55.774 / 57.580** | All accepted |

Fresh input means input minus cached input. Old/new output was 1,060 / 955 tokens; cache was 141,040 / 125,737. Total trial fresh input plus output was **24,496**. Cache is reported separately and is not assumed free. No dollar cost is inferred.

Command executions were 3/3 for LRU, 4/4 for README and 3/3 for JavaScript. New runs used the documented verify helper without inspecting its help or implementation; old README and JavaScript runs inspected the CLI. This supports the shorter instruction's usefulness, but does not isolate its causal effect from model variability or cache state. LRU became more expensive; aggregate elapsed time increased. One pair per synthetic case cannot establish savings across real projects or a 25–30% target.

## Controller accounting

All three experiment reports reference the same controller host task. Count it once, rather than summing per-pair controller totals. The shared six-session ledger is exhausted; do not reset reservations for replacement trials.

The controller had recorded 439,413 fresh-input-plus-output tokens at the first fixture-preparation snapshot. Immediately before/after live execution it recorded 499,369 / 501,734: a **2,365-token observed interval**, separate from the 24,496 trial tokens. This interval is not per-function attribution or the whole development cost. A later whole-task snapshot exceeded 503,000 tokens, including earlier planning, implementation, repairs and verification. It was still running and incomplete. Do not present the interval as the entire controller bill or infer end-to-end savings.

Machine-local reports and raw events remain outside this repository. They retain frozen hashes, exact commits, terminal usage, snapshots and reservations. A later local `--grade` refresh updates completed controller telemetry without starting a model.

## Release boundary

Trials inherited this host's already-authorized full-access policy, checked before each turn. They did **not** validate Windows workspace sandbox provisioning. No security configuration changed. Autonomous skill activation across machines remains unverified.

The candidate was promoted after passing the checks, with its previous Stable payload retained for rollback. Functional improvements can ship; universal savings and commercial readiness remain outside this evidence. See [Vietnamese notes](daily-use-results.vi.md), [runner instructions](paired-benchmark.md) and [validation history](source-validation.md).
