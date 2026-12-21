"""Run explicitly authorized paired single-executor screening jobs."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
if __package__:
    from . import benchmark_plan, codex_client, measurement, runtime_probe, benchmark_profiles, benchmark_budget
else:
    import benchmark_plan, codex_client, measurement, runtime_probe, benchmark_profiles, benchmark_budget

def validate_job(job,base):
    import hashlib
    workspace=(base/job["workspace"]).resolve()
    if not workspace.is_relative_to(base):
        raise ValueError("Workspace escapes the fixture plan.")
    for name,expected in job["source_hashes"].items():
        if Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("Invalid fixture source path.")
        file=(workspace/name).resolve()
        if not file.is_relative_to(workspace) or not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest()!=expected:
            raise ValueError("Fixture changed before its first run.")
    oracle=(base/job["oracle"]).resolve()
    if not oracle.is_relative_to(base) or not oracle.is_file() or hashlib.sha256(oracle.read_bytes()).hexdigest()!=job["oracle_sha256"]:
        raise ValueError("Independent oracle changed before execution.")
    return workspace

def execute(plan_path,profiles_path,out,*,live=False,max_jobs=18,timeout=180,budget_ledger=None):
    if not live:
        raise ValueError("Live model execution requires explicit --live authorization.")
    if type(max_jobs) is not int or not 1<=max_jobs<=324:
        raise ValueError("Job limit must be 1..324.")
    if budget_ledger is None:
        raise ValueError("A shared authorized session ledger is required.")
    plan_path,profiles_path=Path(plan_path).resolve(),Path(profiles_path).resolve()
    base,profile_base=plan_path.parent,profiles_path.parent
    plan=json.loads(plan_path.read_text(encoding="utf-8"))
    if plan.get("obsolete"):
        raise ValueError("This fixture plan is obsolete. Prepare a fresh corpus.")
    profiles=json.loads(profiles_path.read_text(encoding="utf-8"))
    if not profiles.get("offline_prompt_isolation_passed"):
        raise ValueError("Offline profile isolation has not passed.")
    jobs=plan["jobs"]
    if len(jobs)>max_jobs:
        raise ValueError("The complete paired plan exceeds the authorized job ceiling.")
    import shutil
    if any(job.get("requires_node") for job in jobs) and not shutil.which("node"):
        raise ValueError("The selected corpus requires Node.")
    from collections import Counter
    if any(not isinstance(job.get("case"),str) or job.get("variant") not in ("baseline","v4","v5") for job in jobs):
        raise ValueError("Invalid case or variant.")
    counts=Counter((job["case"],job["variant"]) for job in jobs)
    cases={job["case"] for job in jobs}
    if not jobs or any(counts[(case,variant)]!=1 for case in cases for variant in ("baseline","v4","v5")):
        raise ValueError("Screening requires exactly one attempt per case and variant.")
    available=benchmark_budget.remaining(budget_ledger)
    if available<len(jobs):
        raise ValueError(f"The complete plan needs {len(jobs)} sessions, but only {available} remain authorized.")
    for job in jobs:
        validate_job(job,base)
    # Verify all configuration hashes and sandbox conditions before paid requests.
    for variant in ("baseline","v4","v5"):
        entry=profiles["profiles"][variant]
        if entry.get("default_permissions")!=":workspace" or entry.get("workspace_write_policy_observed") is not True:
            raise ValueError("Workspace-write policy was not observed in the profile audit.")
        if entry.get("approval_policy")!="never":
            raise ValueError("Noninteractive approval policy was not configured.")
        home=(profile_base/entry["profile"]).resolve()
        if not home.is_relative_to(profile_base) or benchmark_profiles.profile_digest(home)!=entry.get("configuration_sha256"):
            raise ValueError("Profile configuration changed after its offline audit.")
        env=os.environ.copy()
        env["CODEX_HOME"]=str(home)
        workspace=(base/next(job["workspace"] for job in jobs if job["variant"]==variant)).resolve()
        if not workspace.is_relative_to(base):
            raise ValueError("Workspace escapes the fixture plan.")
        probe=runtime_probe.sandbox(environment=env,workspace=workspace)
        if probe["status"]!="passed" or probe.get("workspace_write_verified") is not True:
            raise ValueError("Workspace sandbox preflight failed. No model runs started.")
    out=Path(out).resolve()
    if out.exists():
        raise ValueError("Use a new result directory. Existing attempts are never overwritten.")
    out.mkdir(parents=True)
    attempts=[]
    stopped_reason=None
    for index,job in enumerate(jobs):
        workspace=validate_job(job,base)
        variant=job["variant"]
        if variant not in ("baseline","v4","v5"):
            raise ValueError("Unknown variant.")
        home=(profile_base/profiles["profiles"][variant]["profile"]).resolve()
        if not home.is_relative_to(profile_base):
            raise ValueError("Profile escapes its audit folder.")
        if benchmark_profiles.profile_digest(home)!=profiles["profiles"][variant].get("configuration_sha256"):
            raise ValueError("Profile changed during the experiment.")
        env=os.environ.copy()
        env["CODEX_HOME"]=str(home)
        log=out/(str(index)+".jsonl")
        stderr=out/(str(index)+".stderr")
        command=[codex_client.executable(),"exec","--ephemeral","--json","--no-subagents",
                 "--disable","multi_agent","--disable","multi_agent_v2",
                 "--skip-git-repo-check","-s","workspace-write","-C",str(workspace),job["prompt"]]
        reservation=benchmark_budget.reserve(budget_ledger,job["case"],variant) if budget_ledger else None
        start=time.monotonic()
        launch_error=None
        with log.open("w",encoding="utf-8") as output,stderr.open("w",encoding="utf-8") as errors:
            try:
                process=subprocess.Popen(command,env=env,stdout=output,stderr=errors)
            except OSError as error:
                launch_error=type(error).__name__
                exit_code=None
                timed_out=False
            else:
                timed_out=False
                try:
                    exit_code=process.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    timed_out=True
                    if os.name=="nt":
                        subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],capture_output=True)
                    else:
                        process.kill()
                    exit_code=process.wait()
        events=[]
        invalid_events=False
        for line in log.read_text(encoding="utf-8").splitlines():
            try:
                value=json.loads(line)
                if isinstance(value,dict):
                    events.append(value)
                else:
                    invalid_events=True
            except json.JSONDecodeError:
                invalid_events=True
        infrastructure=measurement.execution_failures(events,stderr.read_text(encoding="utf-8",errors="replace"))
        if launch_error:
            infrastructure=sorted(set(infrastructure+["CLI process could not start."]))
        usage=measurement.summarize(events)
        if invalid_events:
            usage["usage_complete"]=False
        read_evidence=measurement.skill_read_evidence(events)
        reads=read_evidence["observed"]
        category=job.get("category","coding")
        expected=None if category=="negative" or variant=="baseline" else "swarm" if variant=="v4" else "orqen"
        matches=None if not read_evidence["complete"] else (not reads if expected is None else expected in reads)
        activation=dict(expected=expected,observed=reads,observation_complete=read_evidence["complete"],matches=matches)
        check=benchmark_plan.evaluate(job,base)
        if exit_code or timed_out:
            check["status"]="failed"
            check["exit_code"]=exit_code or 1
        if infrastructure:
            check["oracle_status"]=check["status"]
            check["status"]="unverified"
            check["infrastructure_failure"]=infrastructure
        check_path=out/(str(index)+".check.json")
        check_path.write_text(json.dumps(check,indent=2),encoding="utf-8")
        attempts.append(dict(case=job["case"],variant=variant,events=log.name,check_receipt=check_path.name,
                             exit_code=exit_code,timeout=timed_out,elapsed_seconds=round(time.monotonic()-start,3),
                             event_log_bytes=log.stat().st_size,stderr_bytes=stderr.stat().st_size,
                             measurement=usage,reservation=reservation,launch_error=launch_error,
                             infrastructure_failure=infrastructure,activation=activation,category=category,
                             language=job.get("language","en"),delegation="disabled screening condition"))
        (out/"attempts.json").write_text(json.dumps(attempts,indent=2),encoding="utf-8")
        if exit_code or timed_out or infrastructure or not usage["usage_complete"]:
            stopped_reason="Infrastructure failure, CLI failure, timeout or incomplete usage."
            break
    return dict(attempts=len(attempts),planned=len(jobs),all_jobs_finished=len(attempts)==len(jobs),execution_complete=len(attempts)==len(jobs) and stopped_reason is None,stopped_reason=stopped_reason,
                results=str(out/"attempts.json"),delegation="disabled",
                note="Single-executor screening does not validate multi-agent savings.")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan",type=Path,required=True)
    parser.add_argument("--profiles",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--live",action="store_true")
    parser.add_argument("--max-jobs",type=int,default=18)
    parser.add_argument("--budget-ledger",type=Path,required=True)
    args=parser.parse_args()
    try:
        result=execute(args.plan,args.profiles,args.out,live=args.live,max_jobs=args.max_jobs,budget_ledger=args.budget_ledger)
        print(json.dumps(result,indent=2))
        if not result["execution_complete"]:
            parser.exit(1,"Benchmark stopped with incomplete execution.\n")
    except (OSError,ValueError,KeyError) as error:
        parser.exit(1,str(error)+"\n")
