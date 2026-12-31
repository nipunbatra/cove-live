"""Small, checked insertion points for the Cove 1.6 offline build."""
from pathlib import Path
from base64 import b64encode

HERE = Path(__file__).parent

def integrate(html):
    def edit(before, after):
        nonlocal html
        if html.count(before) != 1:
            raise RuntimeError("Unexpected Cove version at "+repr(before[:60]))
        html = html.replace(before, after)
    edit('<title>Cove OS · A desktop in your browser</title>', '<title>Cove Live · Linux workspace</title>')
    edit("const apps={\n files:", "const apps={\n studio:['Studio',960,596,390],library:['Applications',830,536,470],files:")
    edit("terminal:['Terminal',660", "terminal:['Cove Shell',660")
    edit("const pinned=['files','launchpad','browser','writer','sheets','notes','calendar','tasks','clock','viewer','player','paint','calc','terminal','code','python','store','settings','trash']", "const pinned=['files','launchpad','library','notes','calendar','terminal','studio','monitor','store','settings','trash']")
    edit("if(!restoreWindows())launch('files')","if(!restoreWindows())launch('library')")
    edit("const art=id=>", "const art=id=>id.startsWith('system:')?workspace.nativeIcon(id.slice(7)):")
    edit("let locationKey='home',", "let locationKey='projects',")
    edit("pictures:'Pictures',trash:'Trash'}", "pictures:'Pictures',trash:'Trash',projects:'Projects'}")
    edit("const k=locationKey,rows=[]","if(locationKey==='projects')return workspace.render()\n const k=locationKey,rows=[]")
    edit("const side=Object.keys(folderNames).map", "const side=Object.keys(folderNames).filter(k=>k!=='projects').map")
    edit("'<aside><small>Favorites</small>'+side+favoriteFolders()", "'<aside>'+workspace.side()+side+favoriteFolders()")
    edit("return ((['folder','writer'].includes(d.type)", "return (sourceDoc(d)?row('vmExport:'+d.id,'Copy to Linux Projects…'):'')+((['folder','writer'].includes(d.type)")
    edit("if(tabHosts.has(id)){tabHosts.get(id).destroy();","if(id==='studio'&&!workspace.close())return\n if(tabHosts.has(id)){tabHosts.get(id).destroy();")
    edit("'<div class=\"spacer\"></div>'+cmd('overview'", "cmd('menu:linux','Linux')+'<div class=\"spacer\"></div>'+cmd('overview'")
    edit("cmd('menu:app','Files'", """cmd('menu:linux','','id="vmFront" title="Linux windows and applications"')+cmd('menu:app','Files'""")
    edit("actions.menu=(k,el)=>{","actions.menu=(k,el)=>{\n if(k==='linux')return actions.vmMenu(null,el)")
    edit("main:row('about','About Cove')", "main:row('vmHelp','About Cove Live')+row('vmProjects','Linux Projects')+row('vmInstall','Install a Package…')")
    edit("File:(multi.includes(family(active))?", """File:(active==='studio'||(active==='files'&&locationKey==='projects')?row('vmNew','New Project File…')+row('vmFolder','New Project Folder…')+row('vmTerminal','Open in Linux Terminal')+(active==='studio'?row('vmSave','Save to Disk','Ctrl+S'):'')+sep:'')+(multi.includes(family(active))?""")
    edit("popup(el,menus[k])", """if(k==='File'&&active==='studio')return popup(el,row('vmNew','New Project File…','Ctrl+N')+row('vmSave','Save to Disk','Ctrl+S')+row('vmReload','Reload from Disk')+sep+row('vmTerminal','Linux Terminal Here')+row('vmShowFolder','Show in Projects')+row('close','Close Studio'))
 if(k==='File'&&active==='files'&&locationKey==='projects')return popup(el,row('vmNew','New File…','Ctrl+N')+row('vmFolder','New Folder…')+row('vmRefresh','Refresh')+sep+row('vmTerminal','Linux Terminal Here')+row('vmFiles','Show in Linux Files')+row('dir:home','Cove Home'))
 popup(el,menus[k])""")
    edit("for(const id of applications())add(apps[id][0]", "if(q)workspace.search(add,q)\n for(const id of applications())add(apps[id][0]")
    edit("art(id)+apps[id][0])).join('')||'<p>No matches</p>'","art(id)+apps[id][0])).join('')+workspace.grid(q.value)||'<p>No matches</p>'")
    edit("+'<span class=\"spacer\"></span><small>On this device", "+cmd('vmInstall',sym('download')+'Linux packages')+cmd('vmApps',sym('grid')+'Linux Apps')+'<span class=\"spacer\"></span><small>On this device")
    edit("cmd('launch:'+id,art(id),'data-dock=", "cmd(id==='terminal'?'vmDock':['files','settings','store'].includes(id)?'vmCore:'+id:'launch:'+id,art(id),'data-dock=")
    edit("b.classList.toggle('running',!!n)", "if(!['terminal','files','settings','store'].includes(b.dataset.dock))b.classList.toggle('running',!!n)")
    edit("function drawDock(){","function drawDock(){\n delete dock.dataset.linux;queueMicrotask(workspace.syncNative)")
    edit("const id=b.dataset.dock,label=dockName(id)", "if(['files','settings','store'].includes(b.dataset.dock))return popupAt(e.clientX-95,e.clientY-80,row('vmCore:'+b.dataset.dock,'Open '+({files:'Cove Files',settings:'Cove Settings',store:'Cove Software'})[b.dataset.dock])+row('launch:'+b.dataset.dock,({files:'Cove Documents',settings:'Desktop Settings',store:'Web App Store'})[b.dataset.dock]))\n if(b.dataset.dock==='terminal')return popupAt(e.clientX-95,e.clientY-70,row('vmTerminal','New Linux Terminal')+row('launch:terminal','Open Cove Shell'))\n const id=b.dataset.dock,label=dockName(id)")
    js=(HERE/'live.js').read_text().replace('// @system-tools',(HERE/'library.js').read_text()+'\n'+(HERE/'monitor.js').read_text())
    js=js.replace('@@UTILITY_WASM@@',b64encode((HERE/'coveutils.wasm').read_bytes()).decode())
    edit("\ndesktop()\n", "\nglyphs.studio=['#598afa','#1855c6',glyphs.code[2]]\n"+js+"\ndesktop()\n")
    html=html.replace('[data-family=code]',':is([data-family=code],[data-family=studio])')
    edit('</style>\n</head>',(HERE/'live.css').read_text()+(HERE/'system.css').read_text()+'</style>\n</head>')
    return html
