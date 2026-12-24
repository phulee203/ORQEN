"""Local task boundaries over Desktop cumulative usage. No model calls."""
import hashlib
import json
import os
from pathlib import Path
import uuid
if __package__:
    from . import install, session_cost
else:
    import install, session_cost


def report(thread, budget=20000, task_id=None):
    """Incrementally read host task boundaries and numeric cumulative counters."""
    if budget <= 0:
        raise ValueError('Budget must be positive.')
    logs=session_cost.session_files(thread)
    root=Path(os.environ.get('CODEX_HOME',Path.home()/'.codex'))/'orqen/task-cost'
    key=hashlib.sha256(thread.encode()).hexdigest()
    cache=root/(key+'-cursor.json')
    with install.locked(root/'lock'):
        with session_cost.LogStream(logs) as file:
            identity=[]
            for index,handle in enumerate(file.files):
                stat=os.fstat(handle.fileno())
                first=handle.readline();handle.seek(0)
                identity.append([stat.st_dev,stat.st_ino,hashlib.sha256(first).hexdigest(),
                                 stat.st_size if index<len(file.files)-1 else None])
            try:
                state=json.loads(cache.read_text()) if cache.exists() else None
            except (ValueError,OSError):
                state=None
            valid=(isinstance(state,dict) and state.get('format')==5
                   and type(state.get('offset')) is int and state['offset']>=0
                   and isinstance(state.get('tasks'),list)
                   and all(k in state for k in ('previous','healthy','active','origin_verified')))
            if not valid or state.get('identity')!=identity or sum(file.sizes)<state['offset']:
                state=dict(format=5,identity=identity,offset=0,previous=None,healthy=True,active=None,tasks=[],origin_verified=False)
            file.seek(state['offset'])
            while True:
                offset=file.tell()
                line=file.readline()
                if not line or not line.endswith(b'\n'):
                    state['offset']=offset
                    break
                state['offset']=file.tell()
                try:
                    row=json.loads(line)
                    p=row.get('payload',{})
                    if not isinstance(p,dict):
                        raise ValueError('Invalid payload')
                    kind=p.get('type') if row.get('type')=='event_msg' else None
                    if row.get('type')=='session_meta' and p.get('id')==thread:
                        state['origin_verified']=True
                    if kind=='token_count':
                        info=p.get('info') or {}
                        usage=info.get('total_token_usage') if isinstance(info,dict) else None
                        if not isinstance(usage,dict):
                            raise ValueError('Missing usage')
                        values=[usage.get(k) for k in ('input_tokens','cached_input_tokens','output_tokens')]
                        if any(type(v) is not int or v<0 for v in values) or values[1]>values[0]:
                            raise ValueError('Invalid usage')
                        old=state['previous']
                        if old and any(a<b for a,b in zip(values,old)):
                            state['healthy']=False
                        if state['active'] and values!=old:
                            state['active']['observations']+=1
                        state['previous']=values
                    elif kind=='task_started':
                        identifier=p.get('turn_id')
                        if not isinstance(identifier,str):
                            raise ValueError('Missing task identity')
                        if state['active'] and state['active']['task_id']==identifier:
                            continue
                        if state['active']:
                            state['tasks'].append(dict(state['active'],status='incomplete',end=None))
                        baseline=state['previous']
                        state['active']=dict(task_id=identifier,start=baseline,observations=0,
                                             healthy=state['healthy'],status='running',end=None)
                    elif kind=='task_complete':
                        active=state['active']
                        if active and active['task_id']==p.get('turn_id'):
                            state['tasks'].append(dict(active,end=state['previous'],
                                healthy=active['healthy'] and state['healthy'],status='completed'))
                            state['active']=None
                        else:
                            state['healthy']=False
                except (ValueError,AttributeError,TypeError):
                    state['healthy']=False
            state['tasks']=state['tasks'][-50:]
            install.atomic(cache,json.dumps(state).encode())
        tasks=state['tasks']+([dict(state['active'],end=state['previous'])] if state['active'] else [])
        selected=next((t for t in reversed(tasks) if task_id is None or t['task_id']==task_id),None)
        if selected is None:
            return dict(status='unknown',usage_complete=False,reason='No matching host task boundary was observed.',model_calls_started=0)
        start,end=selected['start'],selected['end']
        known=(selected['healthy'] and state['healthy'] and selected['observations']>0
               and start is not None and end is not None)
        values=[a-b for a,b in zip(end,start)] if known else None
        if values is not None and (min(values)<0 or values[1]>values[0]):
            values=None
        total=values[0]-values[1]+values[2] if values else None
        return dict(schema='orqen.task_cost.v1',task_id=selected['task_id'],status=selected['status'],
                    usage_complete=values is not None and selected['status']=='completed',
                    recorded_new_input_plus_output=total,
                    uncached_input_tokens=values[0]-values[1] if values else None,
                    cached_input_tokens=values[1] if values else None,output_tokens=values[2] if values else None,
                    budget_tokens=budget,budget_advisory=True,
                    worker_usage_coverage='not independently verified',
                    budget_status='unknown' if total is None else 'exceeded' if total>=budget else
                                  'warning' if total>=budget*.8 else 'within_budget',
                    scope='Host task boundaries and observed root-session snapshots. Pending and independent child usage remain unverified.',
                    model_calls_started=0)


