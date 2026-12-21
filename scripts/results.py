"""Shared, bounded result records for checks and reviews."""
from pathlib import Path
import hashlib
import json
import os

SCHEMA = 'orqen.result.v1'
STATUSES = frozenset(('passed', 'failed', 'skipped', 'no_tests', 'timeout', 'unverified', 'not_run'))


def identifiers(workspace, identity):
    root = Path(workspace).resolve()
    project_value = os.path.normcase(str(root))
    value = json.dumps(identity, ensure_ascii=True, separators=(',', ':'))
    project_id = hashlib.sha256(('orqen-project\0' + project_value).encode('utf-8', 'surrogatepass')).hexdigest()[:24]
    check_id = hashlib.sha256(('orqen-check\0' + value).encode('utf-8', 'surrogatepass')).hexdigest()[:24]
    return project_id, check_id


def receipt(status, *, kind, project_id=None, check_id=None, exit_code=None, elapsed_seconds=None,
            output='', output_truncated=False, output_complete=True, scope='', baseline=None,
            counts=None, reason=None, include_baseline=True, **details):
    if not isinstance(status, str) or status not in STATUSES:
        raise ValueError('Unknown result status.')
    record = dict(schema=SCHEMA, kind=kind, status=status, project_id=project_id, check_id=check_id,
                  exit_code=exit_code, elapsed_seconds=elapsed_seconds, output=output,
                  output_truncated=bool(output_truncated), output_complete=bool(output_complete), scope=scope)
    if include_baseline:
        record['baseline'] = baseline or dict(status='not_run', reason='No baseline check was run for this result.')
    if counts is not None:
        record['counts'] = counts
    if reason:
        record['reason'] = reason
    record.update({key: value for key, value in details.items() if value is not None})
    return record


def normalize(value, *, kind='command', project_id=None, check_id=None, false_status='unverified'):
    """Accept current records and conservatively adapt older boolean receipts."""
    if (isinstance(value, dict) and value.get('schema') == SCHEMA
            and isinstance(value.get('status'), str) and value.get('status') in STATUSES):
        record = dict(value)
        if 'baseline' not in record and record.get('kind') != 'review':
            record['baseline'] = dict(status='not_run', reason='No baseline check was run for this result.')
        return record
    status = value.get('status') if isinstance(value, dict) else None
    if not isinstance(status, str) or status not in STATUSES:
        ok = value.get('ok') if isinstance(value, dict) else value if isinstance(value, bool) else None
        status = 'passed' if ok is True else false_status if ok is False else 'unverified'
    source = value if isinstance(value, dict) else {}
    return receipt(status, kind=source.get('kind', kind), project_id=source.get('project_id', project_id),
                   check_id=source.get('check_id', check_id), exit_code=source.get('exit_code'),
                   elapsed_seconds=source.get('elapsed_seconds'), output=source.get('output', ''),
                   output_truncated=source.get('output_truncated', False),
                   output_complete=source.get('output_complete', True), scope=source.get('scope', ''),
                   baseline=source.get('baseline'), counts=source.get('counts'), reason=source.get('reason'),
                   include_baseline=source.get('kind', kind) != 'review',
                   **{key: val for key, val in source.items() if key not in {
                       'schema', 'kind', 'status', 'project_id', 'check_id', 'exit_code', 'elapsed_seconds',
                       'output', 'output_truncated', 'output_complete', 'scope', 'baseline', 'counts', 'reason', 'ok'}})
