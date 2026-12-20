"""Prepare paired offline fixtures. Does not start model turns."""
import ast
import hashlib
import json
from pathlib import Path
VARIANTS=("baseline","v4","v5")

def literal_assignment(file,name):
    tree=ast.parse(Path(file).read_text(encoding="utf-8-sig"))
    for node in tree.body:
        if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id==name for target in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError("Fixture definition not found: "+name)

def definitions(source):
    sources=literal_assignment(source/"tests/benchmark_expanded.py","SOURCES")
    requests=literal_assignment(source/"tests/benchmark_expanded.py","REQUESTS")
    checks=literal_assignment(source/"tests/fixtures/maintenance_checks.py","CHECKS")
    sources["dedupe"]={"dedupe.py":"def unique(values):\n    return list(set(values))\n"}
    requests["dedupe"]=[("dedupe.py","Preserve first occurrence order, support unhashable lists and empty input, and do not mutate input.")]
    checks["dedupe"]="from dedupe import unique; a=[[2],[1],[2]]; assert unique(a)==[[2],[1]]; assert a==[[2],[1],[2]]; assert unique([])==[]"
    sources["bug"]={"pricing.py":"def subtotal(units, price):\n    return (units or 1) * price\n"}
    requests["bug"]=[("pricing.py","Fix zero units to cost zero and preserve positive quantities.")]
    checks["bug"]="from pricing import subtotal; assert subtotal(0,10)==0; assert subtotal(2,10)==20"
    return sources,requests,checks

def prepare(source,out):
    source,out=Path(source).resolve(),Path(out).resolve()
    if out.exists():
        raise ValueError("Use a new benchmark output directory.")
    sources,requests,checks=definitions(source)
    out.mkdir(parents=True)
    jobs=[]
    for index,case in enumerate(("bug","pagination","config","cart","tests","dedupe")):
        rotated=VARIANTS[index%3:]+VARIANTS[:index%3]
        oracle=out/"oracles"/(case+".py")
        oracle.parent.mkdir(exist_ok=True)
        oracle.write_text(checks[case],encoding="utf-8")
        for variant in rotated:
            root=out/"projects"/case/variant
            root.mkdir(parents=True)
            for name,content in sources[case].items():
                (root/name).write_text(content,encoding="utf-8")
            prompt="\n".join(name+" — "+goal for name,goal in requests[case])
            jobs.append(dict(case=case,variant=variant,workspace=str(root.relative_to(out)),
                             prompt=prompt,oracle=str(oracle.relative_to(out)),
                             oracle_sha256=hashlib.sha256(oracle.read_bytes()).hexdigest(),
                             source_hashes={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in sources[case]}))
    manifest=dict(model_runs_started=0,phase="English screening fixtures only",
                  isolation_verified=False,variants=VARIANTS,jobs=jobs,
                  required_before_live=["approved budget","verified variant instructions and skill isolation",
                                        "working sandbox","frozen independent checks","record all retries and child usage"])
    (out/"plan.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    return manifest


def evaluate(job,base):
    """Check a disposable copy so mutation oracles cannot alter the candidate."""
    import tempfile
    import sys
    if __package__:
        from .verify import verify
    else:
        from verify import verify
    base=Path(base).resolve()
    oracle=(base/job["oracle"]).resolve()
    if not oracle.is_relative_to(base):
        raise ValueError("Oracle path escapes the benchmark.")
    script=oracle.read_bytes()
    if hashlib.sha256(script).hexdigest()!=job["oracle_sha256"]:
        raise ValueError("Independent oracle changed after preparation.")
    workspace=(base/job["workspace"]).resolve()
    if not workspace.is_relative_to(base):
        raise ValueError("Workspace path escapes the benchmark.")
    with tempfile.TemporaryDirectory(prefix="orqen-oracle-") as folder:
        snapshot=Path(folder)
        for name in job["source_hashes"]:
            if Path(name).is_absolute() or ".." in Path(name).parts:
                raise ValueError("Invalid candidate file path.")
            file=(workspace/name).resolve()
            if not file.is_relative_to(workspace) or not file.is_file() or file.stat().st_size>128*1024:
                return dict(status="failed",exit_code=1,reason="Required candidate file missing or invalid.")
            dest=snapshot/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(file.read_bytes())
        result=verify(snapshot,[sys.executable,"-B","-c",script.decode("utf-8")],timeout=20)
        result.pop("command",None)
        result["oracle_sha256"]=job["oracle_sha256"]
        result["candidate_modified_by_oracle"]=False
        return result

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    try:
        value=prepare(Path(__file__).resolve().parent.parent,args.out)
        print(json.dumps(dict(jobs=len(value["jobs"]),model_runs_started=0,plan=str(args.out/"plan.json"))))
    except (OSError,ValueError) as error:
        parser.exit(1,str(error)+"\n")
