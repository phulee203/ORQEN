"""Compare V3 Auto with the installed V2 on fixed synthetic tasks using real turns."""
import argparse
import hashlib
import importlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import benchmark_swarm as benchmark
from scripts import isolation, session

CASES = ('bug', 'feature')
VARIANTS = ('v2', 'v3-auto')
VERSUS = re.compile(r'usage.?limit|rate.?limit|quota|try again at|chạm giới hạn|hạn mức sử dụng', re.I)
HASH_FILES = ('session.py', 'router.py', 'auto_planner.py', 'delivery.py', 'integration.py',
              'isolation.py', 'codex_client.py', 'board.py', 'edits.py', 'budget.py', 'swarm_tasks.py')
EXPERIMENT_FILES = (
    'tests/benchmark_v3_live.py',
    'tests/benchmark_swarm.py',
    'tests/fixtures/project_factory.py',
    'tests/fixtures/check_receipts.py',
)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def usage_limited(row):
    texts = [row.get('error', '')]
    texts.extend(t.get('error', '') for t in row.get('turnDetails', []))
    texts.extend(t.get('reason', '') for t in row.get('tasks', []))
    texts.extend(t.get('feedback', '') for t in row.get('tasks', []))
    return bool(VERSUS.search(' '.join(str(x) for x in texts)))


def usage_known(turns):
    return bool(turns) and all(
        type(turn.get('usage', {}).get(key)) is int and turn['usage'][key] >= 0
        for turn in turns for key in ('input', 'output'))


def integrated_tip(path, state):
    """Return only the live integrated commit represented by a settled ready state."""
    if not state or state.get('phase') != 'ready':
        return None
    tasks = (state.get('run') or {}).get('tasks', [])
    if not tasks or any(task.get('state') != 'done' or task.get('integration') != 'integrated'
                        or not task.get('commit') for task in tasks):
        return None
    receipt = state.get('integration') or {}
    branch, tip, base = receipt.get('branch'), receipt.get('tip'), receipt.get('base')
    if (not isinstance(branch, str) or not re.fullmatch(r'refs/heads/swarm/[A-Za-z0-9_-]{1,64}', branch)
            or not isinstance(tip, str) or not re.fullmatch(r'[0-9a-f]{40}(?:[0-9a-f]{24})?', tip)
            or not isinstance(base, str) or not re.fullmatch(r'[0-9a-f]{40}(?:[0-9a-f]{24})?', base)):
        return None
    try:
        if benchmark.git(path, 'rev-parse', '--verify', branch) != tip:
            return None
        benchmark.git(path, 'cat-file', '-e', tip + '^{commit}')
        if benchmark.git(path, 'merge-base', base, tip) != base:
            return None
        for task in tasks:
            benchmark.git(path, 'cat-file', '-e', task['commit'] + '^{commit}')
            if benchmark.git(path, 'merge-base', task['commit'], tip) != task['commit']:
                return None
    except (OSError, RuntimeError, ValueError):
        return None
    return tip


def classify(row):
    """Keep quota, infrastructure, measurement, and product outcomes distinct."""
    if usage_limited(row):
        return 'quota_exhausted'
    if row.get('error') or any(turn.get('error') for turn in row.get('turnDetails', [])):
        return 'infrastructure_error'
    if not row.get('ready'):
        return 'not_ready'
    if not row.get('integrationValid'):
        return 'integration_invalid'
    if not row.get('usageKnown'):
        return 'missing_usage'
    return 'accepted' if row.get('accepted') else 'quality_failure'


def resume_needed(row):
    """Resume interrupted or incomplete measurements; keep complete scores immutable."""
    return not (row.get('integrationValid') and row.get('usageKnown')
                and row.get('classification') in ('accepted', 'quality_failure'))


