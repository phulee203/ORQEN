"""Compare recorded benchmark attempts. This command never invokes a model."""
import argparse
from collections import Counter
import json
from pathlib import Path
if __package__:
    from . import measurement
else:
    import measurement

VARIANTS=("baseline","v4","v5")

def report(records,base):
    base=Path(base)
    grouped={name:[] for name in VARIANTS}
    for item in records:
        variant=item.get("variant")
        if variant not in grouped or not isinstance(item.get("case"),str) or not item["case"]:
            raise ValueError("Each attempt requires a case and baseline, v4 or v5 variant.")
        log=base/item["events"]
        receipt=base/item["check_receipt"]
        with log.open(encoding="utf-8-sig") as file:
            usage=measurement.summarize(json.loads(line) for line in file if line.strip())
        check=json.loads(receipt.read_text(encoding="utf-8-sig"))
        accepted=check.get("status")=="passed" and type(check.get("exit_code")) is int and check["exit_code"]==0
        grouped[variant].append((item["case"],usage,accepted))
    sets=[Counter(row[0] for row in rows) for rows in grouped.values()]
    if not sets[0] or any(value!=sets[0] for value in sets[1:]):
        raise ValueError("Variants must contain the same cases and attempt counts.")
    summary={}
    for variant,rows in grouped.items():
        complete=all(usage["usage_complete"] for _,usage,_ in rows)
        accepted=sum(ok for _,_,ok in rows)
        tokens=sum(usage["recorded_total_tokens"] for _,usage,_ in rows) if complete else None
        summary[variant]=dict(attempts=len(rows),accepted_from_supplied_checks=accepted,
                              usage_complete=complete,total_tokens=tokens,
                              tokens_per_accepted=tokens/accepted if complete and accepted else None)
    return dict(variants=summary,note="All attempts contribute cost, including failures. Acceptance comes from supplied check receipts. This report does not establish isolation, independent oracles or statistical confidence.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    args=parser.parse_args()
    try:
        records=json.loads(args.manifest.read_text(encoding="utf-8-sig"))
        print(json.dumps(report(records,args.manifest.resolve().parent),indent=2))
    except (OSError,ValueError,KeyError) as error:
        parser.exit(1,str(error)+"\n")
if __name__=="__main__":
    main()
