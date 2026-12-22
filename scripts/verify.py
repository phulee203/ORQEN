"""Run an explicitly supplied check and return a bounded evidence receipt."""
from pathlib import Path
import os
import re
import subprocess
import time
if __package__:
    from . import integration, results
else:
    import integration
    import results

def identifiers(workspace, command, timeout=120):
    command_value=[os.fsdecode(os.fspath(part)) for part in command]
    return results.identifiers(workspace,dict(command=command_value,timeout=timeout))

def _recognized_test_result(command, output, exit_code):
    parts=[os.fsdecode(os.fspath(part)).casefold() for part in command]
    if 'unittest' in parts:
        ran=re.search(r'(?im)^Ran\s+(\d+)\s+tests?\s+in\s+',output)
        if ran:
            total=int(ran.group(1))
            skipped_match=re.search(r'(?i)\bskipped=(\d+)\b',output)
            failures_match=re.search(r'(?i)(?:^|[(,])\s*failures=(\d+)\b',output)
            errors_match=re.search(r'(?i)\berrors=(\d+)\b',output)
            skipped=int(skipped_match.group(1)) if skipped_match else 0
            failures=int(failures_match.group(1)) if failures_match else 0
            errors=int(errors_match.group(1)) if errors_match else 0
            status='no_tests' if total == 0 else 'failed' if exit_code != 0 or failures or errors else \
                   'skipped' if skipped == total else 'passed'
            return status,dict(tests_run=total,tests_skipped=skipped,failures=failures,errors=errors)
    if 'pytest' in parts or any(part == '-m' and i + 1 < len(parts) and parts[i + 1] == 'pytest'
                                for i,part in enumerate(parts)):
        if re.search(r'(?i)\bno tests ran\b',output):
            return 'no_tests',dict(tests_run=0,tests_skipped=0,failures=0,errors=0)
        summary=re.search(r'(?im)^=+\s*(.*?)\s+in\s+[0-9.]+s\s*=+\s*$',output)
        if summary:
            line=summary.group(1)
            counts={name:int(value) for value,name in re.findall(
                r'(?i)(\d+)\s+(passed|failed|error|errors|skipped)\b',line)}
            passed=counts.get('passed',0); failed=counts.get('failed',0)
            errors=counts.get('error',0)+counts.get('errors',0); skipped=counts.get('skipped',0)
            total=passed+failed+errors+skipped
            status='failed' if exit_code != 0 or failed or errors else \
                   'skipped' if total and skipped == total else 'passed'
            return status,dict(tests_run=total,tests_skipped=skipped,failures=failed,errors=errors)
    return ('passed' if exit_code == 0 else 'failed'),None

def verify(workspace, command, timeout=120):
    root=Path(workspace).resolve()
    if not root.is_dir() or not command or timeout <= 0:
        raise ValueError("An existing workspace, command and positive timeout are required.")
    project_id,check_id=identifiers(root,command,timeout)
    started=time.monotonic()
    import threading
    try:
        process=subprocess.Popen(command,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                 shell=False,start_new_session=os.name!="nt")
    except OSError as error:
        return results.receipt('failed',kind='command',project_id=project_id,check_id=check_id,
                               exit_code=None,elapsed_seconds=round(time.monotonic()-started,3),
                               command=command,reason=str(error)[:500],
                               scope="Only the explicitly supplied command was checked.")
    tail=bytearray()
    size=0
    def drain():
        nonlocal size
        with process.stdout:
            while True:
                chunk=process.stdout.read(4096)
                if not chunk:
                    break
                size+=len(chunk)
                tail.extend(chunk)
                del tail[:-8192]
    reader=threading.Thread(target=drain,daemon=True)
    reader.start()
    timed_out=False
    try:
        code=process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out=True
        if os.name=="nt":
            subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],capture_output=True)
        else:
            import signal
            os.killpg(process.pid,signal.SIGKILL)
        code=process.wait()
    reader.join(timeout=2)
    raw=bytes(tail)
    raw_text=raw.decode("utf-8",errors="replace")
    text=raw_text
    if integration.SENSITIVE.search(raw):
        text="[Output withheld because it may contain sensitive data.]"
    status,counts=_recognized_test_result(command,raw_text,code)
    if timed_out:
        status='timeout'
    omitted=status=='passed'
    return results.receipt(status,
                           kind='command',project_id=project_id,check_id=check_id,exit_code=code,
                           command=command,elapsed_seconds=round(time.monotonic()-started,3),
                           output='' if omitted else text,output_omitted=omitted,output_bytes=size,
                           output_truncated=size>8192,output_complete=not reader.is_alive(),counts=counts,
                           reason='The check exceeded its time limit.' if status=='timeout' else
                                  'No tests were discovered.' if status=='no_tests' else
                                  'Every discovered test was skipped.' if status=='skipped' else None,
                           scope="Only the explicitly supplied command was checked.")


def verify_many(workspace, checks, timeout=120):
    """Run named independent checks in one local batch and preserve each receipt."""
    root=Path(workspace).resolve()
    if not root.is_dir() or not isinstance(checks,dict) or timeout<=0:
        raise ValueError("An existing workspace, named checks and positive timeout are required.")
    if any(not isinstance(name,str) or not name or not isinstance(command,(list,tuple)) or not command
           for name,command in checks.items()):
        raise ValueError("Each named check needs a nonempty command.")
    started=time.monotonic()
    outcomes=[]
    output_budget=8192
    for name,command in checks.items():
        receipt=verify(root,command,timeout)
        if receipt.get("status")!="passed":
            text=receipt.get("output","")
            keep=max(0,min(len(text),output_budget))
            if keep<len(text):
                receipt["output"]=text[-keep:] if keep else ""
                receipt["output_truncated"]=True
                receipt["output_omitted"]=not keep
            output_budget-=keep
        outcomes.append(dict(name=name,receipt=receipt))
    statuses=[item["receipt"]["status"] for item in outcomes]
    if not statuses:
        status="no_tests"
    elif all(item=="passed" for item in statuses):
        status="passed"
    else:
        status=next((item for item in ("failed","timeout","no_tests","skipped","unverified","not_run")
                     if item in statuses),"unverified")
    project_id,check_id=identifiers(root,{"checks":[[name,list(command)] for name,command in checks.items()],"timeout":timeout})
    counts={name:statuses.count(name) for name in sorted(set(statuses))}
    return results.receipt(status,kind="check_batch",project_id=project_id,check_id=check_id,
                           exit_code=0 if status=="passed" else 1,
                           elapsed_seconds=round(time.monotonic()-started,3),output="",
                           output_omitted=True,counts=dict(checks=len(outcomes),statuses=counts),
                           checks=outcomes,scope="Named checks ran sequentially as one local batch; each receipt keeps its own status and bounded failure output.")
