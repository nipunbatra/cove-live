"""Cross-window and display contracts. Use the same Linux fixture as release_test."""
import json, os, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace as Object
from unittest.mock import Mock, patch

home=tempfile.TemporaryDirectory()
os.environ['HOME']=home.name
sys.path[:0]=['/opt/cove/native','/opt/cove']
import core, files, file_clipboard as clip, frame, session

class Clipboard(unittest.TestCase):
    def setUp(self):
        run=tempfile.TemporaryDirectory()
        self.addCleanup(run.cleanup)
        os.environ['XDG_RUNTIME_DIR']=run.name
        self.first=files.Files(False)
        self.second=files.Files(False)
        self.addCleanup(self.first.shutdown)
        self.addCleanup(self.second.shutdown)
        self.src=Path(tempfile.mkdtemp(dir=core.PROJECTS))
        self.dst=Path(tempfile.mkdtemp(dir=core.PROJECTS))
        self.a=self.src/'First.dat'
        self.b=self.src/'मौसम.csv'
        self.a.write_bytes(b'\x00\x01')
        self.b.write_text('µ,µ')
        for obj,path in [(self.first,self.src),(self.second,self.dst)]:
            obj.visit(path)
            obj.frame()
        self.first.respond(124,0,"1,2")
    def paste(self):
        self.second.action(24,0)
    def corrupt(self,value):
        clip.record().write_text(value)
        with self.assertRaises(ValueError): self.paste()
        self.assertFalse(list(self.dst.iterdir()))
    def test_private_reference(self):
        self.assertEqual(clip.record().stat().st_mode&0o077,0)
        self.assertNotIn('µ',clip.record().read_text())
    def test_paste_in_another_process_session(self):
        self.assertIsNone(self.second.clip)
        self.paste()
        for f in (self.a,self.b):
            self.assertEqual(f.read_bytes(),(self.dst/f.name).read_bytes())
    def test_last_copy_wins(self):
        self.first.action(27,1)
        self.paste()
        self.assertEqual(len(list(self.dst.iterdir())),1)
    def test_no_partial_overwrite(self):
        (self.dst/self.b.name).write_text('kept')
        with self.assertRaises(ValueError): self.paste()
        self.assertFalse((self.dst/self.a.name).exists())
        self.assertEqual((self.dst/self.b.name).read_text(),'kept')
    def test_modified_source(self):
        self.b.write_text('changed')
        with self.assertRaises(ValueError): self.paste()
        self.assertFalse(list(self.dst.iterdir()))
    def test_disappearing_source(self):
        self.a.unlink()
        with self.assertRaises(OSError): self.paste()
    def test_replaced_file(self):
        self.b.rename(self.src/'old')
        self.b.write_text('µ,µ')
        with self.assertRaises(ValueError): self.paste()
    def test_replaced_by_link(self):
        self.a.unlink()
        self.a.symlink_to(self.b)
        with self.assertRaises(ValueError): self.paste()
    def test_clipboard_link(self):
        clip.record().unlink()
        clip.record().symlink_to(self.b)
        with self.assertRaises(OSError): self.paste()
    def test_missing_record(self):
        clip.record().unlink()
        self.assertEqual(clip.load(self.first.clip),[])
    def test_runtime_privacy(self):
        clip.record().parent.chmod(0o755)
        self.assertIsNone(clip.record())
        self.assertEqual(len(clip.load(self.first.clip)),2)
        self.assertFalse(clip.available())
    def test_relative_runtime(self):
        with patch.dict(os.environ,XDG_RUNTIME_DIR='.'):
            self.assertIsNone(clip.record())
    def test_malformed(self): self.corrupt('{')
    def test_array_only(self): self.corrupt('{}')
    def test_oversize(self): self.corrupt(' '*1048577)
    def test_bad_member(self): self.corrupt('[[42,1,2,3,4]]')
    def test_noninteger(self): self.corrupt('[["/tmp/a",false,1,1,1]]')
    def test_zero(self): self.corrupt('[]')
    def test_over_limit(self): self.corrupt(json.dumps(self.first.clip*26))
    def test_write_limit(self):
        with self.assertRaises(ValueError): clip.store([(self.a,self.a.stat())]*51)
    def test_downloads_favorite(self):
        (core.HOME/'Downloads').mkdir(exist_ok=True)
        frame_data=self.first.respond(125,0,'1')
        self.assertIn(b'Downloads\tFavorite',frame_data)
    def test_launcher_argument(self):
        with patch.object(files,'spawn') as spawn:
            self.first.action(132,0)
            spawn.assert_called_once_with('cove-files','--folder',str(self.src))

class Pages(unittest.TestCase):
    def test_virtual_page(self):
        render=Mock(side_effect=lambda i,x:(i,x))
        rows=session.page_rows(range(12000),239,render=render)
        self.assertEqual(render.call_count,50)
        self.assertEqual(rows[0],(11901,11900))
        self.assertIn('239 of 240',rows[-1])
    def test_short_page(self):
        self.assertEqual(session.page_rows(range(101),4,render=lambda n,v:n)[0],101)
    def test_empty_page(self):
        self.assertEqual(session.page_rows([],1,render=lambda n,v:1),[])
    def test_unpaginated(self):
        self.assertEqual(session.page_rows([1,2,3],11),[1,2,3])

class Shutdown(unittest.TestCase):
    def test_reap_after_termination(self):
        import shell
        queue=[]
        proc=Mock()
        proc.poll.side_effect=[None,None,0]
        shell.retire(proc,queue)
        proc.terminate.assert_called_once()
        shell.collect(queue)
        self.assertEqual(queue,[proc])
        shell.collect(queue)
        self.assertEqual(queue,[])
    def test_never_started(self):
        import shell
        queue=[]
        shell.retire(None,queue)
        self.assertFalse(queue)
    def test_already_gone(self):
        import shell
        proc=Mock()
        proc.poll.return_value=0
        shell.retire(proc,[])
        proc.terminate.assert_not_called()
    def test_mixed_exit_order(self):
        import shell
        a,b=Mock(),Mock()
        a.poll.return_value=None
        b.poll.return_value=-15
        queue=[a,b]
        shell.collect(queue)
        self.assertEqual(queue,[a])

class Displays(unittest.TestCase):
    pair=((0,0,1440,900),(1440,120,1100,700))
    def fit(self,rect): return frame.recovered(rect,2540,900,self.pair)
    def test_secondary_inset(self):
        self.assertEqual(self.fit((1500,121,600,355)),(1500,153,600,355))
    def test_moves_by_largest_overlap(self):
        self.assertEqual(self.fit((1200,245,800,411)),(1440,245,800,411))
    def test_coordinate_gap(self):
        self.assertEqual(self.fit((2020,0,300,110)),(2020,153,300,110))
    def test_disconnected(self):
        self.assertEqual(frame.recovered((1880,310,710,550),1440,900,self.pair[:1]),(730,260,710,550))
    def test_oversize(self):
        self.assertEqual(self.fit((1540,245,1800,1220)),(1440,153,1100,577))
    def test_idempotent(self):
        r=self.fit((1700,20,927,719))
        self.assertEqual(self.fit(r),r)
    def test_no_extension(self):
        self.assertEqual(frame.displays(Object()),())
    def test_ignore_unusable_output(self):
        root=Mock()
        root.xrandr_get_monitors.return_value.monitors=[
            Object(x=0,y=0,width_in_pixels=1200,height_in_pixels=740),
            Object(x=0,y=0,width_in_pixels=0,height_in_pixels=0)]
        self.assertEqual(frame.displays(root),((0,0,1200,740),))

if __name__=='__main__': unittest.main()
