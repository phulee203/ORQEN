"""One-command paired probe. Default is entirely offline."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

if not __package__:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import paired_fixture as case, paired_backend as backend
from scripts import benchmark_profiles, codex_client, runtime_probe, install

REPO=Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def protected_files(work):
    return {p.relative_to(work).as_posix():digest(p) for p in work.rglob('*')
            if p.is_file() and p.relative_to(work).as_posix()!='cache.py'
            and '__pycache__' not in p.relative_to(work).parts}


def git(repo,*args):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    return subprocess.check_output(['git',*args],cwd=repo,env=env)


def oracle(work, oracle_file):
    # Copy only the submitted implementation. Never trust model-written tests.
    with tempfile.TemporaryDirectory(prefix='orqen-oracle-') as folder:
        root=Path(folder)
        shutil.copy2(work/'cache.py',root/'cache.py')
        shutil.copy2(oracle_file,root/'oracle.py')
        result=subprocess.run([sys.executable,'-I','-B','-c',
            "import runpy,sys;sys.path.insert(0,'.');runpy.run_path('oracle.py',run_name='__main__')"],
            cwd=root,capture_output=True,timeout=20)
        return dict(exit_code=result.returncode,passed=result.returncode==0,
                    output=(result.stdout+result.stderr).decode('utf8',errors='replace')[-2000:])


def prepare(out,old='7d475c0',new='68f0a09',repo=REPO,token_target=10000):
    if type(token_target) is not int or token_target<=0:
        raise ValueError('Advisory token target must be positive.')
    out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=False)
    (out/'oracle.py').write_text(case.ORACLE,encoding='utf8')
    (out/'prompt.txt').write_text(case.PROMPT.replace('10000',str(token_target)),encoding='utf8')
    variants=[]
    for label,revision in (('old',old),('new',new)):
        commit=git(repo,'rev-parse','--verify','--end-of-options',revision+'^{commit}').decode().strip()
        work=out/label/'work';work.mkdir(parents=True)
        target=work/'.agents/skills/orqen';target.mkdir(parents=True)
        archive=git(repo,'archive','--format=zip',commit)
        with zipfile.ZipFile(io.BytesIO(archive)) as source:
            for item in source.infolist():
                name=Path(item.filename)
                if name.parts[0] not in install.PAYLOAD:
                    continue
                destination=(target/name).resolve()
                if not destination.is_relative_to(target.resolve()) or (item.external_attr>>16)&0o170000==0o120000:
                    raise ValueError('Unsafe snapshot entry.')
                if not item.is_dir():
                    destination.parent.mkdir(parents=True,exist_ok=True)
                    destination.write_bytes(source.read(item))
        for name,text in (('cache.py',case.SOURCE),('test_smoke.py',case.SMOKE)):
            (work/name).write_text(text,encoding='utf8')
        (work/'AGENTS.md').write_text('Use the local orqen skill. No subagents.\n',encoding='utf8')
        baseline=oracle(work,out/'oracle.py')
        if baseline['passed']:
            raise ValueError('Oracle must reject the buggy fixture.')
        # Prove that the evaluator accepts the known reference fix locally.
        original=(work/'cache.py').read_bytes()
        (work/'cache.py').write_text(case.SOURCE.replace(
            'return self._items.get(key, default)',
            'if key not in self._items:\n            return default\n        self._items.move_to_end(key)\n        return self._items[key]'),encoding='utf8')
        reference=oracle(work,out/'oracle.py')
        (work/'cache.py').write_bytes(original)
        if not reference['passed']:
            raise ValueError('Reference fix must pass the oracle.')
        variants.append(dict(variant=label,commit=commit,source_sha256=digest(work/'cache.py'),
                             smoke_sha256=digest(work/'test_smoke.py'),
                             protected_files=protected_files(work),
                             skill_sha256=benchmark_profiles.tree_digest(target)))
    manifest=dict(schema='orqen.paired.v1',model='gpt-6.1-sol',effort='low',order=['new','old'],
                  variants=variants,prompt_sha256=digest(out/'prompt.txt'),oracle_sha256=digest(out/'oracle.py'),
                  live_runs=0,subagents=False,retry=0,max_turns=2,advisory_threshold=token_target)
    manifest['runner_hashes']={name:digest(Path(__file__).with_name(name))
        for name in ('paired_benchmark.py','paired_backend.py','paired_fixture.py')}
    (out/'frozen-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    return manifest


def grade(out):
    out=Path(out).resolve()
    manifest=json.loads((out/'frozen-manifest.json').read_text())
    if manifest.get('schema')!='orqen.paired.v1':
        raise ValueError('Unsupported manifest. Historical experiments are left unchanged.')
    if digest(out/'oracle.py')!=manifest['oracle_sha256']:
        raise ValueError('Frozen oracle changed.')
    rows=[]
    for frozen in manifest['variants']:
        label=frozen['variant'];work=out/label/'work'
        check=oracle(work,out/'oracle.py')
        file=out/label/'result.json'
        result=json.loads(file.read_text()) if file.exists() else {}
        usage=result.get('usage')
        observed=(isinstance(usage,dict) and all(type(usage.get(k)) is int and usage[k]>=0
                  for k in ('inputTokens','cachedInputTokens','outputTokens'))
                  and usage['cachedInputTokens']<=usage['inputTokens'])
        complete=observed and result.get('status') in ('completed','failed','interrupted')
        tokens=usage['inputTokens']-usage['cachedInputTokens']+usage['outputTokens'] if observed else None
        unchanged=(protected_files(work)==frozen['protected_files'] and digest(work/'test_smoke.py')==frozen['smoke_sha256'] and
                   benchmark_profiles.tree_digest(work/'.agents/skills/orqen')==frozen['skill_sha256'])
        valid=(check['passed'] and unchanged and result.get('status')=='completed' and
               not any(result.get(k) for k in ('failure','timeout','reroute','host_retry_announced')))
        rows.append(dict(variant=label,check_passed=check['passed'],accepted=valid,
                         frozen_inputs_unchanged=unchanged,usage_complete=complete,
                         fresh_plus_output=tokens,cached_input=usage['cachedInputTokens'] if observed else None,
                         elapsed_seconds=result.get('elapsed_seconds')))
    summary=dict(schema='orqen.paired_report.v1',results=rows,
                 orchestration_tokens=None,scope='One synthetic case; orchestration usage is separate and unverified.')
    summary['recorded_pair_total']=(sum(r['fresh_plus_output'] for r in rows)
        if all(r['fresh_plus_output'] is not None for r in rows) else None)
    old,new=rows
    summary['saving_percent']=(round((1-new['fresh_plus_output']/old['fresh_plus_output'])*100,2)
        if all(r['accepted'] and r['usage_complete'] for r in rows) and old['fresh_plus_output']>0 else None)
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    (out/'REPORT.md').write_text('# Paired LRU probe\n\n'+
        '| Variant | Accepted | Fresh + output | Cached | Seconds |\n|---|---|---|---|---|\n'+
        '\n'.join('| '+ ' | '.join(str(r[k]) for k in ('variant','accepted','fresh_plus_output','cached_input','elapsed_seconds'))+' |' for r in rows)+
        '\n\nSavings on this case: '+str(summary['saving_percent'])+'%. Orchestration usage is unknown. One pair cannot establish general savings.\n',encoding='utf8')
    return summary


def live(out,manifest,approved_sessions,token_target):
    if approved_sessions!=2 or token_target is None or token_target<=0:
        raise ValueError('Live mode requires an explicitly approved two-session budget and advisory token target.')
    out=Path(out).resolve()
    if (out/'live-started.json').exists():
        raise ValueError('This experiment has already started. No implicit retry.')
    backend.ROOT=out
    backend.PROMPT=(out/'prompt.txt').read_text(encoding='utf8')
    home=Path(os.environ.get('CODEX_HOME',Path.home()/'.codex'))
    disabled=[dict(path=str(p.resolve()),enabled=False) for base in (Path.home()/'.agents/skills',home/'skills')
              if base.exists() for p in base.glob('*/SKILL.md')]
    settings=dict(model=manifest['model'],model_reasoning_effort=manifest['effort'],
                  approval_policy='never',sandbox_mode='workspace-write',default_permissions=':workspace',
                  web_search='disabled')
    settings.update({'features.multi_agent':False,'features.multi_agent_v2':False,'features.apps':False,
                     'features.plugins':False,'features.browser_use':False,'skills.config':disabled,
                     'sandbox_workspace_write.network_access':False})
    # Read configuration only to disable registered MCP servers, never copy credentials.
    try:
        import tomllib
    except ImportError:
        raise ValueError('Live profile auditing requires Python 3.11+. Offline mode supports Python 3.9+.')
    cfg=tomllib.loads((home/'config.toml').read_text(encoding='utf8')) if (home/'config.toml').exists() else {}
    for name in cfg.get('mcp_servers',{}):settings['mcp_servers.'+json.dumps(name)+'.enabled']=False
    for label in manifest['order']:
        work=out/label/'work'
        probe=runtime_probe.sandbox(workspace=work)
        if probe.get('workspace_write_verified') is not True:
            raise ValueError('Workspace sandbox preflight failed; no model request started.')
        audit=subprocess.run([codex_client.executable(),'debug','prompt-input',*backend.flags(settings),backend.PROMPT],
                             cwd=work,capture_output=True,encoding='utf8',timeout=30)
        if audit.returncode:raise ValueError('Prompt audit failed.')
        catalog=benchmark_profiles.catalog_paths(json.loads(audit.stdout))
        if benchmark_profiles.normalized(str(work/'.agents/skills/orqen/SKILL.md')) not in catalog or any(
            benchmark_profiles.normalized(x['path']) in catalog for x in disabled):
            raise ValueError('Skill isolation audit failed.')
    manifest['settings']=settings
    manifest['advisory_threshold']=token_target
    with (out/'live-started.json').open('x',encoding='utf8') as file:
        json.dump(dict(approved_sessions=2,advisory_token_target=token_target),file)
    for label in manifest['order']:
        backend.run_one(label,manifest)
    return grade(out)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--old',default='7d475c0');parser.add_argument('--new',default='68f0a09')
    parser.add_argument('--grade',action='store_true')
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--approved-sessions',type=int);parser.add_argument('--token-target',type=int)
    args=parser.parse_args(argv)
    try:
        if args.grade and args.live:raise ValueError('Choose grade or live.')
        if args.live and (args.approved_sessions!=2 or not args.token_target or args.token_target<=0):
            raise ValueError('Live execution requires a separately approved budget.')
        if args.grade:result=grade(args.out)
        else:
            manifest=prepare(args.out,args.old,args.new,token_target=args.token_target or 10000)
            result=live(args.out,manifest,args.approved_sessions,args.token_target) if args.live else dict(
                offline='passed',model_calls_started=0,variants=[v['commit'][:8] for v in manifest['variants']],
                oracle='bug rejected; reference fix accepted',report=str(args.out/'frozen-manifest.json'))
        print(json.dumps(result,ensure_ascii=True))
        return 0
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        parser.exit(1,str(error)+'\n')

if __name__=='__main__':
    raise SystemExit(main())
