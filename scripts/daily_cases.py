"""Small synthetic daily-use cases with local independent evaluators."""
from . import paired_fixture


def get(name):
    if name=='auto':
        spec=get('lru')
        spec['auto_activation']=True
        spec['prompt']='Fix the LRU cache get operation so a successful read refreshes recency and eviction removes the least recently used entry. Preserve missing-key behavior and capacity semantics. Run python -m unittest test_smoke. Change only cache.py. No subagents, retries or extra model sessions.'
        return spec
    if name in ('invoice','write-tests'):
        from . import project_cases
        return project_cases.get(name)
    if name=='lru':
        return dict(source_file='cache.py',source=paired_fixture.SOURCE,smoke=paired_fixture.SMOKE,
                    oracle=paired_fixture.ORACLE,prompt=paired_fixture.PROMPT,
                    reference=paired_fixture.SOURCE.replace('return self._items.get(key, default)',
                        'if key not in self._items:\n            return default\n        self._items.move_to_end(key)\n        return self._items[key]'))
    rules=paired_fixture.PROMPT[paired_fixture.PROMPT.index('Use the orqen skill'):]
    if name=='readme':
        return dict(source_file='README.md',source='# Demo\n\nSay helo to the project.\n',
            reference='# Demo\n\nSay hello to the project.\n',
            prompt='Replace "helo" with "hello" in README.md. Change nothing else. Run the focused unittest smoke check. '+rules,
            smoke="import unittest\nfrom pathlib import Path\nclass Smoke(unittest.TestCase):\n    def test_readable(self): self.assertTrue(Path('README.md').read_text().startswith('# Demo'))\n",
            oracle="from pathlib import Path\nassert Path('README.md').read_bytes()==b'# Demo\\n\\nSay hello to the project.\\n'\nprint('Exact requested change passed')\n")
    if name=='javascript':
        source="function uniqueValues(values) { return Array.from(new Set(values.filter(Boolean))); }\nmodule.exports = { uniqueValues };\n"
        checks="const assert=require('assert');const {uniqueValues:f}=require('./cache.js');assert.deepStrictEqual(f([0,0,false,false,'','',null,null]),[0,false,'',null]);assert.deepStrictEqual(f([2,1,2]),[2,1]);assert.deepStrictEqual(f([]),[]);const a=[0,1,0];f(a);assert.deepStrictEqual(a,[0,1,0]);assert.deepStrictEqual(f([undefined,undefined]),[undefined]);assert.deepStrictEqual(f(['x','x','y']),['x','y']);"
        return dict(source_file='cache.js',source=source,reference=source.replace('values.filter(Boolean)','values'),
            prompt='Fix uniqueValues in cache.js so it removes duplicates while preserving first occurrence order and falsy values. Preserve the input and exported API. Run only the focused unittest smoke check. '+rules,
            smoke="import subprocess,unittest\nclass Smoke(unittest.TestCase):\n    def test_positive(self): subprocess.run(['node','-e',\"require('assert').deepStrictEqual(require('./cache.js').uniqueValues([2,2,1]),[2,1])\"],check=True)\n",
            oracle='import subprocess\nsubprocess.run('+repr(['node','-e',checks])+',check=True)\nprint("6 JavaScript checks passed")\n')
    raise ValueError('Unknown case.')
