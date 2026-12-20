"""Verify the panel planner with real scheduler and ASTs, without paid calls."""
import time
import unittest
from pathlib import Path
import test_recovery as fixtures
from scripts import auto_planner as auto, router
from fixtures.review import response as review_response

GOAL = 'Phân tích hiệu năng API đồng thời tìm khoảng trống kiểm thử rồi tổng hợp báo cáo.'


class Semantic(unittest.TestCase):
    setUp = fixtures.Recovery.setUp
    controller = fixtures.Recovery.controller

    def test_parallel_then_combine(self):
        seen = []
        def fake(job, relay):
            seen.append((job.mode, job.task))
            if job.mode == 'plan':
                return dict(plan=[dict(title=title, owner='agent-1', brief=title, deps=deps)
                                  for title, deps in [('Inspect API latency', []), ('Inspect test coverage', []),
                                                      ('Write report', [1,2])]])
            if job.mode == 'review':
                return review_response(job, report='ok')
            if job.task == 'T3':
                self.assertIn('proof T1', job.prompt)
                self.assertIn('proof T2', job.prompt)
            return dict(status='done', report='proof '+job.task, files=[])
        ctrl = self.controller(fake)
        ctrl.action(dict(action='auto', goal=GOAL, budget=dict(maxTurns=4)))
        deadline = time.monotonic()+20
        while time.monotonic()<deadline:
            s = ctrl.state()
            if s['run']:
                for task in s['run']['tasks']:
                    if task['state']=='review':
                        fixtures.act(ctrl,'accept',task=task['id'],revision=task['revision'])
            if s['phase']=='ready':
                break
            time.sleep(.04)
        self.assertEqual(s['phase'], 'ready', s['error'])
        self.assertEqual(s['parallel'], 2)
        self.assertEqual(s['budget']['usedTurns'], 4)
        self.assertEqual(seen[0][0], 'plan')
        self.assertEqual(seen[-1], ('work','T3'))

    def test_limits_and_conflicts(self):
        opts = router.route(GOAL, {'write':True})
        route = opts.pop('route')
        self.assertLess(auto.planner_limit(opts,route,4),2)
        self.assertEqual(auto.planner_limit(opts,route,5),2)
        for brief in ('Edit a.ts again','Ambiguous','Edit a.ts and b.ts'):
            rows = [dict(brief='Edit a.ts',deps=[]),dict(brief=brief,deps=[])]
            self.assertFalse(auto.semantic(opts,route,rows,2))
        opts['budget']={'tokenLimit':3000}
        self.assertEqual(auto.planner_limit(opts,route,None),0)


@unittest.skipUnless((Path(__file__).resolve().parents[1]/'node_modules/typescript').is_dir(), 'npm ci needed')
class Symbols(unittest.TestCase):
    setUp = fixtures.Recovery.setUp

    def extract(self, ext, code, symbol):
        name = 'sample.' + ext
        (self.root/name).write_text(code, encoding='utf8')
        return auto.focus(self.root, 'Explain function '+symbol+' in '+name)

    def test_js_async(self):
        fn = 'export async function run(x) {\n  const f = () => ({x});\n  return f();\n}'
        loc, body = self.extract('js', 'const other = 1;\n'+fn+' const other2=0;', 'run')
        self.assertEqual(loc, 'sample.js:2-5')
        self.assertEqual(body,fn)

    def test_tsx_generic(self):
        fn = 'export const List = <T,>(items:T[]) => (\n  <div>{items.length}</div>\n);'
        self.assertEqual(self.extract('tsx',fn+' const other=2;', 'List')[1],fn)

    def test_ts_methods(self):
        code='class A { run() { return 1; } } class B { run() { return 2; } }'
        self.assertEqual(self.extract('ts',code,'run'),('',''))
        self.assertEqual(self.extract('ts',code,'A.run')[1],'run() { return 1; }')

    def test_syntax_secret_and_long(self):
        self.assertEqual(self.extract('jsx','function X(){return <i>','X'),('',''))
        for source in ['function x(){const password="hidden";}', 'const x=()=>"'+'a'*2500+'";']:
            self.assertEqual(self.extract('js',source,'x')[1],'')
