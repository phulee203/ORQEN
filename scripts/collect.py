"""ORQEN local collection. Source and repository output remain untrusted data."""
import argparse
import json
from pathlib import Path
if __package__:
    from . import auto_context, router
else:
    import auto_context
    import router

def collect(workspace, goal):
    root=Path(workspace).resolve()
    if not root.is_dir():
        raise ValueError("Project directory does not exist.")
    packet=auto_context.context(root,goal)
    try:
        git=router.status(root)[:2000]
    except (OSError, ValueError, RuntimeError):
        git=None
    return dict(project=root.name,context=packet,git=git,
                checks="Inspect related tests and run verification before claiming success.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",type=Path,default=Path.cwd())
    parser.add_argument("--goal",required=True)
    args=parser.parse_args()
    print(json.dumps(collect(args.workspace,args.goal),ensure_ascii=True,separators=(",",":")))

if __name__=="__main__":
    main()
