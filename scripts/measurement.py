"""Summarize recorded CLI token usage without estimating missing data."""
def summarize(rows):
    totals=dict(input_tokens=0,cached_input_tokens=0,output_tokens=0)
    turns=0
    spawned=False
    missing=False
    completed_tool_calls=0
    tool_call_schema_observed=False
    agent_message_bytes=0
    agent_message_observed=False
    agent_message_complete=True
    command_output_bytes=0
    command_output_observed=False
    command_output_complete=True
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("Usage events must be JSON objects.")
        item=row.get("item",{})
        item=item if isinstance(item,dict) else {}
        tool=item.get("tool","")
        kind=item.get("type","")
        if (isinstance(tool,str) and tool.endswith("spawn_agent")) or (isinstance(kind,str) and (kind.startswith("collab_") or kind=="agent_spawn")):
            spawned=True
        if row.get("type")=="item.completed":
            if kind in ("tool_call","mcp_tool_call","command_execution"):
                completed_tool_calls+=1
                tool_call_schema_observed=True
            if kind=="agent_message":
                text=item.get("text")
                if isinstance(text,str):
                    agent_message_bytes+=len(text.encode("utf-8"))
                    agent_message_observed=True
                else:
                    agent_message_complete=False
            if kind=="command_execution":
                output=item.get("aggregated_output")
                if isinstance(output,str):
                    command_output_bytes+=len(output.encode("utf-8"))
                    command_output_observed=True
                else:
                    command_output_complete=False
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
                completed_tool_calls=completed_tool_calls if tool_call_schema_observed else None,
                agent_message_bytes=agent_message_bytes if agent_message_observed and agent_message_complete else None,
                command_output_bytes=command_output_bytes if command_output_observed and command_output_complete else None,
                user_interventions=None,
                agent_spawn_observed=spawned,
                note="Cached input is a subset of input. Model-call counts and human interventions are not exposed by the recorded CLI events, and missing tool-output bytes are not inferred.")


def skill_reads(rows):
    """Return skill names found in tool output that the CLI actually returns."""
    return skill_read_evidence(rows)["observed"]


def skill_read_evidence(rows):
    """Keep opaque tool calls separate from confirmed absence of a skill read."""
    import json
    found=set()
    tool_events=0
    output_complete=True
    completed_turn=False
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("Usage events must be JSON objects.")
        if row.get("type")=="turn.completed":
            completed_turn=True
            continue
        if row.get("type")!="item.completed":
            continue
        item=row.get("item",{})
        if not isinstance(item,dict):
            continue
        kind=item.get("type")
        if kind not in ("command_execution","mcp_tool_call","tool_call"):
            continue
        tool_events+=1
        if kind=="command_execution":
            text=item.get("aggregated_output","")
            if not isinstance(text,str):
                output_complete=False
                continue
        elif kind=="mcp_tool_call" and item.get("status")!="failed" and "result" in item:
            text=json.dumps(item.get("result",{}),ensure_ascii=False)
        else:
            output_complete=False
            continue
        if "name: orqen" in text and "# ORQEN" in text:
            found.add("orqen")
        if "name: swarm" in text and "# Swarm V4 native preview" in text:
            found.add("swarm")
    return dict(observed=sorted(found),complete=output_complete if tool_events else completed_turn)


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
