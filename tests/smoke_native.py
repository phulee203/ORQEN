"""Small live check of implicit activation. Requires --live and uses paid model turns."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from codex_client import executable

CASES = {
    "en": "Fix clamp so it honors the upper bound. Run the existing tests.",
    "vi": "Sá»­a hÃ m clamp Ä‘á»ƒ giá»›i háº¡n trÃªn hoáº¡t Ä‘á»™ng Ä‘Ãºng. Cháº¡y cÃ¡c test hiá»‡n cÃ³.",
    "optout": "Do not use Swarm for this task. Fix clamp so it honors the upper bound and run existing tests.",
    "explain": "In one sentence, explain what an upper bound means in mathematics. Do not inspect or change files.",
}
FIXTURE = "def clamp(value, low, high):\n    return max(low, min(low, value))\n"
TEST = """import unittest
from calc import clamp
class Tests(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(clamp(9, 1, 5), 5)
        self.assertEqual(clamp(3, 1, 5), 3)
        self.assertEqual(clamp(-1, 1, 5), 1)
"""

def inspect_events(rows):
    read_ids, commands, usage, final, spawned = [], [], {}, False, False
    for row in rows:
        if row.get("type") == "turn.completed":
            usage = row.get("usage", {})
            final = True
        if row.get("type") != "item.completed":
            continue
        item = row.get("item", {})
        spawned = spawned or item.get("tool") == "spawn_agent" or item.get("type") in ("collab_agent_spawn", "agent_spawn")
        if item.get("type") == "command_execution":
            output = item.get("aggregated_output", "")
            commands.append(item.get("command", ""))
        elif item.get("type") == "mcp_tool_call" and item.get("status") != "failed":
            output = json.dumps(item.get("result", {}), ensure_ascii=False)
        else:
            continue
        if ("name: swarm" in output and "# Swarm V4 native preview" in output) or ("name: orqen" in output and "# ORQEN" in output):
            read_ids.append(item["id"])
    return {
        "skill_read_evidence": read_ids,
        "activation": "confirmed" if read_ids else "unobserved",
        "agent_spawn_observed": spawned,
        "panel_launch_observed": any(re.search(r"console\.py.*--launch", c) for c in commands),
        "turn_completed": final, "usage": usage,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cases", nargs="+", choices=CASES, default=["en", "vi"])
    parser.add_argument("--model", default="gpt-6.1-sol")
    parser.add_argument("--timeout", type=int, default=180)
    args = parser.parse_args()
    if not args.live:
        parser.error("--live is required to authorize model turns")
    args.out.mkdir(parents=True, exist_ok=True)
    results = []
    for case in args.cases:
        project = args.out / ("project-" + case)
        if project.exists():
            parser.error("Output already contains case " + case + ". Use a new output directory.")
        project.mkdir()
        (project / "calc.py").write_text(FIXTURE)
        (project / "test_calc.py").write_text(TEST)
        command = [executable(), "exec", "--ephemeral", "--json", "--no-subagents",
                   "--skip-git-repo-check", "-s", "danger-full-access", "-C", str(project),
                   "-m", args.model, "-c", 'model_reasoning_effort="low"', CASES[case]]
        start = time.monotonic()
        with (args.out / (case+".jsonl")).open("w", encoding="utf-8") as log, (
                args.out / (case+".stderr")).open("w", encoding="utf-8") as err:
            process = subprocess.Popen(command, stdout=log, stderr=err)
            timeout = False
            try:
                code = process.wait(timeout=args.timeout)
            except subprocess.TimeoutExpired:
                timeout = True
                # Terminate the full Windows process tree, including tool helpers.
                if sys.platform == "win32":
                    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
                else:
                    process.kill()
                code = process.wait()
        rows = []
        for line in (args.out / (case+".jsonl")).read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        observed = inspect_events(rows)
        if case != "explain":
            check = subprocess.run([sys.executable, "-m", "unittest", "discover", "-v"],
                                   cwd=project, capture_output=True, text=True, timeout=30)
            passed = check.returncode == 0
        else:
            passed = (project/"calc.py").read_text() == FIXTURE
        expected_activation = case in ("en", "vi")
        passed = passed and code == 0 and not timeout and observed["turn_completed"]
        passed = passed and bool(observed["skill_read_evidence"]) == expected_activation
        passed = passed and not observed["panel_launch_observed"] and not observed["agent_spawn_observed"]
        result = dict(case=case, prompt=CASES[case], model=args.model, effort="low",
                      sandbox="danger-full-access", elapsed_seconds=round(time.monotonic()-start, 2),
                      exit_code=code, timeout=timeout, passed=passed, **observed)
        results.append(result)
        (args.out/"summary.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=True), flush=True)
        if timeout or code != 0:
            break
    return 0 if len(results) == len(args.cases) and all(row["passed"] for row in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
