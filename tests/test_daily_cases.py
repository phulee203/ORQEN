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
            for name in ('lru','readme','javascript','invoice','write-tests'):
                spec=daily_cases.get(name)
                work=root/name;work.mkdir()
                oracle=work/'oracle.py';oracle.write_text(spec['oracle'],encoding='utf8')
                source=work/spec['source_file'];source.write_bytes(spec['source'].encode())
                for file,text in spec.get('files',{}).items():(work/file).write_bytes(text.encode())
                submitted=[spec['source_file'],*spec.get('files',{})]
                self.assertFalse(runner.oracle(work,oracle,submitted)['passed'],name)
                source.write_bytes(spec['reference'].encode())
                for file,text in spec.get('references',{}).items():(work/file).write_bytes(text.encode())
                self.assertTrue(runner.oracle(work,oracle,submitted)['passed'],name)

    def test_editable_files_do_not_hide_unexpected_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            work=Path(folder)
            for name in ('invoice.py','tax.py','test_smoke.py'):(work/name).write_text('original')
            baseline=runner.protected_files(work,['invoice.py','tax.py'])
            (work/'tax.py').write_text('changed')
            self.assertEqual(baseline,runner.protected_files(work,['invoice.py','tax.py']))
            (work/'unexpected.py').write_text('extra')
            self.assertNotEqual(baseline,runner.protected_files(work,['invoice.py','tax.py']))

    def test_shared_budget_is_not_reset_or_overrun(self):
        with tempfile.TemporaryDirectory() as folder:
            ledger=Path(folder)/'budget.json'
            benchmark_budget.initialize(ledger,6,[])
            for case in ('lru','readme','javascript'):
                for variant in ('old','new'):benchmark_budget.reserve(ledger,case,variant)
            self.assertEqual(benchmark_budget.remaining(ledger),0)
            with self.assertRaises(ValueError):benchmark_budget.reserve(ledger,'retry','old')
            with self.assertRaises(ValueError):benchmark_budget.initialize(ledger,6,[])
