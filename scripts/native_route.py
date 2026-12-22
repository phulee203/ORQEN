"""Print offline routing JSON. Never executes the proposed work."""
import argparse
import hashlib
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
            # References live only in this plan result; do not reuse them across turns.
            seen_context = {}
            for index, task in enumerate(result["plan"]):
                packet = engine.auto_context.context(args.workspace.resolve(), task["brief"], remaining)
                unique = []
                for fragment in packet["fragments"]:
                    owner = task.get("owner")
                    if owner is None:
                        unique.append(fragment)
                        continue
                    content_id = hashlib.sha256(fragment["source"].encode("utf-8")).hexdigest()
                    key = (owner, content_id)
                    if key in seen_context:
                        source_task, location = seen_context[key]
                        task.setdefault("contextRefs", []).append(
                            dict(task=source_task, location=location, contentId=content_id))
                    else:
                        fragment["contentId"] = content_id
                        seen_context[key] = (index, fragment["location"])
                        unique.append(fragment)
                if unique:
                    task["context"] = unique[0]
                    if len(unique) > 1:
                        task["contextFragments"] = unique[1:]
                    remaining -= sum(len(item["source"]) for item in unique)
                task["contextIncomplete"] = packet["incomplete"]
                task["expandContext"] = packet["expand"]
        print(json.dumps(result, ensure_ascii=True, separators=(",", ":")))
    except (ValueError, OSError) as error:
        parser.exit(1, str(error) + "\n")

if __name__ == "__main__":
    main()
