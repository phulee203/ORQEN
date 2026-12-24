"""One local verification command with durable, explicit resume receipts."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

if __package__:
    from . import install, verify
else:
    import install, verify


def fingerprint(root):
    digest = hashlib.sha256()
    # Include source, tests and configuration; never include generated run state.
    for folder in ('scripts', 'tests', 'references', 'examples', 'agents', 'assets', 'site', '.github'):
        base = root / folder
        if not base.exists():
            continue
        for path in sorted(base.rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc':
                digest.update(path.relative_to(root).as_posix().encode())
                digest.update(path.read_bytes())
    for name in ('SKILL.md', 'README.md', 'README.vi.md', 'package.json', 'package-lock.json', 'VERSION', '.orqen.json', 'pyproject.toml'):
        if (root / name).is_file():
            digest.update(name.encode()); digest.update((root / name).read_bytes())
    runtime=root/'node_modules/typescript/lib/typescript.js'
    if runtime.is_file():
        digest.update(runtime.read_bytes())
    digest.update(sys.version.encode())
    return digest.hexdigest()


def plan(scope):
    if scope == 'full':
        return [('regression', [sys.executable, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'tests'])]
    if scope != 'focused':
        raise ValueError('Choose focused or full verification.')
    return [(name, [sys.executable, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_' + name + '.py'])
            for name in ('activation', 'offline', 'comparison_report', 'machine_check', 'runtime_probe', 'doctor_cli', 'verify', 'daily_cases', 'project_cases', 'paired_benchmark')]


def compact(state):
    rows = state['steps']
    return dict(schema='orqen.offline.v1', status=state['status'], scope=state['scope'],
                model_calls_started=0, steps=[dict(name=r['name'], status=r['status'],
                historical=r.get('historical', False), counts=r.get('receipt', {}).get('counts')) for r in rows],
                failures=[dict(name=r['name'], output=r.get('receipt', {}).get('output', '')[-2000:])
                          for r in rows if r['status'] not in ('passed', 'not_run')],
                current_verification=not any(r.get('historical') for r in rows))


def inspect(out):
    out=Path(out).resolve()
    state=json.loads((out/'checkpoint.json').read_text())
    result=compact(state)
    result['ownership']='unresolved_lock_present' if (out/'owner.lock').exists() else 'unlocked'
    result['process_liveness_verified']=False
    return result


def run(root, out, scope='focused', resume=False, timeout=1800, retry_step=None):
    root = Path(root).resolve(strict=True)
    out = Path(out).resolve()
    if out == root or root in out.parents:
        raise ValueError('Keep run receipts outside the source tree.')
    out.mkdir(parents=True, exist_ok=True)
    state_path = out / 'checkpoint.json'
    lock = out / 'owner.lock'
    # A lock is never claimed as proof of a live process. Ambiguous interrupted
    # ownership requires inspection instead of silently starting another runner.
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError('Run ownership is unresolved. Inspect the original process; do not restart based on a stale lock alone.')
    try:
        os.write(fd, str(os.getpid()).encode()); os.close(fd)
        signature = fingerprint(root)
        commands = plan(scope)
        if state_path.exists():
            if not resume:
                raise ValueError('Run exists. Use --resume to inspect and continue its checkpoint.')
            state = json.loads(state_path.read_text())
            if state.get('fingerprint') != signature or state.get('scope') != scope:
                raise ValueError('Inputs changed. Preserve this receipt and start a new run directory.')
            if [(r['name'], r['command']) for r in state['steps']] != commands:
                raise ValueError('Verification plan changed.')
            unresolved=[r for r in state['steps'] if r['status'] not in ('passed', 'not_run')]
            if retry_step:
                if len(unresolved)!=1 or unresolved[0]['name']!=retry_step:
                    raise ValueError('Explicit retry must name the one unresolved step after diagnosis.')
                row=unresolved[0]
                row.setdefault('previous_attempts',[]).append(dict(status=row['status'],receipt=row.get('receipt')))
                row['status']='not_run'
            elif unresolved:
                raise ValueError('An interrupted or failed step requires diagnosis; no automatic retry.')
            for row in state['steps']:
                if row['status'] == 'passed':
                    row['historical'] = True
        else:
            if resume:
                raise ValueError('No checkpoint exists to resume.')
            if retry_step:
                raise ValueError('A retry requires an existing checkpoint and --resume.')
            state = dict(schema='orqen.offline.v1', fingerprint=signature, scope=scope,
                         status='running', steps=[dict(name=name, command=command, status='not_run') for name, command in commands])
        for row in state['steps']:
            if row['status'] == 'passed':
                continue
            if fingerprint(root) != signature:
                raise ValueError('Inputs changed during verification; do not reuse this run as current evidence.')
            row['status'] = 'running'; row['started'] = time.time()
            install.write_json(state_path, state)
            row['receipt'] = verify.verify(root, row['command'], timeout)
            row['status'] = row['receipt']['status']
            install.write_json(state_path, state)
            if row['status'] != 'passed':
                break
        state['status'] = ('inputs_changed' if fingerprint(root) != signature else
                          'passed' if all(r['status'] == 'passed' for r in state['steps']) else 'incomplete')
        install.write_json(state_path, state)
        report = compact(state)
        install.write_json(out / 'summary.json', report)
        (out / 'REPORT.md').write_text('# Offline verification\n\nScope: ' + scope + '\n\n' +
            '\n'.join('- ' + r['name'] + ': ' + r['status'] + (' (historical receipt)' if r.get('historical') else '') for r in state['steps']) +
            '\n\nModel calls: 0. Historical receipts are not fresh test outcomes.\n', encoding='utf8')
        return report
    finally:
        lock.unlink(missing_ok=True)
