# Task measurement and small-edit validation

The current Stable payload SHA-256 is eea65523f16f03f981786dde0d9416847ed0b57e29ad2b1e14fea698f7afeaba, version 5.0.0-beta.1. The previous managed Stable was retained for rollback and comparison.

## Implemented

- task-cost report reads host task_started/task_complete boundaries and cumulative root usage. It keeps a numeric-only cursor, reads new complete lines, joins verified chronological JSONL segments and retries a partially written final line. At most 50 task summaries are retained. Missing baselines, missing fresh usage or resets remain unknown. Explicit begin/end supports manually defined scopes without charging prior chat history to the new task.
- Native routing describes literal README checks and returns the requested substitution. literal-check verifies immutable Git commits using the same local proof as the panel. Wrong, ambiguous, additional or risky changes keep the review path. Git application approval remains required. English and accented/unaccented Vietnamese substitutions are recognized.
- SKILL.md was reduced from 4,803 to 3,202 characters/UTF-8 bytes by moving detailed task-measurement instructions to a reference. This is a text-size measurement, not a verified token-savings percentage.

## Verification

The final isolated candidate passed all 298 tests in 814.986 seconds, zero skips/failures/errors. Focused tests cover two consecutive tasks, old chat usage, duplicate snapshots, resets, partial lines, rollover, absent baselines and missing new usage. The local Git checker accepts the exact edit and rejects extra files. Panel tests confirm correct EN/VI literal edits use only the work turn while wrong edits still request review.

An actual isolated install ran begin/end through the installed CLI, measured the expected 60 tokens from synthetic counters and uninstalled without removing its disposable session log. After promotion, the installed report command read a completed task in an existing local session. Doctor confirmed one registration, global activation and no pending recovery. No new model session or paid benchmark was started.

## Limits

Host turn boundaries may cover only part of a semantic task spanning several turns. Use explicit boundaries when needed. Reports include available root snapshots, not pending receipts or independently verified child-agent totals. Manual begin/end still scans the log at both ends. Automatic report rebuilds its cursor when log segments change. Compressed archives are not read. Budget warnings are advisory.

The panel already had a local proof for exact English README edits. This change extends bilingual matching, exposes the checker to native workflows and clarifies native routing. It does not establish a newly eliminated reviewer turn for every existing English task. Comparative model-token savings and cross-machine autonomous activation remain unverified. Windows CLI sandbox limitations remain documented in README.
