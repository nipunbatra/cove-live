"""Run under Debian ARM64 with /opt/cove installed. Uses a throwaway home, no network."""
import sys,os,tempfile,json,threading,unittest
from unittest.mock import patch
from pathlib import Path

sandbox=tempfile.TemporaryDirectory()
os.environ['HOME']=sandbox.name
sys.path[:0]=['/opt/cove/native','/opt/cove']
import core,files,preferences,software,session,portal
portal.ROOT=core.PROJECTS

class Library(unittest.TestCase):
    def tearDown(self):
        core.PREFS.unlink(missing_ok=True)
    def test_all_pages(self):
        for app,n in enumerate((7,6,6),1):
            for page in range(1,n+1):
                spec=core.draw(app,page)
                self.assertEqual(spec[0].title,'Cove '+core.APPS[app-1].title())
                self.assertEqual(sum(node.kind=='nav' for node in spec),n)
    def test_fallback(self):
        for data in ('garbage','[]','{"30":true,"31":-1,"32":222,"33":2}'):
            core.atomic(core.PREFS,data)
            self.assertEqual(core.read_settings(),core.DEFAULT)
    def test_save(self):
        core.save_setting(31,6)
        core.save_setting(33,45)
        self.assertEqual(core.read_settings()[31],6)
        self.assertEqual(portal.desktop_state()['prefs'][33],45)
    def test_bad_setting(self):
        for key,val in [(0,0),(30,2),(31,7),(33,59),(33,False),(38,3),(42,50)]:
            with self.assertRaises(ValueError): core.save_setting(key,val)
    def test_file_defaults(self):
        for key,val in [(38,1),(39,1),(40,1)]: core.save_setting(key,val)
        f=files.Files()
        self.assertEqual(f.page,2)
        self.assertTrue(f.grid and f.hidden)
    def test_control_filter(self):
        s=preferences.Settings()
        self.assertIn(b'Sound',s.respond(91,0,'volum'))
        self.assertIn(b'No matching',s.respond(91,0,'xylophone'))
    def test_audio(self):
        with patch('preferences.sound',side_effect=['36%','Mute: yes']):
            self.assertEqual(preferences.audio(),{42:36,43:1})
    def test_escaping(self):
        self.assertEqual(session.row('note',title='a\tb\nc\r\0').count('\t'),7)
        self.assertFalse('\n' in session.row('note',title='a\nb'))
    def test_page_bounds(self):
        data=list(range(59))
        self.assertEqual(session.page_rows(data,500)[:-1],data[50:])
        self.assertEqual(session.page_rows(data,-1)[:-1],data[:50])

