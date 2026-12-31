// Blood owns ranking and Dock decisions. The view maps Linux desktop IDs
// to buttons. IDs stay inside data attributes and never become commands.
const machine=new WebAssembly.Instance(new WebAssembly.Module(bytes('@@UTILITY_WASM@@'))).exports
machine.__wasm_call_ctors()
const mem=machine.blood_alloc(65536,16)
const enc=new TextEncoder()
function score(name,q){
  const n=enc.encode(name.toLowerCase()).slice(0,1024),v=enc.encode(q.trim().toLowerCase()).slice(0,512)
  new Uint8Array(machine.memory.buffer,mem,n.length).set(n)
  new Uint8Array(machine.memory.buffer,mem+1024,v.length).set(v)
  return machine.app_score(mem,n.length,mem+1024,v.length)
}
let registry={},revision=null,scanning=false,section='All Apps',loadingError='',menuID='',signature=''
const coreIds={files:'cove-files.desktop',settings:'cove-settings.desktop',store:'cove-software.desktop'}
let applied=''
function applyLinux({prefs,reveal}){
  if(prefs && applied!==JSON.stringify(prefs)){
    applied=JSON.stringify(prefs)
    Object.assign(preferences,{night:!!prefs[30],auto:false,accent:Object.keys(accentColors)[prefs[31]],size:prefs[33],
      magnify:!!prefs[34],autoHide:!!prefs[35],widgets:!!prefs[36],hideIcons:!prefs[37]})
    preferences.walls[current]=wallNames[prefs[32]]
    preferences.tint=0
    applyPrefs()
  }
  if(reveal)openSource(reveal)
}
actions.vmCore=async id=>{
  const app=coreIds[id]
  if(!app)return
  await refreshInfo()
  if(!registry[app]&&revision===null)await scan()
  if(!registry[app])return launch(id)
  const matches=matching(app)
  if(matches.length>1){
    const r=$('[data-dock='+id+']',dock).getBoundingClientRect()
    return systemMenu(app,r.x-50,r.y-155)
  }
  if(matches.length)return actions.vmWindow(matches[0].id)
  native('openApp',{id:app})
}
const defaults=['firefox-esr.desktop','thunderbird.desktop','libreoffice-writer.desktop','libreoffice-calc.desktop','libreoffice-impress.desktop','geany.desktop','mpv.desktop']
const fixed=id=>Object.values(coreIds).includes(id)
const pins=()=>Array.isArray(preferences.linuxDock)?preferences.linuxDock:defaults
const idsOfApps=()=>Object.keys(registry).sort((a,b)=>registry[a].label.localeCompare(registry[b].label))
const nativeIcon=id=>{
  const meta=registry[id]
  if(!meta?.icon)return art(appIcon(id))
  return '<img class="art" draggable="false" alt="" src="data:image/png;base64,'+esc(meta.icon)+'">'
}
const forWindow=w=>{
  const wm=w.app.toLowerCase()
  return Object.keys(registry).find(id=>{
    const app=registry[id]
    return [app.wm,app.binary,id.replace(/\.desktop$/,'').split('.').at(-1)].some(k=>k&&wm===k.toLowerCase())||
      (id==='firefox-esr.desktop'&&wm.includes('firefox'))||
      (id==='thunderbird.desktop'&&wm.includes('thunderbird'))||
      (id.startsWith('libreoffice-')&&w.title.endsWith('LibreOffice '+app.label))
  })
}
const matching=id=>info.windows.filter(w=>forWindow(w)===id)
const buttonAttrs=id=>'data-vmapp="'+esc(id)+'" title="'+esc(registry[id].name)+'"'
const filterApps=(q,group='All Apps')=>idsOfApps().filter(id=>group==='All Apps'||(group==='In Dock'?(fixed(id)||pins().includes(id)):registry[id].group===group))
  .map(id=>{
    const app=registry[id]
    return {id,rank:Math.max(score(app.label,q),score(app.name,q),score(app.binary,q))}
  }).filter(v=>v.rank).sort((a,b)=>b.rank-a.rank).map(v=>v.id)
