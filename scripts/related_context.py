"""Bounded Python call-site hints. These are candidates, not a full call graph."""
import ast
import os
from pathlib import Path
import re
if __package__:
    from . import auto_planner, edits
else:
    import auto_planner
    import edits

def hints(root,goal,limit=8):
    root=Path(root).resolve()
    symbols=set()
    for name in auto_planner.paths(goal):
        rel=edits.relative(root,name)
        if not rel or rel.suffix!=".py" or not edits.permitted(rel):
            continue
        file=root/rel
        try:
            if not file.resolve().is_relative_to(root):
                continue
            raw=edits.read_text(file,file.lstat())
            tree=ast.parse(raw.decode("utf-8-sig")) if raw else None
            functions=[node.name for node in ast.walk(tree) if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))] if tree else []
            explicit=[name for name in functions if re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)",goal)]
            symbols.update(explicit or functions if len(functions)<=4 else explicit)
        except (OSError,ValueError,SyntaxError):
            continue
    if not symbols:
        return dict(candidates=[],complete=False,reason="No unambiguous Python symbol scope.")
    found=[]
    files=entries=used=0
    for parent,dirs,names in os.walk(root):
        entries+=len(dirs)
        allowed=[]
        for directory in sorted(dirs):
            path=Path(parent)/directory
            try:
                if (not directory.startswith(".") and directory not in edits.IGNORE
                    and len(path.relative_to(root).parts)<=12 and not edits.linked(path.lstat())
                    and path.resolve().is_relative_to(root)):
                    allowed.append(directory)
            except OSError:
                continue
        dirs[:]=allowed
        for name in sorted(names):
            entries+=1
            if entries>4000 or files>=128 or used>=1024*1024:
                return dict(candidates=found,complete=False,reason="Local scan limit reached.")
            file=Path(parent)/name
            rel=file.relative_to(root)
            if file.suffix!=".py" or not edits.permitted(rel):
                continue
            try:
                if not file.resolve().is_relative_to(root):
                    continue
                info=file.lstat()
                if info.st_size+used>1024*1024:
                    continue
                raw=edits.read_text(file,info)
                if not raw:
                    continue
                files+=1
                used+=len(raw)
                tree=ast.parse(raw.decode("utf-8-sig"))
                for node in ast.walk(tree):
                    if not isinstance(node,ast.Call):
                        continue
                    target=node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else None
                    if target in symbols:
                        found.append(dict(path=rel.as_posix(),line=node.lineno,symbol=target,kind="candidate-call"))
                        if len(found)>=limit:
                            return dict(candidates=found,complete=False,reason="Result limit reached.")
            except (OSError,ValueError,SyntaxError):
                continue
    return dict(candidates=found,complete=False,reason="Names and attributes may be aliased; inspect candidates before changing code.")
