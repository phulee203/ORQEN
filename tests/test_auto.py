"""Offline tests for the one-click panel path."""
import unittest
import test_recovery as helpers
from scripts import router
from fixtures.review import response as review_response


class Auto(unittest.TestCase):
    setUp = helpers.Recovery.setUp
    controller = helpers.Recovery.controller

    def test_local_status_no_model(self):
        ctrl = self.controller(lambda *_: self.fail('Model called'))
        ctrl.available = False
        result = ctrl.action(dict(action='auto', goal='git status'))
        self.assertIn('## main', result['localResult'])
        self.assertIsNone(ctrl.path)

    def test_one_turn(self):
        seen = []
        def runner(job, relay):
            seen.append(job)
            job.usage = dict(input=80, output=20, cached=40)
            return dict(status='done', report='Read the files', files=[])
        ctrl = self.controller(runner)
        goal = 'Explain the subtotal function'
        ctrl.action(dict(action='auto', goal=goal))
        state = helpers.wait(ctrl)
        self.assertEqual([job.mode for job in seen], ['work'])
        self.assertFalse(seen[0].write)
        self.assertEqual(seen[0].prompt.count(goal), 2)  # request plus explicit acceptance criterion
        self.assertEqual(state['budget']['tokens'], 100)
        self.assertGreater(state['turns'][0]['promptChars'], 0)

    def test_literal(self):
        self.check_edit('new', ['work'])

    def test_wrong_edit_needs_review(self):
        self.check_edit('wrong', ['work', 'review'])

    def test_vietnamese_literal_avoids_model_reviewer(self):
        self.check_edit('new', ['work'], goal='Sửa lỗi chính tả "old" bằng "new" trong README.md')

    def check_edit(self, replacement, expected, goal='Replace "old" with "new" in README.md'):
        path = self.root / 'README.md'
        path.write_bytes(b'old')
        helpers.git(self.root, 'add', 'README.md')
        helpers.git(self.root, 'commit', '-qm', 'docs')
        seen = []
        def runner(job, relay):
            seen.append(job.mode)
            if job.mode == 'review':
                return review_response(job, verdict='blocked', report='Incorrect edit')
            (job.workspace / 'README.md').write_bytes(replacement.encode())
            return dict(status='done', report='Changed README', files=['README.md'])
        ctrl = self.controller(runner)
        ctrl.action(dict(action='auto', goal=goal, write=True))
        state = helpers.wait(ctrl)
        self.assertEqual(seen, expected)
        self.assertEqual(state['phase']=='ready', replacement=='new')
        self.assertEqual(path.read_bytes(), b'old')

    def test_risk_and_direct(self):
        self.assertTrue(router.route('Sửa phân quyền', {})['autoReview'])
        self.assertEqual(router.route('Edit', dict(write=True, mode='direct'))['mode'], 'isolated')

    def test_history_requires_comparable_successes(self):
        models = {'a':['low'], 'b':['medium']}
        cheap = [('a','low',100,1)]*20
        costly = [('b','medium',200,1)]*20
        self.assertIsNone(router.recommend(cheap + costly[:-1], models))
        self.assertEqual(router.recommend(cheap + costly, models), ('a','low'))
        self.assertIsNone(router.recommend(cheap + costly + [('a','low',0,0)], models))

    def test_history_is_local(self):
        cfg = dict(route=dict(literal=None, risk=False), workspace=str(self.root), goal='Read', write=False,
                   turns=[dict(mode='work', model='a', effort='low', usageKnown=True)], usage=dict(input=70, output=30))
        models = {'a':['low'], 'b':['medium']}
        for i in range(40):
            if i == 20:
                cfg['turns'][0].update(model='b', effort='medium')
                cfg['usage']['input'] = 200
            router.history(self.parent, cfg, models, dict(id=str(i), tasks=[{}], status='done'))
        self.assertEqual(router.history(self.parent, cfg, models), ('a','low'))
        self.assertIsNone(router.history(self.parent, dict(cfg, workspace='elsewhere'), models))
        cfg['route']['learn'] = False
        self.assertIsNone(router.history(self.parent, cfg, models))

    def test_parallel_only_when_requested_and_budgeted(self):
        goal = 'Song song:\n- Explain pricing.py\n- Find receipt tests'
        self.assertEqual(router.route(goal, dict(budget=dict(maxTurns=1)))['parallel'], 1)
        self.assertEqual(router.route(goal, dict(write=True))['parallel'], 1)
        jobs = {}
        def runner(job, relay):
            jobs[job.task] = job.prompt
            return dict(status='done', report='Read', files=[])
        ctrl = self.controller(runner)
        ctrl.action(dict(action='auto', goal=goal))
        helpers.wait(ctrl)
        self.assertEqual(set(jobs), {'T1','T2'})
        self.assertNotIn('receipt tests', jobs['T1'])
        self.assertNotIn('pricing.py', jobs['T2'])

