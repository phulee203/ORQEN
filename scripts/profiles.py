"""Local project check profiles. Commands are argument arrays, never shell text."""
import json
from pathlib import Path
if __package__:
    from .install import atomic
else:
    from install import atomic

def load(workspace):
    path=Path(workspace)/".orqen.json"
    if not path.exists():
        return dict(version=1,checks={})
    if path.stat().st_size>65536:
        raise ValueError("Project profile exceeds 64 KB.")
    data=json.loads(path.read_text(encoding="utf-8-sig"))
    if data.get("version")!=1 or not isinstance(data.get("checks"),dict):
        raise ValueError("Unsupported project profile.")
    for name,command in data["checks"].items():
        if not isinstance(name,str) or not name or not isinstance(command,list) or not command or any(not isinstance(arg,str) or not arg or "\0" in arg for arg in command):
            raise ValueError("Checks must be nonempty argument arrays.")
    return data

def save_check(workspace,name,command):
    root=Path(workspace).resolve()
    if not root.is_dir() or not name or not command:
        raise ValueError("Workspace, check name and command are required.")
    data=load(root)
    data["checks"][name]=command
    payload=json.dumps(data,indent=2,ensure_ascii=True).encode()
    # Validate before modifying the project.
    if any(not isinstance(arg,str) or not arg or "\0" in arg for arg in command):
        raise ValueError("Invalid command arguments.")
    atomic(root/".orqen.json",payload)
    return data
