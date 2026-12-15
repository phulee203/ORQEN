"""Exercise the complete Git workflow with temporary checkouts, never a live project."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fixtures.project_factory import git, project, NOTE, NOTE_BYTES, PRICING, RECEIPT
from scripts import isolation as iso
from scripts import integration


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='test integration ')
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.root = project(self.home)
        worktrees = patch.object(iso, 'WORKTREES', self.home / 'worktrees')
        worktrees.start()
        self.addCleanup(worktrees.stop)
        self.state = iso.start(self.root, 'run1')
        self.base = self.state['base']
        self.api = integration

    def make(self, task='T1', file='pricing.py', content='one\n'):
        work = iso.worker(self.state, task, 1)
        (Path(work['path']) / file).write_bytes(content.encode())
        return self.api.candidate(self.state, work, 1)

    def prepare(self, candidate):
        return self.api.prepare(self.state, candidate, candidate['revision'], candidate['commit'])

    def accept(self, candidate):
        cp = self.prepare(candidate)
        self.assertFalse(cp['conflicts'])
        self.assertEqual(self.api.advance(self.state, cp), cp['after'])
        return cp

    def test_git_diff_covers_valid_new_files_and_never_commits_exclusions(self):
        (self.root / '.git/info/exclude').write_text('ignored.py\n')
        work = iso.worker(self.state, 'T1', 1)
        path = Path(work['path'])
        (path / 'src').mkdir()
        valid = 'src/điểm số.py'
        (path / valid).write_bytes('điểm = 1\n'.encode())
        for file in ('.env', 'src/secrets.txt', 'ignored.py', 'pricing.py', 'src/binary.py'):
            (path / file).write_bytes(b'EXCLUDED' + (b'\0' if file.endswith('binary.py') else b''))
        (path / 'src/config.json').write_bytes(b'{"api_key": "EXCLUDED"}')
        (path / 'src/session.py').write_bytes(b'token = "EXCLUDED"')
        (path / 'receipt.py').unlink()
        git(path, 'add', '-f', '--', 'ignored.py', '.env', 'pricing.py')
        before = git(path, 'status', '--porcelain')
        cand = self.api.candidate(self.state, work, 1, ['src', 'receipt.py', '.env', 'ignored.py'])
        self.assertEqual(git(path, 'status', '--porcelain'), before)
        self.assertEqual(cand['files'], {valid: 'add', 'receipt.py': 'delete'})
        self.assertIn('điểm = 1', cand['diff'])
        self.assertNotIn('EXCLUDED', json.dumps(cand))
        self.assertIn('pricing.py', cand['excluded'])
        self.assertIn('ignored.py', cand['excluded'])
        changed = git(self.root, 'diff', '--name-only', self.base, cand['commit']).splitlines()
        self.assertCountEqual(changed, [valid, 'receipt.py'])
        (path / valid).write_bytes(b'unreviewed')
        review = iso.worker(self.state, 'T1-review', 1, base=cand['commit'])
        self.assertEqual((Path(review['path']) / valid).read_bytes(), 'điểm = 1\n'.encode())
        self.assertTrue(iso.cleanup(self.state, review))
        self.assertFalse(iso.cleanup(self.state, work))
        empty = self.api.candidate(self.state, work, 2, [])
        self.assertEqual(empty['files'], {})
        self.assertEqual(git(self.root, 'diff', self.base, empty['commit']), '')

    def test_two_disjoint_edits_are_checked_together_then_explicitly_applied(self):
        left = self.make()
        right = self.make('T2', 'receipt.py', 'two\n')
        self.accept(left)
        dep = iso.worker(self.state, 'T3', 1)
        self.assertEqual((Path(dep['path']) / 'pricing.py').read_bytes(), b'one\n')
        self.accept(right)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), self.base)
        self.assertEqual((self.root / 'pricing.py').read_text(), PRICING)
        self.assertEqual((self.root / 'receipt.py').read_text(), RECEIPT)
        self.assertEqual(self.api.preview(self.state)['files'], {'pricing.py': 'update', 'receipt.py': 'update'})
        seen = []

        def combined(path):
            seen.append(path)
            return (path / 'pricing.py').read_bytes() == b'one\n' and (path / 'receipt.py').read_bytes() == b'two\n'

        failed = self.api.verify(self.state, lambda path: False)
        with self.assertRaises(iso.Unsafe):
            self.api.apply(self.state, failed, confirmed=True)
        passed = self.api.verify(self.state, combined)
        self.assertTrue(passed['ok'])
        self.assertFalse(seen[0].exists())
        with self.assertRaises(iso.Unsafe):
            self.api.apply(self.state, passed)
        self.assertEqual(self.api.apply(self.state, passed, confirmed=True), self.state['tip'])
        self.assertTrue(self.api.applied(self.state))
        self.assertEqual(self.api.apply(self.state, passed, confirmed=True), self.state['tip'])
        self.assertTrue(combined(self.root))
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_same_line_conflict_preserves_both_commits_and_session_tip(self):
        left = self.make()
        right = self.make('T2', 'pricing.py', 'two\n')
        good = self.accept(left)
        bad = self.prepare(right)
        self.assertEqual(bad['conflicts'], ['pricing.py'])
        with self.assertRaises(iso.Unsafe):
            self.api.advance(self.state, bad)
        self.assertEqual(git(self.root, 'rev-parse', self.state['branch']), good['after'])
        self.assertEqual(git(self.root, 'show', right['commit'] + ':pricing.py'), 'two')
        self.assertEqual(git(self.root, 'show', left['commit'] + ':pricing.py'), 'one')
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), self.base)

    def rename(self, task):
        work = iso.worker(self.state, task, 1)
        path = Path(work['path'])
        (path / 'pricing.py').rename(path / 'renamed.py')
        return self.api.candidate(self.state, work, 1, ['pricing.py', 'renamed.py'])

    def test_merge_must_not_follow_rename_outside_approved_paths(self):
        rename = self.rename('T1')
        work = iso.worker(self.state, 'T2', 1)
        updated = PRICING.replace('(units or 1)', 'units')
        (Path(work['path']) / 'pricing.py').write_bytes(updated.encode())
        other = self.api.candidate(self.state, work, 1, ['pricing.py'])
        first = self.accept(rename)
        # Serialized display metadata is not the authority for approved paths.
        other['files']['renamed.py'] = 'update'
        cp = self.prepare(other)
        self.assertEqual(cp['conflicts'], ['renamed.py'])
        with self.assertRaises(iso.Unsafe):
            self.api.advance(self.state, cp)
        self.assertEqual(git(self.root, 'rev-parse', self.state['branch']), first['after'])
        self.assertEqual(git(self.root, 'show', first['after'] + ':renamed.py'), PRICING.rstrip())
        self.assertEqual(git(self.root, 'show', other['commit'] + ':pricing.py'), updated.rstrip())
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), self.base)

    def test_selective_rollback_must_not_follow_a_later_rename(self):
        first = self.accept(self.make(content=PRICING.replace('(units or 1)', 'units')))
        self.accept(self.rename('T2'))
        tip = self.api.apply(self.state, self.api.verify(self.state, lambda path: True), True)
        with self.assertRaisesRegex(iso.Unsafe, 'renamed.py'):
            self.api.rollback(self.state, first)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), tip)

    def test_checkpoint_bound_to_revision_commit_and_previous_branch_tip(self):
        cand = self.make()
        for rev, sha in [(2, cand['commit']), (1, self.base), (True, cand['commit'])]:
            with self.assertRaises(iso.Unsafe):
                self.api.prepare(self.state, cand, rev, sha)
        cp = self.prepare(cand)
        stale = self.prepare(self.make('T2', 'receipt.py', 'two\n'))
        for altered in [dict(cp, task='T2'), dict(cp, revision=2), dict(cp, commit=stale['commit'])]:
            with self.assertRaises(iso.Unsafe):
                self.api.advance(self.state, altered)
        restored = json.loads(json.dumps(self.state))
        self.assertEqual(git(self.root, 'rev-parse', self.state['branch']), cp['before'])
        self.api.advance(self.state, cp)
        self.api.advance(restored, json.loads(json.dumps(cp)))
        self.assertEqual(restored['tip'], cp['after'])
        with self.assertRaises(iso.Unsafe):
            self.api.advance(restored, stale)
        self.assertEqual(git(self.root, 'rev-parse', self.state['branch']), cp['after'])

    def test_modified_verification_checkout_and_old_result_never_authorize_apply(self):
        self.accept(self.make())
        original = self.api.verify(self.state, lambda path: True)
        self.accept(self.make('T2', 'receipt.py', 'two\n'))
        seen = []

        def changed(path):
            seen.append(path)
            (path / 'pricing.py').write_bytes(b'different during tests')
            return True

        unsuccessful = self.api.verify(self.state, changed)
        self.assertFalse(unsuccessful['ok'])
        self.assertTrue(seen[0].exists())
        for result in (original, unsuccessful, dict(unsuccessful, ok=True)):
            with self.assertRaises(iso.Unsafe):
                self.api.apply(self.state, result, confirmed=True)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), self.base)

    def test_apply_stops_for_user_changes_ignored_collision_or_changed_source(self):
        self.accept(self.make('T1', NOTE, 'agent'))
        verified = self.api.verify(self.state, lambda path: True)
        note = self.root / NOTE
        note.write_bytes(NOTE_BYTES)
        with self.assertRaises(iso.Unsafe):
            self.api.apply(self.state, verified, True)
        (self.root / '.git/info/exclude').write_bytes((NOTE + '\n').encode())
        self.assertTrue(iso.probe(self.root)['eligible'])
        with self.assertRaises(iso.Unsafe):
            self.api.preview(self.state)
        with self.assertRaises(iso.Unsafe):
            self.api.apply(self.state, verified, True)
        self.assertEqual(note.read_bytes(), NOTE_BYTES)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), self.base)
        git(self.root, 'switch', '-q', '-c', 'other')
        with self.assertRaises(iso.Unsafe):
            self.api.apply(self.state, verified, True)
        self.assertFalse(self.api.applied(self.state))

    def test_new_ignore_rule_blocks_incoming_path_before_and_after_preview(self):
        self.accept(self.make('T1', NOTE, 'agent'))
        self.assertEqual(self.api.preview(self.state)['files'], {NOTE: 'add'})
        verified = self.api.verify(self.state, lambda path: True)
        (self.root / '.git/info/exclude').write_bytes((NOTE + '\n').encode())
        with self.assertRaises(iso.Unsafe):
            self.api.preview(self.state)
        with self.assertRaises(iso.Unsafe):
            self.api.apply(self.state, verified, True)
        self.assertFalse((self.root / NOTE).exists())

    def test_retry_restores_only_filtered_unstaged_changes_at_same_base(self):
        work = iso.worker(self.state, 'T1', 1)
        original = Path(work['path'])
        (original / 'pricing.py').write_bytes(b'draft\n')
        (original / 'receipt.py').unlink()
        (original / NOTE).write_bytes(b'new')
        (original / '.env').write_bytes(b'private')
        cand = self.api.candidate(self.state, work, 1)
        retry = iso.worker(self.state, 'T1', 2)
        path = Path(retry['path'])
        self.assertTrue(self.api.rehydrate(self.state, retry, cand))
        self.assertEqual((path / 'pricing.py').read_bytes(), b'draft\n')
        self.assertFalse((path / 'receipt.py').exists())
        self.assertEqual((path / NOTE).read_bytes(), b'new')
        self.assertFalse((path / '.env').exists())
        self.assertEqual(git(path, 'diff', '--cached'), '')
        self.assertEqual(git(path, 'rev-parse', 'HEAD'), self.base)
        (path / 'pricing.py').write_bytes(b'fixed\n')
        with self.assertRaises(iso.Unsafe):
            self.api.rehydrate(self.state, retry, cand)
        corrected = self.api.candidate(self.state, retry, 2)
        self.assertEqual(corrected['files'], cand['files'])
        self.assertIn('fixed', corrected['diff'])
        self.assertEqual((original / 'pricing.py').read_bytes(), b'draft\n')
        self.assertEqual(git(self.root, 'status', '--porcelain'), '')

    def test_retry_rejects_other_task_or_nonempty_checkout_and_skips_stale_candidate(self):
        cand = self.make()
        other = iso.worker(self.state, 'T2', 1)
        with self.assertRaises(iso.Unsafe):
            self.api.rehydrate(self.state, other, cand)
        work = iso.worker(self.state, 'T1', 2)
        path = Path(work['path'])
        (self.root / '.git/info/exclude').write_text('local.txt\n')
        (path / 'local.txt').write_bytes(b'my draft')
        with self.assertRaises(iso.Unsafe):
            self.api.rehydrate(self.state, work, cand)
        self.assertEqual((path / 'local.txt').read_bytes(), b'my draft')
        self.assertEqual((path / 'pricing.py').read_text(), PRICING)
        self.accept(self.make('T3', 'receipt.py'))
        retry = iso.worker(self.state, 'T1', 3)
        self.assertFalse(self.api.rehydrate(self.state, retry, cand))
        self.assertEqual(git(Path(retry['path']), 'status', '--porcelain'), '')

    def test_apply_stops_for_tracked_edits_and_new_commit_after_review(self):
        self.accept(self.make())
        verified = self.api.verify(self.state, lambda path: True)
        (self.root / 'pricing.py').write_bytes(b'my edits')
        with self.assertRaises(iso.Unsafe):
            self.api.apply(self.state, verified, True)
        git(self.root, 'commit', '-qam', 'User changes')
        with self.assertRaises(iso.Unsafe):
            self.api.apply(self.state, verified, True)
        self.assertEqual((self.root / 'pricing.py').read_bytes(), b'my edits')

    def test_rollback_requires_new_review_and_preserves_other_task(self):
        a = self.make()
        b = self.make('T2', 'receipt.py', 'two\n')
        first = self.accept(a)
        self.accept(b)
        with self.assertRaises(iso.Unsafe):
            self.api.rollback(self.state)
        passed = self.api.verify(self.state, lambda path: True)
        tip = self.api.apply(self.state, passed, True)
        full = self.api.rollback(self.state)
        self.assertEqual(git(self.root, 'diff', self.base, full['tip']), '')
        single = self.api.rollback(self.state, first)
        self.assertNotEqual(self.state['branch'], single['branch'])
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), tip)
        self.assertEqual(self.api.preview(single)['files'], {'pricing.py': 'update'})
        with self.assertRaises(iso.Unsafe):
            self.api.apply(single, passed, True)
        self.api.apply(single, self.api.verify(single, lambda path: True), True)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD^'), tip)
        self.assertEqual((self.root / 'pricing.py').read_text(), PRICING)
        self.assertEqual((self.root / 'receipt.py').read_bytes(), b'two\n')
