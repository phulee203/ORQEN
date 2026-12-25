"""Project-level safety and detached worker checkouts in a disposable home."""
from pathlib import Path
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fixtures.project_factory import git, project, NOTE, NOTE_BYTES, PRICING
from scripts import isolation as iso


class Isolation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='test isolation ')
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.root = project(self.home)
        worktrees = patch.object(iso, 'WORKTREES', self.home / 'worktrees')
        worktrees.start()
        self.addCleanup(worktrees.stop)

    def test_probes_clean_root_only_without_touching_index(self):
        folder = self.home / 'empty'
        folder.mkdir()
        self.assertFalse(iso.probe(folder)['eligible'])
        git(folder, 'init', '-q')
        self.assertFalse(iso.probe(folder)['eligible'])
        sub = self.root / 'nested'
        sub.mkdir()
        self.assertFalse(iso.probe(sub)['eligible'])
        index = self.root / '.git/index'
        before = index.stat().st_mtime_ns, index.read_bytes()
        with patch.dict(os.environ, GIT_DIR=str(folder / '.git'), GIT_WORK_TREE=str(folder)):
            clean = iso.probe(self.root)
        self.assertTrue(clean['eligible'])
        self.assertEqual(clean['head'], git(self.root, 'rev-parse', 'HEAD'))
        self.assertEqual(before, (index.stat().st_mtime_ns, index.read_bytes()))
        git(self.root, 'config', 'status.showUntrackedFiles', 'no')
        (self.root / NOTE).write_bytes(NOTE_BYTES)
        with self.assertRaises(iso.Unsafe):
            iso.start(self.root, 'dirty')
        self.assertEqual((self.root / NOTE).read_bytes(), NOTE_BYTES)
        git(self.root, 'add', '--', NOTE)
        self.assertFalse(iso.probe(self.root)['eligible'])
        self.assertEqual(git(self.root, 'branch', '--list', 'swarm/*'), '')

    def test_git_index_must_not_hide_local_edits(self):
        git(self.root, 'update-index', '--assume-unchanged', 'pricing.py')
        (self.root / 'pricing.py').write_text('my private changes')
        self.assertFalse(iso.probe(self.root)['eligible'])

    def test_worker_copies_never_share_edits_or_reuse_an_old_attempt(self):
        head = git(self.root, 'rev-parse', 'HEAD')
        state = json.loads(json.dumps(iso.start(self.root, 'run1')))
        self.assertEqual(state['source'], 'refs/heads/main')
        self.assertTrue(iso.pinned(state, self.root))
        self.assertFalse(iso.pinned(state, self.home))
        (self.root / NOTE).write_bytes(NOTE_BYTES)
        a = iso.worker(state, 'T1', 1)
        one = Path(a['path'])
        (one / 'pricing.py').write_text('one', encoding='utf-8')
        b = iso.worker(state, 'T2', 1)
        two = Path(b['path'])
        (two / 'pricing.py').write_text('two', encoding='utf-8')
        self.assertEqual((one / 'pricing.py').read_text(), 'one')
        self.assertEqual((two / 'pricing.py').read_text(), 'two')
        self.assertEqual((self.root / 'pricing.py').read_text(), PRICING)
        self.assertEqual((self.root / NOTE).read_bytes(), NOTE_BYTES)
        self.assertEqual(git(self.root, 'rev-parse', state['branch']), head)
        self.assertEqual(git(self.root, 'rev-parse', 'HEAD'), head)
        self.assertEqual(a['base'], head)
        self.assertFalse(iso.cleanup(state, a))
        self.assertTrue(one.exists())
        retry = iso.worker(state, 'T1', 2)
        self.assertNotEqual(retry['path'], a['path'])
        self.assertEqual(Path(retry['path']).parent.parent.resolve(), iso.WORKTREES.resolve())
        self.assertTrue(iso.cleanup(state, retry))
        self.assertFalse(Path(retry['path']).exists())
        self.assertFalse(iso.cleanup(state, dict(a, path=str(self.root))))
        with self.assertRaises(iso.Unsafe):
            iso.start(self.root, '../outside')
        with self.assertRaises(iso.Unsafe):
            iso.worker(state, '../outside', 1)

    def test_ignored_file_survives_cleanup(self):
        (self.root / '.git/info/exclude').write_text('local.txt\n')
        (self.root / 'local.txt').write_text('mine')
        state = iso.start(self.root, 'run2')
        record = iso.worker(state, 'T1-review', 1)
        path = Path(record['path']) / 'local.txt'
        path.write_text('keep')
        self.assertFalse(iso.cleanup(state, record))
        self.assertEqual(path.read_text(), 'keep')
        self.assertEqual((self.root / 'local.txt').read_text(), 'mine')
        git(self.root, 'switch', '-q', '-c', 'another')
        self.assertFalse(iso.pinned(state, self.root))

    def test_direct_writer_lock_is_nonblocking_and_canonical(self):
        with iso.writer(self.root):
            with self.assertRaises(iso.Unsafe):
                with iso.writer(self.root / '..' / self.root.name):
                    self.fail('A second direct writer entered the same project')
            with iso.writer(self.home):
                pass
        with iso.writer(self.root):
            pass
