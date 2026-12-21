"""Minimal local check history. No source, command arguments or output is stored."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
if __package__:
    from . import install
else:
    import install

def directory():
    return Path(os.environ.get("CODEX_HOME",Path.home()/".codex"))/"orqen"

def records():
    file=directory()/"history.json"
    if not file.exists():
        return []
    if file.stat().st_size>2_000_000:
        raise ValueError("History exceeds its size limit.")
    value=json.loads(file.read_text())
    if not isinstance(value,list):
        raise ValueError("Invalid local history.")
    for row in value:
        if isinstance(row,dict):
            row.setdefault('baseline_status','not_run')
    return value

def append(receipt):
    root=directory()
    with install.locked(root/"history-lock"):
        rows=records()
        baseline=receipt.get('baseline') if isinstance(receipt.get('baseline'),dict) else {}
        rows.append(dict(time=datetime.now(timezone.utc).isoformat(),status=receipt["status"],
                         exit_code=receipt["exit_code"],elapsed_seconds=receipt["elapsed_seconds"],
                         project_id=receipt.get("project_id"),check_id=receipt.get("check_id"),
                         baseline_status=baseline.get('status','not_run'),
                         model_tokens=None))
        install.atomic(root/"history.json",json.dumps(rows[-1000:],indent=2).encode())
    return rows[-1]

def clear_cache():
    root=directory()/"cache"
    removed=0
    if root.is_dir():
        for file in root.glob("*.json"):
            if file.is_file() and file.resolve().parent==root.resolve():
                file.unlink()
                removed+=1
    return dict(removed=removed)

def clear():
    """Delete only saved check history while holding the history writer lock."""
    root=directory()
    file=root/"history.json"
    with install.locked(root/"history-lock"):
        existed=file.exists()
        count=None
        if existed:
            try:
                count=len(records())
            except (OSError,ValueError):
                count=None
            file.unlink()
    return dict(records_removed=count if existed else 0,history_file_removed=existed)
