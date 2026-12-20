"""Regression checks for live benchmark classification and recovery."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import benchmark_v3_live as live
from fixtures.project_factory import git, project
from scripts import integration, isolation


class LiveBenchmark(unittest.TestCase):
    def test_classifies_quota_infrastructure_missing_usage_and_quality_separately(self):
        self.assertEqual(live.classify(dict(error='usage limit reached')), 'quota_exhausted')
        self.assertEqual(live.classify(dict(error='Git worker failed')), 'infrastructure_error')
        self.assertEqual(live.classify(dict(ready=True, integrationValid=True, usageKnown=False,
                                            accepted=True)), 'missing_usage')
        self.assertEqual(live.classify(dict(ready=True, integrationValid=True, usageKnown=True,
                                            accepted=False)), 'quality_failure')
        self.assertEqual(live.classify(dict(ready=True, integrationValid=True, usageKnown=True,
                                            accepted=True)), 'accepted')

    def test_resume_skips_only_complete_scored_attempts(self):
        self.assertFalse(live.resume_needed(dict(integrationValid=True, usageKnown=True,
                                                 classification='accepted')))
        self.assertFalse(live.resume_needed(dict(integrationValid=True, usageKnown=True,
                                                 classification='quality_failure')))
        self.assertTrue(live.resume_needed(dict(integrationValid=True, usageKnown=False,
                                                classification='missing_usage')))
        self.assertTrue(live.resume_needed(dict(integrationValid=False, usageKnown=False,
                                                classification='infrastructure_error')))

    def test_resume_closes_interrupted_attempt_without_changing_its_turn_log(self):
        with tempfile.TemporaryDirectory(prefix='benchmark resume ') as temp:
            out = Path(temp)
            attempt = out / 'attempts' / 'bug-v3-auto' / 'attempt-01'
            live.write_json(attempt / 'started.json', dict(case='bug', variant='v3-auto', attempt=1),
                            exclusive=True)
            turns = [dict(mode='work', usage={'input': 12, 'output': 3})]
            live.write_json(attempt / 'turns.json', turns)

            live.recover_interrupted(out)

            result = live.read_json(attempt / 'result.json')
            self.assertEqual(result['classification'], 'infrastructure_error')
            self.assertEqual(live.read_json(attempt / 'turns.json'), turns)
            self.assertEqual(live.next_attempt(out, 'bug', 'v3-auto'), 2)
            with self.assertRaises(FileExistsError):
                live.write_json(attempt / 'result.json', dict(attempt=1), exclusive=True)

    def test_snapshot_writer_preserves_unicode_values(self):
        with tempfile.TemporaryDirectory(prefix='benchmark unicode ') as temp:
            path = Path(temp) / 'results.json'
            live.write_json(path, dict(error='hạn mức sử dụng'))
            self.assertEqual(live.read_json(path)['error'], 'hạn mức sử dụng')

    def test_only_ready_state_with_current_integrated_ref_can_be_scored(self):
        with tempfile.TemporaryDirectory(prefix='benchmark git ') as temp:
            root = project(Path(temp))
            with patch.object(isolation, 'WORKTREES', Path(temp) / 'trees'):
                state = isolation.start(root, 'bench1')
                work = isolation.worker(state, 'T1', 1)
                pricing = Path(work['path']) / 'pricing.py'
                pricing.write_text('def subtotal(units, price):\n    return units * price\n', encoding='utf-8')
                candidate = integration.candidate(state, work, 1)
                checkpoint = integration.prepare(state, candidate, 1, candidate['commit'])
                integration.advance(state, checkpoint)

                settled = dict(phase='ready', run={'tasks':[dict(state='done', integration='integrated',
                                                                  commit=candidate['commit'])]},
                               integration=dict(branch=state['branch'], base=state['base'], tip=state['tip']))
                self.assertEqual(live.integrated_tip(root, settled), state['tip'])
                self.assertIsNone(live.integrated_tip(root, dict(settled, phase='working')))
                altered = dict(settled, integration=dict(settled['integration'], tip=state['base']))
                self.assertIsNone(live.integrated_tip(root, altered))
                unrelated = git(root, 'commit-tree', git(root, 'rev-parse', state['base'] + '^{tree}'),
                                '-p', state['base'], '-m', 'unrelated')
                tampered = dict(settled, run=dict(settled['run'], tasks=[dict(
                    settled['run']['tasks'][0], commit=unrelated)]))
                self.assertIsNone(live.integrated_tip(root, tampered))


if __name__ == '__main__':
    unittest.main()
