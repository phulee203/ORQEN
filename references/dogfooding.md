# Developing ORQEN with ORQEN

Keep the installed Stable skill separate from the Dev checkout. Stage a local candidate, validate its copied payload with the Dev test suite, and promote only after the receipt passes:

```powershell
python scripts/dogfood.py prepare
python scripts/dogfood.py validate <candidate-id>
python scripts/dogfood.py promote <candidate-id>
```

The candidate and numeric receipts live under `CODEX_HOME/orqen/dogfood` (or the default Codex data folder). Promotion saves the previous managed Stable skill there; rollback is available with `python scripts/dogfood.py rollback <candidate-id>`. It refuses to replace Stable if the candidate, backup, or current Stable no longer matches its recorded digest. Version numbers stay unchanged unless the release itself needs a version change.

For machine-local usage evidence, pass a selected CLI event file to `python scripts/dogfood.py record --events <path> --candidate-id <candidate-id>`. The script stores observed numeric totals only. It does not copy event logs, prompts, source, or file paths. Missing telemetry remains unknown. Do not use a prior development run as a Codex baseline.
