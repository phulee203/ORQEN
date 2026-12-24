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
from scripts import paired_usage, daily_cases, benchmark_budget

REPO=Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def protected_files(work,source_file="cache.py"):
    editable={source_file} if isinstance(source_file,str) else set(source_file)
    return {p.relative_to(work).as_posix():digest(p) for p in work.rglob('*')
            if p.is_file() and p.relative_to(work).as_posix() not in editable
            and '__pycache__' not in p.relative_to(work).parts}


def git(repo,*args):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    return subprocess.check_output(['git',*args],cwd=repo,env=env)


def oracle(work, oracle_file,source_file="cache.py"):
    # Copy only the submitted implementation. Never trust model-written tests.
    with tempfile.TemporaryDirectory(prefix='orqen-oracle-') as folder:
        root=Path(folder)
        files=[source_file] if isinstance(source_file,str) else source_file
        for name in files:
            destination=root/name
            if not destination.resolve().is_relative_to(root.resolve()):raise ValueError('Unsafe oracle path.')
            destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(work/name,destination)
        shutil.copy2(oracle_file,root/'oracle.py')
        result=subprocess.run([sys.executable,'-I','-B','-c',
            "import runpy,sys;sys.path.insert(0,'.');runpy.run_path('oracle.py',run_name='__main__')"],
            cwd=root,capture_output=True,timeout=20)
        return dict(exit_code=result.returncode,passed=result.returncode==0,
                    output=(result.stdout+result.stderr).decode('utf8',errors='replace')[-2000:])


