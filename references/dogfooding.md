# Developing ORQEN with ORQEN

Keep the installed Stable skill separate from the Dev checkout. Stage a local candidate, validate its copied payload with the Dev test suite, and promote only after the receipt passes:

```powershell
python scripts/dogfood.py prepare
python scripts/dogfood.py validate <candidate-id>
python scripts/dogfood.py promote <candidate-id>
```

The candidate and numeric receipts live under `CODEX_HOME/orqen/dogfood` (or the default Codex data folder). Promotion saves the previous managed Stable skill there; rollback is available with `python scripts/dogfood.py rollback <candidate-id>`. It refuses to replace Stable if the candidate, backup, or current Stable no longer matches its recorded digest. Version numbers stay unchanged unless the release itself needs a version change.

Default validation runs the full repository test suite. If that run times out, its status remains `timeout`. After a full Dev regression has passed, the candidate's focused M0/M1/M3 tests can run with `python scripts/dogfood.py validate <candidate-id> --focused`; the receipt names that narrower scope. Each attempt is kept separately, and timeout is never converted to pass.

Validation exits successfully only for `passed`. Other outcomes show the verifier's bounded, sensitive-data-filtered diagnostics at the terminal when available. Diagnostic text is not persisted in candidate metadata or validation attempts; saved receipts retain status, scope, timing and counts.

For machine-local usage evidence, pass a selected CLI event file to `python scripts/dogfood.py record --events <path> --candidate-id <candidate-id>`. The script stores observed numeric totals only. It does not copy event logs, prompts, source, or file paths. Missing telemetry remains unknown. `orqen stats --log <path>` reports the same counters for inspection. Cached input is a subset of input; uncached input is derived only when both values are present. Shell segments are declared commands, not proof each child ran. Worker usage stays separate when the host does not expose whether parent totals already include it. Do not use a prior development run as a Codex baseline.

Project `.orqen.json` profiles can be run together with `python scripts/orqen.py verify --all`. Checks run locally and sequentially, one receipt per check, with one compact batch result. A successful check omits its log; failures keep bounded output, with an overall output cap for the batch.
