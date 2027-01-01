"""System desktop entries provide names, categories, launchers and icons."""
import base64
import json
import os
from pathlib import Path

DIRECTORIES = (Path('/usr/share/applications'), Path('/usr/local/share/applications'))
SKIP = {'openbox','picom','debian-xterm','debian-uxterm','rxvt-unicode','pcmanfm-desktop-pref',
        'python3.13','libreoffice-startcenter','libreoffice-xsltfilter','org.xfce.mousepad-settings',
        'display-im6.q16','vim','zutty','code-url-handler'}

LABELS = {
    'firefox-esr':'Firefox', 'org.xfce.mousepad':'Mousepad','pcmanfm':'Linux Files',
    'org.gnome.Evince':'Document Viewer','evince':'Document Viewer','mpv':'mpv',
    'ristretto':'Ristretto','org.xfce.ristretto':'Ristretto','thunderbird':'Thunderbird',
    'xarchiver':'Xarchiver','galculator':'Galculator','org.xfce.taskmanager':'Task Manager',
    'pavucontrol':'Volume Control','org.pulseaudio.pavucontrol':'Volume Control',
    'libreoffice-draw':'Draw','libreoffice-writer':'Writer','libreoffice-impress':'Impress','libreoffice-calc':'Calc'
}


def entries():
    from gi.repository import Gio
    for directory in DIRECTORIES:
        if not directory.is_dir():
            continue
        for file in sorted(directory.rglob("*.desktop")):
            try:
                # Debian's LibreOffice entries are root-owned symlinks to /usr/lib.
                resolved = file.resolve(strict=True)
                if (file.stem in SKIP or not resolved.is_relative_to('/usr') or
                    not resolved.is_file() or resolved.stat().st_uid != 0 or resolved.stat().st_mode & 0o022):
                    continue
                app = Gio.DesktopAppInfo.new_from_filename(str(file))
                if not app or not app.should_show() or app.get_string("Type") != "Application":
                    continue
                key = str(file.relative_to(directory)).replace('/', '-')
                yield key, app, file
            except (OSError,TypeError,RuntimeError):
                continue


def category(app):
    keys=set((app.get_categories() or '').split(';'))
    for label, types in [('Development',{'Development','IDE','TextEditor'}),
                         ('Media',{'AudioVideo','Graphics','Video','Audio'}),
                         ('Internet',{'Network','Email','WebBrowser'}),
                         ('Office',{'Office','WordProcessor','Spreadsheet','Presentation'}),
                         ('System',{'Settings','System','FileManager'})]:
        if keys & types:
            return label
    return 'Utilities'


def scan():
    import gi
    gi.require_version('Gtk','3.0')
    from gi.repository import Gtk, GLib
    theme = Gtk.IconTheme.get_default()
    result = {}
    for key,app,file in entries():
        title=app.get_display_name()
        metadata=dict(label=LABELS.get(file.stem,title),name=title,
                      binary=Path(app.get_executable() or '').name,
                      group=category(app),wm=app.get_startup_wm_class() or '')
        icon = app.get_icon()
        if icon and theme:
            try:
                resolved=theme.lookup_by_gicon(icon,80,Gtk.IconLookupFlags.FORCE_SIZE)
                if resolved:
                    _, image=resolved.load_icon().save_to_bufferv("png",[],[])
                    metadata['icon']=base64.b64encode(image).decode()
            except (GLib.Error,ValueError,TypeError):
                pass
        result[key]=metadata
    return result


if __name__=='__main__':
    print(json.dumps(scan()))