class Planner(unittest.TestCase):
    setUp = helpers.Recovery.setUp
    controller = helpers.Recovery.controller

    def test_auto_real_dispatch(self):
        seen = {}
        def runner(job, relay):
            seen[job.task] = job.prompt
            return dict(status='done', report='ok', files=[])
        ctrl = self.controller(runner)
        ctrl.action(dict(action='auto', goal='Giải thích hàm subtotal trong pricing.py và kiểm tra receipt.py'))
        result = helpers.wait(ctrl)
        self.assertEqual(len(seen), 2)
        self.assertIn('return (units or 1) * price', seen['T1'])
        self.assertNotIn('receipt.py', seen['T1'])
        self.assertNotIn('pricing.py', seen['T2'])
        self.assertEqual(result['run']['tasks'][0]['focus'], 'pricing.py:1-2')

    def test_dependencies_and_budget(self):
        goal = 'Fix pricing.py then update receipt.py'
        opts = router.route(goal, dict(write=True))
        self.assertEqual(opts['parallel'], 1)
        self.assertEqual(opts['plan'][1]['deps'], [1])
        self.assertEqual(opts['plan'][1]['scope'], ['receipt.py'])
        for goal in ('Fix pricing.py and update pricing.py', 'Fix login.py and update receipt.py',
                     'Fix pricing.py and update receipt.py without changing imports'):
            self.assertEqual(len(router.route(goal, dict(write=True))['plan']), 1)
        goal = 'Fix pricing.py and update receipt.py'
        self.assertEqual(router.route(goal, dict(write=True))['parallel'], 2)
        self.assertEqual(router.route(goal, dict(write=True, budget=dict(maxTurns=3)))['parallel'], 1)
        self.assertEqual(router.route('Phân tích frontend và kiểm tra API', {})['parallel'], 2)

    def test_explicit_file_rows_split_with_row_local_constraints(self):
        from scripts.auto_planner import divide
        goal = ('pricing.py — Keep subtotal unchanged below ten units. Do not change tests.\n'
                'receipt.py — Add optional currency formatting. Preserve existing imports.')
        plan = divide(goal, True, {'maxTurns': 4}, None)
        self.assertEqual([row['scope'] for row in plan], [['pricing.py'], ['receipt.py']])
        self.assertEqual([row['owner'] for row in plan], ['agent-1', 'agent-2'])
        self.assertEqual(divide(goal, True, {'maxTurns': 3}, None), [])
        duplicate = goal.replace('receipt.py', 'pricing.py')
        self.assertEqual(divide(duplicate, True, {'maxTurns': 4}, None), [])

    def test_related_pair_keeps_both_requirements_in_one_review(self):
        import benchmark_swarm as benchmark
        goal = '\n'.join(benchmark.assignment('feature', i)['brief'] for i in range(2))
        self.root = benchmark.project(self.parent / 'related')
        self.base = benchmark.git(self.root, 'rev-parse', 'HEAD')
        seen = []

        def runner(job, relay):
            seen.append(job.mode)
            self.assertIn('optional currency argument', job.prompt)
            self.assertIn('ten or more units', job.prompt)
            if job.mode == 'review':
                result = review_response(job)
                self.assertEqual(len(result['criteria']), 2)
                return result
            return benchmark.simulate(job, 'feature', True)

        ctrl = self.controller(runner)
        ctrl.action(dict(action='auto', goal=goal, write=True, budget=dict(maxTurns=4)))
        result = helpers.wait(ctrl)
        self.assertEqual(seen, ['work', 'review'])
        self.assertEqual(result['phase'], 'ready')
        self.assertEqual(benchmark.score(self.root, 'feature', result['integration']['tip']), (5, 5))

    def test_explicit_multi_file_split_reviews_and_integrates(self):
        import benchmark_swarm as benchmark

        assignments = [benchmark.assignment('feature', i) for i in range(2)]
        goal = '\n'.join(row['brief'] for row in assignments).replace('from pricing.py', 'from the existing import')
        reviews = {}
        project_parent = self.parent / 'outputs' / 'v3-live-official-comparison' / 'feature-v3-auto'
        project_parent.mkdir(parents=True)
        self.root = benchmark.project(project_parent)
        self.base = benchmark.git(self.root, 'rev-parse', 'HEAD')

        def runner(job, relay):
            if job.mode == 'review':
                reviews[job.task] = job.prompt
                self.assertIn('Check every supplied acceptance criterion', job.prompt)
                self.assertIn('Existing passing tests alone are insufficient', job.prompt)
                expected = 'ten or more units' if job.task == 'T1' else 'optional currency argument'
                self.assertIn(expected, job.prompt)
                return review_response(job, report='Checked each requested behavior.')

            name = 'pricing.py' if job.task == 'T1' else 'receipt.py'
            path = job.workspace / name
            source = path.read_text(encoding='utf-8')
            if job.task == 'T1':
                source = source.replace(
                    '    return (units or 1) * price',
                    '    total = (units or 1) * price\n'
                    '    if units >= 10:\n'
                    '        total = max(0, total - 5)\n'
                    '    return total')
            else:
                source = source.replace('def receipt(units, price):',
                                        'def receipt(units, price, currency=\"VND\"):' )
                source = source.replace(' VND\"', ' {currency}\"')
            path.write_text(source, encoding='utf-8')
            return dict(status='done', report='Implemented the assigned requirement.', files=[name])

        ctrl = self.controller(runner)
        ctrl.action(dict(action='auto', goal=goal, write=True, budget=dict(maxTurns=8)))
        result = helpers.wait(ctrl)

        self.assertEqual(result['phase'], 'ready', result.get('run', {}).get('tasks'))
        tasks = result['run']['tasks']
        self.assertEqual([task['scope'] for task in tasks], [['pricing.py'], ['receipt.py']])
        self.assertEqual([task['integration'] for task in tasks], ['integrated', 'integrated'])
        self.assertEqual(set(reviews), {'T1', 'T2'})
        self.assertEqual(benchmark.score(self.root, 'feature', result['integration']['tip']), (5, 5))

    def test_symbol_scope(self):
        from scripts.auto_planner import focus
        file = self.root / 'sample.py'
        file.write_text('class A:\n    @staticmethod\n    async def run():\n        return 1\nclass B:\n    def run(self):\n        return 2\n')
        self.assertEqual(focus(self.root, 'run sample.py'), ('', ''))
        loc, snippet = focus(self.root, 'A.run sample.py')
        self.assertEqual(loc, 'sample.py:2-4')
        self.assertIn('@staticmethod', snippet)
        self.assertNotIn('return 2', snippet)
        self.assertEqual(focus(self.root, 'A.run ../sample.py'), ('', ''))
        file.write_text('def run():\n    password = "sensitive"\n')
        self.assertEqual(focus(self.root, 'run sample.py')[1], '')
        file.write_text('def run(:')
        self.assertEqual(focus(self.root, 'run sample.py'), ('', ''))

    def test_skill_local_and_missing(self):
        from scripts.auto_planner import select
        root = self.parent / 'skills'
        self.assertEqual(select('Sửa lỗi', root)[0], 'builtin/debugger')
        (root/'debugger').mkdir(parents=True)
        (root/'debugger/SKILL.md').write_text('---\nname: debugger\n---\nCheck the failing example.')
        self.assertEqual(select('Debug', root), ('debugger', 'Check the failing example.'))
        self.assertEqual(select('Explain this', root)[0], 'general')

    def test_implicit_symbol_and_custom_skill(self):
        from scripts.auto_planner import focus, select
        self.assertEqual(focus(self.root, 'Giải thích hàm subtotal')[0], 'pricing.py:1-2')
        (self.root/'other.py').write_text('def subtotal(): pass')
        self.assertEqual(focus(self.root, 'Explain function subtotal'), ('', ''))
        skills = self.parent/'skills'
        (skills/'perf').mkdir(parents=True)
        (skills/'perf/SKILL.md').write_text('---\nname: perf\nswarm-auto: slow query, truy vấn chậm\n---\nInspect query plan.', encoding='utf8')
        self.assertEqual(select('Phân tích truy vấn chậm', skills), ('perf','Inspect query plan.'))

    def test_sequential_writes_use_accepted_tip(self):
        seen = []
        def runner(job, relay):
            seen.append((job.task, job.mode))
            if job.mode == 'review':
                return review_response(job, report='Verified revision')
            name = 'pricing.py' if job.task == 'T1' else 'receipt.py'
            if job.task == 'T2':
                self.assertTrue((job.workspace/'pricing.py').read_bytes().startswith(b'# T1'))
                self.assertIn('checked pricing', job.prompt)
            path = job.workspace / name
            path.write_bytes(b'# '+job.task.encode()+b'\n'+path.read_bytes())
            return dict(status='done', report='checked pricing', files=[name])
        ctrl = self.controller(runner)
        ctrl.action(dict(action='auto', goal='Update pricing.py then update receipt.py', write=True))
        import time
        deadline = time.monotonic()+100
        while time.monotonic()<deadline:
            result = ctrl.state()
            if result['phase']=='ready' or result['error'] or not result['jobs']:
                break
            time.sleep(.2)
        self.assertEqual(result['phase'], 'ready', result['run']['tasks'])
        self.assertEqual(seen, [('T1','work'),('T1','review'),('T2','work'),('T2','review')])
        self.assertEqual(helpers.git(self.root, 'rev-parse', 'HEAD'), self.base)
