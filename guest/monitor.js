// Counters are sampled in Linux. Blood converts deltas, keeps history and
// sorts process indices. No process-control surface is exposed to the page.
builders.monitor=()=>{
  clearInterval(monitorInterval)
  const root=win('monitor'),pane=content('monitor')
  const history=new Float64Array(60)
  let last,reading=false,paused=false,sort='cpu',data=[],samples=0
  title('monitor','')
  toolbar('monitor','<b>Activity Monitor</b><span class="spacer"></span>'+
      '<div class="vmTabs">'+cmd('vmSort:cpu','CPU')+cmd('vmSort:rss','Memory')+'</div>'+
      tool('vmPause','pause','Pause samples')+
      '<label class="vmSearch">'+sym('search')+'<input type="search" id="procQuery" aria-label="Filter processes" placeholder="Filter"></label>')
  pane.innerHTML='<div class="vmMeters"><div class="cpuGraph"><div>CPU load<b id="vmCPU">—</b></div><svg viewBox="0 0 260 52" preserveAspectRatio="none" aria-label="CPU history"><path d="M0 13H260M0 26H260M0 39H260" stroke="currentColor" opacity=".12"/><path id="vmFill" fill="#2185f027"/><path id="vmGraph" fill="none" stroke="#2683ed" stroke-width="2" vector-effect="non-scaling-stroke"/></svg><small id="vmPeak"></small></div>'+
      '<div class="ramGraph"><div>Memory<b id="vmRAM">—</b></div><progress max="100" id="vmBar"></progress><small id="vmMemory"></small><small id="vmSwap"></small></div></div>'+
      '<div class="vmProcs vmHeader"><span>Process name</span><span>PID</span><span>CPU</span><span>Memory</span><span>Threads</span></div>'+
      '<section id="procList" aria-label="Linux processes"></section><footer id="procFoot"></footer>'
  const list=$('#procList',pane)
  function paint(){
    const needle=$('#procQuery').value
    const rows=data.filter(d=>score(d.label+' '+d.pid,needle)>0)
    const n=rows.length,order=mem+32768
    new Float64Array(machine.memory.buffer,mem,n).set(rows.map(d=>d[sort]))
    if(machine.rank_processes(mem,n,order,n)!==n)return
    const ids=[...new Int32Array(machine.memory.buffer,order,n)]
    const top=list.scrollTop
    list.innerHTML=ids.map(i=>{
       const d=rows[i]
       return '<div class="vmProcs"><b class="ell">'+esc(d.label)+'</b><span>'+d.pid+'</span><span>'+d.cpu.toFixed(1)+'%</span><span>'+size(d.rss)+'</span><span>'+d.threads+'</span></div>'
    }).join('')||'<p>No matching processes</p>'
    list.scrollTop=top
    for(const btn of $$('.vmTabs button',root))btn.classList.toggle('chosen',btn.dataset.do==='vmSort:'+sort)
    $('#procFoot').textContent=rows.length+' processes with resident memory  ·  '+(paused?'Paused':(last?.cores||'')+' virtual CPUs  ·  '+(samples<2?'Measuring…':'Updated every 2 seconds'))
  }
  async function sample(){
    if(reading||paused||root.hidden)return
    reading=true
    try{
      const next=await api('activity')
      if(root!==win('monitor')||paused)return
      const prev=last||next
      const cpu=machine.tick_rate(prev.busy,next.busy,prev.ticks,next.ticks)
      const key=p=>p.pid+'/'+p.birth
      const before=new Map(prev.rows.map(d=>[key(d),d.ticks]))
      data=next.rows.map(d=>({...d,cpu:machine.tick_rate(before.get(key(d))??-1,d.ticks,prev.ticks,next.ticks)}))
      last=next;samples++
      const h=new Float64Array(machine.memory.buffer,mem+52000,60)
      h.set(history)
      const peak=machine.history(mem+52000,60,cpu)
      history.set(h)
      const path='M'+history.map((_,i)=>i).reduce((s,i)=>s+(i?' L':'')+(i*260/59).toFixed(1)+' '+(51-history[i]*.5).toFixed(2),'')
      $('#vmGraph').setAttribute('d',path);$('#vmFill').setAttribute('d',path+' L260 52H0Z')
      $('#vmPeak').textContent='Last 2 minutes  ·  Peak '+peak.toFixed(1)+'%'
      $('#vmCPU').textContent=samples<2?'…':cpu.toFixed(1)+'%'
      const m=next.mem,used=m.MemTotal-m.MemAvailable
      const pct=machine.usage(used,m.MemTotal)
      $('#vmRAM').textContent=pct.toFixed(1)+'%';$('#vmBar').value=pct
      $('#vmMemory').textContent=size(used)+' of '+size(m.MemTotal)+' in use'
      $('#vmSwap').textContent=m.SwapTotal?size(m.SwapTotal-m.SwapFree)+' swap used':'No swap configured'
      paint()
    }catch(e){if(root===win('monitor'))$('#procFoot').textContent='Waiting for Linux. '+e.message}
    finally{reading=false}
  }
  actions.vmSort=k=>{sort=k;list.scrollTop=0;paint()}
  actions.vmPause=(_,el)=>{
     paused=!paused
     el.title=paused?'Resume samples':'Pause samples';el.setAttribute('aria-label',el.title)
     el.innerHTML=sym(paused?'play':'pause')
     if(!paused){last=null;samples=0;sample()}
     paint()
  }
  $('#procQuery').oninput=paint
  setTimeout(sample,100);monitorInterval=setInterval(sample,2000)
}
