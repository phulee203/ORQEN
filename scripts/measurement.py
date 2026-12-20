"""Summarize recorded CLI token usage without estimating missing data."""
def summarize(rows):
    totals=dict(input_tokens=0,cached_input_tokens=0,output_tokens=0)
    turns=0
    spawned=False
    missing=False
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("Usage events must be JSON objects.")
        item=row.get("item",{})
        item=item if isinstance(item,dict) else {}
        tool=item.get("tool","")
        kind=item.get("type","")
        if (isinstance(tool,str) and tool.endswith("spawn_agent")) or (isinstance(kind,str) and (kind.startswith("collab_") or kind=="agent_spawn")):
            spawned=True
        if row.get("type")!="turn.completed":
            continue
        turns+=1
        usage=row.get("usage",{})
        usage=usage if isinstance(usage,dict) else {}
        for key in totals:
            value=usage.get(key)
            if type(value) is not int or value<0:
                missing=True
            else:
                totals[key]+=value
        if (type(usage.get("cached_input_tokens")) is int and type(usage.get("input_tokens")) is int
            and usage["cached_input_tokens"]>usage["input_tokens"]):
            raise ValueError("Cached input cannot exceed total input.")
    complete=bool(turns) and not spawned and not missing
    return dict(recorded_usage=totals if turns else None,
                recorded_total_tokens=totals["input_tokens"]+totals["output_tokens"] if turns and not missing else None,
                usage_complete=complete,completed_turns=turns,model_calls=None,
                agent_spawn_observed=spawned,
                note="Cached input is a subset of input. Missing model-call or child-agent telemetry is not inferred.")
