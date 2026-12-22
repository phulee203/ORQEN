"""Bounded shared context and skill recommendations for Auto execution."""
import re
import subprocess
if __package__:
    from . import auto_planner
else:
    import auto_planner

def skills(intent):
    """Rank local procedures by specific, distinct matching phrases."""
    import re
    primary = auto_planner.select(intent)
    norm = auto_planner.router.normalize(intent)
    if any(re.search(r"(?:^|/)test_[^/]+$|[.](?:test|spec)[.]|(?:^|/)tests/", path.casefold())
           for path in auto_planner.paths(intent)):
        norm += " write tests"
    queries = {
        "testing-best-practices": "write tests", "debugger": "debug",
        "frontend-design": "frontend", "database-design": "database",
        "api-design-principles": "api", "typescript-expert": "typescript",
    }
    ranked = []
    builtin_names = {name for name, _, _ in auto_planner.SKILLS}
    if primary[0] != "general" and primary[0].split("/")[-1] not in builtin_names:
        ranked.append((10000, primary))
    for name, pattern, fallback in auto_planner.SKILLS:
        hits = re.findall(r"\b(?:" + pattern + r")\b", norm)
        if not hits:
            continue
        candidate = auto_planner.select(queries[name])
        if candidate[0] == "general":
            candidate = ("builtin/" + name, fallback)
        score = len(set(hits)) * 100 + max(map(len, hits))
        ranked.append((score, candidate))
    selected, seen = [], set()
    for _, candidate in sorted(ranked, key=lambda item: -item[0]):
        name = candidate[0].split("/")[-1]
        if name not in seen:
            selected.append(candidate)
            seen.add(name)
        if len(selected) == 2:
            break
    return selected

def _write_intent(intent):
    normalized=auto_planner.router.normalize(intent)
    return bool(re.search(r"\b(?:fix|add|update|edit|change|modify|implement|refactor|remove|delete|create|write|"
                          r"sua|them|cap nhat|chinh sua|xoa)\b",normalized))

def _focus_hunks(delta,start,end):
    lines=delta.splitlines()
    first=next((index for index,line in enumerate(lines) if line.startswith("@@ ")),None)
    if first is None:
        return None
    header=lines[:first]
    hunks=[]
    index=first
    while index<len(lines):
        if not lines[index].startswith("@@ "):
            index+=1
            continue
        stop=index+1
        while stop<len(lines) and not lines[stop].startswith("@@ "):
            stop+=1
        chunk=lines[index:stop]
        match=re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@",chunk[0])
        if match:
            line=int(match.group(1))
            touches=False
            for item in chunk[1:]:
                if item.startswith("+++"):
                    continue
                if item.startswith("+"):
                    touches=touches or start<=line<=end
                    line+=1
                elif item.startswith("-"):
                    touches=touches or start<=line<=end+1
                elif item.startswith(" "):
                    line+=1
            if touches:
                hunks.extend(chunk)
        index=stop
    return "\n".join(header+hunks)+"\n" if hunks else None

def _git_delta(root,name,location,limit):
    rel=auto_planner.edits.relative(root,name)
    if not rel or not auto_planner.edits.permitted(rel) or limit<=0:
        return None
    match=re.fullmatch(re.escape(rel.as_posix())+r":(\d+)-(\d+)",location)
    if not match:
        return None
    start,end=map(int,match.groups())
    try:
        proc=subprocess.run(["git","diff","--no-ext-diff","--no-color","--unified=3","HEAD","--",rel.as_posix()],
                            cwd=root,capture_output=True,timeout=4,
                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except (OSError,subprocess.TimeoutExpired):
        return None
    raw=proc.stdout
    if (proc.returncode!=0 or not raw or len(raw)>limit*16
        or b"@@" not in raw or auto_planner.integration.SENSITIVE.search(raw)):
        return None
    text=raw.decode("utf-8",errors="replace")
    focused=_focus_hunks(text,start,end)
    return focused if focused and len(focused)<limit else None


def context(root, intent, limit=4800, sources=None):
    """Return bounded source evidence, explicitly flag missing context."""
    if limit <= 0:
        return dict(fragments=[], incomplete=True, expand=["inspect remaining scope directly"])
    sources = sources if isinstance(sources, dict) else {}
    location, fragment = auto_planner.focus(root, intent, sources=sources, limit=limit)
    if location and fragment and len(fragment) <= limit:
        item=dict(location=location,source=fragment)
        expand=["callers","imports","related tests"]
        if _write_intent(intent):
            delta=_git_delta(root,location.split(":",1)[0],location,min(limit,len(fragment)))
            if delta and len(delta)<len(fragment):
                item.update(source=delta,kind="delta")
                expand.insert(0,"full function if the focused diff is insufficient")
        return dict(fragments=[item],incomplete=True,expand=expand)
    if location:
        return dict(fragments=[], incomplete=True,
                    expand=["focused context is unavailable under the current budget or privacy filter"],
                    missing=[location])
    fragments, used, seen = [], 0, set()
    for name in auto_planner.paths(intent):
        if name in seen:
            continue
        seen.add(name)
        rel = auto_planner.edits.relative(root, name)
        if not rel or not auto_planner.edits.permitted(rel):
            continue
        try:
            file = root / rel
            if not file.resolve().is_relative_to(root.resolve()):
                continue
            if file.stat().st_size > min(2400, limit-used):
                continue
            raw = sources.get(rel.as_posix())
            if raw is None:
                raw = auto_planner.edits.read_text(file, file.lstat())
            if not raw or auto_planner.integration.SENSITIVE.search(raw):
                continue
            source = raw.decode("utf-8-sig")
            if used + len(source) > limit:
                continue
            fragments.append(dict(location=rel.as_posix(), source=source))
            used += len(source)
        except (OSError, ValueError, UnicodeError):
            continue
    return dict(fragments=fragments, incomplete=True,
                expand=["inspect missing scope and verify callers, imports and tests"])
