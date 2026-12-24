import json
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import paired_benchmark as runner
RUN_ONE=runner.backend.run_one


class PairedBenchmarkTests(unittest.TestCase):
    def test_offline_pair_and_local_grading(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'experiment'
            with patch.object(runner.backend,'run_one',side_effect=AssertionError('No model allowed')):
                manifest=runner.prepare(out)
                self.assertEqual(manifest['live_runs'],0)
                self.assertEqual(runner.grade(out)['saving_percent'],None)
                # Exercise the adapter with a synthetic app-server stream only.
                messages=[]
                class Input:
                    def write(self,value):messages.append(json.loads(value))
                    def flush(self):pass
                    def close(self):pass
                class Process:
                    stdin=Input()
                    stdout=io.BytesIO(b'\n'.join(json.dumps(row).encode() for row in [
                        dict(id=1,result={}),
                        dict(id=2,result=dict(model='gpt-6.1-sol',reasoningEffort='low',
                            approvalPolicy='never',sandbox=dict(type='workspaceWrite'),thread=dict(id='fake'))),
                        dict(id=3,result=dict(turn=dict(id='turn'))),
                        dict(method='thread/tokenUsage/updated',params=dict(tokenUsage=dict(total=dict(
                            inputTokens=100,cachedInputTokens=50,outputTokens=10)))),
                        dict(method='turn/completed',params=dict(turn=dict(status='interrupted'))),
                    ])+b'\n')
                    def wait(self,timeout=None):return 0
                fake_manifest=dict(manifest,settings={},advisory_threshold=10)
                with patch.object(runner.backend,'ROOT',out),patch.object(runner.backend.subprocess,'Popen',return_value=Process()):
                    result=RUN_ONE('old',fake_manifest)
                self.assertTrue(result['threshold_stop_requested'])
                self.assertEqual(sum(m['method']=='turn/start' for m in messages),1)
                self.assertEqual(sum(m['method']=='turn/interrupt' for m in messages),1)
                for label,cost in (('old',100),('new',60)):
                    work=out/label/'work'
                    (work/'cache.py').write_text(runner.case.SOURCE.replace(
                        'return self._items.get(key, default)',
                        'if key not in self._items:\n            return default\n        self._items.move_to_end(key)\n        return self._items[key]'))
                    (out/label/'result.json').write_text(json.dumps(dict(status='completed',usage=dict(
                        inputTokens=cost+100,cachedInputTokens=100,outputTokens=0))))
                self.assertEqual(runner.grade(out)['saving_percent'],40)
                # A modified visible smoke test invalidates acceptance even if oracle passes.
                (out/'new/work/test_smoke.py').write_text('pass')
                self.assertIsNone(runner.grade(out)['saving_percent'])
                with self.assertRaises(FileExistsError):runner.prepare(out)

    def test_unapproved_live_never_starts(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(runner,'prepare',side_effect=AssertionError('Must gate first')):
                with self.assertRaises(SystemExit):
                    runner.main(['--out',str(Path(folder)/'out'),'--live'])
            with patch.object(runner.backend,'run_one',side_effect=AssertionError('No model')):
                with self.assertRaises(ValueError):runner.live(Path(folder),{},None,None)
