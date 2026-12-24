import hashlib,json,os,queue,subprocess,sys,threading,time
from pathlib import Path
from . import codex_client
from .paired_fixture import PROMPT
ROOT=None
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def save(name, value): (ROOT/name).write_text(json.dumps(value,indent=2),encoding='utf-8')

def env():
    return os.environ.copy()


def flags(settings):
    def toml(v):
        if isinstance(v,list): return '['+','.join('{path='+json.dumps(x['path'])+',enabled=false}' for x in v)+']'
        return json.dumps(v)
    return [part for k,v in settings.items() for part in ('-c', k+'='+toml(v))]

def run_one(label, manifest):
    work=ROOT/label/'work'; result={'variant':label,'usage':None,'retry':0,'turn_starts':0}; start=time.monotonic()
    source_file=manifest.get('source_file','cache.py')
    frozen=next(x for x in manifest['variants'] if x['variant']==label)
    if any(digest(work/name)!=value for name,value in frozen.get('editable_sha256',{source_file:frozen['source_sha256']}).items()): raise ValueError('Source changed before run')
    if digest(work/'test_smoke.py')!=frozen['smoke_sha256']: raise ValueError('Smoke check changed before run')
    if digest(ROOT/'prompt.txt')!=manifest['prompt_sha256']: raise ValueError('Prompt changed before run')
    if digest(ROOT/'oracle.py')!=manifest['oracle_sha256']: raise ValueError('Oracle changed before run')
    from . import benchmark_profiles
    if benchmark_profiles.tree_digest(work/'.agents/skills/orqen')!=frozen['skill_sha256']: raise ValueError('Skill changed before run')
    command=[codex_client.executable(),'app-server',*flags(manifest['settings'])]
    stderr_file=(ROOT/label/'server.stderr').open('wb')
    inbox=queue.Queue()
    try:
        proc=subprocess.Popen(command,cwd=work,env=env(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=stderr_file,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),start_new_session=os.name!='nt')
    except BaseException:
        stderr_file.close()
        raise
    def reader():
        for line in proc.stdout: inbox.put(line)
        inbox.put(None)
    threading.Thread(target=reader,daemon=True).start()
    def send(i,method,params):
        msg={'method':method,'params':params}
        if i is not None: msg['id']=i
        proc.stdin.write((json.dumps(msg)+'\n').encode()); proc.stdin.flush()
    tid=turnid=None; interrupted=False; interrupt_time=None
    try:
        send(1,'initialize',{'clientInfo':{'name':'orqen_paired_probe','version':'1'},'capabilities':{'experimentalApi':True}})
        with (ROOT/label/'events.jsonl').open('w',encoding='utf-8') as log:
            while True:
                if time.monotonic()-start>240 and not interrupted:
                    result['timeout']=True; interrupted=True; interrupt_time=time.monotonic()
                    if tid and turnid: send(9,'turn/interrupt',{'threadId':tid,'turnId':turnid})
                if interrupted and interrupt_time and time.monotonic()-interrupt_time>12: raise RuntimeError('interrupt completion not received')
                try: raw=inbox.get(timeout=.2)
                except queue.Empty: continue
                if raw is None: raise RuntimeError('server exited')
                msg=json.loads(raw); log.write(json.dumps(msg)+'\n'); log.flush()
                key=msg.get('id'); method=msg.get('method'); p=msg.get('params') or {}
                if method and key is not None:
                    send_error={'id':key,'error':{'code':-32601,'message':'No interactive or external tools permitted'}}
                    proc.stdin.write((json.dumps(send_error)+'\n').encode()); proc.stdin.flush(); continue
                if 'error' in msg: raise RuntimeError(str(msg['error'])[:700])
                if key==1:
                    send(None,'initialized',{})
                    send(2,'thread/start',{'cwd':str(work),'runtimeWorkspaceRoots':[str(work)],'approvalPolicy':'never','sandbox':manifest['settings'].get('sandbox_mode','workspace-write'),'ephemeral':True,'model':'gpt-6.1-sol','allowProviderModelFallback':False,'config':manifest['settings'],'developerInstructions':'Run this local single-executor bug-fix experiment. Use only this workspace. Never launch subagents or other model sessions. Do not access parent or sibling files. Do not retry failed model requests.'})
                elif key==2:
                    r=msg['result']; result['effective']={k:r.get(k) for k in ('model','reasoningEffort','approvalPolicy','sandbox')}
                    if r.get('model')!='gpt-6.1-sol' or r.get('reasoningEffort')!='low' or r.get('approvalPolicy')!='never': raise RuntimeError('effective config mismatch')
                    sandbox=r.get('sandbox')
                    sandbox_type=sandbox.get('type') if isinstance(sandbox,dict) else sandbox
                    expected=('dangerFullAccess','danger-full-access') if manifest.get('permission_mode')=='host-full-access' else ('workspaceWrite','workspace-write')
                    if sandbox_type not in expected: raise RuntimeError('effective sandbox mismatch')
                    tid=r['thread']['id']; result['turn_starts']=1
                    send(3,'turn/start',{'threadId':tid,'input':[{'type':'text','text':PROMPT}]})
                elif key==3: turnid=msg['result']['turn']['id']
                if method=='thread/tokenUsage/updated':
                    u=p.get('tokenUsage',{}).get('total',{}); result['usage']=u
                    if all(type(u.get(k)) is int for k in ('inputTokens','cachedInputTokens','outputTokens')):
                        measured=u['inputTokens']-u['cachedInputTokens']+u['outputTokens']; result['uncached_plus_output']=measured
                        if measured>=manifest["advisory_threshold"] and not interrupted:
                            interrupted=True; interrupt_time=time.monotonic(); result['threshold_stop_requested']=True
                            if tid and turnid: send(9,'turn/interrupt',{'threadId':tid,'turnId':turnid})
                if method=='model/rerouted': result['reroute']=p
                if method=='error' and p.get('willRetry'):
                    result['host_retry_announced']=True
                    if not interrupted:
                        interrupted=True; interrupt_time=time.monotonic()
                        if tid and turnid: send(9,'turn/interrupt',{'threadId':tid,'turnId':turnid})
                if method=='item/completed' and p.get('item',{}).get('type')=='agentMessage': result['final']=p['item'].get('text','')
                if method=='turn/completed':
                    result['status']=p['turn'].get('status'); result['turn_error']=p['turn'].get('error'); break
    except Exception as e: result['failure']=str(e)
    finally:
        try: proc.stdin.close(); proc.wait(timeout=3)
        except Exception:
            if os.name=='nt': subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
            else:
                import signal
                os.killpg(proc.pid,signal.SIGKILL)
            proc.wait()
        stderr_file.close()
    result['elapsed_seconds']=round(time.monotonic()-start,3)
    save(label+'/result.json',result)
    return result
