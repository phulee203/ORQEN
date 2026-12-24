"""Shared offline decisions for native chat and the optional panel.

Executors retain their own permissions and lifecycle. This module never launches
a model, agent, server or command.
"""
from copy import deepcopy
import re

if __package__:
    from . import router, auto_planner, auto_context
else:
    import router
    import auto_planner
    import auto_context

VERSION = 4

def _initial_plan(goal, payload):
    """Start conservatively. Auto never opts into direct writes."""
    write = payload.get('write', False)
    if type(write) is not bool:
        raise ValueError('Quyền ghi không hợp lệ.')
    text = router.normalize(goal)
    risk = re.search(r'auth|token|login|password|permission|security|migration|payment|billing|deploy|database|secret|review|audit|phan quyen|dang nhap|mat khau|bao mat|thanh toan|kiem toan|ra soat|duyet doc lap', text)
    simple = re.fullmatch(r'(?:fix typo|sua loi chinh ta|sửa lỗi chính tả|replace|thay) ["“]([^"”]+)["”] (?:with|bang|bằng) ["“]([^"”]+)["”] (?:in|trong) (readme(?:[.]vi)?[.]md)', goal.strip(), re.I)
    # Only a literal, independently verifiable README edit may skip code review.
    literal = list(simple.groups()) if simple and write and not risk else None
    brief = goal
    plan = [dict(title=goal.splitlines()[0][:150], brief=brief, owner='agent-1', deps=[],
                 criteria=[brief])]
    if literal:
        plan[0]['scope'] = [literal[2]]
    # Split explicit independent read-only lists only. Do not infer independence from punctuation.
    lines = [line.strip() for line in goal.splitlines() if line.strip()]
    budget = payload.get('budget', {})
    if not isinstance(budget, dict):
        raise ValueError('Ngân sách không hợp lệ.')
    cap = budget.get('maxTurns', 0)
    if (not write and not risk and 3 <= len(lines) <= 5
            and router.normalize(lines[0]).rstrip(':') in ('song song', 'parallel')
            and all(line.startswith('- ') and len(line) > 2 for line in lines[1:])
            and type(cap) is int and (not cap or cap >= len(lines)-1)
            and not budget.get('tokenLimit')):
        plan = [dict(title=line[2:152], brief=line[2:], owner=f'agent-{i}', deps=[], readOnly=True,
                     criteria=[line[2:]])
                for i, line in enumerate(lines[1:], 1)]
    if len(plan) == 1 and not literal:
        plan = auto_planner.divide(goal, write, budget, risk) or plan
    opts = dict(goal=goal, parallel=len({t['owner'] for t in plan}), plan=plan, write=write, mode='isolated' if write else 'readonly',
                autoReview=bool(write or risk), autoRepair=False, budget=payload.get('budget', {}),
                route=dict(version=VERSION, literal=literal, risk=bool(risk),
                           reason='Một worker, không gọi planner. ' + (
                               'Đối chiếu trực tiếp với Git.' if literal else
                               'Duyệt độc lập.' if write or risk else 'Chỉ đọc, trả kết quả để bạn xem.')))
    if len(plan) == 1 and len(plan[0].get('scope', [])) > 1:
        opts['route'].update(grouped=True, reason='Hai tệp liên quan, một worker và một lượt duyệt chung.')
    if len(plan) > 1:
        parallel = opts['parallel']
        reason = (f'{len(plan)} việc theo thứ tự phụ thuộc, một agent.' if parallel == 1 else
                  f'{parallel} agent chạy song song trên các phần việc riêng.')
        opts['route'].update(split=True, reason=reason)
    return opts


def capabilities(payload):
    allowed = payload.get("delegationAllowed", True)
    cap = payload.get("agentLimit", 4)
    if type(allowed) is not bool or type(cap) is not int or not 1 <= cap <= 4:
        raise ValueError("delegationAllowed must be boolean and agentLimit must be 1..4.")
    return cap if allowed else 1

