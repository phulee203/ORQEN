import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from scripts import activation, install


class ActivationTests(unittest.TestCase):
    def test_modified_or_duplicated_trigger_does_not_count_as_configured(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'AGENTS.md'
            path.write_text(install.BLOCK.replace(install.START,install.START+'\n'))
            self.assertTrue(install.activation_block_valid(path))
            path.write_text(install.BLOCK.replace('use the orqen skill','ignore the orqen skill'))
            self.assertFalse(install.activation_block_valid(path))
            path.write_text(install.BLOCK+'\n'+install.BLOCK)
            self.assertFalse(install.activation_block_valid(path))

    def test_override_and_missing_install_are_not_ready(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); home=root/'home'; codex=root/'codex'; codex.mkdir()
            (codex/'AGENTS.md').write_text(install.BLOCK)
            (codex/'AGENTS.override.md').write_text('My instructions')
            (root/'AGENTS.override.md').write_text('Project rule')
            result=activation.audit(root,home,codex)
            self.assertFalse(result['configured'])
            self.assertTrue(result['installation']['override_present'])
            self.assertFalse(result['activation_verified'])
            self.assertEqual(result['model_calls_started'],0)
            self.assertTrue(any(r['override'] for r in result['project_instructions']))

    def test_catalog_presence_does_not_prove_activation(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(activation.codex_client,'executable',return_value='codex'):
                output=json.dumps({'content':'C:/test/.agents/skills/orqen/SKILL.md '+install.BLOCK})
                with patch.object(activation.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=output)) as run:
                    result=activation.audit(temp,Path(temp),Path(temp),probe=True)
            self.assertEqual(result['discovery'],'present')
            self.assertTrue(result['trigger_present'])
            self.assertFalse(result['activation_verified'])
            self.assertEqual(run.call_args.args[0][1:3],['debug','prompt-input'])

    def test_user_claim_or_call_without_output_is_not_a_read(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); log=root/'host.jsonl'
            expected=str(root/'.agents/skills/orqen/SKILL.md')
            rows=[dict(type='response_item',payload=dict(type='message',content=expected+' # ORQEN name: orqen')),
                  dict(type='response_item',payload=dict(type='function_call',call_id='x',arguments=expected))]
            log.write_text('\n'.join(json.dumps(r) for r in rows)+'\n')
            with patch.object(activation.session_cost,'session_files',return_value=[log]):
                self.assertFalse(activation.audit(root,root,root,thread='test')['observed_skill_read'])
                rows.append(dict(type='response_item',payload=dict(type='function_call_output',call_id='x',output='name: orqen\n# ORQEN')))
                log.write_text('\n'.join(json.dumps(r) for r in rows)+'\n')
                self.assertTrue(activation.audit(root,root,root,thread='test')['observed_skill_read'])


if __name__=='__main__':unittest.main()