async function scan(){
  if(scanning)return
  scanning=true;loadingError=''
  const at=info.revision
  try{registry=await api('catalog');revision=at;signature='';syncNative()}
  catch(e){loadingError=e.message}
  finally{scanning=false;drawLibrary()}
}
function drawLibrary(){
  const grid=$('#systemApps')
  if(!grid)return
  const q=$('#libFilter').value
  const filtered=filterApps(q,section)
  const count=Object.keys(registry).length
  $('#libCount').textContent=count?filtered.length+' of '+count+' apps':'Linux applications'
  $('#libGroup').textContent=section
  for(const el of $$('[data-group]',win('library')))el.classList.toggle('chosen',el.dataset.group===section)
  if(!filtered.length){
    grid.innerHTML='<p class="libEmpty">'+esc(loadingError||(scanning||revision===null?'Reading applications…':q?'No matching applications.':section==='In Dock'?'Right-click any app to keep it in the Dock.':'No applications in this category.'))+'</p>'
    return
  }
  grid.innerHTML=filtered.map(id=>{
    const a=registry[id],kept=pins().includes(id)
    return '<div class="libItem">'+cmd('vmApp',nativeIcon(id)+'<span>'+esc(a.label)+'</span>',buttonAttrs(id)+' class="libLaunch"')+
      (fixed(id)?'':cmd('vmKeep',sym(kept?'check':'plus'),'data-keep="'+esc(id)+'" class="libKeep" aria-label="'+(kept?'Unpin ':'Pin ')+esc(a.label)+'" title="'+(kept?'Remove from Dock':'Keep in Dock')+'"'))+'</div>'
  }).join('')
}
builders.library=()=>{
  title('library','')
  toolbar('library','<b>Applications</b><span class="spacer"></span>'+tool('vmRescan','reload','Refresh Linux applications')+
      '<label class="vmSearch">'+sym('search')+'<input id="libFilter" type="search" placeholder="Search apps" aria-label="Search installed apps"></label>')
  const groups=[['All Apps','grid'],['In Dock','desk'],['Office','file'],['Development','code'],['Internet','globe'],['Media','image'],['System','sliders'],['Utilities','folder']]
  content('library').innerHTML='<aside><small>Library</small>'+groups.map(([label,icon],i)=>(i===2?'<small>Categories</small>':'')+
    cmd('vmGroup',sym(icon)+label,'data-group="'+label+'"')).join('')+'<span class="spacer"></span>'+cmd('launch:monitor',sym('sliders')+'Activity Monitor')+'</aside>'+
    '<div class="libMain"><div class="libHead"><b id="libGroup"></b><span class="spacer"></span><span id="libCount"></span></div>'+
    '<div id="systemApps"></div><footer>'+cmd('vmInstall',sym('plus')+'Install Package…','class="libInstall"')+
    '<span class="spacer"></span>'+cmd('vmCode',sym('code')+'VS Code…','title="Install or open Microsoft Visual Studio Code"')+'</footer></div>'
  $('#libFilter').oninput=drawLibrary
  $('#libFilter').onkeydown=e=>{if(e.key==='Enter')$('#systemApps [data-vmapp]')?.click()}
  drawLibrary()
  refreshInfo()
}
actions.vmRescan=()=>scan()
actions.vmGroup=(_,el)=>{section=el.dataset.group;$('#libFilter').value='';drawLibrary()}
actions.vmCode=()=>registry['code.desktop']?native('openApp',{id:'code.desktop'}):native('vscode')
actions.vmKeep=(_,el)=>{
  const id=el?.dataset.keep||menuID
  if(!registry[id]||fixed(id))return
  const list=pins()
  if(!list.includes(id)&&list.length>=12)return toast('Unpin an application first. The Dock holds 12 Linux favorites.')
  preferences.linuxDock=list.includes(id)?list.filter(k=>k!==id):[...list,id]
  persist();syncNative();drawLibrary()
}
function systemMenu(id,x,y){
  menuID=id
  const choices=matching(id).map(w=>row('vmWindow:'+w.id,esc(w.title.slice(0,44)))).join('')
  popupAt(x,y,choices+(choices?sep:'')+row('vmOpen','Open '+esc(registry[id].label))+(fixed(id)?'':row('vmKeep',pins().includes(id)?'Remove from Dock':'Keep in Dock')))
}
actions.vmOpen=()=>native('openApp',{id:menuID})
document.addEventListener('contextmenu',e=>{
  const id=e.target.closest('#win-library [data-vmapp],#dock [data-vmapp]')?.dataset.vmapp
  if(!id||!registry[id])return
  e.preventDefault();e.stopImmediatePropagation()
  systemMenu(id,e.clientX,e.clientY)
},true)
actions.vmPinned=async(_,el)=>{
  const id=el.dataset.vmapp,r=el.getBoundingClientRect()
  await refreshInfo()
  const wins=matching(id)
  const action=machine.dock_action(1,wins.length)
  if(action===2)return actions.vmWindow(wins[0].id)
  if(action===3)return systemMenu(id,r.x-50,r.y-160)
  native('openApp',{id})
}
function syncNative(){
  for(const [id,key] of Object.entries(coreIds)){
    const b=$('[data-dock='+id+']',dock)
    if(!b||!registry[key])continue
    b.classList.toggle('running',matching(key).length>0)
    b.setAttribute('aria-label',registry[key].label)
    b.title=registry[key].label
  }
  const term=$('[data-dock=terminal]',dock)
  if(term){term.classList.toggle('running',running().length>0);term.setAttribute('aria-label','Linux Terminal')}
  const current=info.windows.find(w=>w.id===info.front)
  const title=$('#vmFront')
  if(title){
    title.textContent=current?registry[forWindow(current)]?.label||(/term/i.test(current.app)?'Terminal':current.app):''
    $('#menubar').classList.toggle('vmFront',!!current)
  }
  const sig=JSON.stringify([info.windows,pins(),revision])
  const anchor=$('[data-dock=launchpad]',dock),insert=$('[data-dock=trash]',dock)
  if(!anchor||!insert||sig===signature&&dock.dataset.linux===sig)return
  signature=sig;dock.dataset.linux=sig
  for(const b of $$('[data-wid],[data-vmapp]',dock))b.remove()
  const pinned=pins().filter(id=>registry[id]&&!fixed(id))
  const item=id=>{
     const mode=machine.dock_action(+pinned.includes(id),matching(id).length)
     if(!mode)return ''
     return cmd('vmPinned',nativeIcon(id),buttonAttrs(id)+' aria-label="'+esc(registry[id].label)+'" class="'+(mode>1?'running':'')+'"')
  }
  anchor.insertAdjacentHTML('afterend',pinned.map(item).join(''))
  const seen=new Set()
  for(const w of info.windows.filter(w=>!/term/i.test(w.app))){
    if(seen.size===4)break
    const id=forWindow(w)
    if(fixed(id)||pinned.includes(id)||seen.has(id||w.id))continue
    seen.add(id||w.id)
    insert.insertAdjacentHTML('beforebegin',id?item(id):cmd('vmWindow:'+w.id,art(winIcon(w)),'data-wid="'+esc(w.id)+'" class="running" aria-label="'+esc(w.title)+'"'))
  }
  geometry()
}
async function refreshInfo(){
  try{
    info=await api('info')
    applyLinux(info)
    if(revision!==info.revision)scan()
    syncNative()
    const foot=$('#vmStatus')
    if(foot)foot.textContent=status()
  }catch(e){if($('#vmStatus'))$('#vmStatus').textContent='Linux connection lost';loadingError=e.message;drawLibrary()}
}
function grid(q){
  return filterApps(q).map(id=>cmd('vmApp',nativeIcon(id)+'<span class="ell">'+esc(registry[id].label)+'</span>',buttonAttrs(id))).join('')
}
function appSearch(add,q){
   for(const id of filterApps(q)){
     const app=registry[id]
     add(app.label,'system:'+id,'Linux app',()=>native('openApp',{id}),app.name,null,score(app.label,q)>=85?1:5)
   }
}
function handlers(name){
  const ext=name.toLowerCase().split('.').at(-1)
  const common=['py','txt','js','css','html','md','csv','json','blood','sh','rs','c','cpp','ts']
  return Object.keys(registry).filter(id=>{
     const key=id.replace(/\.desktop$/,'').split('.').at(-1).toLowerCase()
     return ({geany:common,code:common,'libreoffice-calc':['csv','tsv','ods','xls','xlsx'],
       'libreoffice-impress':['ppt','pptx','odp'],'libreoffice-writer':['txt','doc','docx','rtf','odt'],
       evince:['pdf'],mpv:['mp4','mp3','webm','flac','ogg','mkv','mov','wav'],ristretto:['png','jpg','jpeg','bmp','webp','gif']})[key]?.includes(ext)
  })
}
function openWith(f){
  if(f.folder)return ''
  return handlers(f.name).map(id=>cmd('vmOpenFile','Open in '+esc(registry[id].label),'class="row" data-openwith="'+esc(id)+'"')).join('')
}
actions.vmOpenFile=(_,el)=>native('openFile',{path:join(folder,selection),id:el.dataset.openwith})
glyphs.library=['#62c9ff','#0061df','<path fill="#ffffff70" d="M12 64 50 45 88 64 50 85Z"/><path fill="#ffffffba" d="M12 49 50 30 88 49 50 70Z"/><path fill="#fff" d="M12 34 50 15 88 34 50 55Z"/>']
