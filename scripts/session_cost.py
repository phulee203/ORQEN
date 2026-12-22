"""Read local Desktop session counters without retaining prompts or source."""
import json
import os
from pathlib import Path
import re


def summarize(lines, budget=20000):
    if budget <= 0:
        raise ValueError('Budget must be positive.')
    previous = None
    totals = [0, 0, 0]
    complete = True
    snapshots = 0
    for line in lines:
        try:
            row = json.loads(line)
        except (ValueError, TypeError):
            complete = False
            continue
        if not isinstance(row, dict):
            complete = False
            continue
        payload = row.get('payload', {})
        if not isinstance(payload, dict) or row.get('type') != 'event_msg' or payload.get('type') != 'token_count':
            continue
        info = payload.get('info') or {}
        usage = info.get('total_token_usage') if isinstance(info, dict) else None
        if not isinstance(usage, dict):
            complete = False
            continue
        values = [usage.get(key) for key in ('input_tokens', 'cached_input_tokens', 'output_tokens')]
        if any(type(value) is not int or value < 0 for value in values) or values[1] > values[0]:
            complete = False
            continue
        if previous is not None and any(a < b for a, b in zip(values, previous)):
            complete = False
        else:
            for index, value in enumerate(values):
                totals[index] += value - (previous[index] if previous else 0)
        previous = values
        snapshots += 1
    known = complete and snapshots > 0
    fresh = totals[0] - totals[1] if known else None
    total = fresh + totals[2] if known else None
    return dict(schema='orqen.session_cost.v1', usage_complete=known, usage_snapshots=snapshots,
                uncached_input_tokens=fresh, cached_input_tokens=totals[1] if known else None,
                output_tokens=totals[2] if known else None, new_input_plus_output=total,
                budget_tokens=budget, budget_advisory=True,
                budget_status='unknown' if total is None else 'exceeded' if total >= budget else
                              'warning' if total >= budget * .8 else 'within_budget',
                model_calls_started=0, worker_usage_coverage='not independently verified',
                scope='Whole root session through its last available cumulative usage snapshot. Not a billing estimate.')


def inspect(thread, budget=20000):
    if not isinstance(thread, str) or not re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}', thread):
        raise ValueError('Provide a valid thread UUID.')
    root = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex')) / 'sessions'
    files = list(root.rglob('*' + thread + '*.jsonl'))
    if len(files) != 1:
        raise ValueError('Expected exactly one session log; use stats for other event formats.')
    with files[0].open(encoding='utf-8') as lines:
        return summarize(lines, budget)
