import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import paired_benchmark as runner, daily_cases, benchmark_budget


class DailyCasesTests(unittest.TestCase):
    def test_three_cases_fail_before_and_pass_reference(self):
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,CODEX_THREAD_ID=''):
            root=Path(folder)
            for name in ('lru','readme','javascript'):
                spec=daily_cases.get(name)
                work=root/name;work.mkdir()
                oracle=work/'oracle.py';oracle.write_text(spec['oracle'],encoding='utf8')
                source=work/spec['source_file'];source.write_bytes(spec['source'].encode())
                self.assertFalse(runner.oracle(work,oracle,spec['source_file'])['passed'],name)
                source.write_bytes(spec['reference'].encode())
                self.assertTrue(runner.oracle(work,oracle,spec['source_file'])['passed'],name)

    def test_shared_budget_is_not_reset_or_overrun(self):
        with tempfile.TemporaryDirectory() as folder:
            ledger=Path(folder)/'budget.json'
            benchmark_budget.initialize(ledger,6,[])
            for case in ('lru','readme','javascript'):
                for variant in ('old','new'):benchmark_budget.reserve(ledger,case,variant)
            self.assertEqual(benchmark_budget.remaining(ledger),0)
            with self.assertRaises(ValueError):benchmark_budget.reserve(ledger,'retry','old')
            with self.assertRaises(ValueError):benchmark_budget.initialize(ledger,6,[])
