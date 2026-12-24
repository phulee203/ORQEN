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


def session_files(thread):
    if not isinstance(thread, str) or not re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}', thread):
        raise ValueError('Provide a valid thread UUID.')
    root = Path(os.environ.get('CODEX_HOME', Path.home() / '.codex')) / 'sessions'
    files = list(root.rglob('*' + thread + '*.jsonl'))
    if not files:
        raise ValueError('No plain JSONL session log was found.')
    if len(files)>1:
        for path in files:
            with path.open('rb') as file:
                row=json.loads(file.readline())
            if row.get('type')!='session_meta' or row.get('payload',{}).get('id')!=thread:
                raise ValueError('Ambiguous session files; identity could not be verified.')
    return sorted(files,key=lambda p:p.name)


class LogStream:
    """Seek over chronological, append-only JSONL segments without copying logs."""
    def __init__(self, paths):
        self.files=[]
        try:
            for path in paths:
                self.files.append(path.open('rb'))
        except OSError:
            self.close()
            raise
        self.sizes=[os.fstat(f.fileno()).st_size for f in self.files]
        self.index=0
        self.position=0

    def close(self):
        for file in self.files:
            file.close()

    def seek(self, offset):
        self.position=offset
        self.index=0
        while self.index<len(self.files)-1 and offset>=self.sizes[self.index]:
            offset-=self.sizes[self.index]
            self.index+=1
        self.files[self.index].seek(offset)

    def tell(self):
        return self.position

    def readline(self):
        while True:
            line=self.files[self.index].readline()
            if line or self.index==len(self.files)-1:
                self.position+=len(line)
                return line
            self.index+=1
            self.files[self.index].seek(0)

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.close()


def inspect(thread, budget=20000):
    def lines():
        for path in session_files(thread):
            with path.open(encoding='utf-8') as file:
                yield from file
    return summarize(lines(), budget)
