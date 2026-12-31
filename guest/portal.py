"""Guest-only session. Serve the bundled desktop and a small set of typed actions."""
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import threading

import workspace as ws
import catalog
import activity

ROOT = Path.home() / "Projects"
PORT = 43127
HERE = Path(__file__).resolve().parent


def desktop_apps():
    return {key: file for key, _, file in catalog.entries()}


def catalog_version():
    return ":".join(str(path.stat().st_mtime_ns) for path in catalog.DIRECTORIES if path.is_dir())


def open_file(app, path):
    """Pass a visible project file to an appropriate native editor or viewer."""
    if app not in desktop_apps():
        raise ValueError("Application unavailable.")
    folder, name = ws.file_parts(path)
    with ws.directory(ROOT,folder) as fd:
        if not ws.checked(os.stat(name,dir_fd=fd,follow_symlinks=False)):
            raise ValueError("Choose a regular project file.")
        allowed = {
            'geany.desktop': {'py','txt','js','css','html','md','csv','json','blood','sh','rs','c','cpp','ts'},
            'code.desktop': {'py','txt','js','css','html','md','csv','json','blood','sh','rs','c','cpp','ts'},
            'libreoffice-calc.desktop': {'csv','ods','xls','xlsx','tsv'},
            'libreoffice-writer.desktop': {'doc','docx','odt','rtf','txt'},
            'libreoffice-impress.desktop': {'ppt','pptx','odp'},
            'org.gnome.Evince.desktop': {'pdf'},
            'evince.desktop': {'pdf'},
            'mpv.desktop': {'mp3','mp4','wav','flac','webm','ogg','mkv','mov'},
            'org.xfce.ristretto.desktop': {'png','jpg','jpeg','gif','bmp','webp'},
            'ristretto.desktop': {'png','jpg','jpeg','gif','bmp','webp'}
        }
        if Path(name).suffix.lower()[1:] not in allowed.get(app,set()):
            raise ValueError("This file type is not supported by this viewer.")
        return launch(['/usr/bin/gio','launch',str(desktop_apps()[app]),str(ROOT/path)])


def windows():
    out = subprocess.run(['/usr/bin/wmctrl','-lx'], capture_output=True, timeout=2)
    active = []
    for row in out.stdout.decode(errors="replace").splitlines():
        vals = row.split(None, 4)
        if len(vals) != 5 or not re.fullmatch(r'0x[0-9a-fA-F]+',vals[0]):
            continue
        wid, _, kind, _, label = vals
        if label.startswith('Cove Live · Linux workspace') and 'firefox' in kind.lower():
            continue
        if label == "N/A":
            label = "Linux Terminal" if "term" in kind.lower() else kind.split(".")[-1]
        active.append(dict(id=wid, title=label[:96], app=kind.split(".")[-1]))
    return active[:32]


def front_window():
    state = subprocess.run(['/usr/bin/xprop','-root','_NET_ACTIVE_WINDOW'],
                           capture_output=True,timeout=2).stdout
    active = re.search(rb'0x[0-9a-fA-F]+',state)
    return f'0x{int(active[0],16):08x}' if active else ''


def launch(argv, **kwargs):
    # No shell, user-supplied argv vectors, URLs, or command strings.
    subprocess.Popen(argv, stdin=subprocess.DEVNULL, start_new_session=True, **kwargs)
    return {}


def desktop_state():
    from native.core import PREFS,STUDIO,read_settings
    reveal=None
    if STUDIO.is_file():
        try:
            candidate=json.loads(STUDIO.read_text())
            if ws.parts(candidate):
                ws.read(ROOT,candidate)
                reveal=candidate
        except (OSError,ValueError): pass
        finally: STUDIO.unlink(missing_ok=True)
    return dict(prefs=read_settings() if PREFS.exists() else None,reveal=reveal)


