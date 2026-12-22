"""Content-keyed local source cache. Verification results are never cached."""
import hashlib
import json
import os
from pathlib import Path
if __package__:
    from . import auto_context, auto_planner, install, isolation
else:
    import auto_context, auto_planner, install, isolation

SCHEMA=1
def context(root,goal,cache_root=None):
    root=Path(root).resolve()
    names=auto_planner.paths(goal)
    if not names or len(names)>16:
        return auto_context.context(root,goal),False
    parts=[str(root),goal,str(SCHEMA)]
    sources={}
    for name in sorted(set(names)):
        rel=auto_planner.edits.relative(root,name)
        if not rel or not auto_planner.edits.permitted(rel):
            return auto_context.context(root,goal),False
        file=root/rel
        try:
            info=file.lstat()
            if not file.resolve().is_relative_to(root) or info.st_size>auto_planner.edits.MAX_FILE:
                return auto_context.context(root,goal),False
            raw=auto_planner.edits.read_text(file,info)
            if raw is None:
                return auto_context.context(root,goal),False
            sources[rel.as_posix()]=raw
            parts.append(name+hashlib.sha256(raw).hexdigest())
        except OSError:
            return auto_context.context(root,goal),False
    for path in (root/".orqen.json",Path(__file__).parent/"auto_context.py",Path(__file__).parent/"symbols.cjs",Path(__file__).parent/"auto_planner.py",
                 Path(__file__).resolve().parent.parent/"VERSION",
                 Path(__file__).resolve().parent.parent/"node_modules/typescript/package.json"):
        if path.exists():
            if path.stat().st_size>1_000_000:
                return auto_context.context(root,goal),False
            parts.append(hashlib.sha256(path.read_bytes()).hexdigest())
    runtime=Path(__file__).resolve().parent.parent/"node_modules/typescript/lib/typescript.js"
    if runtime.exists():
        info=runtime.stat()
        parts.append(str((info.st_size,info.st_mtime_ns)))
    try:
        parts.append(isolation.git(root,"rev-parse","HEAD"))
        parts.append(isolation.git(root,"symbolic-ref","--short","HEAD"))
    except (OSError,ValueError,RuntimeError):
        parts.append("no-branch")
    key=hashlib.sha256(json.dumps(parts).encode()).hexdigest()
    base=Path(cache_root) if cache_root else Path(os.environ.get("CODEX_HOME",Path.home()/".codex"))/"orqen/cache"
    file=base/(key+".json")
    try:
        if file.is_file() and file.stat().st_size<=65536:
            packet=json.loads(file.read_text(encoding="utf-8"))
            if (isinstance(packet,dict) and packet.get("incomplete") is True
                and isinstance(packet.get("fragments"),list)
                and sum(len(item["source"]) for item in packet["fragments"])<=4800
                and not any(auto_planner.integration.SENSITIVE.search(item["source"].encode()) for item in packet["fragments"])):
                return packet,True
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        pass
    packet=auto_context.context(root,goal,sources=sources)
    try:
        install.atomic(file,json.dumps(packet,ensure_ascii=True).encode())
    except OSError:
        pass
    return packet,False
