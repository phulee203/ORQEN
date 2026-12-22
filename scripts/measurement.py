"""Summarize recorded CLI telemetry without estimating missing data."""
import json
import re
from pathlib import PurePosixPath

USAGE_KEYS = ("input_tokens", "cached_input_tokens", "output_tokens")
GET_CONTENT = re.compile(r"(?im)(?:^|(?:&&|\|\||[;|])\s*|\n\s*)(Get-Content)\b")
PATH_ARGUMENT = re.compile(
    r"(?i)-(?:LiteralPath|Path)\s+(?:'([^']*)'|\"([^\"]*)\"|([^\s;&|]+))")


def _identity(row, item):
    for source in (row, item):
        for key in ("event_id", "id"):
            value = source.get(key)
            if type(value) in (int, str) and str(value):
                return (row.get("type"), str(value))
    return None


def _turn_identity(row, worker):
    turn = row.get("turn", {})
    turn = turn if isinstance(turn, dict) else {}
    value = row.get("turn_id", turn.get("id"))
    return (str(worker or "parent"), str(value)) if value is not None else None


def _worker(row, item):
    turn = row.get("turn", {})
    turn = turn if isinstance(turn, dict) else {}
    for source in (row, turn, item):
        for key in ("worker_id", "agent_id", "agent_name"):
            value = source.get(key)
            if isinstance(value, (str, int)) and str(value):
                return str(value)
    return None


def _command_text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, (list, tuple)) and all(isinstance(part, (str, int)) for part in value):
        return " ".join(str(part) for part in value)
    return None


def _segments(command):
    if isinstance(command, (list, tuple)):
        if not command:
            return None
        executable = str(command[0]).replace("\\", "/").rsplit("/", 1)[-1].casefold()
        if executable not in ("sh", "bash", "zsh", "fish", "pwsh", "pwsh.exe",
                              "powershell", "powershell.exe", "cmd", "cmd.exe"):
            return 1
        script = None
        for index, part in enumerate(command[1:], 1):
            if isinstance(part, str) and part.casefold() in ("-c", "-lc", "-command", "--command", "/c", "/k"):
                if index < len(command) - 1:
                    script = " ".join(str(value) for value in command[index + 1:])
                break
        if script is None:
            return None
    elif isinstance(command, str):
        script = command
    else:
        return None
    count, active, quote, escaped = 0, False, None, False
    index = 0
    while index < len(script):
        char = script[index]
        if escaped:
            escaped = False
            active = True
            index += 1
            continue
        if quote:
            if char == quote:
                if quote == "'" and index + 1 < len(script) and script[index + 1] == "'":
                    index += 2
                    continue
                quote = None
            elif char == "`" or char == "\\" and quote == '"':
                escaped = True
            index += 1
            continue
        if char in ("'", '"'):
            quote = char
            active = True
            index += 1
            continue
        if char == "`" and index + 1 < len(script):
            escaped = True
            index += 1
            continue
        if script.startswith(("&&", "||"), index):
            if active:
                count += 1
                active = False
            index += 2
            continue
        if char in (";", "|", "\n", "&"):
            if active:
                count += 1
                active = False
            index += 1
            continue
        if not char.isspace():
            active = True
        index += 1
    if quote:
        return None
    return count + int(active)


def _read_targets(command, calls):
    targets = []
    for match in GET_CONTENT.finditer(command):
        end = len(command)
        for separator in (";", "\n", "&&", "||"):
            position = command.find(separator, match.end())
            if position >= 0:
                end = min(end, position)
        argument = PATH_ARGUMENT.search(command, match.end(), end)
        if argument:
            target = next(value for value in argument.groups() if value is not None)
            targets.append(target.replace("\\", "/").casefold())
        calls += 1
    return targets, calls


def _usage(usage):
    values = {}
    missing = []
    for key in USAGE_KEYS:
        value = usage.get(key)
        if type(value) is int and value >= 0:
            values[key] = value
        else:
            missing.append(key)
    if "cached_input_tokens" in values and "input_tokens" in values and values["cached_input_tokens"] > values["input_tokens"]:
        raise ValueError("Cached input cannot exceed total input.")
    return values, missing


def _bucket():
    return dict(totals={key: 0 for key in USAGE_KEYS}, turns=0, missing=0,
                missing_fields=set(), all_input=True, all_cached=True, all_output=True)


def _add_usage(bucket, usage):
    values, missing = _usage(usage if isinstance(usage, dict) else {})
    bucket["turns"] += 1
    bucket["missing"] += bool(missing)
    bucket["missing_fields"].update(missing)
    for key in USAGE_KEYS:
        if key in values:
            bucket["totals"][key] += values[key]
    bucket["all_input"] &= "input_tokens" in values
    bucket["all_cached"] &= "cached_input_tokens" in values
    bucket["all_output"] &= "output_tokens" in values