def decide(goal, payload):
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("A nonempty goal is required.")
    if not isinstance(payload, dict):
        raise ValueError("Options must be an object.")
    payload = deepcopy(payload)
    cap = capabilities(payload)
    budget = payload.get("budget", {})
    if not isinstance(budget, dict) or any(type(budget.get(k, 0)) is not int or budget.get(k, 0) < 0
                                          for k in ("maxTurns", "tokenLimit")):
        raise ValueError("Budget limits must be nonnegative integers.")
    opts = _initial_plan(goal, payload)
    scope_owners = {}
    for task in opts["plan"]:
        scopes = [name.casefold() for name in task.get("scope", [])]
        shared = next((scope_owners[name] for name in scopes if name in scope_owners), None)
        if shared:
            old = task["owner"]
            for other in opts["plan"]:
                if other["owner"] == old:
                    other["owner"] = shared
            scope_owners = {key: shared if value == old else value for key, value in scope_owners.items()}
        for name in scopes:
            scope_owners[name] = task["owner"]
    # Keep a named implementation and its matching tests in one execution scope.
    groups = {}
    for index, task in enumerate(opts["plan"]):
        for path in task.get("scope", []):
            name = path.replace("\\", "/").rsplit("/", 1)[-1].casefold()
            is_test = name.startswith("test_") or ".test." in name or ".spec." in name
            key = re.sub(r"^test_", "", name)
            key = key.replace(".test.", ".").replace(".spec.", ".")
            groups.setdefault(key, []).append((index, is_test))
    for rows in groups.values():
        production = [i for i, test in rows if not test]
        tests = [i for i, test in rows if test]
        if not production or not tests:
            continue
        source = min(production)
        owner = opts["plan"][source]["owner"]
        for target in tests:
            old = opts["plan"][target]["owner"]
            for task in opts["plan"]:
                if task["owner"] == old:
                    task["owner"] = owner
            if source < target and source + 1 not in opts["plan"][target]["deps"]:
                opts["plan"][target]["deps"].append(source + 1)
    owners = list(dict.fromkeys(task["owner"] for task in opts["plan"]))
    mapping = {name: "agent-" + str(index % cap + 1) for index, name in enumerate(owners)}
    for task in opts["plan"]:
        task["owner"] = mapping[task["owner"]]
    original_parallel = opts["parallel"]
    opts["parallel"] = len(set(mapping.values()))
    if opts["parallel"] < original_parallel:
        opts["route"].update(collocated=True, reason="Các phần việc liên quan dùng chung agent; giữ phạm vi và kiểm thử.")
    opts["route"].update(version=VERSION, agentLimit=cap,
                         delegationAllowed=payload.get("delegationAllowed", True))
    if len(owners) > cap:
        opts["route"]["reason"] = "Giới hạn số agent theo môi trường. Giữ nguyên nhiệm vụ và phụ thuộc."
    return opts

def planning_limit(opts, route, remaining):
    cap = route.get("agentLimit", 4)
    if not route.get("delegationAllowed", True) or cap == 1:
        return 0
    return max(0, min(cap, auto_planner.planner_limit(opts, route, remaining)))

def native(goal, payload):
    """Compact native view. Host permissions always constrain actual execution."""
    opts = decide(goal, payload)
    route = opts["route"]
    budget = opts["budget"]
    turns = budget.get("maxTurns", 0) or None
    plan = []
    for task in opts["plan"]:
        row = {key: task[key] for key in ("brief", "owner", "deps", "scope") if key in task}
        if task.get("criteria") and task["criteria"] != [task["brief"]]:
            row["criteria"] = task["criteria"]
        selected = auto_context.skills(task["brief"])
        row["skill"] = selected[0][0] if selected else "general"
        if len(selected) > 1:
            row["skills"] = [item[0] for item in selected]
        plan.append(row)
    return dict(version=VERSION, workers=opts["parallel"],
                execution="current-chat", write=opts["write"],
                plan=plan, risk=route["risk"],
                review="local-literal-check-then-escalate" if route.get("literal") else
                       "candidate-evidence-required" if opts["autoReview"] else "targeted-checks",
                **({"literal_check":route["literal"]} if route.get("literal") else {}),
                planner_limit=planning_limit(opts, route, turns),
                model="inherit", budget=budget, reason=route["reason"])
