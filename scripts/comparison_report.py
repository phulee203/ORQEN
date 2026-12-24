"""Regrade local pairs and deduplicate controller usage; never starts a model."""
import json
from pathlib import Path
from . import paired_benchmark, task_cost, install


def completed_commands(log):
    with log.open(encoding='utf8') as stream:
        for line in stream:
            event=json.loads(line)
            item=event.get('params',{}).get('item',{})
            if event.get('method')=='item/completed' and item.get('type')=='commandExecution':
                yield item


def build(runs, out):
    cases=[]; identities=set(); seen=set(); tasks={}; snapshots={}; coverage=True
    out=Path(out).resolve()
    for folder in runs:
        folder=Path(folder).resolve()
        if out==folder or folder in out.parents:
            raise ValueError('Keep aggregate reports outside individual experiments.')
        manifest=json.loads((folder/'frozen-manifest.json').read_text())
        identity=(manifest['model'],manifest['effort'],tuple((r['variant'],r['commit']) for r in manifest['variants']))
        identities.add(identity)
        case=manifest.get('case','lru')
        if case in seen:
            raise ValueError('Duplicate case: refuse to count a pair twice.')
        seen.add(case)
        report=paired_benchmark.grade(folder)
        for row in report['results']:
            result_file=folder/row['variant']/'result.json'
            try:raw=json.loads(result_file.read_text()) if result_file.exists() else {}
            except (OSError,ValueError):raw={}
            if not isinstance(raw,dict):raw={}
            usage=raw.get('usage') or {}
            row['output_tokens']=usage.get('outputTokens')
            row['turns_started']=raw.get('turn_starts')
            row['announced_retry']=bool(raw.get('host_retry_announced'))
            row['retry']=raw.get('retry')
            row['failure']=bool(raw.get('failure') or raw.get('timeout') or raw.get('reroute'))
            commands=0;skill_read=False;verified=False;local_test=False
            log=folder/row['variant']/'events.jsonl'
            if log.exists():
                for item in completed_commands(log):
                    commands+=1
                    command=str(item.get('command','')).lower()
                    output=str(item.get('aggregatedOutput',''))
                    success=item.get('exitCode')==0
                    skill_read=skill_read or (success and 'skill.md' in command and 'orqen' in command and '# ORQEN' in output and 'name: orqen' in output)
                    verified=verified or (success and 'orqen' in command and 'verify' in command and 'orqen.result.v1' in output and 'passed' in output)
                    local_test=local_test or (success and 'unittest' in command and 'test_smoke' in command and 'OK' in output and 'Ran ' in output)
                row['command_executions']=commands
            else:
                row['command_executions']=None
            row['observed_skill_read']=skill_read
            row['observed_orqen_verification']=verified
            row['observed_focused_test']=local_test
            row['automatic_use_observed']=(bool(manifest.get('auto_activation')) and skill_read and row['accepted'] and (verified or local_test))
        cases.append({k:report[k] for k in ('case','results','saving_percent','recorded_pair_total')})
        file=folder/'controller-usage.json'
        observed=json.loads(file.read_text()) if file.exists() else []
        coverage=coverage and any(r.get('thread') and r.get('task_id') for r in observed)
        for row in observed:
            key=(row.get('thread'),row.get('task_id'))
            if not all(key):continue
            tasks[key]=row.get('usage',{})
            snapshots.setdefault(key,[]).append(row)
    if len(identities)!=1:
        raise ValueError('Model, effort or revision mismatch across pairs.')
    for key in tasks:
        try:tasks[key]=task_cost.report(key[0],task_id=key[1])
        except (OSError,ValueError):pass
    values=[r.get('recorded_new_input_plus_output') for r in tasks.values()]
    known=bool(values) and all(type(v) is int for v in values)
    intervals=[]
    for key,rows in snapshots.items():
        starts=[r['usage'].get('recorded_new_input_plus_output') for r in rows if r['stage']=='execution-start']
        ends=[r['usage'].get('recorded_new_input_plus_output') for r in rows if r['stage']=='execution-end']
        if starts and ends and all(type(v) is int for v in starts+ends) and max(ends)>=min(starts):
            intervals.append(max(ends)-min(starts))
    trial_values=[r['fresh_plus_output'] for c in cases for r in c['results']]
    trial_known=all(type(v) is int for v in trial_values)
    accepted=all(r['accepted'] and r['usage_complete'] for c in cases for r in c['results'])
    totals={label:sum(r['fresh_plus_output'] for c in cases for r in c['results'] if r['variant']==label)
            for label in ('old','new')} if trial_known else {}
    result=dict(schema='orqen.comparison.v1',cases=cases,model_calls_started=0,
                trial_tokens=sum(trial_values) if trial_known else None,
                trial_totals=totals,all_accepted=accepted,
                reduction_percent=round((1-totals['new']/totals['old'])*100,2) if accepted and totals.get('old') else None,
                controller_observed_tokens=sum(values) if known else None,
                controller_complete=known and coverage and all(r.get('usage_complete') for r in tasks.values()),
                controller_coverage_complete=coverage,
                controller_unique_tasks=len(tasks),controller_tasks=list(tasks.values()),
                live_controller_observed_interval=sum(intervals) if len(intervals)==len(tasks) and tasks else None,
                general_savings_proven=False,
                scope='Whole controller tasks counted once. Live intervals exclude earlier development and are not per-function billing. Trials remain separate. Small paired cases do not establish general savings.')
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    install.write_json(out/'summary.json',result)
    lines=['# Local comparison report','','| Case | Old fresh + output | New fresh + output | Reduction |','|---|---:|---:|---:|']
    for case in cases:
        counts={r['variant']:r['fresh_plus_output'] for r in case['results']}
        lines.append(f"| {case['case']} | {counts.get('old')} | {counts.get('new')} | {case['saving_percent']}% |")
    lines+=['',f"Trial tokens: {result['trial_tokens']}. All accepted: {accepted}.",
            f"Controller whole-task observed tokens: {result['controller_observed_tokens']}; complete: {result['controller_complete']}.",
            f"Live interval only: {result['live_controller_observed_interval']}.",result['scope']]
    (out/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    return {k:v for k,v in result.items() if k not in ('cases','controller_tasks')}
