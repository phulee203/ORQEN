"""Single-agent / tagged V1 / isolated V2 comparison. No implicit model turns."""
import argparse
from contextlib import closing
import hashlib
import importlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import ModuleType
from unittest.mock import patch
from zipfile import ZipFile

from fixtures.project_factory import PRICING, RECEIPT, git, project

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import isolation, session
from fixtures.review import response as review_response

HEAD = 'd307a8bc3184bb6c62296628f50f50d124a4da9c'
MAX_TURNS = 24
VARIANTS = ('single', 'v1', 'v2')
CASES = {
    'bug': [('pricing.py', 'Fix subtotal so zero units cost zero. Keep all positive quantities unchanged.')],
    'feature': [
        ('pricing.py', 'For ten or more units subtract exactly 5 from the total once, floored at zero. '
                       'Keep subtotal unchanged below ten units.'),
        ('receipt.py', 'Add an optional currency argument to receipt, default "VND". '
                       'Format the subtotal from pricing.py followed by one space and the currency.')],
    'change': [
        ('receipt.py', 'When units or price is zero return "FREE" from receipt. Keep other receipts unchanged.'),
        ('receipt.py', 'New requirement replacing FREE. When units or price is zero return "0 VND" '
                       'from receipt, never FREE. Keep other receipts unchanged.')]
}
RULES = (' Work only on the listed file(s). Use simple Python functions, arithmetic, conditions and '
         'f-strings. Preserve the existing import. No other imports, attribute access or file I/O. '
         'Run python -B -m unittest if possible. Do not change tests. List changed paths in files.')
V1_HASHES = {
    'assets/board.html': 'cc4a3ada3b273d7d4c8a964ab50472c8f12399d579db50d0387993cc06e9fb51',
    'scripts/board.py': 'cb731a3e803dd29813fa0ee2bb73f4fcfc292cb89ce635e726475f6533196446',
    'scripts/codex_client.py': '53e61be463898b64142990103a8ad31b98f5346b01b471e6c4f5c80a29d020d6',
    'scripts/edits.py': '3305451ab7a95873df021f6e82d307d5327d53917b5056bc8adb37a201cacf6d',
    'scripts/session.py': '1307a25660a7ffe8205e5de0289560a3426950a44ad689dd7ab9c82a5af71979',
    'scripts/swarm_tasks.py': '83f14f21ffcbcb23593aeb311626d66ca0f8c9c37b6fb24d8af4caef100e33a6',
}


def load_v1(root, archive=None):
    """Read exactly six pinned files. The installed Swarm and the user's project are never copied."""
    if archive is None:
        archive = io.BytesIO(subprocess.check_output(['git', 'archive', '--format=zip', 'v1-baseline'],
                                                     cwd=ROOT, timeout=30))
    with ZipFile(archive) as z:
        for name, checksum in V1_HASHES.items():
            source = name if name in z.namelist() else 'swarm/' + name
            if source not in z.namelist() or z.getinfo(source).file_size > 100000:
                raise ValueError('Missing or invalid V1 file: ' + name)
            data = z.read(source).replace(b'\r\n', b'\n')
            if hashlib.sha256(data).hexdigest() != checksum:
                raise ValueError('V1 checksum mismatch: ' + name)
            target = root / 'v1' / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    package = ModuleType('_swarm_benchmark_v1')
    package.__path__ = [str(root / 'v1' / 'scripts')]
    with patch.dict(sys.modules, {package.__name__: package}):
        return importlib.import_module(package.__name__ + '.session')


def slots(case, variant):
    return (2 if case == 'change' else 1) if variant == 'single' else 2 * len(CASES[case])