def _bucket_result(bucket):
    totals = bucket["totals"]
    complete = bucket["turns"] > 0 and bucket["missing"] == 0
    total = totals["input_tokens"] + totals["output_tokens"] if complete else None
    uncached = (totals["input_tokens"] - totals["cached_input_tokens"]
                if bucket["turns"] and bucket["all_input"] and bucket["all_cached"] else None)
    return dict(recorded_usage=totals if bucket["turns"] else None,
                input_tokens=totals["input_tokens"] if bucket["turns"] and bucket["all_input"] else None,
                cached_input_tokens=totals["cached_input_tokens"] if bucket["turns"] and bucket["all_cached"] else None,
                output_tokens=totals["output_tokens"] if bucket["turns"] and bucket["all_output"] else None,
                recorded_total_tokens=total, uncached_input_tokens=uncached,
                missing_usage_turns=bucket["missing"],
                missing_usage_fields=sorted(bucket["missing_fields"]),
                complete=complete)


def summarize(rows):
    parent, workers = _bucket(), _bucket()
    spawned = False
    seen_events, seen_turns, duplicate_ids = set(), set(), 0
    tool_calls = command_calls = mcp_calls = generic_calls = failed_calls = 0
    tool_schema = command_schema = False
    agent_bytes = command_bytes = mcp_bytes = 0
    agent_observed = command_observed = mcp_observed = False
    agent_complete = command_complete = mcp_complete = True
    commands_observed = False
    command_segments = 0
    segments_complete = True
    get_content_calls = 0
    read_targets = []
    read_complete = True
    commands_complete = True
    turns = 0
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Usage events must be JSON objects.")
        item = row.get("item", {})
        item = item if isinstance(item, dict) else {}
        event_id = _identity(row, item)
        if event_id is not None and event_id in seen_events:
            duplicate_ids += 1
            continue
        if event_id is not None:
            seen_events.add(event_id)
        kind = item.get("type", row.get("item_type", ""))
        tool = item.get("tool", "")
        if (isinstance(tool, str) and tool.endswith("spawn_agent") or
                isinstance(kind, str) and (kind.startswith("collab_") or kind == "agent_spawn")):
            spawned = True
        if row.get("type") == "item.completed":
            if kind in ("tool_call", "mcp_tool_call", "command_execution"):
                tool_calls += 1
                tool_schema = True
                if item.get("status") == "failed":
                    failed_calls += 1
                if kind == "command_execution":
                    command_calls += 1
                    command_schema = True
                elif kind == "mcp_tool_call":
                    mcp_calls += 1
                else:
                    generic_calls += 1
            if kind == "agent_message":
                text = item.get("text")
                if isinstance(text, str):
                    agent_bytes += len(text.encode("utf-8"))
                    agent_observed = True
                else:
                    agent_complete = False
            if kind == "command_execution":
                output = item.get("aggregated_output")
                if isinstance(output, str):
                    command_bytes += len(output.encode("utf-8"))
                    command_observed = True
                else:
                    command_complete = False
                command = _command_text(item.get("command"))
                if command is not None:
                    commands_observed = True
                    segments = _segments(item.get("command"))
                    if type(segments) is int:
                        command_segments += segments
                    else:
                        segments_complete = False
                    targets, get_content_calls = _read_targets(command, get_content_calls)
                    read_targets.extend(targets)
                    if len(targets) < len(GET_CONTENT.findall(command)):
                        read_complete = False
                else:
                    commands_complete = False
                    segments_complete = False
                    read_complete = False
            elif kind == "mcp_tool_call":
                result = item.get("result")
                if item.get("status") != "failed" and "result" in item:
                    try:
                        text = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, separators=(",", ":"))
                        mcp_bytes += len(text.encode("utf-8"))
                        mcp_observed = True
                    except (TypeError, ValueError, UnicodeError):
                        mcp_complete = False
                else:
                    mcp_complete = False
        if row.get("type") != "turn.completed":
            continue
        worker = _worker(row, item)
        identity = _turn_identity(row, worker)
        if identity is not None and identity in seen_turns:
            duplicate_ids += 1
            continue
        if identity is not None:
            seen_turns.add(identity)
        if worker is not None:
            spawned = True
        bucket = workers if worker is not None else parent
        turn = row.get("turn", {})
        turn = turn if isinstance(turn, dict) else {}
        usage = row.get("usage", turn.get("usage", {}))
        _add_usage(bucket, usage)
        if worker is None:
            turns += 1
    parent_result = _bucket_result(parent)
    worker_result = _bucket_result(workers)
    usable_total = parent_result["recorded_total_tokens"] if not spawned else None
    output_complete = ((not command_calls or command_complete) and (not mcp_calls or mcp_complete)
                      and not generic_calls) if tool_schema else None
    output_bytes = (command_bytes + mcp_bytes if (command_observed or mcp_observed)
                    and output_complete is True else None)
    read_counts_known = commands_observed and commands_complete and read_complete
    target_counts = {}
    for path in read_targets:
        target_counts[path] = target_counts.get(path, 0) + 1
    repeated = sum(count - 1 for count in target_counts.values()) if read_counts_known else None
    def is_log_name(path):
        name=PurePosixPath(path).name
        return (name.endswith(".log") or bool(re.search(r"(?:^|[_.-])(?:logs?|stderr|stdout|trace)(?:$|[_.-])",name)))
    log_counts = {path: count for path, count in target_counts.items() if is_log_name(path)}
    log_reads = sum(log_counts.values()) if read_counts_known else None
    log_repeats = sum(count - 1 for count in log_counts.values()) if read_counts_known else None
    return dict(recorded_usage=parent_result["recorded_usage"],
                recorded_total_tokens=usable_total, parent_recorded_total_tokens=parent_result["recorded_total_tokens"],
                input_tokens=parent_result["input_tokens"] if not spawned else None,
                cached_input_tokens=parent_result["cached_input_tokens"] if not spawned else None,
                output_tokens=parent_result["output_tokens"] if not spawned else None,
                parent_input_tokens=parent_result["input_tokens"],
                parent_cached_input_tokens=parent_result["cached_input_tokens"],
                parent_output_tokens=parent_result["output_tokens"],
                uncached_input_tokens=parent_result["uncached_input_tokens"] if not spawned else None,
                parent_uncached_input_tokens=parent_result["uncached_input_tokens"],
                usage_complete=parent_result["complete"] and not spawned,
                completed_turns=turns, worker_turns=workers["turns"],
                recorded_worker_usage=worker_result["recorded_usage"],
                worker_usage_complete=False if spawned else True,
                usage_includes_worker_tokens=None if spawned else False,
                model_calls=None, user_interventions=None,
                missing_usage_turns=parent_result["missing_usage_turns"] + worker_result["missing_usage_turns"],
                missing_usage_fields=sorted(set(parent_result["missing_usage_fields"] + worker_result["missing_usage_fields"])),
                completed_tool_calls=tool_calls if tool_schema else None,
                command_execution_calls=command_calls if command_schema else None,
                mcp_tool_calls=mcp_calls if tool_schema else None,
                generic_tool_calls=generic_calls if tool_schema else None, failed_tool_calls=failed_calls if tool_schema else None,
                agent_message_bytes=agent_bytes if agent_observed and agent_complete else None,
                command_output_bytes=command_bytes if command_observed and command_complete else None,
                mcp_result_payload_bytes=mcp_bytes if mcp_observed and mcp_complete else None,
                returned_tool_output_bytes=output_bytes, tool_output_bytes_complete=output_complete,
                get_content_calls=get_content_calls if commands_observed and commands_complete else None,
                unique_files_read=len(target_counts) if read_counts_known else None,
                repeated_file_reads=repeated, log_read_calls=log_reads, potential_log_polls=log_repeats,
                read_telemetry_complete=read_counts_known, duplicate_event_ids=duplicate_ids,
                subcommand_calls=None, usage_aggregation="sum_unique_turn_usage", agent_spawn_observed=spawned,
                subcommand_segments=command_segments if commands_observed and segments_complete else None,
                subcommand_segments_complete=commands_observed and segments_complete,
                note="Token totals use unique turn IDs and observed per-turn usage. Worker inclusion is unknown after agent spawn, so no worker totals are added to parent totals. Shell subcommands are unknown unless separately reported.")


