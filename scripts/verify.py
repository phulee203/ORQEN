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

_OUTPUT_LIMIT = 8192
_HEAD_LIMIT = 1024
_WINDOW_LIMIT = 1024
_WINDOW_COUNT = 4
_TAIL_LIMIT = 2048
_DIAGNOSTIC_MARK = b"\n... [diagnostic output clipped] ...\n"
_DIAGNOSTIC_SIGNAL = re.compile(
    rb"(?i)(?:\b(?:errors?|fail(?:ed|ure)?|traceback|exception|assert|panic|fatal)\b|"
    rb"\b[A-Za-z_]\w*(?:Error|Exception)\b)"
)


class _OutputCapture:
    """Bounded stream sampling; full logs are neither retained nor persisted."""

    def __init__(self):
        self.size = 0
        self.head = bytearray()
        self.tail = bytearray()
        self.windows = []
        self.seen = set()
        self.last_signal = -1
        self.sensitive = False
        self.diagnostics_limited = False

    def feed(self, chunk):
        previous = bytes(self.tail)
        offset = self.size
        self.size += len(chunk)
        self.sensitive = self.sensitive or bool(integration.SENSITIVE.search(previous + chunk))
        self.head.extend(chunk[:max(0, _OUTPUT_LIMIT - len(self.head))])
        for start, data in self.windows:
            skip = max(0, start + len(data) - offset)
            data.extend(chunk[skip:skip + max(0, _WINDOW_LIMIT - len(data))])
        carry = previous[-768:]
        scan = carry + chunk
        scan_offset = offset - len(carry)
        for match in _DIAGNOSTIC_SIGNAL.finditer(scan):
            position = scan_offset + match.start()
            if position <= self.last_signal:
                continue
            self.last_signal = position
            line_start = scan.rfind(b"\n", 0, match.start()) + 1
            line_end = scan.find(b"\n", match.end())
            key = scan[line_start:line_end if line_end >= 0 else len(scan)].strip()[:256]
            if key in self.seen:
                continue
            if len(self.windows) >= _WINDOW_COUNT:
                self.diagnostics_limited = True
                continue
            self.seen.add(key)
            start = max(0, match.start() - 256)
            self.windows.append((scan_offset + start, bytearray(scan[start:start + _WINDOW_LIMIT])))
        self.tail.extend(chunk)
        del self.tail[:-_OUTPUT_LIMIT]

    def render(self):
        if self.size <= _OUTPUT_LIMIT:
            return bytes(self.head)
        pieces = [(0, self.head[:_HEAD_LIMIT]), *self.windows,
                  (self.size - min(self.size, _TAIL_LIMIT), self.tail[-_TAIL_LIMIT:])]
        merged = []
        for start, data in sorted(pieces, key=lambda item: item[0]):
            if merged and start <= merged[-1][0] + len(merged[-1][1]):
                overlap = merged[-1][0] + len(merged[-1][1]) - start
                merged[-1][1].extend(data[overlap:])
            else:
                merged.append((start, bytearray(data)))
        return _DIAGNOSTIC_MARK.join(bytes(data) for _, data in merged)


def _bounded_text(text, limit):
    """Keep both ends without splitting UTF-8 or exceeding a byte budget."""
    if limit <= 0:
        return ""
    raw = text.encode("utf-8")
    if len(raw) <= limit:
        return text
    if limit <= len(_DIAGNOSTIC_MARK):
        return raw[:limit].decode("utf-8", errors="ignore")
    remaining = limit - len(_DIAGNOSTIC_MARK)
    head = remaining * 2 // 3
    tail = remaining - head
    return (raw[:head].decode("utf-8", errors="ignore") + _DIAGNOSTIC_MARK.decode("ascii")
            + (raw[-tail:].decode("utf-8", errors="ignore") if tail else ""))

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
    capture=_OutputCapture()
    capture_lock=threading.Lock()
    read_failed=threading.Event()
    def drain():
        try:
            with process.stdout:
                while True:
                    chunk=process.stdout.read(4096)
                    if not chunk:
                        break
                    with capture_lock:
                        capture.feed(chunk)
        except Exception:
            read_failed.set()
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
    complete=not reader.is_alive() and not read_failed.is_set()
    with capture_lock:
        diagnostic=capture.render()
        size=capture.size
        recognized_text=bytes(capture.tail).decode('utf-8',errors='replace')
        sensitive=capture.sensitive or bool(integration.SENSITIVE.search(diagnostic))
        diagnostics_limited=capture.diagnostics_limited and size>_OUTPUT_LIMIT
    decoded=diagnostic.decode('utf-8',errors='ignore')
    diagnostic_text=_bounded_text(decoded,_OUTPUT_LIMIT)
    safe_text="[Output withheld because it may contain sensitive data.]" if sensitive else diagnostic_text
    status,counts=_recognized_test_result(command,recognized_text,code)
    if timed_out:
        status='timeout'
    if not complete:
        counts=None
        if status not in ('failed','timeout'):
            status='unverified'
    diagnostic_truncated=size>_OUTPUT_LIMIT or diagnostic_text!=decoded
    omitted=status=='passed'
    return results.receipt(status,
                           kind='command',project_id=project_id,check_id=check_id,exit_code=code,
                           command=command,elapsed_seconds=round(time.monotonic()-started,3),
                           output='' if omitted else safe_text,
                           output_omitted=omitted,output_bytes=size,
                           output_returned_bytes=0 if omitted else len(safe_text.encode('utf-8')),
                           output_truncated=diagnostic_truncated,output_complete=complete,counts=counts,
                           diagnostics_limited=diagnostics_limited,
                           reason='The check exceeded its time limit.' if status=='timeout' else
                                  'Check output could not be fully captured.' if not complete else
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
    for name,command in checks.items():
        receipt=verify(root,command,timeout)
        outcomes.append(dict(name=name,receipt=receipt))
    failed=[item["receipt"] for item in outcomes
            if item["receipt"].get("status")!="passed" and item["receipt"].get("output")]
    allocations={id(receipt):0 for receipt in failed}
    pending=list(failed)
    remaining=_OUTPUT_LIMIT
    while pending and remaining:
        share=max(1,(remaining+len(pending)-1)//len(pending))
        next_pending=[]
        for receipt in pending:
            output=receipt["output"]
            original=len(output.encode("utf-8"))
            need=original-allocations[id(receipt)]
            give=min(need,share,remaining)
            allocations[id(receipt)]+=give
            remaining-=give
            if allocations[id(receipt)]<original and remaining:
                next_pending.append(receipt)
        pending=next_pending
    for receipt in failed:
        original=receipt["output"]
        limit=allocations[id(receipt)]
        if len(original.encode("utf-8"))>limit:
            receipt["output"]=_bounded_text(original,limit)
            receipt["output_truncated"]=True
            receipt["output_omitted"]=not receipt["output"]
        receipt['output_returned_bytes']=len(receipt['output'].encode('utf-8'))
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
