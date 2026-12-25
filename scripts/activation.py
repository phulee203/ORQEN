"""Read-only activation diagnostics. Discovery is not proof of model adherence."""
import json
import os
from pathlib import Path
import subprocess

if __package__:
    from . import install, codex_client, session_cost
else:
    import install, codex_client, session_cost


def audit(workspace, home=None, codex=None, probe=False, thread=None):
    home = Path(home or Path.home())
    codex = Path(codex or os.environ.get('CODEX_HOME', home / '.codex'))
    workspace = Path(workspace).resolve(strict=True)
    if not workspace.is_dir():
        raise ValueError('Workspace must be a directory.')
    diagnostic = install.diagnostic(home, codex)
    target = home / '.agents/skills/orqen/SKILL.md'
    valid_skill = target.is_file() and 'name: orqen' in target.read_text(encoding='utf-8-sig').splitlines()[:12]
    global_file = codex / 'AGENTS.md'
    valid_trigger = install.activation_block_valid(global_file)
    configured = (diagnostic['installed'] and target.is_file()
                  and valid_skill and valid_trigger and not diagnostic['override_present']
                  and not diagnostic['duplicate_registration'])
    instructions = []
    for parent in reversed((workspace, *workspace.parents)):
        for name in ('AGENTS.md', 'AGENTS.override.md'):
            path = parent / name
            if path.is_file():
                instructions.append(dict(path=str(path), override=name.endswith('override.md')))
    result = dict(schema='orqen.activation.v1', configured=configured,
                  installation=diagnostic, project_instructions=instructions,
                  discovery='not_run', observed_skill_read=False,
                  activation_verified=False, model_calls_started=0,
                  next_step='Open a fresh Codex chat in this project. If the skill is not selected, prefix the task with $orqen.')
    result['issues'] = [name for name,condition in (
        ('missing_managed_installation', not diagnostic['installed']),
        ('missing_or_invalid_skill', not valid_skill), ('missing_or_modified_trigger', not valid_trigger),
        ('global_override', diagnostic['override_present']), ('duplicate_skill',diagnostic['duplicate_registration']),
        ('project_override_requires_review', any(r['override'] for r in instructions))) if condition]
    if probe:
        binary = codex_client.executable()
        if not binary:
            result['discovery'] = 'unavailable'
        else:
            try:
                run = subprocess.run([binary, 'debug', 'prompt-input', 'Fix a small bug and run its tests.'],
                                     cwd=workspace, capture_output=True, timeout=45, encoding='utf8', errors='replace')
                if run.returncode or len(run.stdout) > 8 * 1024 * 1024:
                    result['discovery'] = 'failed'
                else:
                    prompt = json.dumps(json.loads(run.stdout), ensure_ascii=False)
                    normalized = prompt.replace('\\\\', '/').replace('\\', '/').lower()
                    result['discovery'] = 'present' if '/orqen/skill.md' in normalized else 'absent'
                    result['trigger_present'] = install.START in prompt and 'use the orqen skill' in prompt.lower()
            except (OSError, ValueError, subprocess.TimeoutExpired):
                result['discovery'] = 'unavailable'
    if thread:
        # Only a matching host tool-call/output pair containing the skill body is
        # evidence of a read. User text, catalog entries and commands alone are not.
        calls = set()
        expected = {str(path).replace('\\', '/').lower() for path in (target.absolute(),target.resolve())}
        for path in session_cost.session_files(thread):
            with path.open(encoding='utf8') as file:
                for line in file:
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    payload = row.get('payload', {})
                    if row.get('type') != 'response_item' or not isinstance(payload, dict):
                        continue
                    kind = payload.get('type')
                    if kind in ('function_call','custom_tool_call'):
                        args = str(payload.get('arguments', payload.get('input',''))).replace('\\\\', '/').replace('\\', '/').lower()
                        if any(path in args for path in expected):
                            calls.add(payload.get('call_id'))
                    if kind in ('function_call_output','custom_tool_call_output') and payload.get('call_id') in calls:
                        output = str(payload.get('output', ''))
                        if '# ORQEN' in output and 'name: orqen' in output:
                            result['observed_skill_read'] = True
        result['observation_scope'] = 'Matching skill read in the selected host log; not proof of automatic selection, application or cross-machine behavior.'
    return result