def perform(op, data):
    path = data.get("path", "")
    if op == 'list':
        return ws.listing(ROOT, path)
    if op == 'preview':
        return dict(src=ws.preview(ROOT,path))
    if op == 'shared':
        if not os.path.ismount('/mnt/mac') or not Path('/mnt/mac/Shared').is_dir():
            raise ValueError("On the Mac, choose Cove VM → Share Mac Folder Read-Only… first.")
        return launch(['/usr/bin/pcmanfm','/mnt/mac/Shared'])
    if op == 'read':
        return ws.read(ROOT, path)
    if op == 'mkdir':
        return ws.mkdir(ROOT, path)
    if op == 'write':
        return ws.write(ROOT, path, data['text'], data.get('version'))
    if op == 'info':
        space = shutil.disk_usage(ROOT)
        info = Path('/proc/mounts').read_text()
        return dict(total=space.total, free=space.free, persistent='upperdir=/run/live/persistence/' in info,
                    **desktop_state(), revision=catalog_version(), windows=windows(), front=front_window(), mac=os.path.ismount('/mnt/mac'))
    if op == 'activity':
        return activity.sample()
    if op == 'catalog':
        return json.loads(subprocess.check_output(['/usr/bin/python3',str(HERE/'catalog.py')],timeout=6))
    if op == 'vscode':
        return launch(['/usr/local/bin/cove-terminal','-e','/usr/local/bin/cove-vscode'])
    if op == 'openFile':
        return open_file(data['id'],path)
    if op == 'windows':
        return dict(windows=windows())
    if op == 'activate':
        if data.get("id") in {w['id'] for w in windows()}:
            return launch(['/usr/bin/wmctrl','-ia',data['id']])
        raise ValueError("Window closed.")
    if op == 'openApp':
        app = data['id']
        installed = desktop_apps()
        if app not in installed:
            raise ValueError("Open Linux Apps to refresh the list.")
        if app == 'firefox-esr.desktop':
            return launch(['/usr/bin/firefox-esr','--profile',str(Path.home()/'.cove-web')])
        return launch(['/usr/bin/gio','launch',str(installed[app])])
    if op == 'apps':
        return launch(['/usr/local/bin/cove-apps'])
    if op == 'install':
        return launch(['/usr/local/bin/cove-terminal','-e','/usr/local/bin/cove-install'])
    if op in ('terminal','files'):
        with ws.directory(ROOT, path) as fd:
            if op == 'terminal':
                return launch(['/usr/local/bin/cove-terminal','--here'],cwd='/proc/self/fd/'+str(fd),pass_fds=(fd,))
            return launch(['/usr/bin/pcmanfm',str(ROOT/path)])
    if op == 'run':
        if not path.endswith('.py') or ws.read(ROOT,path)['version'] != data['version']:
            raise ValueError("Save the current Python file before running.")
        return launch(['/usr/local/bin/cove-terminal','-e','/usr/local/bin/cove-run',path,data['version']])
    raise ValueError("Unknown action.")


def script_policy(html):
    # Match the desktop script and its sandboxed MicroPython iframe bootstrap.
    scripts = [html.split('<script>',1)[1].split('</script>',1)[0],
               html.split('<script>',2)[2].split(r'<\/script>',1)[0]]
    hashes = ["'sha256-"+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()+"'" for s in scripts]
    return ("frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; "
            "worker-src blob:; script-src 'wasm-unsafe-eval' " + " ".join(hashes))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(6)

    def reply(self, status, result, page=False):
        payload = result if page else json.dumps(result).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8' if page else 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('Cross-Origin-Opener-Policy','same-origin')
        self.send_header('X-Frame-Options','DENY')
        if page:
            self.send_header('Content-Security-Policy', self.server.policy)
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path != '/' or self.headers.get('Host') != self.server.host:
            return self.reply(404, {})
        self.reply(200, self.server.page, True)

    def do_POST(self):
        if (self.path != '/action' or self.headers.get('Host') != self.server.host
                or self.headers.get('Origin') != 'http://'+self.server.host
                or self.headers.get('Content-Type') != 'application/json'
                or self.headers.get('Sec-Fetch-Site') != 'same-origin'
                or not secrets.compare_digest(self.headers.get('X-Cove', '').encode(),self.server.key.encode())):
            return self.reply(403, dict(error="Reconnect by restarting the desktop."))
        try:
            count = int(self.headers['Content-Length'])
            if not 0 < count <= 4*1024*1024:
                raise ValueError('Request too large.')
            data = json.loads(self.rfile.read(count))
            if not isinstance(data,dict) or not isinstance(data.get("path",""),str):
                raise ValueError("Invalid request.")
            return self.reply(200,perform(data['op'],data))
        except ws.Conflict as e:
            return self.reply(409,dict(error=str(e)))
        except FileExistsError:
            return self.reply(409,dict(error="Name already in use. Choose another name."))
        except ValueError as e:
            return self.reply(400,dict(error=str(e)))
        except (KeyError,TypeError,AttributeError,RecursionError):
            return self.reply(400,dict(error="Invalid request."))
        except (OSError,subprocess.SubprocessError):
            return self.reply(400,dict(error="Unavailable. Refresh the folder or check access in Linux Files."))


def serve(html, port=PORT):
    server = ThreadingHTTPServer(('127.0.0.1',port),Handler)
    server.host = '127.0.0.1:' + str(server.server_port)
    server.key = secrets.token_urlsafe(32)
    server.page = html.encode()
    server.policy = script_policy(html)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server


if __name__ == '__main__':
    (Path.home()/'.cove-web').mkdir(mode=0o700,exist_ok=True)
    server = serve((HERE/'Cove.html').read_text())
    try:
        subprocess.run(['/usr/bin/firefox-esr','--no-remote','--profile',str(Path.home()/'.cove-firefox'),
                        '--kiosk','http://'+server.host+'/#'+server.key])
    finally:
        server.shutdown()
        server.server_close()