def prepare(out,old='7d475c0',new='68f0a09',repo=REPO,token_target=10000,case_name='lru',case_spec=None):
    if type(token_target) is not int or token_target<=0:
        raise ValueError('Advisory token target must be positive.')
    spec=case_spec if case_spec is not None else daily_cases.get(case_name)
    source_file=spec['source_file']
    editable=spec.get('editable_files',[source_file])
    project_files=[source_file,*spec.get('files',{})]
    for name in [*project_files,*editable,'test_smoke.py']:
        path=Path(name)
        if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0].startswith('.') or name=='AGENTS.md':
            raise ValueError('Unsafe case file path.')
    if not set(editable).issubset(project_files):raise ValueError('Editable files must belong to the frozen project.')
    if not set(spec.get('references',{})).issubset(editable):raise ValueError('Reference fixes must stay within editable files.')
    if source_file=='test_smoke.py' or 'test_smoke.py' in spec.get('files',{}):raise ValueError('The frozen smoke check is reserved.')
    if case_name=='javascript' and not shutil.which('node'):raise ValueError('Node is required.')
    out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=False)
    paired_usage.snapshot(out,'preparation-start')
    (out/'oracle.py').write_text(spec['oracle'],encoding='utf8')
    (out/'prompt.txt').write_text(spec['prompt'].replace('10000',str(token_target)),encoding='utf8')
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
        for name,text in ((source_file,spec['source']),('test_smoke.py',spec['smoke']),*spec.get('files',{}).items()):
            (work/name).parent.mkdir(parents=True,exist_ok=True)
            (work/name).write_bytes(text.encode('utf8'))
        (work/'AGENTS.md').write_text('Work only in this project. No subagents.\n' if spec.get('auto_activation') else 'Use the local orqen skill. No subagents.\n',encoding='utf8')
        baseline=oracle(work,out/'oracle.py',project_files)
        if baseline['passed']:
            raise ValueError('Oracle must reject the buggy fixture.')
        # Prove that the evaluator accepts the known reference fix locally.
        originals={name:(work/name).read_bytes() for name in editable}
        for name,text in {source_file:spec['reference'],**spec.get('references',{})}.items():
            (work/name).write_bytes(text.encode('utf8'))
        reference=oracle(work,out/'oracle.py',project_files)
        for name,data in originals.items():(work/name).write_bytes(data)
        if not reference['passed']:
            raise ValueError('Reference fix must pass the oracle.')
        variants.append(dict(variant=label,commit=commit,source_sha256=digest(work/source_file),
                             editable_sha256={name:digest(work/name) for name in editable},
                             smoke_sha256=digest(work/'test_smoke.py'),
                             protected_files=protected_files(work,editable),
                             skill_sha256=benchmark_profiles.tree_digest(target)))
    manifest=dict(case=case_name,auto_activation=bool(spec.get('auto_activation')),source_file=source_file,editable_files=editable,project_files=project_files,schema='orqen.paired.v1',model='gpt-6.1-sol',effort='low',order=spec.get('order',['old','new'] if case_name in ('readme','write-tests') else ['new','old']),
                  variants=variants,prompt_sha256=digest(out/'prompt.txt'),oracle_sha256=digest(out/'oracle.py'),
                  live_runs=0,subagents=False,retry=0,max_turns=2,advisory_threshold=token_target)
    manifest['runner_hashes']=current_runner_hashes()
    (out/'frozen-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    paired_usage.snapshot(out,'preparation-end')
    return manifest


def grade(out):
    out=Path(out).resolve()
    manifest=json.loads((out/'frozen-manifest.json').read_text())
    if manifest.get('schema')!='orqen.paired.v1':
        raise ValueError('Unsupported manifest. Historical experiments are left unchanged.')
    if digest(out/'oracle.py')!=manifest['oracle_sha256']:
        raise ValueError('Frozen oracle changed.')
    source_file=manifest.get('source_file','cache.py')
    rows=[]
    for frozen in manifest['variants']:
        label=frozen['variant'];work=out/label/'work'
        try:check=oracle(work,out/'oracle.py',manifest.get('project_files',source_file))
        except (OSError,subprocess.SubprocessError):check=dict(passed=False,exit_code=None)
        file=out/label/'result.json'
        try:result=json.loads(file.read_text()) if file.exists() else {}
        except (OSError,ValueError):result={}
        if not isinstance(result,dict):result={}
        usage=result.get('usage')
        observed=(isinstance(usage,dict) and all(type(usage.get(k)) is int and usage[k]>=0
                  for k in ('inputTokens','cachedInputTokens','outputTokens'))
                  and usage['cachedInputTokens']<=usage['inputTokens'])
        complete=observed and result.get('status') in ('completed','failed','interrupted')
        tokens=usage['inputTokens']-usage['cachedInputTokens']+usage['outputTokens'] if observed else None
        unchanged=(protected_files(work,manifest.get('editable_files',source_file))==frozen['protected_files'] and digest(work/'test_smoke.py')==frozen['smoke_sha256'] and
                   benchmark_profiles.tree_digest(work/'.agents/skills/orqen')==frozen['skill_sha256'])
        valid=(check['passed'] and unchanged and result.get('status')=='completed' and
               not any(result.get(k) for k in ('failure','timeout','reroute','host_retry_announced')))
        rows.append(dict(variant=label,check_passed=check['passed'],accepted=valid,
                         frozen_inputs_unchanged=unchanged,usage_complete=complete,
                         fresh_plus_output=tokens,cached_input=usage['cachedInputTokens'] if observed else None,
                         elapsed_seconds=result.get('elapsed_seconds')))
    summary=dict(case=manifest.get('case','lru'),order=manifest['order'],schema='orqen.paired_report.v1',results=rows,
                 orchestration_tokens=None,scope='One synthetic case; orchestration usage is separate and unverified.')
    summary['recorded_pair_total']=(sum(r['fresh_plus_output'] for r in rows)
        if all(r['fresh_plus_output'] is not None for r in rows) else None)
    summary['orchestration']=paired_usage.summary(out)
    summary['orchestration_tokens']=summary['orchestration']['observed_tokens']
    summary['combined_observed_tokens']=(summary['recorded_pair_total']+summary['orchestration_tokens']
        if summary['recorded_pair_total'] is not None and summary['orchestration_tokens'] is not None else None)
    old,new=rows
    summary['saving_percent']=(round((1-new['fresh_plus_output']/old['fresh_plus_output'])*100,2)
        if all(r['accepted'] and r['usage_complete'] for r in rows) and old['fresh_plus_output']>0 else None)
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    (out/'REPORT.md').write_text('# Paired '+manifest.get('case','lru')+' probe\n\n'+
        '| Variant | Accepted | Fresh + output | Cached | Seconds |\n|---|---|---|---|---|\n'+
        '\n'.join('| '+ ' | '.join(str(r[k]) for k in ('variant','accepted','fresh_plus_output','cached_input','elapsed_seconds'))+' |' for r in rows)+
        '\n\nSavings on this case: '+str(summary['saving_percent'])+'%. One pair cannot establish general savings.\n\n'+
        'Controller observed tokens: '+str(summary['orchestration_tokens'])+'; complete: '+str(summary['orchestration']['usage_complete'])+
        '. Combined observed subtotal: '+str(summary['combined_observed_tokens'])+'.\n',encoding='utf8')
    return summary


def preflight(out,manifest,host_full_access=False):
    try:
        return _preflight(out,manifest,host_full_access)
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        from scripts.context import redact
        (Path(out)/'readiness.json').write_text(json.dumps(dict(status='failed',error=redact(str(error)),model_calls_started=0)),encoding='utf8')
        raise


def _preflight(out, manifest, host_full_access=False):
    out=Path(out).resolve()
    paired_usage.snapshot(out,'preflight-start')
    (out/'readiness.json').write_text(json.dumps(dict(status='checking',model_calls_started=0)))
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
    if host_full_access:
        # Inherit only an already-authorized parent policy, never expand it.
        from scripts.session_cost import session_files
        thread=os.environ.get('CODEX_THREAD_ID')
        context=None
        for path in session_files(thread):
            with path.open(encoding='utf8') as file:
                for line in file:
                    row=json.loads(line)
                    if row.get('type')=='turn_context':context=row.get('payload',{})
        if not context or context.get('sandbox_policy',{}).get('type')!='danger-full-access':
            raise ValueError('Parent full-access policy was not verified.')
        settings.update(sandbox_mode='danger-full-access',default_permissions=':full-access')
        settings.pop('default_permissions')  # Legacy CLI has no :full-access built-in profile.
        manifest['permission_mode']='host-full-access'
    # Read configuration only to disable registered MCP servers, never copy credentials.
    try:
        import tomllib
    except ImportError:
        raise ValueError('Live profile auditing requires Python 3.11+. Offline mode supports Python 3.9+.')
    cfg=tomllib.loads((home/'config.toml').read_text(encoding='utf8')) if (home/'config.toml').exists() else {}
    for name in cfg.get('mcp_servers',{}):
        if not name.replace('_','').replace('-','').isalnum():
            raise ValueError('Unsupported MCP override name; no model request started.')
        settings['mcp_servers.'+name+'.enabled']=False
    for label in manifest['order']:
        work=out/label/'work'
        if not host_full_access:
            probe=runtime_probe.sandbox(workspace=work)
            if probe.get('workspace_write_verified') is not True:
                raise ValueError('Workspace sandbox preflight failed; no model request started.')
        audit=subprocess.run([codex_client.executable(),'debug','prompt-input',*backend.flags(settings),backend.PROMPT],
                             cwd=work,capture_output=True,encoding='utf8',timeout=30)
        if audit.returncode:
            from scripts.context import redact
            raise ValueError('Prompt audit failed: '+redact(audit.stderr[-500:]))
        catalog=benchmark_profiles.catalog_paths(json.loads(audit.stdout))
        if benchmark_profiles.normalized(str(work/'.agents/skills/orqen/SKILL.md')) not in catalog or any(
            benchmark_profiles.normalized(x['path']) in catalog for x in disabled):
            raise ValueError('Skill isolation audit failed.')
    receipt=dict(schema='orqen.ready.v1',status='ready',manifest_sha256=digest(out/'frozen-manifest.json'),
                 settings=settings,permission_mode=manifest.get('permission_mode','workspace'),
                 cli=codex_client.executable(),cli_version=subprocess.check_output(
                     [codex_client.executable(),'--version'],encoding='utf8',timeout=15).strip(),
                 runner_hashes=current_runner_hashes())
    receipt['environment_fingerprint']=environment_fingerprint()
    (out/'readiness.json').write_text(json.dumps(receipt,indent=2),encoding='utf8')
    paired_usage.snapshot(out,'preflight-ready')
    return dict(status='ready',model_calls_started=0,permission_mode=receipt['permission_mode'])


def current_runner_hashes():
    return {name:digest(Path(__file__).with_name(name)) for name in
            ('paired_benchmark.py','paired_backend.py','paired_fixture.py','paired_usage.py','daily_cases.py','project_cases.py')}


def environment_fingerprint():
    home=Path(os.environ.get('CODEX_HOME',Path.home()/'.codex'))
    config=home/'config.toml'
    registrations=sorted(str(p.resolve()) for base in (Path.home()/'.agents/skills',home/'skills')
                         if base.exists() for p in base.glob('*/SKILL.md'))
    instructions={name:digest(home/name) if (home/name).exists() else None
                  for name in ('AGENTS.md','AGENTS.override.md')}
    return hashlib.sha256(json.dumps([str(home.resolve()),digest(config) if config.exists() else None,
                                    registrations,instructions],sort_keys=True).encode()).hexdigest()


def live(out,manifest,approved_sessions,token_target,host_full_access=False,budget_ledger=None):
    if approved_sessions!=2 or token_target is None or token_target<=0:
        raise ValueError('Live mode requires an explicitly approved two-session budget and advisory token target.')
    out=Path(out).resolve()
    if (out/'live-started.json').exists():
        raise ValueError('This experiment has already started. No implicit retry.')
    receipt=json.loads((out/'readiness.json').read_text(encoding='utf8'))
    if receipt.get('status')!='ready' or receipt.get('manifest_sha256')!=digest(out/'frozen-manifest.json'):
        raise ValueError('A matching successful offline preflight is required.')
    if receipt['runner_hashes']!=current_runner_hashes() or receipt['cli']!=codex_client.executable():
        raise ValueError('Runner or CLI changed; repeat offline preflight.')
    version=subprocess.check_output([codex_client.executable(),'--version'],encoding='utf8',timeout=15).strip()
    if version!=receipt['cli_version'] or environment_fingerprint()!=receipt['environment_fingerprint']:
        raise ValueError('Host configuration changed; repeat offline preflight.')
    if receipt['permission_mode']!=('host-full-access' if host_full_access else 'workspace'):
        raise ValueError('Permission choice differs from preflight.')
    if host_full_access:
        from scripts.session_cost import session_files
        context=None
        for path in session_files(os.environ.get('CODEX_THREAD_ID')):
            with path.open(encoding='utf8') as file:
                for line in file:
                    row=json.loads(line)
                    if row.get('type')=='turn_context':context=row.get('payload',{})
        if not context or context.get('sandbox_policy',{}).get('type')!='danger-full-access':
            raise ValueError('Parent permission policy changed since preflight.')
    if token_target!=manifest['advisory_threshold']:
        raise ValueError('Token target differs from the frozen plan.')
    source_file=manifest.get('source_file','cache.py')
    for row in manifest['variants']:
        work=out/row['variant']/'work'
        hashes=row.get('editable_sha256',{source_file:row['source_sha256']})
        if any(digest(work/name)!=value for name,value in hashes.items()) or protected_files(work,manifest.get('editable_files',source_file))!=row['protected_files']:
            raise ValueError('Frozen workspace changed; no model started.')
    if digest(out/'prompt.txt')!=manifest['prompt_sha256'] or digest(out/'oracle.py')!=manifest['oracle_sha256']:
        raise ValueError('Frozen prompt or oracle changed.')
    backend.ROOT=out
    backend.PROMPT=(out/'prompt.txt').read_text(encoding='utf8')
    manifest['permission_mode']=receipt['permission_mode']
    settings=receipt['settings']
    if budget_ledger is not None and benchmark_budget.remaining(budget_ledger)<2:raise ValueError('Shared budget cannot fund the pair.')
    manifest['settings']=settings
    manifest['advisory_threshold']=token_target
    (out/'execution-config.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
    with (out/'live-started.json').open('x',encoding='utf8') as file:
        json.dump(dict(approved_sessions=2,advisory_token_target=token_target),file)
    paired_usage.snapshot(out,'execution-start')
    try:
        for label in manifest['order']:
            if budget_ledger is not None:benchmark_budget.reserve(budget_ledger,manifest.get('case','lru'),label)
            try:result=backend.run_one(label,manifest)
            except Exception as error:
                from scripts.context import redact
                result=dict(failure=redact(str(error)),usage=None,status='not_completed')
                (out/label/'result.json').write_text(json.dumps(result),encoding='utf8')
            if any(result.get(key) for key in ('failure','timeout','host_retry_announced')):
                break
            usage=result.get('usage')
            if (result.get('status')!='completed' or result.get('reroute') or not isinstance(usage,dict)
                or any(type(usage.get(k)) is not int or usage[k]<0 for k in ('inputTokens','cachedInputTokens','outputTokens'))
                or usage['cachedInputTokens']>usage['inputTokens']):
                break
    finally:
        paired_usage.snapshot(out,'execution-end')
    return grade(out)


def compact_summary(result,out):
    if 'results' not in result:return result
    keys=('case','results','recorded_pair_total','orchestration_tokens','combined_observed_tokens','saving_percent')
    compact={key:result.get(key) for key in keys}
    compact['orchestration_complete']=result.get('orchestration',{}).get('usage_complete',False)
    compact['report']=str(Path(out)/'REPORT.md')
    return compact


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--old',default='7d475c0');parser.add_argument('--new',default='68f0a09')
    parser.add_argument('--case',choices=('lru','readme','javascript','invoice','write-tests','auto'),default='lru')
    parser.add_argument('--budget-ledger',type=Path)
    parser.add_argument('--grade',action='store_true')
    parser.add_argument('--live',action='store_true')
    parser.add_argument('--preflight',action='store_true',help='Audit configuration offline and persist readiness.')
    parser.add_argument('--host-full-access',action='store_true',help='Inherit verified full-access parent permissions for both variants.')
    parser.add_argument('--approved-sessions',type=int);parser.add_argument('--token-target',type=int)
    args=parser.parse_args(argv)
    try:
        if sum((args.grade,args.live,args.preflight))>1:raise ValueError('Choose one stage.')
        if args.live and (args.approved_sessions!=2 or not args.token_target or args.token_target<=0):
            raise ValueError('Live execution requires a separately approved budget.')
        if args.grade:result=grade(args.out)
        else:
            manifest=json.loads((args.out/'frozen-manifest.json').read_text()) if args.out.exists() else prepare(args.out,args.old,args.new,token_target=args.token_target or 10000,case_name=args.case)
            if args.preflight:
                try:result=preflight(args.out,manifest,args.host_full_access)
                except (ValueError,OSError,subprocess.SubprocessError) as error:
                    (args.out/'readiness.json').write_text(json.dumps(dict(status='failed',error=str(error),model_calls_started=0)),encoding='utf8')
                    raise
                print(json.dumps(result));return 0
            result=live(args.out,manifest,args.approved_sessions,args.token_target,args.host_full_access,args.budget_ledger) if args.live else dict(
                offline='passed',model_calls_started=0,variants=[v['commit'][:8] for v in manifest['variants']],
                oracle='bug rejected; reference fix accepted',report=str(args.out/'frozen-manifest.json'))
        print(json.dumps(compact_summary(result,args.out),ensure_ascii=True))
        return 0
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        parser.exit(1,str(error)+'\n')

if __name__=='__main__':
    raise SystemExit(main())
