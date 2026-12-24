import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import machine_check


class MachineCheckTests(unittest.TestCase):
    def test_failed_sandbox_never_claims_runtime_or_activation_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/'receipt.json'
            with patch.object(machine_check.activation,'audit',return_value=dict(configured=True,discovery='present',issues=[],private='secret')):
                with patch.object(machine_check.runtime_probe,'sandbox',return_value=dict(status='failed',detail='secret path',reason='secret',workspace_test_verified=False)):
                    with patch.object(machine_check.codex_client,'executable',return_value=None):
                        result=machine_check.run(folder,out)
            self.assertEqual(result['status'],'unverified')
            self.assertFalse(result['activation_verified'])
            self.assertEqual(result['model_calls_started'],0)
            self.assertNotIn('secret',out.read_text())


if __name__=='__main__':unittest.main()