def skill_reads(rows):
    """Return skill names found in tool output that the CLI actually returns."""
    return skill_read_evidence(rows)["observed"]


def skill_read_evidence(rows):
    """Keep opaque tool calls separate from confirmed absence of a skill read."""
    found = set()
    tool_events = 0
    output_complete = True
    completed_turn = False
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Usage events must be JSON objects.")
        if row.get("type") == "turn.completed":
            completed_turn = True
            continue
        if row.get("type") != "item.completed":
            continue
        item = row.get("item", {})
        if not isinstance(item, dict) or item.get("type") not in ("command_execution", "mcp_tool_call", "tool_call"):
            continue
        tool_events += 1
        kind = item.get("type")
        if kind == "command_execution":
            text = item.get("aggregated_output", "")
            if not isinstance(text, str):
                output_complete = False
                continue
        elif kind == "mcp_tool_call" and item.get("status") != "failed" and "result" in item:
            text = json.dumps(item.get("result", {}), ensure_ascii=False)
        else:
            output_complete = False
            continue
        if "name: orqen" in text and "# ORQEN" in text:
            found.add("orqen")
        if "name: swarm" in text and "# Swarm V4 native preview" in text:
            found.add("swarm")
    return dict(observed=sorted(found), complete=output_complete if tool_events else completed_turn)


def execution_failures(rows, stderr=""):
    failures = []
    for row in rows:
        item = row.get("item", {})
        if not isinstance(item, dict):
            continue
        if row.get("type") == "item.completed" and item.get("type") == "command_execution" and item.get("status") == "failed" and item.get("exit_code") is None:
            failures.append("Command could not start.")
    for marker in ("approval request failed", "app runtime provisioning service is unavailable",
                   "registered Core process has no package identity", "blocked by policy"):
        if marker.casefold() in stderr.casefold():
            failures.append(marker)
    return sorted(set(failures))
