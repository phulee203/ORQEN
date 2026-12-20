"""Small deterministic helpers for explicit review criteria."""
import re


def criteria(text):
    """Return a conservative, lossless checklist from clearly separated clauses."""
    if not isinstance(text, str):
        return []
    lines = []
    for line in text.splitlines():
        line = re.sub(r'^\s*(?:[-*•]|\d+[.)])\s*', '', line).strip()
        if line.rstrip(':').casefold() in {'song song', 'parallel', 'yêu cầu', 'requirements'}:
            continue
        if line:
            lines.append(line)
    result = []
    for line in lines:
        # Split only at sentence boundaries and semicolons; conjunctions can
        # carry thresholds, exceptions, or shared constraints.
        parts = re.split(r';\s*|(?<=[.!?])\s+(?=[A-ZÀ-Ỵ0-9])', line)
        result.extend(part.strip() for part in parts if part.strip())
    if not result and text.strip():
        result = [text.strip()]
    if len(result) > 24 or any(len(item) > 2000 for item in result):
        result = [text.strip()]
    return [dict(id=f'C{i}', text=item) for i, item in enumerate(result, 1)]


def build(explicit, fallback):
    """Normalize explicit plan criteria, or derive a conservative fallback from the brief."""
    if explicit is None:
        result = criteria(fallback)
        if result:
            return result
        explicit = [fallback]
    elif isinstance(explicit, list) and all(isinstance(row, dict) for row in explicit):
        explicit = [row.get('text') for row in explicit]
    if (not isinstance(explicit, list) or not 1 <= len(explicit) <= 24
            or any(not isinstance(item, str) or not item.strip() or len(item) > 2000 for item in explicit)):
        raise ValueError('Cần từ 1 đến 24 tiêu chí nghiệm thu rõ ràng.')
    values = [item.strip() for item in explicit]
    if len({item.casefold() for item in values}) != len(values):
        raise ValueError('Tiêu chí nghiệm thu bị lặp.')
    return [dict(id=f'C{i}', text=item) for i, item in enumerate(values, 1)]


def validate(result, expected):
    """Require a concrete, passing response for every named criterion."""
    if not isinstance(result, dict) or not isinstance(result.get('criteria'), list):
        return False, ['Reviewer chưa trả checklist có bằng chứng.']
    wanted = {row['id'] for row in expected}
    received = {}
    duplicate = False
    for row in result['criteria']:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str):
            continue
        duplicate = duplicate or row['id'] in received
        received[row['id']] = row
    failures = []
    for criterion in expected:
        row = received.get(criterion['id'])
        evidence = row.get('evidence', '').strip() if row and isinstance(row.get('evidence'), str) else ''
        if not row or row.get('status') != 'pass' or len(evidence) < 8:
            failures.append(criterion['id'] + ': ' + criterion['text'])
    if set(received) != wanted or duplicate or len(result['criteria']) != len(expected):
        failures.append('Checklist không khớp các tiêu chí cần kiểm tra.')
    return not failures, failures
