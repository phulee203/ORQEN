"""Portable no-model evidence without configuration edits or raw prompt export."""
import platform
from pathlib import Path
import subprocess
from . import activation, runtime_probe, codex_client, install


def run(workspace,out):
    audit=activation.audit(workspace,probe=True)
    runtime=runtime_probe.sandbox(workspace=workspace)
    binary=codex_client.executable()
    try:
        version=subprocess.check_output([binary,'--version'],text=True,timeout=15).strip() if binary else None
    except (OSError,subprocess.SubprocessError):version=None
    result=dict(schema='orqen.machine.v1',os=platform.system(),os_release=platform.release(),
                python=platform.python_version(),codex_version=version,model_calls_started=0,
                configured=audit['configured'],discovery=audit['discovery'],issues=audit['issues'],
                activation_verified=False,
                sandbox={k:v for k,v in runtime.items() if k not in ('detail','reason')})
    result['status']='passed' if audit['configured'] and audit['discovery']=='present' and runtime.get('workspace_test_verified') else 'unverified'
    result['scope']='Configuration, prompt discovery and standard sandbox smoke only; not automatic model adherence.'
    install.write_json(Path(out),result)
    return result
