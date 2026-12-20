"""Run an explicitly supplied check and return a bounded evidence receipt."""
from pathlib import Path
import subprocess
import tempfile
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
    with tempfile.TemporaryFile() as output:
        process=subprocess.Popen(command,cwd=root,stdout=output,stderr=subprocess.STDOUT,shell=False)
        timed_out=False
        try:
            code=process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out=True
            import os
            if os.name=="nt":
                subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],capture_output=True)
            else:
                process.kill()
            code=process.wait()
        size=output.tell()
        output.seek(max(0,size-8192))
        raw=output.read(8192)
    text=raw.decode("utf-8",errors="replace")
    if integration.SENSITIVE.search(raw):
        text="[Output withheld because it may contain sensitive data.]"
    return dict(status="timeout" if timed_out else "passed" if code==0 else "failed",
                exit_code=code,command=command,elapsed_seconds=round(time.monotonic()-started,3),
                output=text,output_truncated=size>8192,
                scope="Only the explicitly supplied command was checked.")
