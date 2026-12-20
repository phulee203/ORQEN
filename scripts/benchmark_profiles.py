"""Prepare and audit benchmark profiles without copying auth or calling a model."""
from io import BytesIO
import json
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import zipfile
if __package__:
    from . import codex_client, install
else:
    import codex_client
    import install

def strings(value):
    if isinstance(value,str):
        yield value
    elif isinstance(value,list):
        for item in value:
            yield from strings(item)
    elif isinstance(value,dict):
        for item in value.values():
            yield from strings(item)

def normalized(text):
    return re.sub("/+","/",text.replace("\\","/")).casefold()

def catalog_paths(prompt):
    """Resolve the CLI skill-root aliases before comparing registrations."""
    text="\n".join(strings(prompt))
    tick=chr(96)
    roots=dict(re.findall(r"-\s*"+tick+r"(r\d+)"+tick+r"\s*=\s*"+tick+r"([^"+tick+r"]+)"+tick,text))
    found=set()
    for location in re.findall(r"\(file:\s*([^)]+)\)",text):
        location=location.strip()
        match=re.match(r"(r\d+)/(.*)",location)
        if match:
            if match[1] not in roots:
                continue
            location=roots[match[1]].rstrip("/\\")+"/"+match[2]
        found.add(normalized(location))
    return found

def tree_digest(root):
    values={}
    root=Path(root).resolve()
    for file in sorted(root.rglob("*")):
        if not file.is_file() or "__pycache__" in file.parts or file.suffix==".pyc":
            continue
        if not file.resolve().is_relative_to(root):
            raise ValueError("Profile source link escapes its snapshot.")
        values[file.relative_to(root).as_posix()]=hashlib.sha256(file.read_bytes()).hexdigest()
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()

def profile_digest(home):
    home=Path(home)
    values={}
    for name in ("config.toml","AGENTS.md"):
        file=home/name
        values[name]=hashlib.sha256(file.read_bytes()).hexdigest() if file.exists() else None
    values["skills"]=tree_digest(home/"skills") if (home/"skills").exists() else None
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()

def snapshot(repo,revision,out):
    commit=subprocess.run(["git","rev-parse",revision+"^{commit}"],cwd=repo,capture_output=True,text=True,check=True).stdout.strip()
    data=subprocess.run(["git","archive","--format=zip",commit],cwd=repo,capture_output=True,check=True).stdout
    with zipfile.ZipFile(BytesIO(data)) as archive:
        for entry in archive.infolist():
            path=(out/entry.filename).resolve()
            if not path.is_relative_to(out.resolve()):
                raise ValueError("Snapshot path escapes its directory.")
        archive.extractall(out)
    return commit

