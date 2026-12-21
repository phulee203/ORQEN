from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import board, session_archive, session

class SessionArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='orqen-session-archive-')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.boards=self.root/'boards'
        local=patch.object(board,'ROOT',self.boards)
        local.start()
        self.addCleanup(local.stop)
        self.workspace=self.root/'project'
        self.workspace.mkdir()

    def create_record(self,status='done'):
        result=board.create('Private task',[('worker','Do the task')],workspace=self.workspace)
        path=board.directory(result['id'])
        data=board.read(path)
        data['console']={'workspace':str(self.workspace),'parallel':1}
        data['status']=status
        board.save(path,data)
        return result['id'],path

    def test_completed_record_delete_preserves_worktree_and_removes_latest_pointer(self):
        run_id,path=self.create_record()
        worktree=self.root/'worktree'
        worktree.mkdir()
        (worktree/'result.py').write_text('private work product')
        latest=board.latest_path(self.workspace)
        self.assertTrue(latest.is_file())
        result=session_archive.delete_record(run_id,self.workspace)
        self.assertTrue(result['deleted'])
        self.assertTrue(result['worktree_preserved'])
        self.assertEqual(result['latest_pointers_removed'],1)
        self.assertFalse(path.exists())
        self.assertFalse(latest.exists())
        self.assertEqual((worktree/'result.py').read_text(),'private work product')

    def test_pointer_count_excludes_pointers_that_could_not_be_removed(self):
        run_id,path=self.create_record()
        first=board.latest_path(self.workspace)
        second=self.boards/'latest-second.txt'
        second.write_text(run_id,encoding='ascii')
        unlink=Path.unlink
        def guarded_unlink(pointer,*args,**kwargs):
            if pointer == second:
                raise PermissionError('fixture')
            return unlink(pointer,*args,**kwargs)
        with patch.object(Path,'unlink',guarded_unlink):
            result=session_archive.delete_record(run_id,self.workspace)
        self.assertFalse(path.exists())
        self.assertFalse(first.exists())
        self.assertTrue(second.exists())
        self.assertEqual(result['latest_pointers_removed'],1)

    def test_stale_record_paths_reject_reads_and_saves_after_delete_marker(self):
        run_id,path=self.create_record()
        (path/'.delete-pending').write_text(run_id,encoding='ascii')
        with self.assertRaisesRegex(ValueError,'being deleted'):
            board.read(path)
        with self.assertRaisesRegex(ValueError,'being deleted'):
            board.save(path,dict(id=run_id))

    def test_active_record_cannot_be_deleted(self):
        run_id,path=self.create_record('active')
        with self.assertRaisesRegex(ValueError,'completed session'):
            session_archive.delete_record(run_id,self.workspace)
        self.assertTrue(path.is_dir())

    def test_record_for_a_different_project_cannot_be_deleted(self):
        run_id,path=self.create_record()
        other=self.root/'other'
        other.mkdir()
        with self.assertRaisesRegex(ValueError,'different project'):
            session_archive.delete_record(run_id,other)
        self.assertTrue(path.is_dir())

    def test_open_record_cannot_be_deleted(self):
        run_id,path=self.create_record()
        with board.writer(path,'console.lock',timeout=0):
            with self.assertRaisesRegex(ValueError,'open in another'):
                session_archive.delete_record(run_id,self.workspace)
        self.assertTrue(path.is_dir())

    def test_current_record_cannot_be_deleted(self):
        run_id,path=self.create_record()
        with self.assertRaisesRegex(ValueError,'Close or switch'):
            session_archive.delete_record(run_id,self.workspace,current_id=run_id)
        self.assertTrue(path.is_dir())

    def test_panel_history_action_deletes_the_selected_record(self):
        run_id,path=self.create_record()
        controller=session.Session(self.workspace,runner=lambda *args,**kwargs:{})
        self.addCleanup(controller.close)
        with patch.object(session.isolation,'probe',return_value={'eligible':False,'reason':'fixture','head':''}):
            state=controller.action(dict(action='delete-history',id=run_id,expectedWorkspace=str(self.workspace)))
        self.assertFalse(path.exists())
        self.assertFalse(any(item['id']==run_id for item in state['history']))

    def test_panel_cannot_delete_its_current_record(self):
        run_id,path=self.create_record()
        controller=session.Session(self.workspace,runner=lambda *args,**kwargs:{})
        self.addCleanup(controller.close)
        controller._attach(path)
        with self.assertRaisesRegex(ValueError,'Close or switch'):
            controller.action(dict(action='delete-history',id=run_id,runId=run_id,
                                   expectedWorkspace=str(self.workspace)))
        self.assertTrue(path.is_dir())

if __name__=='__main__':
    unittest.main()
