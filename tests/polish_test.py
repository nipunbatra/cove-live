"""Run on ARM64 Debian with /opt/cove installed. All state lives in a disposable home."""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

home = tempfile.TemporaryDirectory()
os.environ['HOME'] = home.name
sys.path[:0] = ['/opt/cove/native', '/opt/cove']
import core, discovery, files, frame, locations, path_index, preferences, session
from core import HOME, PROJECTS


class Sessions(unittest.TestCase):
    def setUp(self):
        for f in (locations.TABS, locations.SAVED, core.PREFS):
            f.unlink(missing_ok=True)
        self.f = files.Files()
        self.addCleanup(self.f.stop.set)
        self.docs = HOME/'Documents'

    def round_trip(self):
        core.save_setting(54, 1)
        self.f.shutdown()
        return files.Files()

    def test_private_default(self):
        self.f.shutdown()
        self.assertFalse(locations.TABS.exists())

    def test_active_middle(self):
        self.f.new_tab(self.docs)
        self.f.new_tab(HOME)
        self.f.switch(1)
        restored = self.round_trip()
        self.assertEqual((restored.tab, restored.path, len(restored.tabs)), (1, self.docs, 3))

    def test_view(self):
        self.f.grid = self.f.reverse = True
        self.f.sort = 3
        other = self.round_trip()
        self.assertEqual((other.grid, other.reverse, other.sort), (True, True, 3))

    def test_ephemeral(self):
        self.f.visit(self.docs)
        self.f.query = 'private note'
        self.f.hidden = True
        restored = self.round_trip()
        self.assertEqual((restored.query, restored.hidden, restored.prev), ('', False, []))
        self.assertNotIn('private', locations.TABS.read_text())

    def test_explicit_launch(self):
        self.f.visit(self.docs)
        self.round_trip()
        one = files.Files(remember=False)
        self.assertEqual(one.path, PROJECTS)
        one.shutdown()
        self.assertEqual(files.Files().path, self.docs)

    def test_missing_directory(self):
        tmp = PROJECTS/'gone'
        tmp.mkdir()
        self.f.new_tab(tmp)
        self.round_trip()
        tmp.rmdir()
        self.assertEqual(len(files.Files().tabs), 1)

    def test_clear(self):
        self.round_trip()
        preferences.Settings().action(54, 0)
        self.f.shutdown()
        self.assertFalse(locations.TABS.exists())

    def test_bad_preferences(self):
        core.save_setting(54, 1)
        core.atomic(locations.TABS, json.dumps([{'path':'Documents','sort':99,'grid':1}]*10))
        restored = files.Files()
        self.assertEqual((len(restored.tabs), restored.sort, restored.grid), (6, 0, False))

    def test_alias(self):
        alias = HOME/'shortcut'
        alias.symlink_to(self.docs)
        self.addCleanup(alias.unlink)
        self.assertIsNone(locations.decode('shortcut'))

    def test_reject_locations(self):
        for value in ('/tmp', '..', '.config', '', './Documents', 'Documents/../Projects', None, 5, '\x00'):
            with self.subTest(value=value):
                self.assertIsNone(locations.decode(value))

    def test_home(self):
        self.assertEqual(locations.decode('.'), HOME)

    def test_oversized(self):
        core.atomic(locations.SAVED, json.dumps([dict(path='.', query='csv')])+' '*65536)
        self.assertFalse(locations.searches())

    def test_broken_json(self):
        core.atomic(locations.TABS, '[{')
        self.assertEqual(locations.records(locations.TABS, 6), [])

    def test_remove(self):
        self.f.query = 'ext:csv'
        self.f.action(119, 0)
        self.assertEqual(locations.searches(), [(PROJECTS, 'ext:csv')])
        self.f.action(119, 0)
        self.assertFalse(locations.searches())

    def test_reuse(self):
        locations.toggle(self.docs, 'text:solar')
        other = files.Files()
        other.action(120, 0)
        self.assertEqual((other.path, other.query), (self.docs, 'text:solar'))

    def test_saved_order(self):
        for i in range(5):
            locations.toggle(HOME, str(i))
        with self.assertRaises(ValueError):
            locations.toggle(HOME, 'new')
        self.assertEqual([q for _, q in locations.searches()], list('43210'))

    def test_invalid_search(self):
        for q in ('', '  ', 'a\nb', 'x'*181):
            with self.assertRaises(ValueError):
                locations.toggle(HOME, q)

    def test_help(self):
        self.assertIn(b'Ctrl+Shift+S', self.f.respond(121, 0, ''))


