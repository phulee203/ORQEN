# Auto mode

Enter a goal and select Start task. File editing is disabled by default. Auto keeps the original requirements and respects your permissions and budget.

## Planning and workers

Focused requests use one worker without an extra planning turn. Clear independent assignments may be divided. Closely related changes can share a worker. For sufficiently complex requests, Auto may spend a read-only model turn on planning if the budget allows. This is approximate routing and can make mistakes.

Advanced settings let you set a turn cap, an optional token threshold and model preferences. A running model turn can exceed a token threshold before usage is reported. Missing usage is shown as unavailable.

Manual planning remains available. Dependencies must refer to earlier tasks. Independent workers use separate Git worktrees in isolated editing mode.

## Context and skills

Swarm selects compact guidance using task signals and can extract named Python functions. JavaScript, TypeScript, JSX and TSX extraction uses the TypeScript parser.

~~~powershell
npm ci --ignore-scripts
~~~

Extraction is conservative. Ambiguous symbols, unsupported syntax, large fragments or sensitive content can prevent a source snippet from being included. Workers may expand to callers and tests when necessary. A smaller snippet does not guarantee a smaller total model session.

## Review and apply

Most code changes receive independent AI review. Reviewers must address the supplied criteria with evidence. A narrowly recognized exact text change or Python line-ending normalization can use local verification.

Review acceptance does not apply changes to your project. Inspect and verify the combined diff, then confirm its destination. If the project changes externally or Git reports conflicts, inspect the pending work before trying again.

Direct editing writes to the project immediately. It does not provide isolated apply or rollback. Keep a backup or use Git before choosing it.

## Language

The toolbar switches interface labels between English and Vietnamese. User-authored text and CLI output are preserved. Some diagnostics are emitted by the backend in their original language.

[Tiếng Việt](auto-v3.vi.md) · [Quick start](../README.md)
