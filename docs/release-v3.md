# Swarm Anything V3 release notes

V3 adds Auto routing, focused context extraction and criterion-based reviews to the local panel.

## Validation

The release was tested with 126 Python tests and a Chrome workflow covering planning, editing, reviews, pause/resume, retry, apply and rollback.

A local live comparison used gpt-6.1-sol with low reasoning effort on six synthetic maintenance tasks. V2 consumed 621,760 total input/output tokens and accepted five tasks. V3 consumed 419,585 tokens and accepted all six. The observed reduction was 32.52%.

Each case ran once. V2 requested changes on the timeout task and that usage is included. Four early cases preceded final reviewer changes, while the two held-out cases matched the final runtime revision. The results include cached input and do not imply equivalent billing savings or universal performance.

## Verification levels

- L0 compares an exact requested text replacement with Git evidence.
- L1 currently verifies a narrowly specified Python line-ending normalization with exact bytes and AST comparison.
- L2 uses an independent AI reviewer for other code changes or insufficient local evidence.

Passing existing tests alone does not prove that every requirement is satisfied. Native chat retains the permissions and runtime limitations described in SKILL.md.

## English and Vietnamese interface

English is the default interface. Use EN / VI in the toolbar to change language without starting a new session. Task descriptions, source code and agent reports remain in their original language. Raw CLI diagnostics and some server messages may remain in their original language.

The refreshed dashboard uses a graphite palette, high-contrast task controls and responsive layouts. README screenshots use synthetic sessions with simulated agents. No model calls are required to reproduce the UI test.
