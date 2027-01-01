// The desktop alone receives the fresh session key. Remove it from the address.
const workspace = (()=>{
 const session=location.hash.slice(1)||sessionStorage.getItem('live-session')
 if(location.hash){history.replaceState(null,'','/');sessionStorage.setItem('live-session',session)}
 const api=async(op,data={})=>{
   const response=await fetch('/action',{method:'POST',headers:{'Content-Type':'application/json','X-Cove':session},body:JSON.stringify({...data,op}),signal:AbortSignal.timeout(7500)})
   const result=await response.json()
   if(!response.ok){const e=Error(result.error||'Cannot connect to Linux.');e.conflict=response.status===409;throw e}
   return result
 }
 const report=e=>toast(e.message||'Linux is unavailable.')
 const request=(op,data)=>api(op,data).catch(report)
 const join=(p,name)=>p?p+'/'+name:name
 const parent=p=>p.split('/').slice(0,-1).join('/')
 const leaf=p=>p.split('/').at(-1)
 const size=n=>n<1024?n+' B':n<1048576?(n/1024).toFixed(1)+' KB':n<1073741824?(n/1048576).toFixed(1)+' MB':(n/1073741824).toFixed(1)+' GB'
 const icon=file=>file.folder?'folder':file.name.endsWith('.py')?'python':/\.(csv|tsv)$/i.test(file.name)?'sheets':/\.(png|jpg|jpeg)$/i.test(file.name)?'viewer':codeMode(file)!=null?'code':'doc'
 const badge=file=>file.folder?art('folder'):codeBadge({...file,type:sourceType(file.name)})
 let folder='',rows=[],info={apps:{},windows:[]},studio,opening,selection='',query='',serial=0
 const byName=name=>rows.find(f=>f.name===name)
 const appIcon=id=>id.includes('mousepad')?'notes':id.includes('firefox')?'browser':id.includes('pcmanfm')?'files':'launchpad'
 const winIcon=w=>/term/i.test(w.app)?'terminal':/python|matplotlib/i.test(w.app)?'python':appIcon(w.app.toLowerCase())
 const running=()=>info.windows.filter(w=>/term/i.test(w.app))
 
 const native=(op,data={})=>{hidePop();if(dialog.open)dialog.close();return request(op,data)}
 const here=()=>active==='studio'&&studio?studio.cwd():folder
 const terminal=(path=here())=>native('terminal',{path})
 const status=()=>info.total?(info.persistent?'Persistent':'Temporary')+' · '+size(info.free)+' available':'Checking disk…'
 // @system-tools
 function showMenu(el){
   popup(el,row('vmProjects','Projects')+row('vmTerminal','New Linux Terminal','⌃⌥T')+row('vmCore:files','Cove Files','⌃⌥E')+row('vmCore:settings','Cove Settings','⌃⌥S')+row('vmCore:store','Cove Software')+row('vmFiles','Linux Files')+(info.mac?row('vmShared','Mac Folder','Read-only'):'')+
     row('vmApps','Applications')+row('vmFallback','Linux Launcher','F9')+row('launch:monitor','Activity Monitor')+row('vmInstall','Install a Package…')+
     (info.windows.length?sep+info.windows.map(w=>row('vmWindow:'+w.id,esc(w.title.slice(0,38)))).join(''):'')+sep+
     row('vmHelp','About Cove Live'))
   refreshInfo()
 }
 actions.vmMenu=(_,el)=>showMenu(el)
 actions.vmWindow=id=>native('activate',{id})
 actions.vmTerminal=()=>terminal()
 actions.vmDock=async(_,el)=>{
   const r=el.getBoundingClientRect()
   await refreshInfo()
   const terms=running()
   if(terms.length>1)return popupAt(r.x-100,r.y-180,terms.map(w=>row('vmWindow:'+w.id,esc(w.title.slice(0,44)))).join('')+sep+row('vmTerminal','New Linux Terminal'))
   return terms.length?actions.vmWindow(terms[0].id):terminal()
 }
 actions.vmFiles=()=>native('files',{path:here()})
 actions.vmShared=()=>native('shared')
 actions.vmApps=()=>launch('library')
 actions.vmFallback=()=>native('apps')
 actions.vmInstall=()=>native('install')
 actions.vmApp=(_,el)=>native('openApp',{id:el.dataset.vmapp})
 actions.vmProjects=()=>go('')
 actions.vmHelp=()=>dialogBox('<div class="about">'+art('cove')+'<h2>Cove Live 0.11</h2><p>Debian Linux · ARM64 · Cove 1.6</p><p>'+esc(status())+'</p><p>Use Projects in Files for real Linux files. Open a script in Studio, save it with Control + S and choose Run. Confirm in Linux Terminal.</p><p>F9 opens Linux Apps. Control + Option + T opens a new terminal. Option + Tab switches Linux windows. Control + Option + Left or Right tiles them. Up toggles zoom and Down minimizes.</p><p>Cove documents and the original Code and Cove Shell apps use browser storage. Use the copy actions to move text between them.</p>'+cmd('quitDialog','Done','class="btn primary"')+'</div>')
 actions.vmUp=()=>go(parent(folder))
 actions.vmRefresh=()=>{refreshInfo();fetchFolder()}
 actions.vmCrumb=n=>go(folder.split('/').slice(0,+n).join('/'))
 actions.vmNew=()=>newEntry(false)
 actions.vmFolder=()=>newEntry(true)
 actions.vmSelected=()=>openItem(byName(selection))
 async function preview(item,dir=folder){
    if(!item||item.folder)return
    const path=join(dir,item.name)
    const pic=/\.(jpe?g|png)$/i.test(item.name)
    try{
       const result=await api(pic?'preview':'read',{path})
       const body=pic?'<img alt="'+esc(item.name)+'" src="'+esc(result.src)+'">':'<pre>'+esc(result.text)+'</pre>'
       dialogBox('<header>'+art(icon(item))+'<b class="ell">'+esc(item.name)+'</b><span class="spacer"></span>'+(!pic?cmd('vmEditPreview','Open in Studio','class="btn"'):'')+tool('quitDialog','close','Close preview')+'</header>'+body,'vmPreview')
       actions.vmEditPreview=()=>{dialog.close();openSource(path)}
    }catch(e){report(e)}
 }
 actions.vmPreview=()=>preview(byName(selection))
 actions.vmCopy=async()=>{
   const item=byName(selection)
   if(!item||item.folder)return
   try{const d=await api('read',{path:join(folder,item.name)});addFile(item.name,d.text,sourceType(item.name),'docs');toast('Copied to Cove Documents.')}
   catch(e){report(e)}
 }
 actions.vmExport=id=>{
    const doc=lookup(id)
    if(!sourceDoc(doc))return
    ask('Copy to Linux Projects',doc.name,async name=>{
      try{await api('write',{path:name,text:doc.text});go('');toast('Copied to Linux Projects.')}
      catch(e){report(e)}
    })
 }
 function newEntry(isFolder,path=here()){
   ask(isFolder?'New folder in Projects':'New file in Projects',isFolder?'New folder':'untitled.py',async name=>{
     if(name.includes('/'))return toast('Choose a name without slashes.')
     try{await api(isFolder?'mkdir':'write',{path:join(path,name),text:''})
       if(path===folder)fetchFolder()
       studio?.tree()
       if(!isFolder)openSource(join(path,name))
     }catch(e){report(e)}
   })
 }
 function go(p){
    folder=p;selection='';query='';rows=[];total=0
    changeFolder('projects')
 }
 const side=()=>'<small>Linux</small>'+cmd('vmProjects',sym('folder')+'Projects','class="'+(locationKey==='projects'?'chosen':'')+'"')+
    cmd('vmApps',sym('grid')+'Linux Apps')+'<small class="vmLabel">Cove</small>'
 function render(){
   const titleText=leaf(folder)||'Projects'
   win('files').setAttribute('aria-label','Files — '+titleText)
   title('files',titleText)
   toolbar('files',tool(folder?'vmUp':'dir:home','left',folder?'Enclosing folder':'Cove Home')+
     '<b class="ell">'+esc(titleText)+'</b><span class="spacer"></span>'+
     tool('vmNew','new','New file')+tool('vmFolder','folder','New folder')+tool('vmTerminal','console','New Linux Terminal here')+
     tool('vmFiles','external','Show in Linux Files')+tool('vmRefresh','reload','Refresh')+
     '<label class="vmSearch">'+sym('search')+'<input type="search" aria-label="Filter Projects" placeholder="Filter" value="'+esc(query)+'"></label>')
   const crumbs=['Projects',...folder.split('/').filter(Boolean)].map((v,i)=>cmd('vmCrumb:'+i,esc(v))).join(sym('right'))
   content('files').innerHTML='<aside>'+side()+Object.keys(folderNames).filter(k=>k!=='projects').map((k,i)=>cmd('dir:'+k,sym(['home','clock','grid','desk','file','download','image','trash'][i])+folderNames[k])).join('')+favoriteFolders()+'</aside>'+
      '<div class="filesBody"><div class="filePath vmPath">'+sym('desk')+crumbs+'</div>'+
      '<div class="vmColumns"><span>Name</span><span>Modified</span><span>Size</span></div>'+
      '<div id="vmList" role="listbox" aria-label="Linux project files"><p>Reading folder…</p></div>'+
      '<div class="vmFoot"><span id="vmCount"></span><span class="spacer"></span><span id="vmStatus">'+esc(status())+'</span></div></div>'
   $('.vmSearch input').oninput=e=>{query=e.target.value;paintList()}
   $('.vmSearch input').onkeydown=e=>{if(e.key==='Enter')$('#vmList button')?.ondblclick()}
   fetchFolder()
 }
 let total=0
 async function fetchFolder(){
    if(!$('#vmList'))return
    const n=++serial
    try{
       const result=await api('list',{path:folder})
       if(n!==serial||!$('#vmList'))return
       if(JSON.stringify(rows)===JSON.stringify(result.items)&&$('#vmList .vmItem'))return
       rows=result.items;total=result.total
       paintList()
    }catch(e){if($('#vmList')&&n===serial)$('#vmList').innerHTML='<p>'+esc(e.message)+' '+cmd('vmProjects','Return to Projects')+'</p>'}
 }
 function paintList(){
    const list=$('#vmList')
    if(!list)return
    const filtered=rows.filter(r=>score(r.name,query)>0)
    const offset=list.scrollTop
    const stamp=n=>new Date(n).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})
    $('#vmCount').textContent=query?filtered.length+' matches':(total>rows.length?'First '+rows.length+' of ':'')+total+(total===1?' item':' items')
    list.innerHTML=filtered.map(f=>'<button class="vmItem" role="option" aria-selected="'+(selection===f.name)+'"><span>'+art(icon(f))+'<b class="ell">'+esc(f.name)+'</b></span><span>'+esc(stamp(f.time))+'</span><span>'+(f.folder?'—':size(f.size))+'</span></button>').join('')||
       (query?'<p>No matching files</p>':'<p>This folder is empty. '+cmd('vmNew','Create a file')+'</p>')
    list.scrollTop=offset
    const buttons=$$('.vmItem',list)
    buttons.forEach((b,i)=>{
       const f=filtered[i]
       b.onclick=()=>{selection=f.name;buttons.forEach(x=>x.setAttribute('aria-selected',String(x===b)))}
       b.ondblclick=()=>openItem(f)
       b.onkeydown=e=>{
          if(e.key===' '){e.preventDefault();e.stopPropagation();return preview(f)}
          if(['Enter','ArrowDown','ArrowUp'].includes(e.key)){
            e.preventDefault();e.stopPropagation()
            if(e.key==='Enter')return openItem(f)
            const next=buttons[i+(e.key==='ArrowDown'?1:-1)];next?.focus();next?.click()
          }
       }
       b.oncontextmenu=e=>{e.preventDefault();e.stopPropagation();b.click()
          popupAt(e.clientX,e.clientY,row('vmSelected',f.folder?'Open Folder':'Open')+openWith(f)+
             (!f.folder?row('vmPreview','Quick Look','Space')+(!/\.(jpe?g|png)$/i.test(f.name)?row('vmCopy','Copy to Cove Documents'):''):'')+sep+row('vmTerminal','Terminal Here')+row('vmFiles','Show in Linux Files'))}
    })
 }
 function openItem(item){
    if(!item)return
    const path=join(folder,item.name)
    if(!item.folder&&/\.(jpe?g|png)$/i.test(item.name))return preview(item)
    if(item.folder)go(path)
    else if(/\.(pdf|docx?|odt|pptx?|odp|xls[x]?|ods|mp4|mp3|flac|wav|ogg|webm|mov|mkv)$/i.test(item.name)&&handlers(item.name).length)native('openFile',{path,id:handlers(item.name)[0]})
    else openSource(path)
 }
 function openSource(path){
   if(!win('studio')){opening=path;launch('studio')}
   else{launch('studio');studio.open(path)}
 }
 function search(add,q){
   add('Projects','folder','Linux',()=>go(''),'~/Projects')
   add('Linux Terminal','terminal','Linux',()=>terminal())
   add('Install a Package','store','Linux',()=>native('install'),'APT')
   appSearch(add,q)
   for(const item of rows){
     const path=join(folder,item.name)
     add(item.name,icon(item),'Linux',()=>openItem(item),'~/Projects/'+path)
   }
 }
 // Studio gets its own Blood-managed window. Never put guest text in Cove's document store.
 builders.studio=()=>{
   const root=win('studio'), pane=content('studio')
   let file=null, folder=workspace.current(), loading=false, saving=false, treeSeq=0
   const tabs=new Map()
   title('studio','')
   toolbar('studio',tool('vmShowFolder','folder','Reveal folder in Projects')+
     '<b class="ell studioTitle">Studio</b><span class="spacer"></span>'+tool('vmFind','search','Find')+
     tool('vmTerminal','console','Linux Terminal here')+tool('vmReload','reload','Reload from disk')+
     cmd('vmSave','Save','class="stSave" title="Save to Linux disk · Ctrl+S"')+
     cmd('vmRun',sym('play')+'Run','class="codeRun" title="Save and run Python · Ctrl+Enter"'))
   pane.innerHTML='<nav class="stRail"><header>Projects<span class="spacer"></span>'+tool('vmUpStudio','left','Enclosing folder')+tool('vmNew','new','New file')+'</header><div class="stTree"></div></nav>'+
     '<section class="codeMain"><div class="stTabs"></div><div class="stCrumbs"></div><div class="codeHost"></div><div class="stEmpty" hidden><b>Open a project file</b>'+cmd('vmNew','New file…')+'</div></section>'+
     '<footer class="stFoot">'+sym('desk')+'Linux<span id="stSaved"></span><span class="spacer"></span><span id="stPos"></span><span id="stMode"></span></footer>'
   const area=$('.codeHost',pane), list=$('.stTree',pane), bar=$('.stTabs',pane)
   const engine=syntaxEngine||=Garnet.engine(bytes(DATA.garnet))
   const editor=Garnet.editor(area,engine,text=>{
     if(!file)return
     if(text!==null){file.text=text;state()}
     position()
   })
   const dirty=d=>d&&d.text!==d.base
   const busy=()=>loading||saving
   function position(){
     if(file){const [r,col]=editor.position();$('#stPos').textContent='Ln '+r+', Col '+col}
   }
   function state(){
     $('.studioTitle',root).textContent=file?file.name+'   —   Studio':'Studio'
     $('#stSaved').textContent=loading?'Opening…':saving?'Saving…':file?(dirty(file)?'Unsaved changes':'Saved to disk'):''
     $('#stMode').textContent=file?codeLabel(file):''
     $('.codeRun',root).disabled=busy()||!file?.name.endsWith('.py')
     $('.stSave',root).disabled=busy()||!file
     $('.stCrumbs',pane).textContent='~/Projects/'+(file?.id||folder)
     $('.stEmpty',pane).hidden=!!file;area.hidden=!file
     bar.innerHTML=''
     for(const d of tabs.values()){
       const tab=document.createElement('button')
       tab.className=d===file?'current':''
       tab.title=d.id;tab.innerHTML=codeBadge(d)+'<span class="ell">'+esc(d.name)+'</span><i>'+(dirty(d)?'●':'×')+'</i>'
       tab.onclick=e=>{if(e.target.matches('i'))confirmLoss([d],()=>remove(d));else open(d.id)}
       bar.append(tab)
     }
   }
   function remove(d){
     if(busy())return
     tabs.delete(d.id);editor.forget(d.id)
     if(d===file){file=null;const next=[...tabs.keys()].at(-1);if(next)return open(next)}
     state();tree()
   }
   async function tree(){
     const seq=++treeSeq
     try{
       const {items}=await api('list',{path:folder})
       if(seq!==treeSeq||!root.isConnected)return
       list.replaceChildren()
       if(!items.length)list.textContent='No files yet'
       for(const item of items){
         const path=join(folder,item.name),button=document.createElement('button')
         button.classList.toggle('on',path===file?.id)
         button.innerHTML=badge(item)+'<span class="ell">'+esc(item.name)+'</span>';button.title=item.name
         button.onclick=()=>{if(item.folder){folder=path;tree()}else if(/\.(jpe?g|png)$/i.test(item.name))preview(item,folder);else open(path)}
         list.append(button)
       }
     }catch(e){list.textContent=e.message}
   }
   function confirmLoss(items,action){
     if(busy())return
     const unsaved=items.filter(dirty)
     if(!unsaved.length)return action()
     dialogBox('<h2>Discard unsaved edits?</h2><p>'+unsaved.map(d=>esc(d.name)).join(', ')+'</p><div class="actions">'+cmd('quitDialog','Cancel','class="btn"')+'<button class="btn" id="discardEdits">Discard</button></div>')
     $('#discardEdits').onclick=()=>{dialog.close();action()}
   }
   async function open(path,reload=false){
     if(busy())return
     let d=tabs.get(path)
     if(!d||reload||!dirty(d)){
       loading=true;state()
       const before=d?.text
       try{
         const data=await api('read',{path})
         if(!root.isConnected)return
         const name=leaf(path)
         if(d&&d.text!==before)return
         const text=data.text.replace(/\r\n/g,'\n')
         d={id:path,name,text,base:text,crlf:data.text.includes('\r\n'),version:data.version,type:sourceType(name)}
         tabs.set(path,d)
       }catch(e){if(!file){folder=parent(path);tree()}report(e);return}
       finally{loading=false;state()}
     }
     file=d;folder=parent(path);editor.open(d)
     state();position();tree()
     if(active==='studio')editor.focus()
   }
   async function save(run=false){
     if(busy()||!file)return
     const current=file, text=file.text
     saving=true;state()
     try{
        const wasDirty=dirty(file)
        const result=wasDirty?await api('write',{path:file.id,version:file.version,text:file.crlf?text.replaceAll('\n','\r\n'):text}):await api('read',{path:file.id})
        if(!wasDirty&&result.version!==current.version){const err=Error('The file changed on disk.');err.conflict=true;throw err}
        current.version=result.version;current.base=text
        fetchFolder()
        if(run&&!dirty(current))await api('run',{path:current.id,version:current.version})
     }catch(e){
       if(!e.conflict){report(e);return}
       dialogBox('<h2>File changed on disk</h2><p>Your edits are still open. Reload discards them. Save a copy keeps both versions.</p><div class="actions">'+cmd('quitDialog','Cancel','class="btn"')+
       '<button class="btn" id="stDiscard">Reload</button><button id="stCopy" class="btn primary">Save a Copy…</button></div>')
       $('#stDiscard').onclick=()=>{dialog.close();open(current.id,true)}
       $('#stCopy').onclick=()=>ask('Save a copy','copy-'+current.name,async name=>{
          const path=join(parent(current.id),name)
          try{await api('write',{path,text:current.text});current.text=current.base;tabs.delete(current.id);editor.forget(current.id);file=null;open(path);fetchFolder()}
          catch(err){report(err)}
       })
     }finally{saving=false;state()}
   }
   studio={tree,open,save,cwd:()=>file?parent(file.id):folder,
      close:()=>{if(![...tabs.values()].some(dirty)&&!busy()){editor.destroy();studio=null;return true}
          confirmLoss([...tabs.values()],()=>{tabs.clear();closeApp('studio')});return false},
      find:()=>file&&editor.find(),up:()=>{folder=parent(folder);tree()},
      reload:()=>file&&confirmLoss([file],()=>open(file.id,true))}
   state();tree()
   const first=opening||'daylight.py'
   opening=null;open(first)
 }
 actions.vmShowFolder=()=>go(here())
 actions.vmSave=()=>studio?.save()
 actions.vmRun=()=>studio?.save(true)
 actions.vmFind=()=>studio?.find()
 actions.vmUpStudio=()=>studio?.up()
 actions.vmReload=()=>studio?.reload()
 document.addEventListener('keydown',e=>{
   if(dialog.open||!overview.hidden||!(e.ctrlKey||e.metaKey))return
   const k=e.key.toLowerCase()
   const fn=active==='studio'?({s:actions.vmSave,enter:actions.vmRun,n:actions.vmNew,f:actions.vmFind})[k]:
     active==='files'&&locationKey==='projects'?({n:e.shiftKey?actions.vmFolder:actions.vmNew,f:()=>$('.vmSearch input')?.focus()})[k]:null
   if(fn){e.preventDefault();e.stopImmediatePropagation();fn()}
 },true)
 document.addEventListener('keydown',e=>{if(e.key===' '&&dialog.open&&dialog.classList.contains('vmPreview')){e.preventDefault();dialog.close()}},true)
 addEventListener('focus',()=>{refreshInfo();fetchFolder();studio?.tree()})
 setInterval(()=>{if(document.hasFocus()&&!document.hidden){refreshInfo();fetchFolder()}},4500)
 setInterval(()=>{if(!document.hasFocus()&&!document.hidden)refreshInfo()},950)
 setTimeout(refreshInfo,200)
 return {render,side,search,grid,current:()=>folder,close:()=>studio?.close()??true,syncNative,nativeIcon}
})()
