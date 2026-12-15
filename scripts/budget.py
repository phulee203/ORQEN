"""Per-session limits. Mutate cfg inside Session's board writer before dispatch.

The board stores pending reservations and completed receipts together. Replacing a
reservation with its receipt in one save keeps recovery from counting it twice.
"""
from datetime import datetime, timezone
import secrets


ROLES = ('plan', 'work', 'review')


class Exhausted(ValueError):
    """The scheduler must stop dispatching until settings or usage change."""


def _choice(value, models):
    if not isinstance(value, dict):
        raise ValueError('Thiết lập vai trò không hợp lệ.')
    model, effort = value.get('model', ''), value.get('effort', '')
    if not isinstance(model, str) or (model and model not in models):
        raise ValueError('Codex CLI không có model đã chọn. Chọn lại hoặc dùng mặc định.')
    if not isinstance(effort, str) or (effort and effort not in models.get(model, [])):
        raise ValueError('Model không hỗ trợ mức suy luận đã chọn.')
    return dict(model=model, effort=effort)


def configure(cfg, payload, models):
    """Accept limits and role choices only. Keep existing accounting server-side."""
    settings = payload.get('budget', {})
    if not isinstance(settings, dict):
        raise ValueError('Thiết lập ngân sách không hợp lệ.')
    ledger = cfg.get('budget', {})
    maximum = settings.get('maxTurns', ledger.get('maxTurns', 0))
    threshold = settings.get('tokenLimit', ledger.get('tokenLimit', 0))
    if any(type(n) is not int or n < 0 for n in (maximum, threshold)):
        raise ValueError('Hạn mức phải là số nguyên không âm. Nhập 0 để bỏ giới hạn.')
    updates = settings.get('roles', {})
    if not isinstance(updates, dict) or any(name not in ROLES for name in updates):
        raise ValueError('Thiết lập vai trò không hợp lệ.')
    roles = dict(ledger.get('roles', {}))
    for role, value in updates.items():
        roles[role] = _choice(value, models)
    cfg['budget'] = dict(ledger, maxTurns=maximum, tokenLimit=threshold, roles=roles)


def _tokens(usage):
    # Cached input and reasoning output are already part of their respective totals.
    return usage.get('input', 0) + usage.get('output', 0)


def summary(cfg, jobs=()):
    ledger = cfg.get('budget', {})
    maximum = ledger.get('maxTurns', 0)
    threshold = ledger.get('tokenLimit', 0)
    receipts = cfg.get('turns', [])
    used = len(receipts)
    reserved = len(ledger.get('reservations', {}))
    remaining = max(0, maximum - used - reserved) if maximum else None
    tokens = _tokens(cfg.get('usage', {})) + sum(_tokens(j.usage) for j in jobs)
    unknown = sum(not row.get('usageKnown', _tokens(row.get('usage', {}))) for row in receipts)
    reason = ''
    if remaining == 0:
        reason = 'Đã hết số lượt cho phép.'
    elif threshold and tokens >= threshold:
        reason = 'Đã đạt ngưỡng token.'
    elif threshold and unknown:
        reason = 'Chưa biết tổng token. Tắt ngưỡng token nếu muốn tiếp tục.'
    roles = {name: ledger.get('roles', {}).get(name, dict(model='', effort='')) for name in ROLES}
    return dict(maxTurns=maximum, tokenLimit=threshold, roles=roles, usedTurns=used, reserved=reserved,
                tokens=tokens, unknown=unknown, remainingTurns=0 if reason else remaining, reason=reason)


def _now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def reserve(cfg, job, models, jobs=()):
    state = summary(cfg, jobs)
    if state['reason']:
        raise Exhausted(state['reason'])
    role = {'chat': 'work', 'replan': 'plan'}.get(job.mode, job.mode)
    try:
        choice = _choice(state['roles'][role], models)
    except ValueError as exc:
        raise Exhausted(str(exc)) from exc
    job.requested_model = choice['model']
    job.requested_effort = choice['effort']
    pending = cfg.setdefault('budget', {}).setdefault('reservations', {})
    job.reservation = secrets.token_hex(12)
    pending[job.reservation] = dict(task=job.task, mode=job.mode, agent=job.agent,
                                    started=job.started or _now(), requestedModel=job.requested_model,
                                    requestedEffort=job.requested_effort)


def finish(cfg, job, receipt):
    reservation = cfg['budget']['reservations'].pop(job.reservation)
    known = all(type(job.usage.get(k)) is int and job.usage[k] >= 0 for k in ('input', 'output'))
    usage = {k: job.usage.get(k, 0) if known else 0 for k in ('input', 'output', 'cached')}
    total = cfg.setdefault('usage', {})
    for key, value in usage.items():
        total[key] = total.get(key, 0) + value
    reservation.update(receipt)
    reservation.update(usageKnown=known, usage=usage, model=job.model, effort=job.effort)
    cfg.setdefault('turns', []).append(reservation)


def recover(cfg):
    """Consume orphaned reservations once. A lost response could have cost a turn."""
    pending = cfg.get('budget', {}).pop('reservations', {})
    for entry in pending.values():
        entry.update(ended=_now(), model='', effort='', interrupted=True, error=True,
                     usageKnown=False, usage=dict(input=0, output=0, cached=0), commands=0, failedCommands=0)
        cfg.setdefault('turns', []).append(entry)