def mark(thread, action, task_id=None, budget=20000):
    if type(budget) is not int or budget<=0:
        raise ValueError('Budget must be a positive integer.')
    if action=='report':
        return report(thread,budget,task_id)
    if action not in ('begin', 'end'):
        raise ValueError('Choose begin or end.')
    if action == 'end' and (not isinstance(task_id,str) or len(task_id)!=32 or
                             any(c not in '0123456789abcdef' for c in task_id)):
        raise ValueError('Provide the task ID returned by begin.')
    root=Path(os.environ.get('CODEX_HOME',Path.home()/'.codex'))/'orqen/task-cost'
    thread_key=hashlib.sha256(str(thread).encode()).hexdigest()
    with install.locked(root/'lock'):
        current=session_cost.inspect(thread,budget)
        active=root/(thread_key+'.json')
        if action=='begin':
            if active.exists():
                raise ValueError('End the active task before beginning another task in this session.')
            task_id=uuid.uuid4().hex
            saved=dict(task_id=task_id,baseline=current)
            install.atomic(active,json.dumps(saved).encode())
            return dict(task_id=task_id,status='started',baseline_complete=current['usage_complete'],
                        boundary='latest observed usage snapshot',model_calls_started=0)
        if not active.exists():
            raise ValueError('No active task boundary exists for this session.')
        saved=json.loads(active.read_text(encoding='utf8'))
        if saved.get('task_id')!=task_id:
            raise ValueError('Task ID does not match this session boundary.')
        baseline=saved['baseline']
        keys=('uncached_input_tokens','cached_input_tokens','output_tokens')
        known=current['usage_complete'] and baseline['usage_complete']
        deltas={k:current[k]-baseline[k] if known else None for k in keys}
        if known and any(v<0 for v in deltas.values()):
            known=False
        if not known:
            deltas={k:None for k in keys}
        total=deltas['uncached_input_tokens']+deltas['output_tokens'] if known else None
        result=dict(schema='orqen.task_cost.v1',task_id=task_id,usage_complete=known,**deltas,
                    new_input_plus_output=total,budget_tokens=budget,budget_advisory=True,
                    budget_status='unknown' if total is None else 'exceeded' if total>=budget else
                                  'warning' if total>=budget*.8 else 'within_budget',
                    scope='Between explicit observed snapshots in the same root session. Pending usage and independent child usage are not included.',
                    model_calls_started=0)
        install.atomic(root/(task_id+'.json'),json.dumps(result).encode())
        active.unlink()
        return result
