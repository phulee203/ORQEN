# Native V4 preview

Install once from the source checkout with Python 3.9 or newer.

~~~powershell
python -X utf8 scripts/install.py install --dry-run
python -X utf8 scripts/install.py install
python -X utf8 scripts/install.py doctor
~~~

The installer copies a standalone skill to ~/.agents/skills/swarm and adds a marked instruction to $CODEX_HOME/AGENTS.md. The native skill is loaded only when selected. Small tasks run directly with targeted checks. Persistent board and dashboard instructions live in separate references and are read only when needed. The installer does not change model settings, MCP configuration or project files.

An existing non-empty AGENTS.override.md blocks global activation. Resolve that override or install with --skill-only. Unmanaged canonical installations and extra registrations with the same name are reported without replacement.

Recognized V3 registrations under $CODEX_HOME/skills/swarm are moved outside skill discovery. Windows junction targets remain untouched. On uninstall, the registration is restored. Existing panel sessions and the original V3 source remain available.

## Update and recovery

Keep the source checkout outside the installed skill directory. Update the checkout, then run the installer from that checkout.

~~~powershell
git pull
python -X utf8 scripts/install.py update
~~~

Each mutation is journaled before changing disk. Files are written with atomic replacement. A failed update rolls back the skill, registration, receipt and global instructions. If the process is killed, the next install, update or uninstall first replays the recovery journal. Operating-system locks prevent concurrent installers and release when the process exits.

Backups, installation receipts and transaction snapshots live in $CODEX_HOME/swarm-install-v4, outside skill discovery. Backups are retained. Doctor shows pending recovery without changing files.

~~~powershell
python -X utf8 scripts/install.py uninstall
~~~

Uninstall removes the marked instruction and preserves unrelated bytes, including later user edits, UTF-8 BOM and line endings. It restores a migrated V3 registration. A conflicting restoration path causes rollback.

## Validation on the development machine

Windows, Python 3.14.6 and Codex CLI 0.179.0 were used. Twenty installer tests cover Unicode paths, idempotent instructions, legacy directories and junctions, conflicting registrations, overrides, failed writes, recovery after a killed updater and repeated recovery. Five event-parser tests reject self-reported activation and failed reads as evidence.

Installation and repeated update completed on the actual user profile. Doctor found exactly one user-level Swarm registration, global activation instructions and no pending transaction. The installed optional dashboard passed its local doctor check.

Four fresh CLI smoke sessions used gpt-6.1-sol with low reasoning effort. Two independent disposable projects received ordinary EN/VI requests without Swarm invocation keywords. Logs captured the installed SKILL.md content, the requested code fix and passing tests. An explicit opt-out completed the same fix without an observed Swarm read. An explanation-only request returned an answer without a skill read or file edits. No agent spawn or dashboard launch was observed.

The first workspace-write attempt failed because the Windows runtime provisioning service was unavailable. The successful functional sessions used danger-full-access in disposable projects. The VI harness subsequently hit a console encoding error after persisting its successful result. Its result was retained, the harness output was fixed and the remaining cases ran separately.

See [sanitized results](v4-smoke-results.json). Raw logs remain local outside the repository. These are smoke checks, not a measured activation rate or comparative token benchmark. Usage includes the host's other skills and tools and repeated cached context. No token-savings percentage is asserted. Installed V4 is a native preview. VERSION remains the official V3 dashboard release.

## Repeat the live check

The live check spends model usage. It refuses to overwrite an existing case folder.

~~~powershell
python -X utf8 tests/smoke_native.py --live --out D:/Temp/swarm-v4-smoke --cases en vi optout explain
~~~

The harness runs without subagents and uses the current user's Codex authentication and instructions. It checks actual read outputs, tests the resulting files independently, records usage and reports any timeout. Start a new Codex chat after installation. Existing chats may retain their original skill catalog.

[Codex skills](https://developers.openai.com/codex/skills/) document user skill discovery and implicit selection. [Global instructions](https://developers.openai.com/codex/guides/agents-md/) document instruction precedence. Host restrictions and project instructions continue to take precedence. No skill can promise activation in every host configuration.
