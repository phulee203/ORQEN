"""Compare recorded benchmark attempts. This command never invokes a model."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median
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
        grouped[variant].append((item["case"],usage,accepted,item.get("activation"),check.get("status")))
    sets=[Counter(row[0] for row in rows) for rows in grouped.values()]
    if not sets[0] or any(value!=sets[0] for value in sets[1:]):
        raise ValueError("Variants must contain the same cases and attempt counts.")
    summary={}
    for variant,rows in grouped.items():
        complete=all(usage["usage_complete"] for _,usage,_,_,_ in rows)
        accepted=sum(ok for _,_,ok,_,_ in rows)
        tokens=sum(usage["recorded_total_tokens"] for _,usage,_,_,_ in rows) if complete else None
        reads=[row[3] for row in rows]
        read_records=all(isinstance(item,dict) and "expected" in item and isinstance(item.get("observed"),list) for item in reads)
        read_complete=read_records and all(item.get("observation_complete") is True for item in reads)
        read_stats=None
        if read_records:
            known=[item for item in reads if item.get("observation_complete") is True]
            expected=sum(item["expected"] is not None for item in reads)
            observed=sum(item["expected"] is not None and item["expected"] in item["observed"] for item in known)
            unrequested=sum(item["expected"] is None and bool(item["observed"]) for item in known)
            read_stats=dict(expected=expected,observed_expected=observed,unrequested=unrequested,unknown=len(reads)-len(known))
        elapsed=[item.get("elapsed_seconds") for item in records if item.get("variant")==variant]
        elapsed=[value for value in elapsed if type(value) in (int,float) and value>=0]
        def sum_recorded(field):
            values=[item.get(field) for item in records if item.get("variant")==variant]
            return sum(values) if len(values)==len(rows) and all(type(value) is int and value>=0 for value in values) else None
        tool_calls=[usage["completed_tool_calls"] for _,usage,_,_,_ in rows]
        agent_bytes=[usage["agent_message_bytes"] for _,usage,_,_,_ in rows]
        command_bytes=[usage["command_output_bytes"] for _,usage,_,_,_ in rows]
        statuses=dict(Counter(status or "unknown" for *_,status in rows))
        summary[variant]=dict(skill_read_telemetry_complete=read_complete,skill_read_counts=read_stats,attempts=len(rows),accepted_from_supplied_checks=accepted,
                              check_status_counts=statuses,usage_complete=complete,total_tokens=tokens,
                              completed_turns=sum(usage["completed_turns"] for _,usage,_,_,_ in rows),
                              completed_tool_calls=sum(tool_calls) if all(type(value) is int for value in tool_calls) else None,
                              agent_message_bytes=sum(agent_bytes) if all(type(value) is int for value in agent_bytes) else None,
                              command_output_bytes=sum(command_bytes) if all(type(value) is int for value in command_bytes) else None,
                              event_log_bytes=sum_recorded("event_log_bytes"),stderr_bytes=sum_recorded("stderr_bytes"),
                              elapsed_seconds_total=round(sum(elapsed),3) if len(elapsed)==len(rows) else None,
                              elapsed_seconds_median=round(median(elapsed),3) if len(elapsed)==len(rows) else None,
                              model_calls=None,user_interventions=None,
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
