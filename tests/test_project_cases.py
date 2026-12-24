import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import paired_benchmark, daily_cases


class ProjectCasesTests(unittest.TestCase):
    def test_prepared_multi_file_and_submitted_test_cases_grade_independently(self):
        repo=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,CODEX_THREAD_ID=''):
            for name in ('invoice','write-tests'):
                out=Path(folder)/name
                manifest=paired_benchmark.prepare(out,'68f0a09','HEAD',repo=repo,case_name=name)
                spec=daily_cases.get(name)
                for variant in manifest['variants']:
                    work=out/variant['variant']/'work'
                    for file,text in {spec['source_file']:spec['reference'],**spec.get('references',{})}.items():
                        (work/file).write_bytes(text.encode())
                    (out/variant['variant']/'result.json').write_text(json.dumps(dict(status='completed',usage=dict(inputTokens=100,cachedInputTokens=20,outputTokens=10))))
                result=paired_benchmark.grade(out)
                self.assertTrue(all(r['accepted'] for r in result['results']),name)
                protected=out/'new/work/test_smoke.py'
                protected.write_text('modified')
                self.assertFalse(paired_benchmark.grade(out)['results'][1]['accepted'])


if __name__=='__main__':unittest.main()
