"use strict"
const by = id => document.getElementById(id)
const log = msg => { by("log").textContent = (msg+"\n"+by("log").textContent).slice(0,3200) }
const info = msg => { by("info").textContent = msg }
let active = null, serial = 0, readSeq = 0
async function api(name, body) {
  const options = {cache:"no-store", signal:AbortSignal.timeout(4500)}
  if (body !== undefined) Object.assign(options, {
    method:"POST", headers:{"content-type":"application/json"}, body
  })
  const r = await fetch("/studio/rtc/"+name,options)
  const data = await r.json()
  if (!r.ok) throw Error(data.code || "HTTP "+r.status)
  if (data.execution_authority !== false) throw Error("Nieprawidłowy profil")
  return data
}
async function readback() {
  const token = ++readSeq
  by("state").textContent = "…"
  try {
    const s = await api("state")
    if (token !== readSeq) return
    by("state").textContent = s.stage
    log("Odczyt "+s.stage+" · kursor "+s.cursor+" · "+(s.document?.reason || s.error || "brak wyniku")+
        " · odbiór otwarty")
  } catch(e) {
    if (token === readSeq) { by("state").textContent="UNKNOWN"; log(e.message) }
  }
}
function stop(c) {
  if (!c || active !== c) return
  active=null
  for (const id of c.timers) clearInterval(id)
  for (const t of c.tracks) t.stop()
  for (const pc of c.peers) pc.close()
  if (c.audio) c.audio.close().catch(()=>{})
  by("video").srcObject=null
  by("go").disabled=false
  by("save").disabled=by("end").disabled=true
  by("frames").textContent=by("preview").textContent=by("sound").textContent="—"
  info("Zakończono. Stan zapisu sprawdzisz przez odczyt.")
}
async function signal(from,to) {
  if (from.iceGatheringState !== "complete") {
    await new Promise((ok,no)=>{
      const timer=setTimeout(()=>done(Error("Limit ICE")),6000)
      function done(e) {
        clearTimeout(timer)
        from.removeEventListener("icegatheringstatechange",check)
        if (e) no(e)
        else ok()
      }
      function check(){ if(from.iceGatheringState==="complete")done() }
      from.addEventListener("icegatheringstatechange",check)
      check()
    })
  }
  await to.setRemoteDescription(from.localDescription)
}
async function connect(c) {
  const audio=c.audio=new AudioContext()
  await audio.resume()
  if(c!==active)return
  const sample=await api("sample")
  if(c!==active)return
  const wire=c.wire=JSON.stringify(sample)
  if(new TextEncoder().encode(wire).length>1024)throw Error("Przekroczony limit próbki")
  const [a,b]=c.peers=[new RTCPeerConnection({iceServers:[]}),new RTCPeerConnection({iceServers:[]})]
  const canvas=by("canvas"),pen=canvas.getContext("2d")
  let n=0
  function draw(){
    pen.fillStyle="#113938";pen.fillRect(0,0,900,240)
    pen.fillStyle="#99e5bd";pen.font="26px monospace"
    pen.fillText("R99   /   rewizja 7   /   klatka "+(++n),36,60)
    pen.fillStyle="#f1faf3";pen.font="36px sans-serif"
    pen.fillText("Adapter PASS      Integracja FAIL",36,136)
    pen.fillStyle="#99e5bd";pen.fillRect(36,185,(n%50)*16,6)
  }
  const v=canvas.captureStream(5)
  a.addTrack(v.getVideoTracks()[0],v)
  c.tracks.push(...v.getTracks())
  draw()
  c.timers.push(setInterval(draw,200))
  b.ontrack=e=>{
    if(c===active && e.track.kind==="video")by("video").srcObject=e.streams[0]
  }
  for(const pc of c.peers){
    const dest=audio.createMediaStreamDestination()
    const silent=audio.createConstantSource()
    silent.offset.value=0
    silent.connect(dest)
    silent.start()
    const track=dest.stream.getAudioTracks()[0]
    pc.addTrack(track,dest.stream)
    c.tracks.push(silent,track)
    pc.onconnectionstatechange=()=>{
      if(active===c && pc.connectionState==="failed"){log("Utrata ICE • ponów połączenie");stop(c)}
    }
  }
  function receipt(stage){
    return JSON.stringify({schema:"subactor.duplex/rtc-receipt/v1",stage,
      conversation_id:sample.conversation_id,reply_to:sample.message_id,
      revision:sample.registry_revision,turn:sample.turn,epoch:c.epoch,
      verified:false,execution_authority:false})
  }
  const inbound=new Map()
  b.ondatachannel=e=>{
    const ch=e.channel
    if(!RTCPolicy.accept(inbound,ch))return
    if(ch.label==="preview.v1"){
      ch.onmessage=m=>{
        if(c!==active || typeof m.data!=="string" || m.data.length>256)return
        try{
          const msg=JSON.parse(m.data)
          if(RTCPolicy.fresh(c,msg,performance.now())){
            by("preview").textContent="CHECK "+msg.seq
            c.expires=c.sent.get(msg.seq)+250
          }
        }catch{}
      }
      return
    }
    ch.onmessage=async m=>{
      if(c!==active || m.data!==wire)return
      if(!c.requested) {
        RTCPolicy.send(ch,receipt("SAMPLE_OK"))
        return
      }
      const lost=c.lost
      c.requested=false
      try {
        const ack=await api("record",m.data)
        if(c!==active)return
        if(ack.stage!=="RECORDED" || ack.verified!==false ||
           ack.message_id!==sample.message_id || ack.conversation_id!==sample.conversation_id)
          throw Error("Błędny ACK")
        if(lost)log("Pominięto ACK do A. Odczytaj stan lub ponów tę samą próbkę.")
        else if(!RTCPolicy.send(ch,receipt(ack.duplicate?"RECORDED_DUP":"RECORDED")))
          log("Brak miejsca na ACK. Odczytaj stan.")
      }catch(e){if(c===active)log(e.message+" • sprawdź stan przed ponowieniem")}
      finally{if(c===active)by("save").disabled=ch.readyState!=="open"}
    }
  }
  const out=c.out=a.createDataChannel("registry.v1",{ordered:true,protocol:"duplex.v1"})
  const fast=a.createDataChannel("preview.v1",{ordered:false,maxRetransmits:0,protocol:"duplex.v1"})
  out.onopen=()=>{if(c===active && !RTCPolicy.send(out,wire))log("Bufor pełny")}
  out.onclose=()=>{if(c===active)by("save").disabled=true}
  out.onmessage=e=>{
    if(c!==active)return
    if(e.data===receipt("SAMPLE_OK")){
      info("Kanał registry.v1 działa w obie strony. Odbiorca rozpoznał próbkę bez zapisu.")
      by("save").disabled=false
      log("DSL • "+new TextEncoder().encode(wire).length+" B z dokumentu 40 000 B")
    }else if([receipt("RECORDED"),receipt("RECORDED_DUP")].includes(e.data)){
      log("Odpowiedź do A • "+JSON.parse(e.data).stage+" • sprawdź wynik osobno")
    }
  }
  await a.setLocalDescription(await a.createOffer())
  await signal(a,b)
  if(c!==active)return
  await b.setLocalDescription(await b.createAnswer())
  await signal(b,a)
  if(c!==active)return
  let seq=0
  c.timers.push(setInterval(()=>{
    if(c!==active)return
    const now=performance.now()
    if(now>=c.expires) by("preview").textContent="—"
    if(fast.readyState!=="open")return
    const msg={schema:"lab.preview/v1",epoch:c.epoch,scene:c.scene,seq:++seq,label:"CHECK"}
    c.sent.set(seq,now)
    c.sent.delete(seq-16)
    RTCPolicy.send(fast,JSON.stringify(msg))
  },80))
  c.timers.push(setInterval(async()=>{
    if(c!==active || c.measuring)return
    c.measuring=true
    try{
      const s=await Promise.all(c.peers.map(pc=>pc.getStats()))
      if(c!==active)return
      const inbound=(i,kind)=>Array.from(s[i].values()).find(x=>x.type==="inbound-rtp" && x.kind===kind)
      by("frames").textContent=inbound(1,"video")?.framesDecoded??"—"
      by("sound").textContent=[0,1].map(i=>inbound(i,"audio")?.packetsReceived??"—").join(" / ")
    }catch{if(c===active)log("Brak statystyk")}
    finally{c.measuring=false}
  },500))
}
by("go").onclick=()=>{
  if(active)return
  const c=active={epoch:++serial,scene:"demo",lastSeq:0,sent:new Map(),expires:0,peers:[],tracks:[],timers:[]}
  by("go").disabled=true
  by("end").disabled=false
  info("Negocjacja lokalna. Po 60 sekundach próba zakończy się automatycznie.")
  c.timers.push(setTimeout(()=>stop(c),60000))
  connect(c).catch(e=>{if(c===active){log(e.message);stop(c)}})
}
by("save").onclick=()=>{
  const c=active
  if(!c || by("save").disabled)return
  c.lost=by("lost").checked
  c.requested=true
  if(!RTCPolicy.send(c.out,c.wire)){
    c.requested=false
    log("Kanał zajęty lub zamknięty. Brak potwierdzenia.")
    return
  }
  readSeq++
  by("state").textContent="UNKNOWN"
  by("save").disabled=true
  log("Nadano pytanie. Czekam na odczyt.")
}
by("end").onclick=()=>stop(active)
by("poll").onclick=readback
window.addEventListener("pagehide",()=>stop(active))
