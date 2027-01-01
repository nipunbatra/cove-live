"""Load existing Cove, Adwaita and installed application artwork as RGBA."""
import gi
gi.require_version('GdkPixbuf','2.0')
from gi.repository import GdkPixbuf,GLib
from pathlib import Path
from core import ASSETS
PB=GdkPixbuf.Pixbuf

def icon(name,index,blue=False):
    if not name and index not in (27,28,29): return b''
    try:
        if name.startswith('symbol-') or blue and 8<=index<=15:
            import symbols
            code=index if index<16 else int(name.split('-')[1])
            loader=GdkPixbuf.PixbufLoader.new_with_type('svg')
            loader.write(symbols.vector(code,index>=44).encode())
            loader.close()
            pb=loader.get_pixbuf()
        elif name=='estuary.svg':
            pb=PB.new_from_file_at_scale(str(ASSETS/name),156,84,False)
        elif index==27:
            pb=PB.new_from_file_at_scale(str(ASSETS/'horizon.svg'),156,84,False)
        elif index in (28,29):
            # Small component previews for the wallpaper and mode controls.
            dark=index==29
            bg='#212226' if dark else '#ffffff'
            rail='#424754' if dark else '#e5eaf3'
            lines='#747885' if dark else '#d5dbe8'
            preview=f'<rect x="18" y="11" width="120" height="72" rx="6" fill="{bg}"/><rect x="18" y="11" width="31" height="72" rx="5" fill="{rail}"/><rect x="21" y="30" width="25" height="6" rx="3" fill="#2582fa"/><path stroke="{lines}" stroke-width="5" d="M56 30H125M56 42H114M56 54H120"/>'
            svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="156" height="84"><rect width="156" height="84" fill="#fe945a"/><path fill="#eb4962" d="M0 0H156V84C94 77 58 40 0 0"/><path fill="#1376cc" d="M0 24Q84 120 156 2V84H0"/><path fill="#224499" d="M0 84Q80 82 156 23V84"/>{preview}</svg>'
            loader=GdkPixbuf.PixbufLoader.new_with_type('svg')
            loader.write(svg.encode())
            loader.close()
            pb=loader.get_pixbuf()
        elif name=='calendar.svg':
            import time
            svg=(ASSETS/name).read_text()
            svg=svg.split('<path id="date"')[0]
            day=int(time.strftime('%d'))
            svg+=f'<text x="50" y="84" text-anchor="middle" font-family="Inter, sans-serif" font-size="54" fill="#1e2530">{day}</text></svg>'
            loader=GdkPixbuf.PixbufLoader.new_with_type('svg')
            loader.set_size(64,64)
            loader.write(svg.encode())
            loader.close()
            pb=loader.get_pixbuf()
        elif index in (24,25,26):
            pb=PB.new_from_file(str(ASSETS/name)).scale_simple(156,84,GdkPixbuf.InterpType.BILINEAR)
        else:
            path=Path(name)
            if not path.is_absolute():
                path=ASSETS/name
                if not path.is_file():
                    theme=Path('/usr/share/icons/Adwaita')
                    name={'preferences-desktop-theme':'applications-graphics','applications-development':'applications-engineering','applications-office':'folder-documents'}.get(name,name)
                    symbol=next(theme.glob('symbolic/*/'+name+'-symbolic.svg'),None)
                    vector=next(theme.glob('scalable/*/'+name+'.svg'),None)
                    if 8<=index<=15:
                        path=vector or theme/'scalable/mimetypes/text-x-generic.svg'
                    else:
                        path=symbol or vector or next(theme.glob('symbolic/*/applications-system-symbolic.svg'),None)
            if not path: return b''
            pb=PB.new_from_file_at_scale(str(path),64,64,True)
            if pb.get_width()!=64 or pb.get_height()!=64:
                square=PB.new(GdkPixbuf.Colorspace.RGB,True,8,64,64)
                square.fill(0)
                x,y=pb.get_width(),pb.get_height()
                pb.copy_area(0,0,x,y,square,(64-x)//2,(64-y)//2)
                pb=square
        if not pb.get_has_alpha(): pb=pb.add_alpha(False,0,0,0)
        raw=pb.get_pixels()
        if index<=7:
            raw=b''.join((b'\x28\x8a\xf4' if blue else b'\xf7\xfb\xff')+raw[i+3:i+4] for i in range(0,len(raw),4))
        return raw
    except (OSError,GLib.Error,ValueError,AttributeError): return b''
