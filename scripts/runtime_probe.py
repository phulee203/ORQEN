"""Non-model environment probes for the local Codex runtime."""
import subprocess
import sys
import tempfile
from pathlib import Path
if __package__:
    from .codex_client import executable
else:
    from codex_client import executable

def sandbox(environment=None,workspace=None):
    binary=executable()
    if not binary:
        return dict(status="unavailable",reason="Codex CLI was not found.")
    with tempfile.TemporaryDirectory(prefix="orqen-runtime-probe-") as folder:
        root=Path(workspace).resolve() if workspace else Path(folder)
        if not root.is_dir():
            return dict(status="failed",reason="Workspace does not exist.",model_calls=0)
        code="\n".join((
            "import os,tempfile",
            "from pathlib import Path",
            "fd,name=tempfile.mkstemp(prefix='.orqen-runtime-probe-',dir='.')",
            "os.close(fd)",
            "path=Path(name)",
            "try:",
            "    path.write_text('orqen-runtime-ok',encoding='utf-8')",
            "    assert path.read_text(encoding='utf-8')=='orqen-runtime-ok'",
            "    print('ORQEN_WORKSPACE_WRITE_OK')",
            "finally:",
            "    try: path.unlink()",
            "    except FileNotFoundError: pass"))
        command=[binary,"sandbox","-P",":workspace","-C",str(root),"--",sys.executable,"-c",code]
        try:
            run=subprocess.run(command,capture_output=True,text=True,timeout=30,env=environment)
        except (OSError,subprocess.TimeoutExpired) as error:
            return dict(status="unavailable",reason=type(error).__name__)
        passed=run.returncode==0 and "ORQEN_WORKSPACE_WRITE_OK" in run.stdout
        return dict(status="passed" if passed else "failed",exit_code=run.returncode,
                    detail=(run.stdout+run.stderr)[-2000:],
                    model_calls=0,permission_profile=":workspace",workspace_write_verified=passed)
