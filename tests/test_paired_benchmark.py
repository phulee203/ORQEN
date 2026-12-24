import json
import io
from pathlib import Path
import tempfile
import unittest
import os
import subprocess
import sys
from unittest.mock import patch
from scripts import paired_benchmark as runner
RUN_ONE=runner.backend.run_one


class PairedBenchmarkTests(unittest.TestCase):
    def prepare(self,out):
        return runner.prepare(out,repo=Path(__file__).resolve().parents[1])

    def test_stdout_omits_verbose_controller_snapshots(self):
        value=dict(results=[],orchestration=dict(usage_complete=False,stages=['x'*10000]))
        output=runner.compact_summary(value,Path('case'))
        self.assertLess(len(json.dumps(output)),1000)
        self.assertNotIn('stages',json.dumps(output))

    def test_known_verify_syntax_runs_without_source_discovery(self):
        with tempfile.TemporaryDirectory() as folder:
            work=Path(folder)
            (work/'test_smoke.py').write_text('import unittest\nclass Smoke(unittest.TestCase):\n    def test_ok(self): self.assertEqual(2+2,4)\n')
            result=subprocess.run([sys.executable,str(runner.REPO/'scripts/orqen.py'),'verify',
                '--workspace',str(work),'--',sys.executable,'-m','unittest','test_smoke'],
                capture_output=True,encoding='utf8',timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            receipt=json.loads(result.stdout)
            self.assertEqual(receipt['status'],'passed')
            self.assertEqual(receipt['counts']['tests_run'],1)

    def setUp(self):
        self.profile=tempfile.TemporaryDirectory()
        self.addCleanup(self.profile.cleanup)
        patcher=patch.dict(os.environ,CODEX_HOME=self.profile.name,CODEX_THREAD_ID='')
        patcher.start();self.addCleanup(patcher.stop)

    def test_preflight_failures_never_start_model(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'case';manifest=self.prepare(out)
            def audit(args,**kwargs):
                skill=Path(kwargs['cwd'])/'.agents/skills/orqen/SKILL.md'
                return subprocess.CompletedProcess(args,0,json.dumps({'text':'(file: '+str(skill)+')'}),'')
            with patch.object(runner.backend,'run_one',side_effect=AssertionError('No model allowed')):
                with patch.object(runner.runtime_probe,'sandbox',return_value={'workspace_write_verified':False}):
                    with self.assertRaises(ValueError):runner.preflight(out,manifest)
                self.assertEqual(json.loads((out/'readiness.json').read_text())['status'],'failed')
                for error in ('invalid transport in mcp_servers.node_repl','unknown built-in profile :full-access'):
                    with patch.object(runner.runtime_probe,'sandbox',return_value={'workspace_write_verified':True}),patch.object(runner.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'',error)):
                        with self.assertRaises(ValueError):runner.preflight(out,manifest)
                with patch.object(runner.runtime_probe,'sandbox',return_value={'workspace_write_verified':True}),patch.object(runner.subprocess,'run',side_effect=audit),patch.object(runner.subprocess,'check_output',return_value='fake-cli 1'):
                    result=runner.preflight(out,manifest)
                self.assertEqual(result['status'],'ready')
                (out/'new/work/cache.py').write_text('changed')
                with patch.object(runner.subprocess,'check_output',return_value='fake-cli 1'):
                    with self.assertRaises(ValueError):runner.live(out,manifest,2,10000)
                self.assertFalse((out/'live-started.json').exists())

    def test_simulated_ready_pair_reports_locally_and_blocks_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'case';manifest=self.prepare(out)
            receipt=dict(status='ready',manifest_sha256=runner.digest(out/'frozen-manifest.json'),
                settings={},permission_mode='workspace',cli=runner.codex_client.executable(),cli_version='fake-cli 1',
                runner_hashes=runner.current_runner_hashes(),environment_fingerprint=runner.environment_fingerprint())
            (out/'readiness.json').write_text(json.dumps(receipt))
            calls=[]
            def fake(label,plan):
                calls.append(label)
                work=out/label/'work'
                (work/'cache.py').write_text(runner.case.SOURCE.replace('return self._items.get(key, default)',
                    'if key not in self._items:\n            return default\n        self._items.move_to_end(key)\n        return self._items[key]'))
                result=dict(status='completed',usage=dict(inputTokens=200,cachedInputTokens=100,outputTokens=10))
                (out/label/'result.json').write_text(json.dumps(result))
                return result
            with patch.object(runner.subprocess,'check_output',return_value='fake-cli 1'),patch.object(runner.backend,'run_one',side_effect=fake):
                ledger=Path(folder)/'shared.json'
                runner.benchmark_budget.initialize(ledger,6,[])
                result=runner.live(out,manifest,2,10000,budget_ledger=ledger)
                with self.assertRaises(ValueError):runner.live(out,manifest,2,10000)
            self.assertEqual(calls,['new','old'])
            self.assertEqual(result['recorded_pair_total'],220)
            self.assertEqual(runner.benchmark_budget.remaining(ledger),4)
            self.assertIsNone(result['orchestration_tokens'])
            self.assertEqual(runner.grade(out),runner.grade(out))
            result=json.loads((out/'new/result.json').read_text());result.pop('usage')
            (out/'new/result.json').write_text(json.dumps(result))
            self.assertIsNone(runner.grade(out)['saving_percent'])

            out=Path(folder)/'missing-usage';manifest=self.prepare(out)
            receipt['manifest_sha256']=runner.digest(out/'frozen-manifest.json')
            (out/'readiness.json').write_text(json.dumps(receipt))
            calls.clear()
            def missing_usage(label,plan):
                calls.append(label)
                result=dict(status='completed',usage=None)
                (out/label/'result.json').write_text(json.dumps(result))
                return result
            with patch.object(runner.subprocess,'check_output',return_value='fake-cli 1'),patch.object(runner.backend,'run_one',side_effect=missing_usage):
                result=runner.live(out,manifest,2,10000)
            self.assertEqual(calls,['new'])
            self.assertIsNone(result['recorded_pair_total'])

    def test_offline_pair_and_local_grading(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'experiment'
            with patch.object(runner.backend,'run_one',side_effect=AssertionError('No model allowed')):
                manifest=self.prepare(out)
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
                Process.stdout=io.BytesIO(json.dumps(dict(id=1,result={})).encode()+b'\n')
                messages.clear()
                with patch.object(runner.backend,'ROOT',out),patch.object(runner.backend.subprocess,'Popen',return_value=Process()):
                    dropped=RUN_ONE('old',fake_manifest)
                self.assertIn('server exited',dropped['failure'])
                self.assertFalse(any(m['method']=='turn/start' for m in messages))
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
                with self.assertRaises(FileExistsError):self.prepare(out)

    def test_unapproved_live_never_starts(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(runner,'prepare',side_effect=AssertionError('Must gate first')):
                with self.assertRaises(SystemExit):
                    runner.main(['--out',str(Path(folder)/'out'),'--live'])
            with patch.object(runner.backend,'run_one',side_effect=AssertionError('No model')):
                with self.assertRaises(ValueError):runner.live(Path(folder),{},None,None)
