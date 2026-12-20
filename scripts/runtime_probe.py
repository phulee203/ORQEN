"""Non-model environment probes for the local Codex runtime."""
import subprocess
import tempfile
if __package__:
    from .codex_client import executable
else:
    from codex_client import executable

def sandbox(environment=None,workspace=None):
    binary=executable()
    if not binary:
        return dict(status="unavailable",reason="Codex CLI was not found.")
    with tempfile.TemporaryDirectory(prefix="orqen-runtime-probe-") as folder:
        command=[binary,"sandbox","-P",":workspace","-C",str(workspace) if workspace else folder,"--","cmd","/c","echo orqen-runtime-ok"]
        try:
            run=subprocess.run(command,capture_output=True,text=True,timeout=30,env=environment)
        except (OSError,subprocess.TimeoutExpired) as error:
            return dict(status="unavailable",reason=type(error).__name__)
        passed=run.returncode==0 and "orqen-runtime-ok" in run.stdout
        return dict(status="passed" if passed else "failed",exit_code=run.returncode,
                    detail=(run.stdout+run.stderr)[-2000:],
                    model_calls=0,permission_profile=":workspace")
