"""Numeric-only controller snapshots, independent of trial receipts."""
import json
import os
from pathlib import Path
from . import task_cost


def snapshot(out,stage):
    path=Path(out)/'controller-usage.json'
    rows=json.loads(path.read_text()) if path.exists() else []
    thread=os.environ.get('CODEX_THREAD_ID')
    try:
        observed=task_cost.report(thread)
    except (OSError,ValueError):
        observed=dict(usage_complete=False,recorded_new_input_plus_output=None)
    rows.append(dict(stage=stage,thread=thread,task_id=observed.get('task_id'),usage=observed))
    path.write_text(json.dumps(rows[-30:],indent=2),encoding='utf8')


def summary(out):
    path=Path(out)/'controller-usage.json'
    rows=json.loads(path.read_text()) if path.exists() else []
    tasks={}
    for row in rows:
        key=(row.get('thread'),row.get('task_id'))
        if not all(key):continue
        try:tasks[key]=task_cost.report(key[0],task_id=key[1])
        except (OSError,ValueError):tasks[key]=row['usage']
    values=[r.get('recorded_new_input_plus_output') for r in tasks.values()]
    known=bool(values) and all(type(value) is int for value in values)
    return dict(observed_tokens=sum(values) if known else None,
                usage_complete=known and all(r.get('usage_complete') for r in tasks.values()),
                tasks=list(tasks.values()),stages=rows,
                scope='Whole observed controller host tasks, including setup/repair in those tasks. Trial usage is separate; pending and independently aggregated child coverage remain unverified.')
