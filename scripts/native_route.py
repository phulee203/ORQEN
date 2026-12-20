"""Print offline routing JSON. Never executes the proposed work."""
import argparse
import json
import sys
from pathlib import Path
if __package__:
    from . import engine
else:
    import engine

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal")
    parser.add_argument("--workspace", type=Path, help="Opt in to bounded, read-only focused context.")
    parser.add_argument("--write", action="store_true", help="Describe an already authorized write task.")
    parser.add_argument("--agent-limit", type=int, default=4)
    parser.add_argument("--no-delegation", action="store_true")
    parser.add_argument("--max-turns", type=int, default=0)
    parser.add_argument("--token-limit", type=int, default=0)
    args = parser.parse_args()
    try:
        if args.max_turns < 0 or args.token_limit < 0:
            raise ValueError("Budget values must be nonnegative.")
        goal = args.goal if args.goal is not None else sys.stdin.read()
        result = engine.native(goal, dict(write=args.write, agentLimit=args.agent_limit,
            delegationAllowed=not args.no_delegation,
            budget=dict(maxTurns=args.max_turns, tokenLimit=args.token_limit)))
        if args.workspace:
            if not args.workspace.is_dir():
                raise ValueError("Workspace must be an existing directory.")
            remaining = 4800
            for task in result["plan"]:
                location, fragment = engine.auto_planner.focus(args.workspace.resolve(), task["brief"])
                if fragment and len(fragment) <= remaining:
                    task["context"] = dict(location=location, source=fragment)
                    remaining -= len(fragment)
        print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
    except (ValueError, OSError) as error:
        parser.exit(1, str(error) + "\n")

if __name__ == "__main__":
    main()
