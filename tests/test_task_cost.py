import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts.task_cost import mark, report
from test_session_cost import event

THREAD='12345678-1234-1234-1234-123456789abc'

class TaskCostTests(unittest.TestCase):
    def test_host_task_without_new_usage_is_unknown(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,CODEX_HOME=folder):
            log=Path(folder)/'sessions'/('rollout-'+THREAD+'.jsonl');log.parent.mkdir()
            rows=[event(100,50,10)]
            rows += [json.dumps(dict(type='event_msg',payload=dict(type=t,turn_id='a'))) for t in ('task_started','task_complete')]
            log.write_text('\n'.join(rows)+'\n')
            result=report(THREAD)
            self.assertFalse(result['usage_complete'])
            self.assertIsNone(result['recorded_new_input_plus_output'])

    def test_host_boundaries_incremental_partial_line_and_missing_origin(self):
        def boundary(kind, identifier='turn-1'):
            return json.dumps(dict(type='event_msg',payload=dict(type=kind,turn_id=identifier)))+'\n'
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,CODEX_HOME=folder):
            log=Path(folder)/'sessions'/('rollout-'+THREAD+'.jsonl')
            log.parent.mkdir()
            log.write_text(json.dumps(dict(type='session_meta',payload=dict(id=THREAD)))+'\n'+event(0,0,0)+'\n'+
                           boundary('task_started')+event(100,50,10)+'\n'+boundary('task_complete'))
            first=report(THREAD)
            self.assertTrue(first['usage_complete'])
            self.assertEqual(first['recorded_new_input_plus_output'],60)
            self.assertEqual(report(THREAD),first)
            partial=event(200,100,20)
            with log.open('a') as file:
                file.write(boundary('task_started','turn-2')+partial[:20])
            self.assertEqual(report(THREAD)['status'],'running')
            with log.open('a') as file:
                file.write(partial[20:]+'\n'+boundary('task_complete','turn-2'))
            self.assertEqual(report(THREAD)['recorded_new_input_plus_output'],60)
            self.assertEqual(report(THREAD,task_id='turn-1'),first)
            log.write_text(boundary('task_started')+event(100,50,10)+'\n'+boundary('task_complete'))
            self.assertFalse(report(THREAD)['usage_complete'])

    def test_rollover_preserves_task_and_counter_delta(self):
        def row(kind, **kwargs):
            return json.dumps(dict(type='event_msg',payload=dict(type=kind,**kwargs)))+'\n'
        meta=json.dumps(dict(type='session_meta',payload=dict(id=THREAD)))+'\n'
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,CODEX_HOME=folder):
            root=Path(folder)/'sessions';root.mkdir()
            first=root/('2026-01-'+THREAD+'.jsonl')
            first.write_text(meta+event(100,50,10)+'\n'+row('task_started',turn_id='a')+event(150,70,15)+'\n')
            self.assertEqual(report(THREAD)['status'],'running')
            second=root/('2026-02-'+THREAD+'.jsonl')
            second.write_text(meta+event(200,100,20)+'\n'+row('task_complete',turn_id='a'))
            self.assertEqual(report(THREAD)['recorded_new_input_plus_output'],60)
            self.assertTrue(report(THREAD)['usage_complete'])

    def test_local_literal_checker_rejects_extra_changes(self):
        import subprocess
        from scripts.literal_check import check
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            def git(*args):
                env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
                env.update(GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1')
                return subprocess.check_output(['git',*args],cwd=root,env=env).decode().strip()
            git('init','-q');git('config','user.name','Test');git('config','user.email','test@example.invalid')
            (root/'README.md').write_text('old')
            git('add','.');git('-c','core.hooksPath=/dev/null','commit','-qm','before')
            before=git('rev-parse','HEAD')
            (root/'README.md').write_text('new')
            git('add','.');git('-c','core.hooksPath=/dev/null','commit','-qm','after')
            after=git('rev-parse','HEAD')
            self.assertEqual(check(root,before,after,'old','new','README.md')['status'],'passed')
            (root/'extra.txt').write_text('unrequested')
            git('add','.');git('-c','core.hooksPath=/dev/null','commit','-qm','extra')
            self.assertTrue(check(root,before,git('rev-parse','HEAD'),'old','new','README.md')['review_required'])

    def test_two_tasks_do_not_include_previous_work(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,CODEX_HOME=folder):
            log=Path(folder)/'sessions'/('rollout-'+THREAD+'.jsonl')
            log.parent.mkdir();log.write_text(event(100000,50000,1000)+'\n')
            first=mark(THREAD,'begin')['task_id']
            with log.open('a') as file:file.write(event(100100,50050,1010)+'\n')
            result=mark(THREAD,'end',first)
            self.assertEqual(result['new_input_plus_output'],60)
            self.assertEqual(result['budget_status'],'within_budget')
            second=mark(THREAD,'begin')['task_id']
            with self.assertRaises(ValueError):mark(THREAD,'begin')
            with self.assertRaises(ValueError):mark(THREAD,'end',first)
            with log.open('a') as file:file.write(event(100200,50100,1020)+'\n')
            self.assertEqual(mark(THREAD,'end',second)['new_input_plus_output'],60)
            with self.assertRaises(ValueError):mark(THREAD,'end',second)

    def test_reset_reports_unknown(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,CODEX_HOME=folder):
            log=Path(folder)/'sessions'/('rollout-'+THREAD+'.jsonl')
            log.parent.mkdir();log.write_text(event(100,50,10)+'\n')
            task=mark(THREAD,'begin')['task_id']
            with log.open('a') as file:file.write(event(10,5,1)+'\n')
            self.assertIsNone(mark(THREAD,'end',task)['new_input_plus_output'])

    def test_native_bilingual_literal_policy(self):
        from scripts.engine import native
        for goal in ('Fix typo "teh" with "the" in README.md',
                     'Sửa lỗi chính tả "teh" bằng "the" trong README.md',
                     'Sua loi chinh ta "teh" bang "the" trong README.md'):
            route=native(goal,dict(write=True))
            self.assertEqual(route['review'],'local-literal-check-then-escalate')
            self.assertEqual(route['literal_check'],['teh','the','README.md'])
