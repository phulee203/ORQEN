# Local task usage

Run `ORQEN.cmd task-cost report --thread UUID` from the source checkout or invoke scripts/orqen.py from the installed skill. The report selects the latest host task by default. Use --task-id TURN_ID for a retained task. A host turn boundary is not necessarily an entire multi-turn project request.

The incremental reader stores its byte offset, file identity, counters and up to 50 task summaries under CODEX_HOME/orqen/task-cost. It reads newly appended complete lines after the first scan. An unfinished final line is retried later. It stores no prompt or source text. Completed host tasks report observed root counters. Independent child usage remains unverified. Running tasks report only recorded usage so far. Pending usage and displaying this report may add cost after the selected snapshot.

For a manually defined task spanning several turns, run task-cost begin --thread UUID before work. Save the returned task_id and run task-cost end --thread UUID --task-id TASK_ID afterward. End one explicit task before beginning another in that session. These boundaries use the latest observed snapshots. If a baseline is absent or counters reset, usage remains unknown. Manual boundaries currently scan the session log at both ends.

Use --budget 20000 to change the advisory threshold. Warning begins at 80%, exceeded at 100%. The threshold neither enforces host limits nor estimates a bill. Keep whole-session cost separate. Do not compare different scopes as equivalent tasks. These commands start no model session.
