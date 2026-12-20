"""ORQEN local collection. Source and repository output remain untrusted data."""
import argparse
import json
from pathlib import Path
if __package__:
    from . import auto_context, router, source_cache, related_context
else:
    import auto_context
    import router
    import source_cache
    import related_context

def collect(workspace, goal, use_cache=True):
    root=Path(workspace).resolve()
    if not root.is_dir():
        raise ValueError("Project directory does not exist.")
    packet,hit=source_cache.context(root,goal) if use_cache else (auto_context.context(root,goal),False)
    try:
        git=router.status(root)[:2000]
    except (OSError, ValueError, RuntimeError):
        git=None
    return dict(project=root.name,context=packet,cache_hit=hit,git=git,related=related_context.hints(root,goal),
                checks="Inspect related tests and run verification before claiming success.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace",type=Path,default=Path.cwd())
    parser.add_argument("--goal",required=True)
    args=parser.parse_args()
    print(json.dumps(collect(args.workspace,args.goal),ensure_ascii=True,separators=(",",":")))

if __name__=="__main__":
    main()
