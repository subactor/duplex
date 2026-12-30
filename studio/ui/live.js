"use strict"
const el=id=>document.getElementById(id)
const show=(id,text)=>{el(id).textContent=text}
const now=()=>performance.now()
const ZERO="0".repeat(64), KEY="subactor.duplex.av09"
const json=x=>JSON.stringify(x)
const canonical=x=>Array.isArray(x)?"["+x.map(canonical).join(",")+"]":
  x!==null && typeof x==="object"?"{"+Object.keys(x).sort().map(k=>json(k)+":"+canonical(x[k])).join(",")+"}":json(x)
async function hash(obj){
  const bytes=new TextEncoder().encode(canonical(obj))
  const digest=await crypto.subtle.digest("SHA-256",bytes)
  return Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join("")
}
let ctx=null, epoch=0, head=null, busy=false, reading=false, pending=null, fault=false
function note(t){show("message",t)}
function fail(e){
  fault=true
  note("Wstrzymano zapis • "+e.message+" • sprawdź stan i odczytaj historię.")
  controls()
}
function proof(t){show("proof",JSON.stringify(t,null,2))}
function controls(){
  el("record").disabled=!!(fault || !head || pending || busy || reading || !ready(ctx))
  el("retry").disabled=!!(fault || !pending || !head || busy || reading || ctx?.reg?.readyState!=="open" || !ctx?.hello)
  el("sync").disabled=busy || reading
  el("restart").disabled=!ctx
  el("start").disabled=!!ctx
  el("stop").disabled=!ctx
}
async function request(path,body){
  const opts={cache:"no-store",signal:AbortSignal.timeout(6000)}
  if(body)Object.assign(opts,{method:"POST",body,headers:{"content-type":"application/json"}})
  const r=await fetch("/studio/live/"+path,opts)
  const d=await r.json()
  if(!r.ok || d.execution_authority!==false || d.verified!==false)throw Error(d.code||"HTTP "+r.status)
  return d
}
function restore(){
  const raw=localStorage.getItem(KEY)
  const mark=raw?JSON.parse(raw):{seq:0,tag:ZERO,pending:null}
  if(!Number.isSafeInteger(mark.seq)||mark.seq<0||typeof mark.tag!=="string"||!/^[a-f0-9]{64}$/.test(mark.tag))throw Error("LOCAL_CURSOR")
  return mark
}
async function sync(){
  if(reading||busy)return
  reading=true; controls()
  try{
    const saved=restore()
    pending=saved.pending
    let seq=saved.seq,tag=saved.tag,found=false,d,last
    const asked=pending?await hash(pending):null
    do{
      d=await request("events?after="+seq+"&anchor="+tag)
      if(saved.stream && d.stream!==saved.stream)throw Error("REGISTRY_CHANGED")
      if(d.height<seq||d.height>4096||(!d.events.length&&seq!==d.height))throw Error("MISSING")
      for(const row of d.events){
        const x=row.event
        if(x.seq!==seq+1||x.previous!==tag||x.revision!==d.revision||x.profile!==d.profile||
           x.verified!==false||x.execution_authority!==false||await hash(x)!==row.hash)throw Error("INTEGRITY")
        tag=row.hash;seq=x.seq;last=x
        if(pending && x.id===pending.id){
          if(tag!==asked)throw Error("CONFLICT")
          found=true
        }
      }
    }while(seq<d.height)
    if(d.tip!==tag || d.height!==seq)throw Error("TIP")
    if(pending && !found && (pending.seq!==seq+1 || pending.previous!==tag ||
        pending.revision!==d.revision || pending.profile!==d.profile))throw Error("PENDING_CONFLICT")
    if(found)pending=null
    if(restore().tag!==saved.tag || canonical(restore().pending)!==canonical(saved.pending))throw Error("INNA_KARTA")
    head={stream:d.stream,seq,tag,profile:d.profile,revision:d.revision}
    // Only the explicit save path creates browser persistence.
    if(saved.stream)localStorage.setItem(KEY,json({...head,pending}))
    proof({...head,last,pending:pending?.id||null,storage:d.storage,verified:false})
    show("height","Kursor "+seq)
    fault=false
    note(found?"Odzyskano zapis • identyfikator i skrót są zgodne. Odbiór otwarty.":
      pending?"Brak potwierdzenia. Możesz ponowić ten sam odczyt.":"Spójna historia • "+d.storage+" • odbiór otwarty")
  }catch(e){fail(e)}
  finally{reading=false;controls()}
}
function stable(c){
  if(!c || c!==ctx || !c.analysis || now()-c.received>550 || c.count<3)return false
  return c.hz[0]===620 && c.hz[1]===1130 && c.live.every(t=>now()-t<1900)
}
function ready(c){return stable(c)&&c.hello&&c.reg.readyState==="open"}
function send(retry){
  const c=ctx
  if(busy||reading||fault||!head||!c?.hello || c.reg.readyState!=="open")return
  try{
    if(!retry){
      if(!ready(c)||pending)return
      const saved=restore()
      if(saved.pending || (saved.stream && (saved.stream!==head.stream || saved.tag!==head.tag)))throw Error("INNA_KARTA")
      pending={schema:"subactor.duplex/av-observation/v1",revision:head.revision,profile:head.profile,
        previous:head.tag,seq:head.seq+1,id:crypto.randomUUID().replaceAll("-",""),epoch:c.id,
        scene:c.scene,analysis:c.analysis,audio:c.hz.slice(),verified:false,execution_authority:false}
      localStorage.setItem(KEY,json({...head,pending}))
    }
    if(!pending || canonical(restore().pending)!==canonical(pending))throw Error("LOCAL_PENDING")
    c.drop=el("drop").checked
    busy=true;controls()
    c.wait=setTimeout(()=>{if(ctx===c&&busy){busy=false;note("UNKNOWN • sprawdź historię");controls()}},8500)
    if(!RTCPolicy.send(c.reg,json(pending)))throw Error("BUFFER_FULL")
    note("Nadano dokument • wynik zapisu nieznany")
  }catch(e){busy=false;clearTimeout(c.wait);fail(e)}
}
function socket(c,ch){
  if(!RTCPolicy.accept(c.channels,ch))return
  if(ch.label==="registry.v1"){
    const hello=json({schema:"subactor.duplex/hello/v1",epoch:c.id,execution_authority:false})
    const greet=()=>{if(ctx===c)RTCPolicy.send(ch,hello)}
    if(ch.readyState==="open")greet()
    else ch.onopen=greet
    ch.onmessage=async e=>{
      if(ctx!==c||!busy||!pending||e.data!==json(pending)||c.posting)return
      c.posting=true
      try{
        const ack=await request("record",e.data)
        if(ctx!==c||!busy)return
        if(c.drop){
          clearTimeout(c.wait);busy=false
          note("ACK pominięty • UNKNOWN. Odczytaj historię lub ponów ten sam zapis.")
        }else if(!RTCPolicy.send(ch,json(ack)))throw Error("ACK_BUFFER")
      }catch(err){
        if(ctx===c){clearTimeout(c.wait);busy=false;fail(err)}
      }finally{c.posting=false;controls()}
    }
  }else c.returnPreview=ch
}
function attachAudio(c,peer,frequency,slot){
  const dest=c.audio.createMediaStreamDestination()
  const tone=c.audio.createOscillator(),gain=c.audio.createGain()
  tone.frequency.value=frequency;gain.gain.value=0.15
  tone.connect(gain);gain.connect(dest);tone.start()
  const t=dest.stream.getAudioTracks()[0]
  peer.addTrack(t,dest.stream)
  c.tracks.push(t,tone)
  peer.addEventListener("track",e=>{
    if(ctx!==c || e.track.kind!=="audio")return
    const sink=document.createElement("audio")
    sink.srcObject=new MediaStream([e.track]);sink.muted=true;sink.autoplay=true
    c.sinks.push(sink)
    const source=c.audio.createMediaStreamSource(sink.srcObject)
    const analyzer=c.audio.createAnalyser()
    analyzer.fftSize=2048;analyzer.smoothingTimeConstant=0.25
    const mute=c.audio.createGain();mute.gain.value=0
    source.connect(analyzer);analyzer.connect(mute);mute.connect(c.audio.destination)
    c.meters[slot]={source,analyzer,buf:new Float32Array(analyzer.frequencyBinCount)}
  })
}
async function signal(from,to) {
  if(from.iceGatheringState!=="complete")await new Promise((ok,no)=>{
    const timer=setTimeout(()=>done(Error("ICE_TIMEOUT")),7000)
    function done(e){
      clearTimeout(timer);from.removeEventListener("icegatheringstatechange",check)
      if(e)no(e);else ok()
    }
    function check(){if(from.iceGatheringState==="complete")done()}
    from.addEventListener("icegatheringstatechange",check);check()
  })
  await to.setRemoteDescription(from.localDescription)
}
function invalidate(c){
  c.analysis=null;c.count=0;c.received=0
  for(const id of ["code","people","color"])show(id,"—")
  show("result","UNKNOWN")
  controls()
}
function inspect(c){
  const v=el("video"),probe=el("probe").getContext("2d",{willReadFrequently:true})
  const next=()=>{
    if(ctx!==c)return
    if(v.videoWidth && v.videoHeight && c.returnPreview?.readyState==="open"){
      probe.drawImage(v,0,0,800,400)
      const analysis=Pixels.analyze(probe.getImageData(0,0,800,400).data)
      const seq=++c.seq
      c.sent.set(seq,now());c.sent.delete(seq-24)
      if(!RTCPolicy.send(c.returnPreview,json({schema:"subactor.duplex/preview/v1",
          epoch:c.id,turn:c.turn,seq,analysis,execution_authority:false})))invalidate(c)
    }
    c.frame=v.requestVideoFrameCallback(next)
  }
  c.frame=v.requestVideoFrameCallback(next)
}
function receive(c,text){
  if(ctx!==c||typeof text!=="string"||text.length>512)return
  let d
  try{d=JSON.parse(text)}catch{return}
  if(d?.schema!=="subactor.duplex/preview/v1" || d.execution_authority!==false ||
     d.epoch!==c.id||d.turn!==c.turn||d.seq<=c.last||!c.sent.has(d.seq)||now()-c.sent.get(d.seq)>400)return
  c.last=d.seq
  const x=d.analysis
  const expected=c.scene==="A"?["1280",1,"amber"]:c.scene==="B"?["1820",2,"violet"]:null
  if(!x||!expected||json([x.code,x.figures,x.swatch])!==json(expected)){invalidate(c);return}
  c.count=c.analysis&&now()-c.received<=550?c.count+1:1
  c.analysis=x;c.received=now()
  show("code",x.code);show("people",x.figures);show("color",x.swatch==="amber"?"Bursztyn":"Fiolet")
}
async function meters(c){
  if(ctx!==c||c.probing)return
  c.probing=true
  try{
    const stats=await Promise.all(c.peers.map(p=>p.getStats()))
    if(ctx!==c)return
    const get=(i,k)=>Array.from(stats[i].values()).find(x=>x.type==="inbound-rtp"&&x.kind===k)
    const counts=[get(1,"audio")?.packetsReceived||0,get(0,"audio")?.packetsReceived||0,get(1,"video")?.framesDecoded||0]
    for(let i=0;i<3;i++)if(counts[i]>c.prev[i])c.live[i]=now()
    c.prev=counts
    show("frames",counts[2]+" klatek")
    for(let i=0;i<2;i++){
      const m=c.meters[i]
      if(m)m.analyzer.getFloatFrequencyData(m.buf)
      c.hz[i]=m&&now()-c.live[i]<1900?Pixels.frequency(m.buf,c.audio.sampleRate,m.analyzer.fftSize):0
      show(i?"b":"a",c.hz[i]?c.hz[i]+" Hz · "+counts[i]:"—")
    }
    if(c.analysis&&now()-c.received>550)invalidate(c)
    show("result",ready(c)?"AV zgodne":"UNKNOWN")
    controls()
  }catch(e){if(c===ctx){invalidate(c);show("link","Brak statystyk")}}
  finally{c.probing=false}
}
function end(){
  const c=ctx
  if(!c)return
  ctx=null;busy=false
  clearTimeout(c.wait);clearTimeout(c.timeout)
  for(const t of c.timers)clearInterval(t)
  if(c.frame)el("video").cancelVideoFrameCallback(c.frame)
  for(const t of c.tracks)t.stop()
  for(const s of c.sinks)s.srcObject=null
  for(const p of c.peers)p.close()
  c.audio?.close().catch(()=>{})
  el("video").srcObject=null;invalidate(c)
  show("link","Rozłączono");show("frames","0 klatek");show("a","—");show("b","—")
  if(pending)note("UNKNOWN • sprawdź historię po wznowieniu")
  controls()
}
async function start(){
  end()
  const c=ctx={id:++epoch,scene:el("scene").value,turn:1,peers:[],tracks:[],sinks:[],channels:new Map(),
    timers:[],hz:[0,0],meters:[],live:[-Infinity,-Infinity,-Infinity],prev:[0,0,0],seq:0,last:0,sent:new Map()}
  show("link","Łączenie…");controls()
  try{
    c.audio=new AudioContext()
    await c.audio.resume()
    if(c!==ctx)return
    const a=new RTCPeerConnection({iceServers:[]}),b=new RTCPeerConnection({iceServers:[]})
    c.peers=[a,b]
    const canvas=el("source"),pen=canvas.getContext("2d")
    let frame=0
    const draw=()=>Pixels.paint(pen,c.scene,++frame)
    draw()
    const stream=canvas.captureStream(12)
    c.tracks.push(...stream.getTracks());a.addTrack(stream.getVideoTracks()[0],stream)
    c.timers.push(setInterval(draw,84))
    b.ontrack=e=>{if(c===ctx&&e.track.kind==="video")el("video").srcObject=new MediaStream([e.track])}
    attachAudio(c,a,620,1);attachAudio(c,b,1130,0)
    b.ondatachannel=e=>{if(ctx===c)socket(c,e.channel)}
    c.reg=a.createDataChannel("registry.v1",{ordered:true,protocol:"duplex.v1"})
    c.fast=a.createDataChannel("preview.v1",{ordered:false,maxRetransmits:0,protocol:"duplex.v1"})
    c.fast.onmessage=e=>receive(c,e.data)
    c.reg.onmessage=async e=>{
      if(ctx!==c||typeof e.data!=="string"||e.data.length>1024)return
      if(e.data===json({schema:"subactor.duplex/hello/v1",epoch:c.id,execution_authority:false})){
        c.hello=true;show("link","WebRTC · sesja "+c.id);return
      }
      if(!pending||!busy)return
      try{
        const ack=JSON.parse(e.data),tag=await hash(pending)
        if(c!==ctx)return
        if(ack.schema!=="subactor.duplex/av-receipt/v1"||ack.id!==pending.id||ack.stage!=="RECORDED"||
           ack.seq!==pending.seq||ack.hash!==tag||ack.execution_authority!==false||ack.verified!==false)
          throw Error("ACK_BINDING")
        clearTimeout(c.wait);busy=false;await sync()
      }catch(err){if(ctx===c){busy=false;fail(err)}}
    }
    for(const p of c.peers)p.onconnectionstatechange=()=>{
      if(ctx===c&&p.connectionState==="failed"){end();show("link","Awaria ICE • połącz ponownie")}
    }
    await a.setLocalDescription(await a.createOffer());await signal(a,b)
    if(ctx!==c)return
    await b.setLocalDescription(await b.createAnswer());await signal(b,a)
    if(ctx!==c)return
    inspect(c)
    c.timers.push(setInterval(()=>meters(c),250))
    c.timeout=setTimeout(()=>{if(ctx===c)end()},300000)
    if(!reading)await sync()
  }catch(e){if(c===ctx){end();show("link",e.message)}}
}
el("scene").onchange=()=>{
  if(ctx){ctx.scene=el("scene").value;ctx.turn++;ctx.sent.clear();invalidate(ctx)}
}
el("start").onclick=el("restart").onclick=start
el("stop").onclick=end
el("sync").onclick=sync
el("record").onclick=()=>send(false)
el("retry").onclick=()=>send(true)
window.addEventListener("pagehide",end)
window.addEventListener("storage",e=>{if(e.key===KEY){fault=true;note("Zmiana w drugiej karcie. Odczytaj historię.");controls()}})
sync()
