# Swarm Anything V4 Skill First Implementation Plan

**Goal** — Install once per user. Give Codex a normal task in any supported project. Get verified work in the same conversation without opening a panel or managing agents.

**Architecture** — Use a short global instruction for discovery, a small native skill for decisions, and shared Python helpers for complex tasks. Codex owns the conversation and execution permissions. The dashboard is an optional client.

**Tech stack** — Codex skills, AGENTS.md, Python, PowerShell, existing JS/TS symbol extraction and Playwright tests.

## 1. P0 — Establish a baseline before changing activation

- [ ] Create tests/fixtures/native_prompts.json with 24 eligible prompts (12 EN, 12 VI across fixes, features, tests, docs, multi-module changes and refactoring) and 12 negative controls (conversation, explanations, explicit opt-outs and unrelated requests). No invocation keywords in positive cases.
- [ ] Create tests/benchmark_native.py and tests/test_benchmark_native.py. Record separate events for skill load, routing decision, actual delegation, checks and final outcome. Treat missing evidence as unknown, never a successful activation. Test with mock events first.
- [ ] Run a V3 baseline in disposable projects with the same model, effort, permissions and initial files. Record native V3 and plain Codex separately. Keep panel results separate. Gate paid runs behind explicit budget and turn limits.

## 2. P0 — Make the native route the default

- [ ] Add tests/test_skill_contract.py. First demonstrate the current default opens the panel and the description excludes ordinary work.
- [ ] Update SKILL.md and agents/openai.yaml. Keep implicit invocation enabled. Describe concrete triggers and exclusions. Bare invocation uses a pending task or asks for an objective. Only an explicit UI request launches the panel. Preserve board and resume commands for existing sessions.
- [ ] Move detailed protocols into references/native-team.md and references/panel.md. Load only the selected branch. Do not load the panel guide on chat tasks.
- [ ] Test that a simple edit needs no board, background server, second Codex CLI session, planner or reviewer. Verify the relevant diff and run the smallest useful check.
- [ ] Run python -m unittest discover -s tests -p test_skill_contract.py. Commit after green.

## 3. P0 — One-time installation and recovery

- [ ] Create tests/test_install.py using temporary HOME, USERPROFILE and CODEX_HOME. Cover spaces, Unicode, existing user instructions, overrides, V3 junctions, duplicate skill names, a second install, interrupted update and uninstall.
- [ ] Implement scripts/install.py with install, doctor, update and uninstall plus --dry-run. Target ~/.agents/skills/swarm. Detect legacy ~/.codex/skills/swarm and resolve junctions before migration. Never delete a linked source or overwrite an unmanaged installation.
- [ ] Default install explains and adds one marked block to the effective global instructions after consent during setup. Offer --skill-only without global changes. Preserve unrelated text, encoding and line endings. Back up, write atomically, verify and roll back on failure. If an override shadows the base file, explain the conflict and avoid silently editing temporary overrides.
- [ ] Proposed global block under 80 tokens, measured on the selected model

> For coding, testing, refactoring and project documentation tasks, use the swarm skill when available. Keep simple work local. Respect project rules and user opt-outs. Skip general conversation and explanation-only questions.

- [ ] Doctor checks path resolution, duplicate registrations, instruction precedence and dependencies. Verify discovery in a fresh Codex session across two projects. Report degraded capabilities without claiming activation. No project files, MCP configuration or model defaults changed by installation.
- [ ] Run python -m unittest discover -s tests -p test_install.py. Confirm install twice produces identical files and uninstall restores prior content while retaining later user edits.

## 4. P1 — Share routing and minimize overhead

- [ ] Extend tests/test_auto.py and tests/test_semantic.py with equivalent native and panel inputs. Include one coupled three-file change, independent frontend/backend edits, a risky one-line change, disabled agents and unavailable skills.
- [ ] Reuse scripts/router.py route(goal, payload), scripts/auto_planner.py and scripts/budget.py. Add scripts/native_route.py as a local JSON adapter for nontrivial cases. Return scope, dependencies, suggested skills, checks, review level, worker cap and reason. Never start a panel worker from native chat.
- [ ] For trivial work use a short inline rule without Python startup. For coupled work keep a single writer. Delegate independent scopes only when authorized and expected savings justify coordination. Bound by available slots and quota. Fall back to serial execution if restricted.
- [ ] Use visible skill metadata first. Read only relevant instructions. Reuse scripts/context.py and scripts/symbols.cjs for focused context. Widen to callers, imports and tests when needed. Handoff includes changed paths, checks, blockers and remaining risks. Never recursively activate Swarm in workers.
- [ ] Use targeted deterministic checks by default. Escalate review by risk and evidence. Keep host model defaults unless explicitly configurable and permitted. No automatic changes to installed plugins.
- [ ] Run python -m unittest discover -s tests -p "test_*.py". Commit routing separately from context changes.

## 5. P2 — Optional visibility and distribution

- [ ] Modify scripts/board.py and scripts/console.py only as needed for read-only native progress. Existing panel sessions retain their original executor. Opening and closing a viewer must never launch duplicate workers or cancel chat work.
- [ ] Extend tests/ui_e2e.py for viewer lifecycle and EN/VI. Run python tests/ui_e2e.py.
- [ ] Rewrite README.md and README.vi.md around installation, a plain-language request, verification, opt-out and uninstall. Move dashboard screenshots and advanced controls below native examples. Evaluate plugin packaging after native validation.

## Release criteria — proposed targets, not measured results

- [ ] Smoke test six representative cases before the full benchmark. Repeat the 36-case corpus three times per variant in fresh sessions. Use paired inputs and rotate order. Report per-language outcomes, failures, timeouts, median latency, input, cached input and output tokens. Count all workers and retries.
- [ ] At least 95% confirmed activation on eligible prompts, at most 5% false activation, zero violations of explicit opt-out, zero unsolicited UI launches and zero extra agents on trivial tasks. Report raw counts. Missing telemetry blocks an activation claim.
- [ ] No regression in acceptance against either baseline, no critical failures. Target 25–30% lower aggregate tokens on complex tasks versus native V3. Report simple-task overhead separately against plain Codex with a 5% target ceiling. Do not infer billing savings from token counts alone.
- [ ] Validate Windows first. Publish support only for tested hosts. Keep V3 installed until the release gates pass. If discovery is unreliable, report measured limits and retain explicit invocation as fallback.

## References

- [Codex skills](https://developers.openai.com/codex/skills/)
- [Global and project instructions](https://developers.openai.com/codex/guides/agents-md/)
- [Subagents](https://developers.openai.com/codex/subagents/)