class Index(unittest.TestCase):
    def setUp(self):
        core.save_setting(55, 1)
        path_index.clear()
        scratch = tempfile.TemporaryDirectory(dir=HOME)
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.src = self.root/'Solar.PY'
        self.src.write_text('unique-content-marker')
        self.stop = threading.Event()

    def find(self, q='slr'):
        return path_index.candidates(q, self.stop, self.root)

    def test_subsequence(self):
        self.assertEqual(self.find(), ([self.src], False))

    def test_extension(self):
        self.assertEqual(self.find('EXT:Py'), ([self.src], False))
        self.assertEqual(self.find('ext:p'), ([], False))

    def test_skip_links(self):
        (self.root/'solar-link').symlink_to(self.src)
        self.assertEqual(self.find()[0], [self.src])

    def test_skip_hidden(self):
        hidden = self.root/'.secret'
        hidden.mkdir()
        (hidden/'Solar.py').touch()
        self.assertEqual(self.find()[0], [self.src])

    def test_content_excluded(self):
        self.find()
        self.assertNotIn(b'unique-content-marker', path_index.DB.read_bytes())

    def test_owner_only(self):
        self.find()
        self.assertEqual(path_index.DB.stat().st_mode & 0o777, 0o600)

    def test_warm(self):
        self.find()
        with patch.object(path_index, 'build', side_effect=AssertionError):
            self.assertEqual(self.find('solar')[0], [self.src])

    def test_nested_create(self):
        (self.root/'plans').mkdir()
        self.find()
        other = self.root/'plans/solar.txt'
        other.touch()
        self.assertCountEqual(self.find()[0], [other, self.src])

    def test_rename(self):
        self.find()
        new = self.src.rename(self.root/'wind.csv')
        self.assertEqual(self.find('wind')[0], [new])
        self.assertEqual(self.find()[0], [])

    def test_delete(self):
        self.find()
        self.src.unlink()
        self.assertEqual(self.find()[0], [])

    def test_corrupt(self):
        core.atomic(path_index.DB, 'invalid')
        self.assertEqual(self.find()[0], [self.src])

    def test_cancel(self):
        self.stop.set()
        self.assertIsNone(self.find())
        self.assertFalse(path_index.DB.exists())

    def test_opt_out(self):
        self.find()
        preferences.Settings().action(55, 0)
        self.assertIsNone(self.find())
        self.assertFalse(path_index.DB.exists())

    def test_limit(self):
        (self.root/'solar.dat').touch()
        with patch.object(path_index, 'BUDGET', 1):
            paths, limited = self.find()
            self.assertEqual((len(paths), limited), (1, True))

    def test_folded_names(self):
        cv = self.root/'Résumé.txt'
        cv.touch()
        self.assertEqual(self.find('resume')[0], [cv])
        self.assertEqual(self.find('résumé')[0], [cv])

    def test_complex(self):
        for q in ('text:hello', 'kind:code', 'a b', '東京', '*.csv', 'ext:py test'):
            self.assertIsNone(self.find(q))

    def test_provider(self):
        with patch.object(discovery, 'scan', side_effect=AssertionError):
            hits, limited = discovery.file_results('solar', self.stop)
            self.assertIn('Solar.PY', [item.title for item in hits])
            self.assertFalse(limited)

    def test_unsafe_entry(self):
        for name in ('/etc', '../../tmp', '.hidden'):
            self.assertFalse(path_index.inside(self.root, name))


class Controls(unittest.TestCase):
    def test_keep_position(self):
        self.assertEqual(frame.recovered((21, 56, 720, 480), 1440, 900), (21, 56, 720, 480))

    def test_fit(self):
        self.assertEqual(frame.recovered((420, 180, 1300, 930), 1024, 768), (0, 33, 1024, 645))

    def test_top_left(self):
        self.assertEqual(frame.constrain(-100, -200, 720, 540, 1024, 768), (0, 33))

    def test_right_bottom(self):
        self.assertEqual(frame.constrain(900, 700, 720, 540, 1024, 768), (304, 138))

    @patch('frame.subprocess.run')
    def test_double_click(self, run):
        host = frame.Frame.__new__(frame.Frame)
        host.window = SimpleNamespace(id=30)
        host.last = 0
        with patch('frame.time.monotonic', side_effect=[5, 6, 6.2]):
            host.action(233)
            host.action(233)
            run.assert_not_called()
            host.action(233)
        self.assertEqual(run.call_args.args[0], ['wmctrl','-ir','0x1e','-b','toggle,maximized_vert,maximized_horz'])

    def test_cancel_drag(self):
        host = frame.Frame.__new__(frame.Frame)
        host.window = Mock()
        host.gesture = (1, 2)
        host.action(238)
        self.assertIsNone(host.gesture)

    @patch('session.subprocess.Popen')
    def test_speech_input(self, popen):
        session.speak(SimpleNamespace(), 'A\nB')
        self.assertIn('--stdin', popen.call_args.args[0])
        self.assertNotIn('A B', popen.call_args.args[0])
        popen.return_value.stdin.__enter__.return_value.write.assert_called_once_with(b'A B')

    @patch('session.subprocess.Popen')
    def test_repeat_stops(self, popen):
        reader = SimpleNamespace()
        popen.return_value.poll.return_value = None
        session.speak(reader, 'first')
        session.speak(reader, 'first')
        popen.assert_called_once()
        reader.speech.terminate.assert_called_once()


if __name__ == '__main__':
    unittest.main()
