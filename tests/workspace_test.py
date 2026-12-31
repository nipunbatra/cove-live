"""Portable file and portal checks. No host-side Linux actions."""
import concurrent.futures
import http.client
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"guest"))
import activity, os
import overlay
import portal
import workspace as ws


class Files(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)/"Projects"
        self.project.mkdir()
        self.first = ws.write(self.project, "hello.py", "print('one')\n", None)["version"]

    def test_file_roundtrip(self):
        ws.mkdir(self.project, "data")
        ws.write(self.project, "data/नमस्ते.txt", "hi\r\n", None)
        self.assertEqual(ws.read(self.project,"data/नमस्ते.txt")["text"], "hi\r\n")
        self.assertTrue(ws.listing(self.project,"")["items"][0]["folder"])

    def test_limits(self):
        for content in ("a"*(ws.LIMIT+1), "a\0b"):
            with self.assertRaises(ValueError):
                ws.write(self.project,"hello.py",content,self.first)
        self.assertEqual(ws.read(self.project,"hello.py")["version"], self.first)

    def test_existing_name(self):
        with self.assertRaises(FileExistsError):
            ws.write(self.project,"hello.py","new",None)

    def test_reject_invalid_names(self):
        for path in ["/folder","a/../b",".git","x/./y","foo\nbar","a//b","a\\b","a/\x1b"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                ws.parts(path)

    def test_file_modes(self):
        (self.project/"hello.py").chmod(0o750)
        ws.write(self.project,"hello.py","next",self.first)
        self.assertEqual((self.project/"hello.py").stat().st_mode & 0o777, 0o750)

    def test_links(self):
        outside = self.project.parent/"sample"
        outside.write_text("outside")
        (self.project/"link").symlink_to(outside)
        (self.project/"folder").symlink_to(self.project.parent,target_is_directory=True)
        (self.project/"double").hardlink_to(outside)
        self.assertEqual(ws.listing(self.project,"")["total"],1)
        for name in ["link","folder/sample","double"]:
            with self.subTest(name=name),self.assertRaises((ValueError,OSError)):
                ws.read(self.project,name)
        self.assertEqual(outside.read_text(),"outside")

    def test_stale_version(self):
        dest=self.project/"hello.py"
        dest.write_text("external")
        with self.assertRaises(ws.Conflict):
            ws.write(self.project,"hello.py","other",self.first)
        self.assertEqual(dest.read_text(),"external")

    def test_removed(self):
        (self.project/"hello.py").unlink()
        with self.assertRaises(ws.Conflict):
            ws.write(self.project,"hello.py","other",self.first)
        self.assertFalse((self.project/"hello.py").exists())

    def test_concurrent_saves(self):
        def save(value):
            try:
                ws.write(self.project,"hello.py",value,self.first)
                return 1
            except ws.Conflict:
                return 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(save,list("abcd"))),1)

    def test_preview_type(self):
        with self.assertRaises(ValueError):
            ws.preview(self.project,"hello.py")
        (self.project/"img.png").write_bytes(b'\x89PNG\r\n\x1a\n')
        self.assertTrue(ws.preview(self.project,"img.png").startswith("data:image/png;base64,"))

    def test_only_saved_python(self):
        with patch.object(portal,'launch') as launch, patch.object(portal,'ROOT',self.project):
            with self.assertRaises(ValueError):
                portal.perform("run",dict(path="hello.py",version="wrong"))
            launch.assert_not_called()
            portal.perform("run",dict(path="hello.py",version=self.first))
            self.assertEqual(launch.call_args.args[0],['/usr/local/bin/cove-terminal','-e','/usr/local/bin/cove-run','hello.py',self.first])

    def test_no_arbitrary_command_api(self):
        with patch.object(portal,'launch') as launch:
            with self.assertRaises(ValueError):
                portal.perform("shell",{})
            launch.assert_not_called()


    def test_known_open_with(self):
        desktop = Path('/usr/share/applications/geany.desktop')
        with patch.object(portal,'desktop_apps',return_value={'geany.desktop':desktop}), patch.object(portal,'launch') as launched, patch.object(portal,'ROOT',self.project):
            portal.open_file('geany.desktop','hello.py')
            launched.assert_called_once_with(['/usr/bin/gio','launch',str(desktop),str(self.project/'hello.py')])

    def test_unsupported_open_with(self):
        with patch.object(portal,'desktop_apps',return_value={'mpv.desktop':'player'}), patch.object(portal,'launch') as launched, patch.object(portal,'ROOT',self.project):
            for app,path in [('other.desktop','hello.py'),('mpv.desktop','hello.py'),('mpv.desktop','../file.mp4')]:
                with self.assertRaises(ValueError):
                    portal.open_file(app,path)
            with self.assertRaises(ValueError):
                portal.perform('openApp',dict(id='other.desktop'))
            launched.assert_not_called()

    def test_sample_live_counters(self):
        proc=self.project
        (proc/'stat').write_text('cpu 5 0 6 40 8 1 0 0 3 0')
        (proc/'meminfo').write_text('MemTotal: 1000 kB\nMemAvailable: 300 kB\n')
        (proc/'uptime').write_text('11.50 0')
        (proc/'2').mkdir()  # process exited between enumeration and read
        (proc/'3').mkdir()
        fields=[0]*22
        fields[11:13]=[6,7]
        fields[17],fields[19],fields[21]=2,190,83
        (proc/'3/stat').write_text('3 (example ) app) '+' '.join(map(str,fields)))
        result=activity.sample(proc)
        self.assertEqual((result['ticks'],result['busy'],result['mem']['MemTotal']),(60,12,1024000))
        self.assertEqual(result['rows'],[dict(pid=3,birth='190',label='example ) app',ticks=13,rss=83*os.sysconf('SC_PAGE_SIZE'),threads=2)])


class Portal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html=overlay.integrate((ROOT/'source/Cove.html').read_text())
        cls.s=portal.serve(html,0)
        cls.headers={'Host':cls.s.host,'Origin':'http://'+cls.s.host,'Content-Type':'application/json',
                     'Sec-Fetch-Site':'same-origin','X-Cove':cls.s.key}

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()
        cls.s.server_close()

    def request(self,method,path,headers):
        conn=http.client.HTTPConnection(self.s.host,timeout=5)
        self.addCleanup(conn.close)
        conn.request(method,path,json.dumps({"op":"list"}),headers)
        result=conn.getresponse()
        return result,result.read()

    def test_desktop(self):
        res,page=self.request("GET","/",{})
        self.assertEqual(res.status,200)
        self.assertEqual(res.getheader("X-Frame-Options"),"DENY")
        self.assertNotIn(self.s.key.encode(),page)
        self.assertEqual(res.getheader("Content-Security-Policy").count("'sha256-"),2)
        self.assertEqual(self.request("GET","/action",{})[0].status,404)

    def test_reject_incomplete_context(self):
        with patch.object(portal,'perform') as perform:
            for key in self.headers:
                headers=dict(self.headers)
                headers[key]="invalid"
                with self.subTest(key=key):
                    reply,_=self.request("POST","/action",headers)
                    self.assertEqual(reply.status,403)
                    self.assertIsNone(reply.getheader("Access-Control-Allow-Origin"))
            perform.assert_not_called()

    def test_authorized_action(self):
        with patch.object(portal,'perform',return_value={'items':[]}):
            self.assertEqual(self.request("POST","/action",self.headers)[0].status,200)

if __name__ == "__main__":
    unittest.main(verbosity=2)
