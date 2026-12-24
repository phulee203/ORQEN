"""ORQEN command-line entry point."""
import argparse
from pathlib import Path
import json
import os
if __package__:
    from . import collect, install, verify, profiles, integrity, runtime_probe, local_history, measurement
else:
    import collect
    import install
    import verify
    import profiles
    import integrity
    import runtime_probe
    import local_history
    import measurement

ROOT=Path(__file__).resolve().parent.parent

def main():
    parser=argparse.ArgumentParser(prog="orqen")
    parser.add_argument("--version",action="version",version="ORQEN "+(ROOT/"VERSION").read_text().strip())
    sub=parser.add_subparsers(dest="command",required=True)
    item=sub.add_parser('machine-check',help='Export no-model activation and sandbox evidence.')
    item.add_argument('--workspace',type=Path,default=Path.cwd())
    item.add_argument('--out',type=Path,required=True)
    item=sub.add_parser('benchmark-report',help='Regrade saved pairs and count shared controller tasks once, without model calls.')
    item.add_argument('--runs',type=Path,nargs='+',required=True)
    item.add_argument('--out',type=Path,required=True)
    item=sub.add_parser('offline',help='Run local checks and generate a resumable report; never starts a model.')
    item.add_argument('--workspace',type=Path,default=ROOT)
    item.add_argument('--out',type=Path,required=True)
    item.add_argument('--scope',choices=('focused','full'),default='focused')
    item.add_argument('--resume',action='store_true')
    item.add_argument('--status',action='store_true',help='Read the checkpoint without starting checks.')
    item.add_argument('--retry-step',help='Explicitly retry one diagnosed local step; preserves its previous attempt.')
    item.add_argument('--timeout',type=int,default=1800)
    item=sub.add_parser('activation',help='Read-only configuration, discovery and skill-read diagnostics.')
    item.add_argument('--workspace',type=Path,default=Path.cwd())
    item.add_argument('--probe-discovery',action='store_true')
    item.add_argument('--thread')
    item=sub.add_parser("literal-check",help="Verify a single README substitution using Git.")
    item.add_argument("--workspace",type=Path,default=Path.cwd())
    for option in ("before","after","old","new","file"):
        item.add_argument("--"+option,required=True)
    item=sub.add_parser("cost",help="Inspect local Desktop session usage without model calls.")
    item.add_argument("--thread",default=os.environ.get("CODEX_THREAD_ID"))
    item.add_argument("--budget",type=int,default=20000)
    item=sub.add_parser("task-cost",help="Mark explicit task usage boundaries locally.")
    item.add_argument("action",choices=("begin","end","report"))
    item.add_argument("--thread",default=os.environ.get("CODEX_THREAD_ID"))
    item.add_argument("--task-id")
    item.add_argument("--budget",type=int,default=20000)
    for name in ("install","update","uninstall","doctor"):
        item=sub.add_parser(name)
        item.add_argument("--dry-run",action="store_true")
        item.add_argument("--skill-only",action="store_true")
        if name=="doctor":
            item.add_argument("--probe-sandbox",action="store_true")
    item=sub.add_parser("collect")
    item.add_argument("--no-cache",action="store_true")
    item.add_argument("--workspace",type=Path,default=Path.cwd())
    item.add_argument("--goal",required=True)
    sub.add_parser("preview")
    item=sub.add_parser("ui")
    item.add_argument("--workspace",type=Path,default=Path.cwd())
    item=sub.add_parser("stats")
    item.add_argument("--log",type=Path,required=True)
    sub.add_parser("history")
    sub.add_parser("history-clear")
    sub.add_parser("cache-clear")
    sub.add_parser("integrity")
    item=sub.add_parser("profile")
    item.add_argument("--workspace",type=Path,default=Path.cwd())
    item.add_argument("--name",default="test")
    item.add_argument("check",nargs=argparse.REMAINDER)
    item=sub.add_parser("verify")
    item.add_argument("--profile",help="Run a named check from .orqen.json.")
    item.add_argument("--all",action="store_true",help="Run every named project check in one local batch.")
    item.add_argument("--workspace",type=Path,default=Path.cwd())
    item.add_argument("--timeout",type=int,default=120)
    item.add_argument("check",nargs=argparse.REMAINDER)
    args=parser.parse_args()
    try:
        if args.command=='machine-check':
            if __package__:
                from . import machine_check
            else:
                import sys
                sys.path.insert(0,str(ROOT))
                from scripts import machine_check
            result=machine_check.run(args.workspace,args.out)
            print(json.dumps(result,ensure_ascii=True))
            return 0 if result['status']=='passed' else 1
        if args.command=='benchmark-report':
            if __package__:
                from . import comparison_report
            else:
                import sys
                sys.path.insert(0,str(ROOT))
                from scripts import comparison_report
            print(json.dumps(comparison_report.build(args.runs,args.out),ensure_ascii=True))
            return 0
        if args.command=='offline':
            if __package__:
                from . import offline
            else:
                import offline
            result=offline.inspect(args.out) if args.status else offline.run(args.workspace,args.out,args.scope,args.resume,args.timeout,args.retry_step)
            print(json.dumps(result,ensure_ascii=True))
            return 0 if result['status']=='passed' else 1
        elif args.command=='activation':
            if __package__:
                from . import activation
            else:
                import activation
            result=activation.audit(args.workspace,probe=args.probe_discovery,thread=args.thread)
            print(json.dumps(result,ensure_ascii=True,indent=2))
            return 0
        if args.command=="literal-check":
            if __package__:
                from . import literal_check
            else:
                import literal_check
            result=literal_check.check(args.workspace,args.before,args.after,args.old,args.new,args.file)
            print(json.dumps(result,ensure_ascii=True))
            return 0 if result['status']=='passed' else 1
        elif args.command=="task-cost":
            if __package__:
                from . import task_cost
            else:
                import task_cost
            result=task_cost.mark(args.thread,args.action,args.task_id,args.budget)
        elif args.command=="cost":
            if __package__:
                from . import session_cost
            else:
                import session_cost
            result=session_cost.inspect(args.thread,args.budget)
        elif args.command=="preview":
            import webbrowser
            page=ROOT/"site/index.html"
            if not page.is_file():
                raise ValueError("The local preview page is not present.")
            if not webbrowser.open(page.as_uri()):
                raise ValueError("Open site/index.html in your browser.")
            return 0
        elif args.command=="ui":
            import subprocess
            import sys
            return subprocess.run([sys.executable,"-X","utf8",str(ROOT/"scripts/console.py"),
                                   "--launch","--workspace",str(args.workspace)]).returncode
        elif args.command=="stats":
            if args.log.stat().st_size>64*1024*1024:
                raise ValueError("Usage log exceeds 64 MB.")
            def events():
                with args.log.open(encoding="utf-8-sig") as file:
                    for line in file:
                        if len(line)>1024*1024:
                            raise ValueError("Usage event exceeds 1 MB.")
                        if line.strip():
                            yield json.loads(line)
            result=measurement.summarize(events())
        elif args.command=="history":
            result=local_history.records()
        elif args.command=="history-clear":
            result=local_history.clear()
        elif args.command=="cache-clear":
            result=local_history.clear_cache()
        elif args.command=="integrity":
            result=integrity.inspect(ROOT)
            print(json.dumps(result,ensure_ascii=True,indent=2))
            return 0 if result["status"]=="passed" else 1
        elif args.command=="profile":
            command=args.check[1:] if args.check and args.check[0]=="--" else args.check
            result=profiles.save_check(args.workspace,args.name,command) if command else profiles.load(args.workspace)
        elif args.command=="verify":
            command=args.check[1:] if args.check and args.check[0]=="--" else args.check
            if args.all:
                if args.profile or command:
                    raise ValueError("Use --all, a named profile or one explicit command, not a combination.")
                result=verify.verify_many(args.workspace,profiles.load(args.workspace)["checks"],args.timeout)
                for row in result.get("checks",[]):
                    try:
                        local_history.append(row["receipt"])
                    except (OSError,ValueError):
                        pass
                print(json.dumps(result,ensure_ascii=True,indent=2))
                return 0 if result["status"]=="passed" else 1
            if args.profile:
                if command:
                    raise ValueError("Choose a profile check or an explicit command.")
                command=profiles.load(args.workspace)["checks"].get(args.profile)
                if command is None:
                    raise ValueError("Unknown profile check.")
            result=verify.verify(args.workspace,command,args.timeout)
            try:
                local_history.append(result)
            except (OSError,ValueError):
                result["history_saved"]=False
            print(json.dumps(result,ensure_ascii=True,indent=2))
            return 0 if result["status"]=="passed" else 1
        elif args.command=="collect":
            result=collect.collect(args.workspace,args.goal,not args.no_cache)
        else:
            result=install.run(args.command,Path.home(),
                Path(os.environ.get("CODEX_HOME",Path.home()/".codex")),ROOT,args.skill_only,args.dry_run)
            if args.command=="doctor" and args.probe_sandbox:
                result["sandbox_probe"]=runtime_probe.sandbox()
        print(json.dumps(result,ensure_ascii=True,indent=2))
        if args.command=="doctor" and args.probe_sandbox:
            return 0 if result["sandbox_probe"]["status"]=="passed" else 1
    except (OSError,ValueError,RuntimeError) as error:
        parser.exit(1,str(error)+"\n")

if __name__=="__main__":
    raise SystemExit(main())
