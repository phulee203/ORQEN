"""Verify a requested literal README edit at two immutable Git commits."""
if __package__:
    from . import integration, isolation, router
else:
    import integration, isolation, router


def check(workspace, before, after, old, new, name):
    if name not in ('README.md','README.vi.md') or not old or old==new:
        raise ValueError('Provide a nonempty literal change in README.md or README.vi.md.')
    isolation.oid(before); isolation.oid(after)
    candidate=integration._changes(workspace,before,after)
    candidate.update(base=before,commit=after,excluded=[])
    cfg=dict(route=dict(literal=[old,new,name]),git=dict(root=str(workspace)))
    passed=router.verified_literal(cfg,dict(id='T1',revision=1),candidate)
    return dict(status='passed' if passed else 'unverified',
                review_required=not passed,model_calls_started=0,
                scope='Only the exact requested single README substitution between these commits. Git application still needs approval.')
