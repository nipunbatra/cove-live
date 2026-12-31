"""Run the real desktop on loopback against disposable files. Stub Linux process starts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil, sys, os
from playwright.sync_api import sync_playwright, expect
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'guest'))
import portal, overlay

html = overlay.integrate((ROOT/'source/Cove.html').read_text())
calls = []
windows = []
core_apps={}
prefs={}
real = portal.perform
def perform(op,body):
    if op=='info':
        return dict(persistent=True, total=12000000000,free=11000000000,
                    revision='v2' if core_apps else 'v1',prefs=prefs or None,windows=windows,front=windows[0]['id'] if windows else '')
    if op=='catalog':
        return {**core_apps,'mousepad.desktop':dict(label='Mousepad',name='Mousepad',group='Development',binary='mousepad',wm='Mousepad'),
                'libreoffice-calc.desktop':dict(label='Calc',name='LibreOffice Calc',group='Office',binary='soffice',wm='libreoffice-calc')}
    if op=='activity':
        return dict(cores=4,ticks=600,busy=110,
                    rows=[dict(pid=3,label='Worker',birth='60',ticks=23,rss=1024,threads=1),
                          dict(pid=4,label='Renderer',birth='61',ticks=32,rss=2048,threads=2)],
                    mem=dict(MemTotal=4096,MemAvailable=1024,SwapTotal=0,SwapFree=0))
    if op in ('list','write','read','mkdir','preview'):
        return real(op,body)
    calls.append((op,body))
    return {}
portal.perform=perform

def check(engine, temp):
    portal.ROOT = temp/'Projects'
    shutil.copytree(ROOT/'guest/projects',portal.ROOT)
    (portal.ROOT/'Scratch').mkdir()
    shutil.copy(ROOT/'guest/plot.py',portal.ROOT)
    server=portal.serve(html,0)
    browser=engine.launch()
    page=browser.new_page(viewport=dict(width=1440,height=900))
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)[:160]))
    page.on('console',lambda m: print(m.type,m.text[:155]) if m.type=='error' else None)
    page.set_default_timeout(3600)
    q=page.locator
    def action(name):
        q('[data-do="'+name+'"]:visible').first.click()
    def shot(name):
        if os.getenv('COVE_SHOTS'):
            page.wait_for_timeout(330)
            page.screenshot(path=str(Path(os.environ['COVE_SHOTS'])/(name+'.png')))
    try:
        page.goto('http://'+server.host+'/#'+server.key)
        expect(q('#systemApps .libItem')).to_have_count(2)
        q('[data-group=Office]').click()
        expect(q('#systemApps .libItem')).to_have_count(1)
        q('[data-group="All Apps"]').click()
        q('#libFilter').fill('mpad')
        expect(q('#systemApps .libItem')).to_have_count(1)
        q('#libFilter').press('Enter')
        page.wait_for_timeout(180)
        assert calls[-1][0]=='openApp' and calls[-1][1]['id']=='mousepad.desktop'
        q('.libItem').hover()
        q('[data-keep="mousepad.desktop"]').click()
        expect(q('#dock [data-vmapp="mousepad.desktop"]')).to_have_count(1)
        # A process opened outside the shell. The first Dock click must
        # activate it even if no refresh interval has elapsed.
        windows.append(dict(id='0x00001234',title='Document',app='Mousepad'))
        q('#dock [data-vmapp="mousepad.desktop"]').click()
        expect(q('#vmFront')).to_have_text("Mousepad")
        page.wait_for_timeout(160)
        assert calls[-1][0]=='activate' and calls[-1][1]['id']==windows[0]['id']
        windows.append(dict(id='0x00001235',title='Another file',app='Mousepad'))
        q('#dock [data-vmapp="mousepad.desktop"]').click()
        expect(q('#pop')).to_contain_text("Another file")
        q('#pop [data-do="vmWindow:0x00001235"]').click()
        page.wait_for_timeout(160)
        assert calls[-1][0]=='activate' and calls[-1][1]['id']==windows[1]['id']
        windows.clear()
        q('#win-library [data-do="launch:monitor"]').click()
        expect(q('#procList .vmProcs')).to_have_count(2)
        expect(q('#vmRAM')).to_have_text("75.0%")
        action('vmSort:rss')
        expect(q('#procList .vmProcs').first).to_contain_text("Renderer")
        action('vmPause')
        expect(q('#procFoot')).to_contain_text('Paused')
        q('#procQuery').fill('Worker')
        expect(q('#procList .vmProcs')).to_have_count(1)
        q('#win-monitor [data-do=close]').click()
        q('#win-library [data-do=close]').click()
        q('#dock [data-dock=files]').click()
        expect(q('.vmItem')).to_have_count(6)
        q('.vmItem').filter(has_text="readings.csv").click(button="right")
        q('[data-openwith="libreoffice-calc.desktop"]').click()
        page.wait_for_timeout(180)
        assert calls[-1][0]=='openFile' and calls[-1][1]['path']=='readings.csv'
        shot('files')
        q('.vmItem').filter(has_text="readings.csv").click()
        page.keyboard.press('Space')
        expect(q('.vmPreview pre')).to_contain_text('solar_wh')
        page.keyboard.press('Escape')
        q('.vmItem').filter(has_text="totals.py").dblclick()
        editor=q('#win-studio .cm-content')
        expect(editor).to_contain_text('import csv')
        shot('studio')
        editor.click()
        page.keyboard.press('Meta+a' if sys.platform=='darwin' else 'Control+a')
        page.keyboard.insert_text('print("from Studio")')
        page.keyboard.press('Control+s')
        expect(q('#stSaved')).to_have_text('Saved to disk')
        dest=portal.ROOT/'totals.py'
        assert dest.read_text()=='print("from Studio")',dest.read_text()[:60]
        action('vmRun')
        page.wait_for_timeout(320)
        assert calls[-1][0]=='run'
        dest.write_text('print("external")')
        editor.click()
        page.keyboard.press('Meta+a' if sys.platform=='darwin' else 'Control+a')
        page.keyboard.insert_text('print("unsaved")')
        action('vmSave')
        expect(q('#stCopy')).to_be_visible()
        assert dest.read_text()=='print("external")'
        q('#stCopy').click()
        q('#dialog input').press('Enter')
        expect(q('.stTabs')).to_contain_text('copy-totals.py')
        assert (portal.ROOT/'copy-totals.py').read_text()=='print("unsaved")'
        q('#win-studio [data-do=close]').click()
        expect(q('#win-studio')).to_have_count(0)
        q('.vmItem').filter(has_text="Scratch").dblclick()
        expect(q('#vmList')).to_contain_text('empty')
        action('vmNew')
        q('#dialog input').fill('hello.txt')
        q('#dialog input').press('Enter')
        expect(q('.stTabs')).to_contain_text('hello.txt')
        assert (portal.ROOT/'Scratch/hello.txt').exists()
        editor.click()
        page.keyboard.insert_text('discard me')
        expect(q('#stSaved')).to_have_text('Unsaved changes')
        q('#win-studio [data-do=close]').click()
        expect(q('#discardEdits')).to_be_visible()
        q('#discardEdits').click()
        assert (portal.ROOT/'Scratch/hello.txt').read_text()==''

        q('[data-dock=terminal]').click()
        page.wait_for_timeout(200)
        assert calls[-1][0]=='terminal' and calls[-1][1]['path']=='Scratch'
        q('#win-files aside [data-do="dir:home"]').click()
        expect(q('.grid .item').first).to_be_visible()
        action('vmProjects')
        expect(q('.vmItem')).to_have_count(7)
        q('.vmSearch input').fill("readings")
        expect(q('.vmItem')).to_have_count(1)
        q('.vmItem').click(button='right')
        action('vmCopy')
        expect(q('#notice')).to_contain_text('Copied')
        q('#win-files aside [data-do="dir:docs"]').click()
        q('#win-files .item').filter(has_text='readings.csv').first.click(button='right')
        q('#pop [data-do^=vmExport]').click()
        q('#dialog input').fill('copy.csv')
        q('#dialog input').press('Enter')
        expect(q('.vmItem')).to_have_count(8)
        assert (portal.ROOT/'copy.csv').read_bytes()==(portal.ROOT/'readings.csv').read_bytes()
        action('spot')
        q('#dialog input').fill('Mousepad')
        q('#dialog input').press('Enter')
        page.wait_for_timeout(200)
        assert calls[-1][0]=='openApp'
        action('menu:linux')
        expect(q('#pop')).to_contain_text('Install a Package')
        action('vmInstall')
        page.wait_for_timeout(200)
        assert calls[-1][0]=='install'
        q('[data-dock=launchpad]').click()
        q('#dialog input').fill('Mousepad')
        expect(q('#dialog button[data-vmapp]')).to_have_count(1)
        page.keyboard.press('Escape')
        q('[data-dock=store]').click()
        expect(q('#win-store [data-do=vmInstall]')).to_be_visible()
        page.reload()
        expect(q('.vmItem')).to_have_count(8)
        expect(q('#dock [data-vmapp="mousepad.desktop"]')).to_have_count(1)
        for app in ['files','settings','software']:
            label='Cove '+app.title()
            core_apps['cove-'+app+'.desktop']=dict(label=label,name=label,group='System',binary='cove-'+app,wm='Cove-'+app)
        prefs.update({30:1,31:1,32:1,33:50,34:1,35:0,36:1,37:1})
        page.reload()
        expect(q('[data-dock=settings]')).to_have_attribute('aria-label','Cove Settings')
        expect(q('html.dark')).to_have_count(1)
        for app,dock_id in [('software','store'),('files','files'),('settings','settings')]:
            icon=q('#dock [data-dock='+dock_id+']')
            icon.click()
            page.wait_for_timeout(200)
            assert calls[-1][0]=='openApp' and calls[-1][1]['id']=='cove-'+app+'.desktop'
            windows[:]=[dict(id='0x00002345',title='Cove '+app.title(),app='Cove-'+app)]
            icon.click()
            page.wait_for_timeout(180)
            assert calls[-1][0]=='activate' and calls[-1][1]['id']==windows[0]['id']
            expect(q('#dock [data-vmapp="cove-'+app+'.desktop"]')).to_have_count(0)
            expect(q('#dock [data-dock='+dock_id+'].running')).to_have_count(1)
            windows.clear()
        q('[data-dock=files]').click(button='right')
        expect(q('#pop')).to_contain_text('Cove Documents')
        page.keyboard.press('Escape')
        assert not errors,errors
        print(engine.name, "PASS", flush=True)
    except Exception:
        print("Browser errors",errors, flush=True)
        shot('failure')
        raise
    finally:
        browser.close()
        server.shutdown()
        server.server_close()

with sync_playwright() as playwright:
    for name in sys.argv[1:] or ['chromium']:
        with TemporaryDirectory() as tmp:
            calls.clear();windows.clear();core_apps.clear();prefs.clear()
            check(getattr(playwright,name),Path(tmp))
