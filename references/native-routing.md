# Shared routing in V4.2

Use the current conversation as the executor. For a simple, clear task apply the short rules in SKILL.md without starting any helper. For uncertain or multi-part work, ask the local shared engine for a plan.

~~~powershell
python -X utf8 PATH/TO/SWARM/scripts/native_route.py --goal 'Analyze frontend and check API' --agent-limit 2
~~~

Resolve PATH/TO/SWARM from the installed SKILL.md location. Do not launch console.py or another Codex executor for native work. For sensitive or multiline objectives, send the goal over stdin instead of --goal.

Flags describe existing permissions and constraints. They never grant permission.

- --write describes a task already authorized to modify files.
- --agent-limit is the number of execution slots available, from 1 to 4.
- --no-delegation forces one executor and disables planning for parallel work.
- --max-turns and --token-limit carry known budget constraints.
- --workspace opts into the same focused extraction used by the UI. Returned fragments are at most 2400 characters each and 4800 characters total. Missing or ambiguous context must be inspected through normal project tools.

The default output contains task briefs, owners, dependencies, optional scopes and suggested skill names. It omits redundant titles and duplicate acceptance criteria. A builtin/ skill is a built-in procedure suggestion, not proof that a corresponding local skill is installed. Resolve visible installed skills only when relevant.

workers counts logical execution slots. In native chat one means the primary agent and zero additional subagents. In the panel one means its existing CLI worker. These execution environments retain their respective permissions, budget accounting and session lifecycle.

planner_limit is an upper bound when another planning step is useful and allowed. It is not an instruction to spend a model turn. Native chat can reason in its current turn and proceed when the plan is clear. The panel uses its existing budget ledger before dispatching any AI planner. Native budgets constrain the proposed plan and must also be enforced by the host; the adapter does not observe or account for native model usage.

Review remains conservative for writes and risky work. candidate-evidence-required means run deterministic checks and inspect the actual diff, then use independent review when risk or uncertainty warrants it. It never means a candidate has already passed. The panel retains its Git-verified L0/L1 exemptions and independent review fallback.

Both adapters call scripts/engine.py. The engine contains the shared routing policy and reuses the existing local planner, preserving their conservative splitting rules. It starts no model, agent or server and does not override host instructions.

V4.3 returns up to two ranked skill recommendations per task. Source packets explicitly mark incomplete evidence and suggest callers, imports and tests to inspect. Shared explicit file scopes use one writer. Recommendations remain advisory when actual project evidence requires a different scope.


For local-literal-check-then-escalate, use the returned literal_check tuple (old text, new text, README path). Run scripts/orqen.py literal-check --workspace PROJECT --before BASE_SHA --after CANDIDATE_SHA --old OLD --new NEW --file README.md against the actual immutable commits. The checker requires exactly one occurrence and only the requested text change in that file. A non-passed result needs additional review. Recheck after any edit, and preserve Git application approval. The panel already implements this local check before requesting an AI review.
