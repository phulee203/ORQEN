"""Run an explicitly supplied check and return a bounded evidence receipt."""
from pathlib import Path
import subprocess
import time
if __package__:
    from . import integration
else:
    import integration

def verify(workspace, command, timeout=120):
    root=Path(workspace).resolve()
    if not root.is_dir() or not command or timeout <= 0:
        raise ValueError("An existing workspace, command and positive timeout are required.")
    started=time.monotonic()
    import os
    import threading
    process=subprocess.Popen(command,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             shell=False,start_new_session=os.name!="nt")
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
    text=raw.decode("utf-8",errors="replace")
    if integration.SENSITIVE.search(raw):
        text="[Output withheld because it may contain sensitive data.]"
    return dict(status="timeout" if timed_out else "passed" if code==0 else "failed",
                exit_code=code,command=command,elapsed_seconds=round(time.monotonic()-started,3),
                output=text,output_truncated=size>8192,output_complete=not reader.is_alive(),
                scope="Only the explicitly supplied command was checked.")
