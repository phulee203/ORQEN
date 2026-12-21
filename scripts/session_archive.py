"""Remove completed dashboard conversation and report records."""
import shutil
from pathlib import Path
if __package__:
    from . import board
else:
    import board

def delete_record(run_id, workspace, *, current_id=None):
    if not isinstance(run_id, str) or current_id == run_id:
        raise ValueError('Close or switch away from this session before deleting its record.')
    path=board.directory(run_id)
    if path.is_symlink() or path.resolve().parent != board.ROOT.resolve():
        raise ValueError('Session record path is unsafe.')
    selected=Path(workspace).resolve()
    try:
        with board.writer(path,'console.lock',timeout=0):
            with board.writer(path,'write.lock',timeout=0):
                data=board.read(path)
                config=data.get('console')
                if not isinstance(config,dict) or not isinstance(config.get('workspace'),str):
                    raise ValueError('Session has no verified project identity.')
                if Path(config['workspace']).resolve()!=selected:
                    raise ValueError('Session record belongs to a different project.')
                if data.get('status') not in ('done','blocked','stopped'):
                    raise ValueError('Only a completed session record can be deleted.')
                marker=path/'.delete-pending'
                with marker.open('x',encoding='ascii') as file:
                    file.write(run_id)
                    file.flush()
    except TimeoutError:
        raise ValueError('The session is open in another ORQEN window.') from None
    pointers=[]
    for pointer in board.ROOT.glob('latest-*.txt'):
        try:
            if pointer.is_file() and pointer.read_text(encoding='ascii').strip()==run_id:
                pointers.append(pointer)
        except (OSError,UnicodeError):
            continue
    try:
        shutil.rmtree(path)
    except OSError as error:
        raise ValueError('The session record could not be fully removed. Its delete marker was kept.') from error
    pointers_removed = 0
    for pointer in pointers:
        try:
            pointer.unlink(missing_ok=True)
            pointers_removed += 1
        except OSError:
            pass
    return dict(deleted=True,run_id=run_id,worktree_preserved=True,
                latest_pointers_removed=pointers_removed)
