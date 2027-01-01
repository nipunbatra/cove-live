"""Exercise the real Files session, Blood matcher and search providers in a disposable home."""
import os, sys, tempfile, threading, time, unittest
from pathlib import Path
from unittest.mock import patch

home = tempfile.TemporaryDirectory()
os.environ['HOME'] = home.name
sys.path[:0] = ['/opt/cove/native', '/opt/cove']
import files, discovery, instruments, spaces
from core import HOME, PROJECTS


class Tabs(unittest.TestCase):
    def setUp(self):
        self.f = files.Files()
        self.addCleanup(self.f.shutdown)

    def send(self, cmd, index=0, text=''):
        return self.f.respond(cmd, index, text)

    def test_packet(self):
        data = self.send(112)
        self.assertIn(b'navigation\t1\t2', data)
        self.assertEqual(data.count(b'\ntab\t'), 2)

    def test_next_wrap(self):
        self.send(112)
        self.send(115)
        self.assertEqual(self.f.tab, 0)

    def test_previous_wrap(self):
        self.send(112)
        self.send(113, 0)
        self.send(117)
        self.assertEqual(self.f.tab, 1)

    def test_limit(self):
        for _ in range(5):
            self.send(112)
        self.assertIn(b'six tabs', self.send(112))
        self.assertEqual(len(self.f.tabs), 6)

    def test_last_tab(self):
        self.send(114)
        self.assertEqual(len(self.f.tabs), 1)

    def test_close_left(self):
        self.send(112)
        self.send(2)
        self.send(114, 0)
        self.assertEqual((self.f.tab, self.f.heading), (0, 'Downloads'))

    def test_close_right(self):
        self.send(112)
        self.send(2)
        self.send(113, 0)
        self.send(114, 1)
        self.assertEqual(self.f.path, PROJECTS)

    def test_close_active(self):
        self.send(112)
        self.send(2)
        self.send(114, 1)
        self.assertEqual(self.f.path, PROJECTS)

    def test_bad_index(self):
        self.send(113, 12)
        self.send(114, -1)
        self.assertEqual((self.f.tab, len(self.f.tabs)), (0, 1))

    def test_missing_folder(self):
        with tempfile.TemporaryDirectory(dir=PROJECTS) as sub:
            self.f.new_tab(Path(sub))
            self.send(113, 0)
        self.assertIn(b'Folder unavailable', self.send(115))
        self.assertEqual(self.f.path, HOME)

    def test_go_to_folder(self):
        self.send(116)
        self.send(92, text=' ~/Documents ')
        self.assertEqual(self.f.heading, 'Documents')

    def test_home(self):
        self.f.location('~')
        self.assertEqual(self.f.path, HOME)

    def test_relative(self):
        self.f.location('~')
        self.f.location('Projects')
        self.assertEqual(self.f.path, PROJECTS)

    def test_unsafe_location(self):
        for path in ('', '..', '/etc', '~/../', '~/Missing'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.f.location(path)
        self.assertEqual(self.f.path, PROJECTS)

    def test_ancestor_link(self):
        link = PROJECTS / 'alias'
        link.symlink_to(HOME)
        self.addCleanup(link.unlink)
        with self.assertRaises(ValueError):
            self.f.location('alias/Downloads')

    def test_open_folder(self):
        with tempfile.TemporaryDirectory(dir=PROJECTS) as sub:
            self.send(0)
            i = next(i for i, e in enumerate(self.f.entries, 1) if e[0] == Path(sub))
            self.send(118, i)
            self.assertEqual((self.f.tab, self.f.path), (1, Path(sub)))

    def test_regular_file(self):
        with tempfile.NamedTemporaryFile(dir=PROJECTS) as file:
            with self.assertRaises(ValueError):
                self.f.new_tab(Path(file.name))
        self.assertEqual(len(self.f.tabs), 1)

    def test_history(self):
        self.send(2)
        self.send(10)
        self.send(112)
        self.send(3)
        self.send(113, 0)
        self.send(11)
        self.assertEqual(self.f.heading, 'Downloads')
        self.send(115)
        self.send(10)
        self.assertEqual(self.f.path, PROJECTS)

    def test_tab_view(self):
        self.send(112)
        self.send(14)
        self.send(23)
        self.send(102, 2)
        self.send(113, 0)
        self.assertEqual((self.f.grid,self.f.hidden,self.f.sort,self.f.reverse), (False,False,0,False))
        self.send(115)
        self.assertEqual((self.f.grid,self.f.hidden,self.f.sort,self.f.reverse), (True,True,2,True))

    def test_clipboard_shared(self):
        self.send(112)
        with tempfile.TemporaryDirectory(dir=PROJECTS) as folder:
            p = Path(folder)/'Notes.txt'
            p.write_text('Notes')
            self.f.visit(p.parent)
            self.f.frame()
            self.send(27,1)
            self.send(115)
            self.assertEqual(files.file_clipboard.load(self.f.clip)[0][0],p)

    def test_cancel_scan(self):
        self.send(112)
        self.send(91, text='text:solar')
        token = self.f.stop
        self.send(115)
        self.assertTrue(token.is_set())
        self.assertEqual(self.f.query, '')
        self.send(117)
        self.assertEqual(self.f.query, 'text:solar')

    def test_crumbs(self):
        self.send(0)
        self.send(105, 0)
        self.assertEqual(self.f.path, HOME)
        self.send(12)
        self.assertEqual(self.f.path, HOME)


class Search(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=HOME)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.projects = self.root/'Projects'
        self.projects.mkdir()
        self.data = self.projects/'Café.csv'
        self.data.write_text('Solar,Wind\n10,12\n')
        self.cancel = threading.Event()

    def search(self, term):
        return discovery.file_results(term, self.cancel, self.root)[0]

    def test_category(self):
        for key in ('app', 'event', 'file', 'setting'):
            self.assertEqual(discovery.parts(' '+key.upper()+': Light '), (key,'light'))

    def test_operator(self):
        self.assertEqual(discovery.parts('text:Solar'), ('','text:solar'))

    def test_filter(self):
        self.assertEqual(self.search('ext:csv text:solar')[0].detail, '~/Projects')

    def test_unicode(self):
        self.assertEqual(self.search('CAFÉ')[0].target[0], self.data)

    def test_skip_hidden(self):
        (self.root/'.hidden.csv').write_text('solar')
        (self.root/'shortcut.csv').symlink_to(self.data)
        self.assertEqual(len(self.search('ext:csv')), 1)

    def test_large_content(self):
        self.data.write_text('solar'+('x'*262144))
        self.assertFalse(self.search('text:solar'))

    def test_canceled(self):
        self.cancel.set()
        self.assertFalse(self.search('ext:csv'))

    def test_result_limit(self):
        for i in range(42):
            (self.root/f'photo{i}.jpg').touch()
        matches, limit = discovery.file_results('photo', self.cancel, self.root)
        self.assertTrue(limit)
        self.assertEqual(len(matches), 40)

    def test_scan_budget(self):
        for i in range(12001):
            (self.root/f'data{i}').touch()
        matches, limit = discovery.file_results('no-results', self.cancel, self.root)
        self.assertTrue(limit)
        self.assertFalse(matches)

    def test_replaced_file(self):
        hit = self.search('ext:csv')[0]
        self.data.rename(self.root/'original')
        self.data.write_text('replacement')
        with self.assertRaises(ValueError):
            discovery.open_match(hit)

    def test_reveal(self):
        with patch('discovery.spawn') as spawn:
            discovery.open_match(self.search('ext:csv')[0], True)
            spawn.assert_called_once_with('cove-files','--folder',str(self.projects))

    def test_folder(self):
        with patch('discovery.spawn') as spawn:
            discovery.open_match(self.search('projects')[0])
            spawn.assert_called_once_with('cove-files','--folder',str(self.projects))

    def test_file_handler(self):
        with patch('discovery.open_file') as opened:
            discovery.open_match(self.search('ext:csv')[0])
            self.assertEqual(opened.call_args.args[0], self.data)

    def test_settings(self):
        hit = next(discovery.preferences('dock'))
        with patch('discovery.spawn') as spawn:
            discovery.open_match(hit)
            spawn.assert_called_once_with('cove-settings',str(hit.target))

    def test_calendar(self):
        agenda = instruments.Calendar(self.root)
        self.addCleanup(agenda.shutdown)
        agenda.respond(1, 20280229, '')
        agenda.respond(2, 0, '10:30 Café visit')
        hit = next(discovery.agenda(discovery.parts('event:Café')[1], self.root/'calendar.db'))
        self.assertEqual(hit.detail, '2028-02-29')
        with patch('discovery.spawn') as spawn:
            discovery.open_match(hit)
            spawn.assert_called_once_with('cove-calendar', '20280229')

    def test_invalid_db(self):
        self.assertFalse(list(discovery.agenda('missing', self.data)))

    def test_stale_worker(self):
        job = discovery.Discovery()
        self.addCleanup(job.cancel)
        started, resume, finished = (threading.Event() for _ in range(3))
        def slow(*args):
            started.set()
            resume.wait(2)
            finished.set()
            return ['stale'], True
        with patch('discovery.file_results', slow):
            job.begin('file:old', {}, {}, set())
            self.assertTrue(started.wait(2))
            job.begin('app:files', {}, {}, set())
            resume.set()
            self.assertTrue(finished.wait(2))
        self.assertEqual(job.snapshot(), ([], False, False))

    def test_pinned(self):
        job = discovery.Discovery()
        job.begin('app:files', {'files':('Files',), 'linux':('Linux Files',)}, {'files':20}, {'files'})
        matches, pending, limit = job.snapshot()
        self.assertFalse(pending or limit)
        self.assertEqual((matches[0].title, matches[0].detail), ('Files', 'In Dock'))

    def test_background(self):
        job = discovery.Discovery()
        self.addCleanup(job.cancel)
        job.begin('file:text:solar', {}, {}, set())
        for _ in range(150):
            if not job.snapshot()[1]: break
            time.sleep(.02)
        matches, pending, limit = job.snapshot()
        self.assertFalse(pending or limit)
        self.assertEqual([m.title for m in matches], ['Café.csv'])


class Desks(unittest.TestCase):
    client = spaces.Client(104,0,'Cove-files','Files',72)

    def test_move(self):
        with patch('spaces.execute') as run:
            for desk in range(4):
                spaces.transfer(self.client, desk)
                run.assert_called_with('-ir','0x68','-t',str(desk))

    def test_reject(self):
        with patch('spaces.execute') as run:
            for desk in (-1,4):
                with self.assertRaises(ValueError):
                    spaces.transfer(self.client, desk)
            run.assert_not_called()

    def test_overlay_excluded(self):
        self.assertTrue({'Cove-overview','Cove-toast','Cove-bar','Cove-dock'} <= spaces.EXCLUDE)


if __name__ == '__main__':
    unittest.main()