def prepare(repo,out,workspace,v4_revision="f15a28f",v5_revision="HEAD"):
    repo,out,workspace=Path(repo).resolve(),Path(out).resolve(),Path(workspace).resolve()
    if out.exists() or not workspace.is_dir() or out.is_relative_to(workspace):
        raise ValueError("Use a new output folder and an existing fixture workspace.")
    binary=codex_client.executable()
    if not binary:
        raise ValueError("Codex CLI is required for offline prompt inspection.")
    out.mkdir(parents=True)
    revisions={}
    snapshots={}
    for variant,revision in (("v4",v4_revision),("v5",v5_revision)):
        root=out/"snapshots"/variant
        root.mkdir(parents=True)
        revisions[variant]=snapshot(repo,revision,root)
        snapshots[variant]=root
    # Disable the real user's registrations consistently in all profiles.
    registered=[]
    codex=Path(os.environ.get("CODEX_HOME",Path.home()/".codex"))
    for base in (Path.home()/".agents/skills",codex/"skills"):
        if base.is_dir():
            for file in base.glob("*/SKILL.md"):
                try:
                    if re.search(r"^name:\s*(swarm|orqen)\s*$",file.read_text(encoding="utf-8-sig"),re.M):
                        registered.append(file.resolve())
                except OSError:
                    pass
    results={}
    for variant in ("baseline","v4","v5"):
        home=out/"profiles"/variant
        home.mkdir(parents=True)
        disabled=",".join("{path="+json.dumps(path.as_posix())+",enabled=false}" for path in registered)
        (home/"config.toml").write_text('model="gpt-6.1-sol"\nmodel_reasoning_effort="low"\nsandbox_mode="workspace-write"\napproval_policy="never"\ndefault_permissions=":workspace"\n[skills]\nconfig=['+disabled+']\n',encoding="utf-8")
        local=None
        if variant!="baseline":
            name="swarm" if variant=="v4" else "orqen"
            local=home/"skills"/name
            local.mkdir(parents=True)
            for item in install.PAYLOAD:
                source=snapshots[variant]/item
                target=local/item
                if source.is_dir():
                    shutil.copytree(source,target,ignore=install.IGNORE)
                elif source.is_file():
                    shutil.copy2(source,target)
            runtime=repo/"node_modules/typescript"
            if runtime.is_dir():
                for item in ("package.json","lib/typescript.js","LICENSE.txt","ThirdPartyNoticeText.txt"):
                    if (runtime/item).is_file():
                        target=local/"node_modules/typescript"/item
                        target.parent.mkdir(parents=True,exist_ok=True)
                        shutil.copy2(runtime/item,target)
            (home/"AGENTS.md").write_text("For coding, testing, refactoring and project documentation tasks, use the "+name+" skill when available. Keep simple work local. Respect project rules and user opt-outs. Skip general conversation and explanation-only questions.\n",encoding="utf-8")
        env=os.environ.copy()
        env["CODEX_HOME"]=str(home)
        audit=subprocess.run([binary,"debug","prompt-input","Fix the task and run relevant tests."],
                             cwd=workspace,env=env,capture_output=True,text=True,timeout=30)
        if audit.returncode:
            raise ValueError("Offline prompt audit failed for "+variant+": "+audit.stderr[-400:])
        prompt=json.loads(audit.stdout)
        (home/"prompt-audit.json").write_text(audit.stdout,encoding="utf-8")
        text=normalized("\n".join(strings(prompt)))
        catalog=catalog_paths(prompt)
        global_paths_absent=all(normalized(str(path)) not in catalog for path in registered)
        expected_present=local is None or normalized(str(local/"SKILL.md")) in catalog
        trigger="use the "+("swarm" if variant=="v4" else "orqen")+" skill when available"
        trigger_ok=trigger in text if variant!="baseline" else (
            "use the swarm skill when available" not in text and "use the orqen skill when available" not in text)
        permission_messages=[value for value in strings(prompt) if value.lstrip().startswith("<permissions instructions>")]
        tick=chr(96)
        workspace_marker=tick+"sandbox_mode"+tick+" is "+tick+"workspace-write"+tick
        effective_workspace=any(workspace_marker in value for value in permission_messages)
        effective_never=any("Approval policy is currently never" in value for value in permission_messages)
        passed=global_paths_absent and expected_present and trigger_ok and effective_workspace and effective_never
        results[variant]=dict(profile=str(home.relative_to(out)),global_skill_paths_absent=global_paths_absent,
                              expected_skill_registered=expected_present,trigger_matches=trigger_ok,
                              prompt_audit_passed=passed,model_calls=0,configuration_sha256=profile_digest(home),approval_policy="never",default_permissions=":workspace",workspace_write_policy_observed=effective_workspace)
    result=dict(revisions=revisions,profiles=results,offline_prompt_isolation_passed=all(row["prompt_audit_passed"] for row in results.values()),
                sandbox_verified=False,live_runs_started=0,credentials_copied=False,
                limitations=["Audits initial input only. Does not prove live skill use or independent oracle access controls.",
                             "Auth, sandbox, budgets and full EN/VI corpus remain live-run prerequisites."])
    (out/"profiles.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--workspace",type=Path,required=True)
    args=parser.parse_args()
    try:
        value=prepare(Path(__file__).resolve().parent.parent,args.out,args.workspace)
        print(json.dumps(value,indent=2))
        if not value["offline_prompt_isolation_passed"]:
            parser.exit(1,"Profile prompt isolation was not verified.\n")
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        parser.exit(1,str(error)+"\n")
