"""Build schema-valid reviewer answers from the criteria in the actual prompt."""
import json


def response(job, verdict='accept', report='Reviewed the exact proposed result.'):
    marker = '\n\nProject context in JSON\n'
    if marker not in job.prompt:
        raise AssertionError('Review prompt is missing its structured criteria.')
    context, _ = json.JSONDecoder().raw_decode(job.prompt.split(marker, 1)[1].lstrip())
    criteria = context.get('acceptance_criteria', [])
    return dict(verdict=verdict, report=report, criteria=[
        dict(id=row['id'], status='pass', evidence='Observed the requested behavior in the checked-out files: '
             + row['text'][:120]) for row in criteria])
