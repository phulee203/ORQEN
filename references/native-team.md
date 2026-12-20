# Persistent native teams

Use this protocol only when persistent tracking is useful. For small work keep the lightweight workflow in SKILL.md. Respect the host's delegation policy. Resolve scripts from the installed skill root.

## Execute with native agents

1. Inspect project instructions, relevant files and existing changes. Define observable acceptance checks. Split independent scopes across real workers. Give each file one writer at a time. Use dependencies for shared files, integration and handoffs. For tightly coupled work use one implementer and an independent reviewer. Respect slot limits, reuse agents in waves and inherit the model by default.
2. Create a board for the real roster, then add actual tasks with owners and reviewers. Save the returned ID. Give the user a short roster and a clickable absolute `html` viewer path. On Windows use forward slashes in links. Reset `$B` in each new PowerShell session.

```powershell
$B = Join-Path $HOME '.agents/skills/orqen/scripts/board.py'
python -B $B start 'Search pagination' --worker api 'Own handler' --worker tests 'Own regression tests' --verifier review 'Verify both changes'
python -B $B add ID 'Fix page boundaries' --owner api --reviewer review --brief 'Change search.py only. Check empty pages.'
python -B $B add ID 'Regression tests' --owner tests --reviewer review --brief 'Own test_search.py. Cover repeated results.'
python -B $B tasks ID --ready
```

3. **Spawn the workers** with `spawn_agent`, concurrently where independent, using `fork_turns=none` when available. Launch the independent reviewer when useful. Provide project path, constraints, goal, owned files, task ID, exclusions, checks, board path, run ID and roster. Give each member the instructions below. Map names to real agent IDs. The board records coordination. Posting alone does not wake a worker.
4. As coordinator use `send_message` for running agents and `followup_task` for idle ones. Relay handoffs and user direction. Wake the next owner when prerequisites pass. Read missed posts with `board ID --after N`. Use native waits between reports. Handle independent integration work meanwhile. If a tool is unavailable, continue with available tools and disclose exactly what could not run.
5. Inspect the combined result and run the acceptance checks. Resolve failures and recheck affected work before `finish ID done 'evidence'`. Use `blocked` only for a genuine terminal blocker. Report the deliverable, concrete checks, outstanding limitations and board link. Boards live under `CODEX_SWARM_HOME` or `~/.codex/swarm` by default.

## Instructions for members

Use `python -B $B` followed by the commands below. If a member cannot access the board, the coordinator can record its real handoff.

- Read `inbox ID NAME --json` and `tasks ID --member NAME --json`. Acknowledge handled deliveries with `ack ID NAME SEQ`. Claim a ready assignment with `claim ID T1 NAME` before editing. Unassigned work can be claimed once. If the claim fails, check ownership and dependencies before proceeding.
- Send meaningful facts via `post ID NAME 'message' --to PEER` and notify the recipient through native messaging. Repeat `--to` or use `'@workers'` or `'@all'`. Report actual blockers with `block ID T1 NAME 'reason'`. Submit deliverables, paths, checks and limitations via `submit ID T1 NAME 'evidence'`. Then notify the reviewer.
- Review independently against real files or evidence. Read the current submission number. Use `accept ID T1 review 'checks' --revision 1` or `changes ID T1 review 'specific failure' --revision 1` with the revision actually inspected. Wake the same owner to claim and resubmit corrections. Recheck the new revision.
- For prerequisites, repeat `--depends T1` on `add`. To reassign, stop the former owner before `release ID T1 coordinator 'reason'` and `assign ID T1 NAME`. Before `reopen ID T1 coordinator 'reason'`, stop affected dependents. Their old results will be invalidated. Recheck in dependency order. Member states follow tasks automatically. Mark a genuinely idle member with no outstanding tasks via `post ID coordinator 'summary' --for NAME --state done`.
