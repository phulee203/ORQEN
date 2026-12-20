"""ORQEN command-line entry point."""
import argparse
from pathlib import Path
import json
import os
if __package__:
    from . import collect, install, verify
else:
    import collect
    import install
    import verify

ROOT=Path(__file__).resolve().parent.parent

def main():
    parser=argparse.ArgumentParser(prog="orqen")
    parser.add_argument("--version",action="version",version="ORQEN "+(ROOT/"VERSION").read_text().strip())
    sub=parser.add_subparsers(dest="command",required=True)
    for name in ("install","update","uninstall","doctor"):
        item=sub.add_parser(name)
        item.add_argument("--dry-run",action="store_true")
        item.add_argument("--skill-only",action="store_true")
    item=sub.add_parser("collect")
    item.add_argument("--workspace",type=Path,default=Path.cwd())
    item.add_argument("--goal",required=True)
    item=sub.add_parser("verify")
    item.add_argument("--workspace",type=Path,default=Path.cwd())
    item.add_argument("--timeout",type=int,default=120)
    item.add_argument("check",nargs=argparse.REMAINDER)
    args=parser.parse_args()
    try:
        if args.command=="verify":
            command=args.check[1:] if args.check and args.check[0]=="--" else args.check
            result=verify.verify(args.workspace,command,args.timeout)
            print(json.dumps(result,ensure_ascii=True,indent=2))
            return 0 if result["status"]=="passed" else 1
        if args.command=="collect":
            result=collect.collect(args.workspace,args.goal)
        else:
            result=install.run(args.command,Path.home(),
                Path(os.environ.get("CODEX_HOME",Path.home()/".codex")),ROOT,args.skill_only,args.dry_run)
        print(json.dumps(result,ensure_ascii=True,indent=2))
    except (OSError,ValueError,RuntimeError) as error:
        parser.exit(1,str(error)+"\n")

if __name__=="__main__":
    raise SystemExit(main())