class Projects(unittest.TestCase):
    def setUp(self):
        self.f=files.Files()
        self.dir=tempfile.TemporaryDirectory(dir=core.PROJECTS)
        self.addCleanup(self.dir.cleanup)
        self.p=Path(self.dir.name)
        self.file=self.p/'Café.csv'
        self.file.write_text('power,day\nsolar,Monday\n')
        self.f.visit(self.p)
        self.f.load()
    def find(self,q,hidden=False):
        return [entry[1] for entry in files.scan(self.p,q,hidden,threading.Event())[0]]
    def test_filter(self):
        self.assertEqual(self.find('cafe ext:csv'),['Café.csv'])
        self.assertEqual(self.find('ext:py'),[])
    def test_body(self):
        self.assertEqual(self.find('text:SOLAR'),['Café.csv'])
        self.assertEqual(self.find('text:missing'),[])
    def test_deep(self):
        (self.p/'sub').mkdir()
        (self.p/'sub/index.py').touch()
        self.assertEqual(self.find('ext:py'),['index.py'])
    def test_hidden(self):
        (self.p/'.hidden').touch()
        self.assertNotIn('.hidden',self.find(''))
        self.assertIn('.hidden',self.find('',True))
    def test_symlink(self):
        link=self.p/'link'
        link.symlink_to(self.file)
        self.assertFalse(files.allowed(link))
        self.assertNotIn('link',self.find(''))
        with self.assertRaises(ValueError): files.copy_regular(link,self.p/'copied')
    def test_preview(self):
        with patch('files.spawn') as run: self.f.respond(26,1,'')
        run.assert_called_once_with('cove-preview',self.file)
        self.file.write_bytes(b'data\0more')
        with self.assertRaises(ValueError): files.read_small(self.file)
    def test_restore(self):
        tmp=files.trash(self.file)
        self.assertFalse(self.file.exists())
        files.put_back(tmp)
        self.assertIn('Monday',self.file.read_text())
    def test_collision(self):
        tmp=files.trash(self.file)
        self.file.write_text('newer')
        with self.assertRaises(FileExistsError): files.put_back(tmp)
        self.assertEqual(self.file.read_text(),'newer')
        self.assertIn('Monday',tmp.read_text())
    def test_duplicate(self):
        self.f.action(21,1)
        self.assertEqual((self.p/'Café copy.csv').read_bytes(),self.file.read_bytes())
    def test_new_folder_rename(self):
        self.f.respond(15,0,'')
        self.f.respond(92,0,'Logs')
        self.assertTrue((self.p/'Logs').is_dir())
        self.f.respond(20,1,'')
        self.f.respond(92,0,'Data')
        self.assertTrue((self.p/'Data').is_dir())
    def test_readonly(self):
        self.f.page=6
        for cmd in (15,20,21,22,24,108):
            with self.assertRaises(ValueError): self.f.action(cmd,1)
    def test_names(self):
        for name in ('..','.', '  ','x\ty','a/b','x\\y','é'*128):
            with self.assertRaises(ValueError): files.valid(name)
    def test_history(self):
        self.f.action(10,0)
        self.assertEqual(self.f.path,core.PROJECTS)
        self.f.action(11,0)
        self.assertEqual(self.f.path,self.p)
    def test_studio(self):
        with patch('files.spawn') as run: self.f.edit(self.file)
        run.assert_called_once_with('cove-editor',self.file)
        core.atomic(core.STUDIO,json.dumps(str(self.file.relative_to(core.PROJECTS))))
        self.assertEqual(portal.desktop_state()['reveal'],str(self.file.relative_to(core.PROJECTS)))
        self.assertIsNone(portal.desktop_state()['reveal'])
        core.atomic(core.STUDIO,json.dumps('../bad'))
        self.assertIsNone(portal.desktop_state()['reveal'])

class Packages(unittest.TestCase):
    def setUp(self):
        self.index=patch('software.index_ready',return_value=True)
        self.addCleanup(self.index.stop)
        self.index.start()
    def test_first_use(self):
        s=software.Software()
        with patch('software.index_ready',return_value=False),patch('software.run') as call:
            s.start('check','tree')
            self.assertIn(b'Download the Debian index',s.frame())
            s.respond(93,0,'')
            self.assertFalse(s.busy)
            call.assert_not_called()
    def test_argv(self):
        self.assertEqual(software.apt_args('libc6'),['--no-remove','install','--','libc6'])
        for name in ('--help','./local','thing-','tree;','foo bar','pkg=3','', 'tree\n'):
            with self.assertRaises(ValueError): software.apt_args(name)
    def test_search(self):
        s=software.Software()
        s.query='Inkscape'
        self.assertEqual(len(s.body()),1)
        self.assertIn('Inkscape',s.body()[0])
    def test_confirm(self):
        s=software.Software()
        with patch('software.run',return_value='Inst tree (2.1 example)') as call:
            s.start('check','tree')
            s.job.join()
            s.finish()
            self.assertTrue(s.dialog)
            self.assertEqual(call.call_args.args[:2],('apt-get','-s'))
            s.respond(93,0,'')
            self.assertEqual(call.call_count,1)
    def test_explicit_install(self):
        s=software.Software()
        with patch('software.run',return_value='Inst tree (2.1 example)') as call:
            s.start('check','tree')
            s.job.join()
            s.finish()
            s.respond(92,0,'')
            s.job.join()
            call.assert_called_with('sudo','-n','apt-get','-y','--no-remove','install','--','tree')
    def test_no_install_on_error(self):
        s=software.Software()
        with patch('software.run',side_effect=ValueError('unavailable')) as call:
            s.start('check','tree')
            s.job.join()
            s.finish()
            self.assertIn(b'unavailable',s.frame())
            self.assertEqual(call.call_count,1)

if __name__=='__main__': unittest.main()