def write_json(path, value, *, exclusive=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    # board.atomic_write deliberately uses ASCII for file:// snapshots. Keep
    # resumable JSON compatible with it by escaping non-ASCII characters.
    payload = json.dumps(value, indent=2, ensure_ascii=True) + '\n'
    if exclusive:
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    else:
        session.board.atomic_write(path, payload)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def result_rows(out):
    rows = []
    attempts = out / 'attempts'
    if attempts.exists():
        for path in sorted(attempts.glob('*/attempt-*/result.json')):
            rows.append(read_json(path))
    return rows


def recover_interrupted(out):
    """Close started attempts left by a killed process, retaining their turn logs."""
    attempts = out / 'attempts'
    if not attempts.exists():
        return
    for start in sorted(attempts.glob('*/attempt-*/started.json')):
        result = start.with_name('result.json')
        if result.exists():
            continue
        meta = read_json(start)
        turns_path = start.with_name('turns.json')
        turns = read_json(turns_path) if turns_path.exists() else []
        row = dict(meta, ready=False, integrationValid=False, accepted=False, passed=None, total=5,
                   tokens=None, usageKnown=usage_known(turns), turnDetails=turns,
                   error='The prior process ended before this case settled.',
                   outcome='not_ready', classification='infrastructure_error')
        write_json(result, row, exclusive=True)


def next_attempt(out, case, variant):
    folder = out / 'attempts' / f'{case}-{variant}'
    numbers = [int(match.group(1)) for path in folder.glob('attempt-*')
               if (match := re.fullmatch(r'attempt-(\d+)', path.name))]
    return max(numbers, default=0) + 1


def snapshot_results(out):
    write_json(out / 'results.json', result_rows(out))


def should_stop(row):
    return row['classification'] in {
        'quota_exhausted', 'infrastructure_error', 'not_ready', 'integration_invalid', 'missing_usage'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path('../outputs/v3-live-final-20261217'))
    parser.add_argument('--resume', action='store_true', help='Continue an existing, matching experiment.')
    parser.add_argument('--cases', nargs='+', choices=CASES, default=list(CASES))
    parser.add_argument('--variants', nargs='+', choices=VARIANTS, default=list(VARIANTS))
    parser.add_argument('--model', default='gpt-6-astra')
    parser.add_argument('--effort', default='max')
    parser.add_argument('--turn-timeout', type=int, default=900,
                        help='Maximum seconds for one model turn (default: 900).')
    parser.add_argument('--settle-timeout', type=int, default=4000,
                        help='Maximum seconds for one complete case (default: 4000).')
    parser.add_argument('--v2-scripts', type=Path, default=Path('D:/Learning/Tools/swarm-v2/scripts'))
    args = parser.parse_args(argv)

    v2_scripts = args.v2_scripts.resolve(strict=True)
    if not (v2_scripts / 'session.py').is_file():
        parser.error(f'Official V2 session.py not found in {v2_scripts}')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,119}', args.model):
        parser.error('Invalid model name.')
    if not 30 <= args.turn_timeout <= 3600 or not 30 <= args.settle_timeout <= 14400:
        parser.error('Timeouts must be between 30 and 3600 seconds per turn and 30 and 14400 per case.')

    out = args.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        'schema': 2,
        'model': args.model,
        'effort': args.effort,
        'cases': args.cases,
        'variants': args.variants,
        'base_commit': benchmark.HEAD,
        'official_v2_scripts': str(v2_scripts),
        'official_v2_sha256': {name: digest(v2_scripts / name) for name in HASH_FILES if (v2_scripts / name).is_file()},
        'v3_sha256': {name: digest(ROOT / 'scripts' / name) for name in HASH_FILES if (ROOT / 'scripts' / name).is_file()},
        'experiment_sha256': {name: digest(ROOT / name) for name in EXPERIMENT_FILES},
        'protocol': {'maxTurns': 8, 'write': True, 'mode': 'isolated', 'autoReview': True,
                     'autoRepair': False, 'turnTimeoutSeconds': args.turn_timeout,
                     'settleTimeoutSeconds': args.settle_timeout,
                     'workspacePathPolicy': 'short OS temp path to avoid Windows Git ref path-length failures',
                     'same_goal_and_model_effort': True},
        'score': 'Independent deterministic 5-check acceptance suite; only integrated ready runs are scored.',
    }
    if args.resume:
        if not out.is_dir() or not (out / 'manifest.json').is_file():
            parser.error(f'No resumable experiment found at {out}')
        if read_json(out / 'manifest.json') != manifest:
            parser.error('Resume settings or source files differ from the original experiment.')
    elif out.exists():
        parser.error(f'Output directory already exists: {out}')
    else:
        out.mkdir(exist_ok=False)
        write_json(out / 'manifest.json', manifest, exclusive=True)

    available = session.client.discover_models(out.parent)
    if args.effort not in available.get(args.model, []):
        parser.error('The installed CLI did not advertise this model and effort; no benchmark turns were started.')
    pkg = ModuleType('_official_v2')
    pkg.__path__ = [str(v2_scripts)]
    sys.modules[pkg.__name__] = pkg
    v2 = importlib.import_module('_official_v2.session')
    apis = {'v2': v2, 'v3-auto': session}

    with session.board.writer(out, 'benchmark.lock', timeout=0):
        recover_interrupted(out)
        snapshot_results(out)
        for case in args.cases:
            for variant in args.variants:
                prior = [row for row in result_rows(out)
                         if row.get('case') == case and row.get('variant') == variant]
                latest = max(prior, key=lambda row: row.get('attempt', 0), default=None)
                if latest and not resume_needed(latest):
                    print(json.dumps(dict(skipped=f'{case}/{variant}',
                                          classification=latest['classification'])), flush=True)
                    continue

                attempt = next_attempt(out, case, variant)
                case_root = out / 'attempts' / f'{case}-{variant}' / f'attempt-{attempt:02d}'
                case_root.mkdir(parents=True, exist_ok=False)
                started = time.monotonic()
                started_meta = dict(case=case, variant=variant, attempt=attempt,
                                    model=args.model, effort=args.effort, startedAt=time.time())
                write_json(case_root / 'started.json', started_meta, exclusive=True)
                # Windows sandbox identities need inherited ACLs. TemporaryDirectory
                # creates a private directory on recent Python versions.
                runtime_base = Path('D:/Learning/Tools/.swarm-bench')
                runtime_base.mkdir(exist_ok=True)
                runtime_path = runtime_base / ('r' + os.urandom(5).hex())
                runtime_path.mkdir()
                runtime = type('Runtime', (), {'name': str(runtime_path), 'cleanup': lambda self: None})()
                runtime_root = Path(runtime.name)
                path = benchmark.project(runtime_root)
                turns = []
                api = apis[variant]

                def save_turns():
                    write_json(case_root / 'turns.json', turns)

                def runner(job, relay):
                    job.requested_model = args.model
                    job.requested_effort = args.effort
                    turn = {'task': job.task, 'mode': job.mode, 'requestedModel': args.model,
                            'requestedEffort': args.effort}
                    turns.append(turn)
                    save_turns()  # Durable reservation before the model call.
                    try:
                        result = api.client.run_turn(job, relay, timeout=args.turn_timeout)
                        turn['result'] = result
                        if job.model != args.model or job.effort != args.effort:
                            raise RuntimeError(f'Unexpected model/effort: {job.model}/{job.effort}')
                        return result
                    except Exception as exc:
                        turn['error'] = str(exc)[:1000]
                        raise
                    finally:
                        turn.update(model=job.model, effort=job.effort, usage=job.usage)
                        save_turns()

                plan = [benchmark.assignment(case, i) for i in range(2 if case == 'feature' else 1)]
                goal = '\n'.join(item['brief'] for item in plan)
                state = None
                error = ''
                ctrl = None
                try:
                    with patch.object(api.board, 'ROOT', case_root / 'boards'), \
                         patch.object(api.isolation, 'WORKTREES', runtime_root / 'trees'):
                        ctrl = api.Session(path, runner=runner)
                        opts = dict(action='auto' if variant == 'v3-auto' else 'start', goal=goal,
                                    write=True, budget={'maxTurns': 8}, autoRepair=False)
                        if variant == 'v2':
                            opts.update(plan=plan, parallel=2, mode='isolated', autoReview=True)
                        state = benchmark.wait_for_turns(ctrl, ctrl.action(opts), timeout=args.settle_timeout)
                except Exception as exc:
                    error = str(exc)[:1000]
                finally:
                    if ctrl is not None:
                        with patch.object(api.board, 'ROOT', case_root / 'boards'), \
                             patch.object(api.isolation, 'WORKTREES', runtime_root / 'trees'):
                            ctrl.close()

                run_state = (state.get('run') or {}) if state else {}
                tasks = run_state.get('tasks', [])
                ready = bool(state and state.get('phase') == 'ready')
                tip = integrated_tip(path, state)
                valid = tip is not None
                passed, total = benchmark.score(path, case, tip) if valid else (None, 5)
                known = usage_known(turns)
                accepted = valid and passed == total
                outcome = ('not_ready' if not ready else 'integration_invalid' if not valid
                           else 'accepted' if accepted else 'quality_failure')
                usages = [t.get('usage', {}) for t in turns]
                row = dict(
                    started_meta, phase=state.get('phase') if state else 'error', ready=ready,
                    integrationValid=valid, integratedTip=tip, outcome=outcome,
                    passed=passed, total=total, accepted=accepted, usageKnown=known,
                    route=state.get('route') if state else None, tasks=tasks,
                    seconds=round(time.monotonic() - started, 2), turns=len(turns),
                    tokens=sum(u['input'] + u['output'] for u in usages) if known else None,
                    cached=sum(u.get('cached', 0) for u in usages), turnDetails=turns,
                    error=error or (state.get('error') if state else ''))
                row['classification'] = classify(row)
                write_json(case_root / 'result.json', row, exclusive=True)
                snapshot_results(out)
                print(json.dumps(row, ensure_ascii=True), flush=True)
                runtime.cleanup()

                if should_stop(row):
                    reason = ('Codex usage limit reached; stopped before starting another comparison.'
                              if row['classification'] == 'quota_exhausted' else
                              'Benchmark stopped on an incomplete or unmeasurable run.')
                    print(reason, file=sys.stderr, flush=True)
                    return 2

    return 0


if __name__ == '__main__':
    raise SystemExit(main())
