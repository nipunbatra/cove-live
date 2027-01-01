"""Exercise the Files protocol and real copies without touching a user's home."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

home = tempfile.TemporaryDirectory()
os.environ['HOME'] = home.name
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'guest'/'native'))
sys.path.extend(['/opt/cove/native','/opt/cove'])
import chooser, core, files


class FilesIntegration(unittest.TestCase):
    def setUp(self):
        self.f = files.Files(False)
        self.addCleanup(self.f.stop.set)
        self.base = Path(tempfile.mkdtemp(dir=core.PROJECTS))
        self.a = self.base/'a.csv'
        self.b = self.base/'Café.md'
        self.out = self.base/'Folder'
        self.out.mkdir()
        self.a.write_bytes(b'x,y\n2,4\n')
        self.b.write_text('Unicode · नमस्ते')
        self.f.visit(self.base)
        self.f.frame()
        self.ids = {r[0]:str(i) for i,r in enumerate(self.f.entries,1)}
        self.both = self.ids[self.a]+','+self.ids[self.b]
        self.dest = int(self.ids[self.out])

    def send(self, cmd, n=0, text=''):
        return self.f.respond(cmd,n,text)

    def choose(self, name):
        idx = next(i for i, r in enumerate(self.f.chooser.options) if r[0]==name)
        return self.send(126,idx)

    def copy(self):
        return self.send(125,self.dest,self.both)

    def test_drag_needs_explicit_confirmation(self):
        self.assertIn(b'Copy Here',self.copy())
        self.assertEqual(list(self.out.iterdir()),[])

    def test_copy_keeps_sources_and_bytes(self):
        self.copy()
        self.assertIn(b'Copied 2 items',self.send(92))
        for p in (self.a,self.b):
            self.assertEqual((self.out/p.name).read_bytes(),p.read_bytes())

    def test_notice_is_emitted_once(self):
        self.copy()
        self.send(92)
        self.assertNotIn(b'notice\t',self.send(0))

    def test_escape_cancels(self):
        self.copy()
        self.send(93)
        self.send(92)
        self.assertFalse(list(self.out.iterdir()))

    def test_unavailable_picker_index(self):
        self.send(127)
        self.assertIn(b'Choose a listed item',self.send(126,300))
        self.assertIsNone(self.f.confirm)

    def test_stale_picker_reference(self):
        self.send(127)
        self.send(93)
        self.assertIn(b'closed',self.send(126,1))

    def test_picker_opens_one_selected_file(self):
        self.send(127)
        with patch.object(self.f,'open') as launch:
            self.choose(self.b.name)
            launch.assert_called_once()
            self.assertEqual(launch.call_args.args[0],self.b)

    def test_browsing_picker_does_not_change_main_folder(self):
        self.send(127)
        self.choose('Folder')
        self.assertEqual(self.f.path,self.base)
        self.assertIn(self.b.name.encode(),self.choose('Enclosing folder'))

    def test_copy_lists_folders(self):
        result = self.send(125,0,self.both)
        self.assertNotIn(self.b.name.encode(),result)
        self.choose('Folder')
        self.send(92)
        self.assertTrue((self.out/self.a.name).exists())

    def test_clipboard_pastes_in_another_folder(self):
        self.send(124,0,self.both)
        self.f.visit(self.out)
        self.f.frame()
        self.assertIn(b'Copied 2 items',self.send(24))
        self.assertEqual(len(list(self.out.iterdir())),2)

    def test_preflight_stops_on_second_conflict(self):
        (self.out/self.b.name).write_text('keep')
        self.copy()
        self.assertIn(b'already exists',self.send(92))
        self.assertEqual((self.out/self.b.name).read_text(),'keep')
        self.assertFalse((self.out/self.a.name).exists())

    def test_source_replaced_after_drag(self):
        self.copy()
        other = self.base/'temp'
        other.touch()
        other.replace(self.b)
        self.assertIn(b'changed',self.send(92))
        self.assertEqual(list(self.out.iterdir()),[])

    def test_changed_folder(self):
        self.copy()
        self.out.rename(self.base/'elsewhere')
        self.out.mkdir()
        self.assertIn(b'changed',self.send(92))
        self.assertEqual(list(self.out.iterdir()),[])

    def test_file_size_rechecked_before_first_write(self):
        self.copy()
        with self.b.open('ab') as stream:
            stream.truncate(128*1024*1024+1)
        self.assertIn(b'128 MB',self.send(92))
        self.assertFalse(list(self.out.iterdir()))

    def test_symlink_source_is_not_an_item(self):
        self.a.unlink()
        self.a.symlink_to(self.b)
        self.assertIn(b'unavailable',self.copy())

    def test_symlink_destination_refused(self):
        self.copy()
        self.out.rmdir()
        self.out.symlink_to(core.PROJECTS)
        self.assertIn(b'unavailable',self.send(92))

    def test_destination_dangling_link_does_not_get_replaced(self):
        link = self.out/self.b.name
        link.symlink_to(self.base/'absent')
        self.copy()
        self.assertIn(b'already exists',self.send(92))
        self.assertTrue(link.is_symlink())
        self.assertFalse((self.out/self.a.name).exists())

    def test_no_hidden_or_symlink_in_picker(self):
        (self.base/'.secret').touch()
        (self.base/'alias').symlink_to(self.a)
        data = self.send(127)
        self.assertNotIn(b'.secret',data)
        self.assertNotIn(b'alias',data)

    def test_picker_next_and_previous(self):
        for n in range(40):
            (self.base/f'z{n:02}.txt').touch()
        data = self.send(127)
        self.assertIn(b'Next page',data)
        self.assertNotIn(b'z39.txt',data)
        self.assertIn(b'z39.txt',self.choose('Next page'))
        self.assertIn(b'a.csv',self.choose('Previous page'))

    def test_out_of_page(self):
        self.f.number = 2
        with self.assertRaises(ValueError):
            chooser.selection(self.f,self.both)

    def test_invalid_group(self):
        for bad in ('','0','1,1','-1','99999','1,','x','1.2','0'*99,','.join(['1']*51)):
            with self.subTest(ids=bad), self.assertRaises(ValueError):
                chooser.selection(self.f,bad)

    def test_cannot_drag_folder_as_file(self):
        with self.assertRaises(ValueError):
            chooser.selection(self.f,self.ids[self.out])

    def test_cannot_drag_to_file(self):
        self.assertIn(b'Choose a folder',self.send(125,int(self.ids[self.a]),self.both))

    def test_reject_unfinished_search(self):
        self.f.busy = True
        with self.assertRaises(ValueError):
            chooser.selection(self.f,self.both)

    def test_reject_trash(self):
        self.f.page = 7
        with self.assertRaises(ValueError):
            chooser.selection(self.f,self.both)

    def test_partial_io_failure_reports_count(self):
        self.copy()
        copy = files.copy_regular
        def fail_second(p,dst):
            if p == self.b:
                raise OSError('test write failure')
            copy(p,dst)
        with patch.object(files,'copy_regular',fail_second):
            self.assertIn(b'Copied 1 of 2',self.send(92))
        self.assertEqual((self.out/self.a.name).read_bytes(),self.a.read_bytes())
        self.assertFalse((self.out/self.b.name).exists())


if __name__ == '__main__':
    unittest.main()