class Ledger:
    """One locked file per experiment. Persist each reservation before invoking the CLI."""
    def __init__(self, path, simulate, model, effort):
        self.path, self.simulate = path, simulate
        self.model, self.effort = model, effort
        self.lock = threading.Lock()
        header = dict(schema=1, simulated=simulate, model=model, effort=effort, base=HEAD, cap=MAX_TURNS)
        self.data = json.loads(path.read_text(encoding='ascii')) if path.exists() else dict(header, trials={})
        if any(self.data.get(k) != v for k, v in header.items()):
            raise ValueError('Use the original experiment settings and a separate ledger for simulation.')
        self.trials = self.data['trials']

    def save(self):
        session.board.atomic_write(self.path, json.dumps(self.data, indent=2, ensure_ascii=True))

    def begin(self, case, variant):
        key = case + '/' + variant
        if key in self.trials:
            raise ValueError('Trial already started. Never dispatch twice.')
        if case != 'bug' and any(not self.trials.get('bug/' + v, {}).get('complete') for v in VARIANTS):
            raise ValueError('Complete all three pilot trials first.')
        self.case, self.variant = case, variant
        self.current = self.trials[key] = dict(complete=False, turns=[])
        self.save()

    def reserve(self, task, mode):
        with self.lock:
            turns = self.current['turns']
            used = sum(len(t['turns']) for t in self.trials.values())
            limit = slots(self.case, self.variant)
            valid = ('work',) if self.variant == 'single' else ('work', 'review')
            if (used >= MAX_TURNS or len(turns) >= limit or mode not in valid
                    or task not in ['T' + str(i + 1) for i in range(limit // len(valid))]
                    or any((t['task'], t['mode']) == (task, mode) for t in turns)):
                raise ValueError('Duplicate or unauthorized model turn.')
            row = dict(task=task, mode=mode, tokens=None)
            turns.append(row)
            self.save()
            return row

    def record(self, row, model, effort, usage):
        with self.lock:
            counts = [usage.get(k) for k in ('input', 'output')]
            known = all(type(n) is int and n >= 0 for n in counts) and sum(counts) > 0
            row.update(model=model, effort=effort, tokens=sum(counts) if known else None)
            self.save()

    def total(self):
        values = [row['tokens'] for row in self.current['turns']]
        return sum(values) if values and None not in values else None


def changed(path, base, tip=None):
    args = ['diff', '--name-only', '--no-renames', '-z', base]
    raw = git(path, *args, tip) if tip else git(path, *args)
    if not tip:
        raw += git(path, 'ls-files', '--others', '-z')
    return set(filter(None, raw.split('\0')))


def score(path, case, tip=None):
    """Run independent checks outside the working copy, reading only the two expected files."""
    validator = ROOT / 'tests' / 'fixtures' / 'check_receipts.py'
    sources = []
    for name in ('pricing.py', 'receipt.py'):
        if tip:
            try:
                source = git(path, 'show', tip + ':' + name)
            except (subprocess.CalledProcessError, UnicodeError):
                return 0, 5
        else:
            f = path / name
            if not f.is_file() or f.is_symlink() or f.resolve().parent != path.resolve() or f.stat().st_size > 32768:
                return 0, 5
            try:
                source = f.read_text(encoding='utf-8')
            except (OSError, UnicodeError):
                return 0, 5
        sources.append(source)
    try:
        proc = subprocess.run([sys.executable, '-I', '-S', '-B', str(validator), case],
                              input=json.dumps(sources), capture_output=True, encoding='ascii', timeout=5)
        return (int(proc.stdout), 5) if proc.returncode == 0 else (0, 5)
    except subprocess.TimeoutExpired:
        return 0, 5


def assignment(case, index):
    name, request = CASES[case][index]
    return dict(owner='agent-' + str(index + 1), title=name, scope=[name],
                brief=name + ' — ' + request + RULES)


def simulate(job, case, single):
    """Exercise scheduling, review and Git. Never estimate real tokens or model quality."""
    job.model, job.effort = 'simulation', 'none'
    if job.mode == 'review':
        return review_response(job, report='Simulated review')
    if case == 'bug':
        edits = {'pricing.py': PRICING.replace('(units or 1)', 'units')}
    elif case == 'feature':
        edits = {'pricing.py': PRICING.replace('    return',
                 '    if units >= 10:\n        return max(0, units * price - 5)\n    return'),
                 'receipt.py': RECEIPT.replace('receipt(units, price)', 'receipt(units, price, currency="VND")')
                                      .replace(' VND"', ' {currency}"')}
        if not single:
            name = CASES[case][int(job.task[1:]) - 1][0]
            edits = {name: edits[name]}
    else:
        label = 'FREE' if job.task == 'T1' else '0 VND'
        if job.task == 'T2':
            if 'FREE' not in (job.workspace / 'receipt.py').read_text(encoding='utf-8'):
                raise ValueError('Missing accepted dependency')
            if 'New requirement replacing FREE' not in job.prompt:
                raise ValueError('Missing changed requirement')
        edits = {'receipt.py': RECEIPT.replace('    return',
                 f'    if not units or not price:\n        return "{label}"\n    return')}
    for name, source in edits.items():
        (job.workspace / name).write_bytes(source.encode())
    return dict(status='done', report='Simulated edit', files=list(edits))


class Runner:
    def __init__(self, api, ledger):
        self.ledger = ledger
        self.client = api.client
        self.failed = False
        self.outside = set()
        self.initial = 0
        self.command = [self.client.executable(), 'app-server', '-c', 'features.apps=false',
                        '-c', 'features.plugins=false', '-c', 'features.browser_use=false',
                        '-c', 'web_search="disabled"', '-c', 'model=' + json.dumps(ledger.model),
                        '-c', 'model_reasoning_effort=' + json.dumps(ledger.effort)]

    def __call__(self, job, relay):
        book = self.ledger
        row = book.reserve(job.task, job.mode)
        try:
            if book.simulate:
                result = simulate(job, book.case, book.variant == 'single')
            else:
                if hasattr(job, 'requested_model'):
                    job.requested_model, job.requested_effort = book.model, book.effort
                result = self.client.run_turn(job, relay, command=self.command, timeout=300)
            if (job.model, job.effort) != (book.model, book.effort):
                raise ValueError('Unexpected model or effort')
            row['result'] = result
            return result
        except Exception:
            self.failed = True
            raise ValueError('Turn failed or returned a different model or effort.') from None
        finally:
            book.record(row, job.model, job.effort, job.usage)
            if job.mode == 'work' and book.variant == 'v2':
                scope = assignment(book.case, int(job.task[1:]) - 1)['scope']
                self.outside.update(changed(job.workspace, 'HEAD') - set(scope))


def run_single(path, runner, goal):
    """A writer alone, with the same request, budgeted separately from reviewed runs."""
    for i in range(slots(runner.ledger.case, 'single')):
        if i:
            runner.initial, _ = score(path, 'initial')
        request = goal if i == 0 else assignment('change', i)['brief']
        prompt = request + '\nComplete this task and return status, report and files.'
        job = runner.client.Turn('T' + str(i + 1), 'work', 'agent-1', path, prompt, ['agent-1'], write=True)
        if runner(job, None).get('status') != 'done':
            return False, None, 0, i
    return True, None, 0, i


def wait_for_turns(ctrl, state, timeout=1400):
    deadline = time.monotonic() + timeout
    while True:
        if state['phase'] in ('ready', 'paused', 'closed') or state['error']:
            break
        tasks = (state.get('run') or {}).get('tasks', [])
        runnable = any(
            task['state'] == 'working'
            or task['state'] == 'queued' and task.get('ready')
            or task['state'] == 'review' and state.get('autoReview') and not task.get('manualReview')
            or task.get('retryPending')
            for task in tasks
        )
        if not state['jobs'] and not runnable:
            break
        if time.monotonic() >= deadline:
            raise TimeoutError('Benchmark session did not settle.')
        time.sleep(.08)
        state = ctrl.state()
    if state['error']:
        raise ValueError('Session failed, trial will not be repeated.')
    return state


def run_team(api, path, runner, goal, plan):
    book = runner.ledger
    directions = 0
    with closing(api.Session(path, runner=runner)) as ctrl:
        start = dict(action='start', goal=goal, plan=plan, parallel=2, write=True, mode='isolated',
                     autoReview=True, autoRepair=False, budget={'maxTurns': slots(book.case, book.variant)})
        state = wait_for_turns(ctrl, ctrl.action(start))
        if book.case == 'change' and state['phase'] == 'ready':
            first_tip = state['integration']['tip'] if book.variant == 'v2' else None
            runner.initial, _ = score(path, 'initial', first_tip)
            directions += 1
            update = dict(action='add', runId=state['run']['id'], deps=['T1'], **assignment('change', 1))
            state = wait_for_turns(ctrl, ctrl.action(update))
        conflicts = sum(t.get('integration') == 'conflict' for t in state['run']['tasks'])
        tip = None
        if book.variant == 'v2':
            tip = state['integration']['tip']
            if git(path, 'rev-parse', 'HEAD') != HEAD or changed(path, HEAD):
                raise ValueError('Isolated run modified the original project.')
        return state['phase'] == 'ready', tip, conflicts, directions


def trial(api, root, book, case, variant):
    path = project(root)
    if git(path, 'rev-parse', 'HEAD') != HEAD or git(path, 'status', '--porcelain'):
        raise ValueError('Unexpected starting fixture.')
    plan = [assignment(case, i) for i in range(2 if case == 'feature' else 1)]
    goal = '\n'.join(row['brief'] for row in plan)
    scope = {name for name, _ in CASES[case]}
    runner = Runner(api, book)
    book.begin(case, variant)
    started = time.monotonic()
    with patch.object(api.board, 'ROOT', root / 'boards'), patch.object(isolation, 'WORKTREES', root / 'trees'):
        if variant == 'single':
            ready, tip, conflicts, directions = run_single(path, runner, goal)
        else:
            ready, tip, conflicts, directions = run_team(api, path, runner, goal, plan)
    elapsed = round(time.monotonic() - started, 3)
    outside = runner.outside | (changed(path, HEAD, tip) - scope)
    passed, count = score(path, case, tip)
    if case == 'change':
        if not directions:
            passed = 0
        passed += runner.initial
        count += 5
    accepted = ready and passed == count and not conflicts and not outside and not runner.failed
    total = round(time.monotonic() - started, 3)
    metrics = dict(complete=not runner.failed, ready=ready, accepted=accepted, testsPassed=passed,
                   testsTotal=count, secondsToReady=elapsed if ready else None,
                   secondsToAcceptance=total if accepted else None, elapsed=total, tokens=book.total(),
                   interventions=directions, conflicts=conflicts, outsideScope=len(outside))
    if case == 'change':
        metrics['initialPassed'] = runner.initial
    with book.lock:
        book.current.update(metrics)
        book.save()
    print(json.dumps(dict(case=case, variant=variant, simulated=book.simulate,
                          turns=len(book.current['turns']), **metrics)), flush=True)
    if runner.failed or (book.simulate and (not accepted or len(book.current['turns']) != slots(case, variant))):
        raise ValueError('Turn or session failed. The reserved trial will not be repeated.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--simulate', action='store_true', help='Run all variants without Codex calls.')
    mode.add_argument('--live', choices=['pilot', 'remaining'], help='Uses real model quota.')
    parser.add_argument('--ledger', type=Path, help='Reuse one JSON file for both live stages.')
    parser.add_argument('--v1-archive', type=Path, help='Verified V1 zip, otherwise use Git tag v1-baseline.')
    parser.add_argument('--variants', nargs='+', choices=VARIANTS, default=list(VARIANTS))
    parser.add_argument('--model')
    parser.add_argument('--effort')
    args = parser.parse_args(argv)
    if args.live and not (args.ledger and args.model and args.effort):
        parser.error('Live mode requires --ledger --model --effort.')
    if args.simulate:
        args.model, args.effort = 'simulation', 'none'
    cases = list(CASES) if args.simulate else ['bug'] if args.live == 'pilot' else ['feature', 'change']
    with tempfile.TemporaryDirectory(prefix='sw-b-') as tmp:
        root = Path(tmp).resolve()
        path = args.ledger.resolve() if args.ledger else root / 'simulated.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        old = load_v1(root, args.v1_archive)
        with session.board.writer(path.parent, path.name + '.lock', timeout=0):
            book = Ledger(path, args.simulate, args.model, args.effort)
            if args.live:
                cli = session.client.executable()
                if not cli or subprocess.run([cli, 'login', 'status'], cwd=root, capture_output=True,
                                             timeout=20).returncode:
                    parser.error('Codex CLI login is required. No trial was reserved.')
                available = session.client.discover_models(root)
                if args.effort not in available.get(args.model, []):
                    parser.error('The installed CLI did not advertise this model and effort.')
            for case in cases:
                for variant in args.variants:
                    key = case + '/' + variant
                    if key in book.trials:
                        print(json.dumps(dict(skipped=key, complete=book.trials[key]['complete'])))
                        continue
                    api = old if variant == 'v1' else session
                    trial(api, root / case / variant, book, case, variant)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit('Benchmark stopped (' + type(exc).__name__ + '). Check the ledger before resuming.')
