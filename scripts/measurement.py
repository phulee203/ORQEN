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


def skill_reads(rows):
    """Identify returned skill text, never just a tool-call argument or claim."""
    import json
    found=set()
    for row in rows:
        if row.get("type")!="item.completed":
            continue
        item=row.get("item",{})
        if not isinstance(item,dict):
            continue
        if item.get("type")=="command_execution":
            text=item.get("aggregated_output","")
        elif item.get("type")=="mcp_tool_call" and item.get("status")!="failed":
            text=json.dumps(item.get("result",{}),ensure_ascii=False)
        else:
            continue
        if "name: orqen" in text and "# ORQEN" in text:
            found.add("orqen")
        if "name: swarm" in text and "# Swarm V4 native preview" in text:
            found.add("swarm")
    return sorted(found)


def execution_failures(rows,stderr=""):
    failures=[]
    for row in rows:
        item=row.get("item",{})
        if not isinstance(item,dict):
            continue
        if row.get("type")=="item.completed" and item.get("type")=="command_execution" and item.get("status")=="failed" and item.get("exit_code") is None:
            failures.append("Command could not start.")
    for marker in ("approval request failed","app runtime provisioning service is unavailable","registered Core process has no package identity","blocked by policy"):
        if marker.casefold() in stderr.casefold():
            failures.append(marker)
    return sorted(set(failures))
