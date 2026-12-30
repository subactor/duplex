"use strict"
const el=id=>document.getElementById(id)
const show=(id,text)=>{el(id).textContent=text}
const setState=t=>show("status",t)
const here=c=>active===c
const base="/studio/media/"
const SPEECH_GAP="[przerwa — możliwa utrata fragmentu mowy]"
let active=null, generation=0, docToken=0, docAbort=null, resumeConfig=null
function markTranscriptGap(text){
  const t=(text||"").trim()
  if(!t)return ""
  return t.endsWith(SPEECH_GAP)?t:t+"\n"+SPEECH_GAP
}
function captureResume(c,{markGap=false}={}){
  const priorTranscript=markGap?markTranscriptGap(c.text):(c.text||"")
  resumeConfig={
    demo:Boolean(c.demo),video:Boolean(c.video),mic:Boolean(c.mic),
    ocr:Boolean(c.ocr),hog:Boolean(c.hog),
    facing:el("facing")?.value||"",
    cameraDevice:el("cameraDevice")?.value||"",
    micDevice:el("micDevice")?.value||"",
    priorTranscript,
    hasGap:Boolean(markGap),
  }
  const btn=el("resume")
  if(btn){btn.hidden=false;btn.disabled=false}
  return resumeConfig
}
async function sample(name,signal){
  const res=await fetch(base+"sample/"+name,{signal,cache:"no-store"})
  if(!res.ok)throw Error("Brak próbki")
  return res.blob()
}
async function scan(blob,page,isFrame,signal){
  if(blob.size>(isFrame?1048576:6291456))throw Error("Zbyt duży plik")
  const r=await fetch(base+"analyze?page="+page,{method:"POST",body:blob,signal,cache:"no-store",
    headers:{"Content-Type":blob.type,"X-Duplex-Input":isFrame?"camera":"document","X-Duplex-Consent":"once"}})
  const d=await r.json()
  if(!r.ok||d.schema!=="subactor.duplex/document-read/v1"||
     d.execution_authority!==false||d.verified!==false)throw Error(d.code||"Odrzucony dokument")
  return d
}
async function documentInput(demo){
  const id=++docToken
  docAbort?.abort()
  docAbort=new AbortController()
  const signal=docAbort.signal
  show("docstate","Odczytuję…");show("document","—");show("fields","—")
  try{
    const blob=demo?await sample("card.pdf",signal):el("file").files[0]
    if(!blob)throw Error("Wybierz plik")
    const page=demo?1:Number(el("page").value)
    if(!Number.isInteger(page)||page<1||page>30)throw Error("Wybierz stronę 1–30")
    const result=await scan(blob,page,false,signal)
    if(id!==docToken)return
    show("docstate",result.engine+" · "+result.chars+" znaków · "+result.elapsed_ms+
         " ms · "+result.state+(result.truncated?" · ucięto tekst":""))
    show("document",result.text||"Brak rozpoznanego tekstu")
    show("fields",Object.entries({id:"Numer",amount:"Kwota",date:"Data"}).map(([k,label])=>{
      const f=result.fields[k];return label+" · "+(f.value??f.status)
    }).join("\n"))
  }catch(e){if(id===docToken)show("docstate",e.message)}
}
function closeMic(c){
  if(!c)return
  for(const t of c.src?.getAudioTracks()||[])t.stop()
  if(c.worklet){c.worklet.port.onmessage=null;c.worklet.disconnect()}
  if(c.voice)try{c.voice.stop()}catch{}
  c.closing=true;el("finish").disabled=true
}
function stop(message="Sesja zatrzymana",opts={}){
  const c=active
  if(!c)return
  active=null
  clearTimeout(c.flushDeadline);clearTimeout(c.drainDeadline)
  if(c.callback!=null)el("screen").cancelVideoFrameCallback?.(c.callback)
  el("pause").hidden=true
  el("pause").textContent="Wstrzymaj obraz próbki"
  el("health").setAttribute?.("data-warning","0")
  for(const k of ["health","focus","score","meter","timing","stable"])show(k,"—")
  c.abort.abort();clearTimeout(c.limit);clearTimeout(c.asrDeadline);clearTimeout(c.loss);clearInterval(c.tick);clearInterval(c.paint)
  closeMic(c)
  for(const t of c.src?.getTracks()||[])t.stop()
  if(c.socket && c.socket.readyState<2)c.socket.close()
  if(c.remoteAudio)c.remoteAudio.srcObject=null
  el("capture").width=1;el("capture").height=1
  for(const pc of c.peers)pc.close()
  c.audio?.close().catch(()=>{})
  el("screen").srcObject=null;el("screen").hidden=false
  el("real").disabled=el("lab").disabled=false;el("stop").disabled=true
  for(const k of ["camera","mic","ocr","hog","facing","cameraDevice","micDevice"]){const node=el(k);if(node){node.disabled=false;if(["camera","mic","ocr","hog"].includes(k))node.checked=false}}
  show("stats","WebRTC wyłączone")
  show("vision","—");show("regions","—");show("readout","—");show("asr","Zatrzymana")
  if(opts.keepResume){
    if(opts.preservedTranscript){
      show("transcript",opts.preservedTranscript)
      el("transcript")?.setAttribute?.("data-gap",opts.hasGap?"1":"0")
    }else{
      show("transcript","—")
      el("transcript")?.setAttribute?.("data-gap",opts.hasGap?"1":"0")
    }
  }else{
    resumeConfig=null
    const btn=el("resume");if(btn){btn.hidden=true;btn.disabled=false}
    show("transcript","—")
    el("transcript")?.setAttribute?.("data-gap","0")
  }
  setState(message)
}
function speech(c){
  return new Promise((ok,no)=>{
    const wsProto=location.protocol==="https:"?"wss://":"ws://"
    const ws=c.socket=new WebSocket(wsProto+location.host+base+"speech","duplex.audio.v1")
    const timer=c.asrDeadline=setTimeout(()=>no(Error("Nie udało się otworzyć STT")),15000)
    ws.onopen=()=>ws.send(JSON.stringify({schema:"subactor.duplex/stt-open/v1",rate:16000,
        format:"s16le-mono",consent:true,epoch:c.id}))
    ws.onmessage=e=>{
      if(!here(c)||c.degraded)return
      try{
        const r=JSON.parse(e.data)
        if(r.schema!=="subactor.duplex/stt/v1"||r.epoch!==c.id||r.verified!==false||
           r.execution_authority!==false||!Number.isInteger(r.seq)||r.seq>c.seq||r.seq<0||
           typeof r.text!=="string"||r.text.length>4000||c.final)throw Error("STT_BINDING")
        if(r.kind==="ready"&&!c.ready&&r.seq===0){c.ready=true;clearTimeout(timer);ok();return}
        if(!c.ready)throw Error("STT_NOT_READY")
        if(r.kind==="final"){
          if(!c.closing||r.seq!==c.seq||r.seq!==c.ack)throw Error("STT_FINAL")
          clearTimeout(c.asrDeadline)
        }else if(!["segment","partial"].includes(r.kind)||r.seq!==c.ack+1)throw Error("STT_SEQUENCE")
        if(r.kind!=="final"&&c.sent){
          const start=c.sent.get(r.seq)
          if(start===undefined)throw Error("STT_MISSING")
          c.sent.delete(r.seq)
          c.sttTime=Quality.sample(c.sttSeries,performance.now()-start)
        }
        if(r.kind!=="partial"&&r.text){
          const score=r.confidence
          if(score!=null&&(!Number.isFinite(score)||score<0||score>1))throw Error("STT_SCORE")
          show("score",score==null?"Brak oceny modelu dla fragmentu":
            "Ostatni fragment · średnia ocen Vosk "+score.toFixed(2)+" · sprawdź słowa i cyfry")
        }
        c.ack=r.seq
        if(r.kind!=="partial"&&r.text)c.text=(c.text+" "+r.text).trim().slice(-3000)
        show("transcript",(c.text+(r.kind==="partial"?" "+r.text:"")).trim()||"—")
        show("asr",r.kind==="final"?"Zakończono":"Vosk PL · "+r.seq+" okien · "+r.kind)
        if(r.kind==="final")c.final=true
      }catch{stop("Niezgodna odpowiedź STT")}
    }
    ws.onclose=e=>{
      clearTimeout(timer)
      if(!here(c)){no(Error("Zatrzymano"));return}
      if(!c.final&&!c.degraded){
        no(Error(e?.code===1013?"STT zajęte przez inną sesję":"STT zajęte lub niedostępne"))
        if(c.ready)audioFailure(c,"Połączenie z STT zakończone")
      }
    }
  })
}
function audioFailure(c,message){
  if(!here(c)||c.degraded)return
  const saved=captureResume(c,{markGap:true})
  if(!c.video||c.demo){
    stop(message,{keepResume:true,preservedTranscript:saved.priorTranscript,hasGap:true})
    show("asr",message+" · możliwa utrata fragmentu mowy — użyj Wznów sesję")
    return
  }
  c.degraded=true
  clearTimeout(c.flushDeadline);clearTimeout(c.drainDeadline);clearTimeout(c.asrDeadline)
  closeMic(c)
  if(c.socket&&c.socket.readyState<2)c.socket.close()
  if(c.remoteAudio)c.remoteAudio.srcObject=null
  c.audio?.close().catch(()=>{})
  c.sent.clear();c.text=saved.priorTranscript
  if(saved.priorTranscript){
    show("transcript",saved.priorTranscript)
    el("transcript")?.setAttribute?.("data-gap","1")
  }else{
    show("transcript","—")
    el("transcript")?.setAttribute?.("data-gap","1")
  }
  show("meter","—");show("score","—")
  show("asr",message+" · możliwa utrata fragmentu mowy — użyj Wznów sesję")
  setState("Kamera pozostaje aktywna · mikrofon wyłączony")
}
async function audioIn(c,track){
  const a=c.audio, stream=new MediaStream([track])
  c.remoteAudio=document.createElement("audio")
  c.remoteAudio.muted=true;c.remoteAudio.autoplay=true;c.remoteAudio.srcObject=stream
  const input=a.createMediaStreamSource(stream),sink=a.createGain()
  const w=c.worklet=new AudioWorkletNode(a,"duplex-pcm")
  sink.gain.value=0
  input.connect(w);w.connect(sink);sink.connect(a.destination)
  c.input=input
  w.port.onmessage=e=>{
    if(!here(c)||c.closing)return
    if(e.data?.kind==="flushed"){
      if(!c.flushing||!Number.isInteger(e.data.tail)||e.data.tail<0||e.data.tail>=3200){
        audioFailure(c,"Błąd domknięcia PCM");return
      }
      clearTimeout(c.flushDeadline)
      completeSpeech(c)
      return
    }
    const ws=c.socket
    if(ws.readyState!==1||ws.bufferedAmount>32000||c.seq-c.ack>=12){
      audioFailure(c,"Przekroczony bufor STT.");return
    }
    if(e.data?.byteLength!==6400){audioFailure(c,"Błąd PCM");return}
    const level=Quality.sound(e.data)
    c.pcmAt=performance.now()
    const label={LOW:"Cisza lub cicho",SIGNAL:"Sygnał",CLIP:"Przesterowanie"}[level.state]
    show("meter",label+" · "+level.db+" dBFS")
    const msg=new Uint8Array(6404)
    new DataView(msg.buffer).setUint32(0,++c.seq,false)
    msg.set(new Uint8Array(e.data),4)
    c.sent.set(c.seq,c.pcmAt)
    try{ws.send(msg)}catch{audioFailure(c,"Błąd wysyłania mowy");return}
    if(!c.flushing)el("finish").disabled=false
  }
}
function finish(){
  const c=active
  if(!c||!c.socket||c.closing||c.flushing)return
  if(!c.worklet){completeSpeech(c);return}
  c.flushing=true
  el("finish").disabled=true
  show("asr","Zamykam ostatnie okno dźwięku…")
  for(const t of c.src?.getAudioTracks()||[])t.stop()
  c.flushDeadline=setTimeout(()=>audioFailure(c,"Brak ostatniego okna PCM"),1600)
  c.drainDeadline=setTimeout(()=>{if(here(c)&&!c.closing)c.worklet.port.postMessage("flush")},250)
}
function completeSpeech(c){
  closeMic(c)
  if(!c.socket||c.socket.readyState!==1){audioFailure(c,"Brak połączenia STT");return}
  c.asrDeadline=setTimeout(()=>{if(here(c)&&!c.final)audioFailure(c,"Brak końcowej odpowiedzi STT")},8000)
  try{c.socket.send(JSON.stringify({schema:"subactor.duplex/stt-close/v1",epoch:c.id}))}catch{audioFailure(c,"Błąd zamknięcia STT")}
}
async function negotiate(a,b){
  if(a.iceGatheringState!=="complete")await new Promise((ok,no)=>{
    const timer=setTimeout(()=>done(Error("Limit ICE")),6000)
    function done(e){clearTimeout(timer);a.removeEventListener("icegatheringstatechange",test);if(e)no(e);else ok()}
    function test(){if(a.iceGatheringState==="complete")done()}
    a.addEventListener("icegatheringstatechange",test);test()
  })
  await b.setRemoteDescription(a.localDescription)
}
async function fixture(c){
  const signal=c.abort.signal
  const [img,wav]=await Promise.all([sample("card.png",signal),sample("speech.wav",signal)])
  const bitmap=await createImageBitmap(img)
  const buffer=await c.audio.decodeAudioData(await wav.arrayBuffer())
  if(!here(c)){bitmap.close();return}
  const canvas=el("card"),g=canvas.getContext("2d")
  g.drawImage(bitmap,0,0,960,540);bitmap.close()
  const dst=c.audio.createMediaStreamDestination()
  c.voice=c.audio.createBufferSource();c.voice.buffer=buffer;c.voice.loop=true;c.voice.connect(dst)
  const stream=canvas.captureStream(10)
  let frame=0
  c.paint=setInterval(()=>{
    if(c.paused)return
    g.fillStyle="#115752";g.fillRect(0,505,960,35)
    g.fillStyle="#f1faf3";g.font="18px monospace";g.fillText("TEST   /   "+(++frame),28,529)
  },100)
  stream.addTrack(dst.stream.getAudioTracks()[0]);c.src=stream
}
function invalidate(c){
  c.view++;c.good=0;c.prev=null;c.lastRead=null;show("stable","—")
  show("readout","—");show("regions","—")
}
function framesIn(c){
  const v=el("screen")
  if(!v.requestVideoFrameCallback)return
  const mark=()=>{
    if(!here(c))return
    if(!c.paused){c.lastFrame=performance.now();c.frame++}
    c.callback=v.requestVideoFrameCallback(mark)
  }
  c.callback=v.requestVideoFrameCallback(mark)
}
function watch(c){
  const now=performance.now()
  const result=Quality.health(now,{...c,mic:c.mic&&!c.degraded,pending:c.sent.size,oldest:c.sent.values().next().value})
  const stale=c.paused||c.loss||result.video==="STALE"
  if(stale){
    if(!c.stale)invalidate(c)
    show("vision","Brak aktualnej klatki");show("focus","—")
  }
  c.stale=Boolean(stale)
  const warn=stale||result.audio==="STALE"||result.ack==="LATE"||c.degraded
  const video=!c.video?"wył.":stale?"przerwa":c.frame?"świeży":"oczekiwanie"
  const audio=c.degraded?"błąd":result.audio==="OFF"?"wył.":result.audio==="STALE"?"przerwa":c.seq?"płynie":"oczekiwanie"
  show("health","Obraz "+video+" · PCM "+audio+" · STT w toku "+c.sent.size+(result.ack==="LATE"?" · opóźnienie":""))
  el("health").setAttribute("data-warning",warn?"1":"0")
  const fmt=(name,t)=>name+" "+(t?t.p50+"/"+t.p95+" ms (n="+t.n+")":"—")
  show("timing","p50/p95 · "+fmt("odpowiedź STT",c.sttTime)+" · "+fmt("OCR kadru",c.ocrTime))
  if(now-c.hogAt>4500)show("regions","—")
  if(now-c.ocrAt>5500){show("readout","—");show("stable","—");c.lastRead=null}
  if(!c.closing&&c.mic&&now-c.pcmAt>(c.seq?4500:9500))audioFailure(c,"Przerwa PCM")
}
async function inspect(c){
  const v=el("screen"),can=el("capture")
  if(!here(c)||c.stale||!c.frame||v.readyState<2||!v.videoWidth||c.lastInspected===c.frame)return
  c.lastInspected=c.frame
  const scale=Math.min(1,1440/Math.max(v.videoWidth,v.videoHeight))
  const w=Math.round(scale*v.videoWidth),h=Math.round(scale*v.videoHeight)
  if(can.width!==w||can.height!==h){can.width=w;can.height=h;invalidate(c)}
  const g=can.getContext("2d",{willReadFrequently:true})
  g.drawImage(v,0,0,w,h)
  const data=g.getImageData(0,0,w,h).data
  const q=Quality.visual(data,w,h,c.prev)
  c.prev=q.small
  show("vision",w+" × "+h+" · jasność "+q.luma+"/255 · zmiana "+Math.round(q.motion*100)+"%")
  const hint={DARK:"Doświetl kadr",WHITE:"Sprawdź prześwietlenie",MOVING:"Ustabilizuj obraz",FLAT:"Brak wyraźnych krawędzi",OK:"Kadr stabilny"}
  show("focus",hint[q.state])
  if(q.state!=="OK"){
    invalidate(c);c.prev=q.small
    if(q.state!=="MOVING")return
  }else c.good++
  const canRead=c.ocr&&c.good>=2
  if((!canRead&&!c.hog)||c.scanning||performance.now()<c.nextOCR)return
  c.scanning=true;c.nextOCR=performance.now()+1700
  const view=c.view, sent=performance.now()
  try{
    const blob=await new Promise(ok=>can.toBlob(ok,"image/jpeg",.88))
    if(!here(c)||!blob||view!==c.view||c.stale||c.loss)return
    if(c.hog){
      try{
        const res=await fetch(base+"analyze",{method:"POST",body:blob,signal:c.abort.signal,cache:"no-store",
          headers:{"X-Duplex-Input":"silhouettes","X-Duplex-Consent":"once","Content-Type":"image/jpeg"}})
        const r=await res.json()
        if(!res.ok||r.schema!=="subactor.duplex/regions/v1"||r.verified!==false||r.execution_authority!==false)
          throw Error("HOG niedostępny")
        if(here(c)&&view===c.view&&performance.now()-sent<3000){
          c.hogAt=sent
          show("regions","HOG · kandydaci "+r.candidates+" · do sprawdzenia")
        }
      }catch{if(here(c)&&view===c.view)show("regions","HOG niedostępny")}
    }
    if(!here(c)||!canRead||view!==c.view||c.stale||c.loss)return
    const r=await scan(blob,1,true,c.abort.signal)
    if(here(c)&&view===c.view && performance.now()-sent<5000){
      c.lastRead=Quality.consensus(c.lastRead,r.fields,sent)
      show("stable",c.lastRead.summary)
      c.ocrAt=sent
      c.ocrTime=Quality.sample(c.ocrSeries,performance.now()-sent)
      show("readout",r.text.slice(0,600)||"Brak tekstu")
    }
  }catch(e){if(here(c)&&view===c.view){c.lastRead=null;show("stable","—");show("readout",e.message)}}
  finally{c.scanning=false}
}
async function stats(c){
  if(!here(c)||c.counting)return
  c.counting=true
  try{
    const values=await c.peers[1].getStats()
    if(!here(c))return
    const inbound=Array.from(values.values()).filter(r=>r.type==="inbound-rtp")
    const frames=inbound.find(r=>r.kind==="video")?.framesDecoded||0
    const packets=inbound.find(r=>r.kind==="audio")?.packetsReceived||0
    show("stats",frames+" klatek · "+packets+" pakietów audio · sesja "+c.id)
    if(!el("screen").requestVideoFrameCallback&&frames>c.frame&&!c.paused){
      c.frame=frames;c.lastFrame=performance.now()
    }
  }finally{c.counting=false}
}
function mediaConstraints(video,audio){
  let v=false
  if(video){
    const camId=el("cameraDevice")?.value||""
    const facing=el("facing")?.value||""
    v={width:{ideal:1280},height:{ideal:720}}
    if(camId)v.deviceId={exact:camId}
    else if(facing==="environment"||facing==="user")v.facingMode={ideal:facing}
  }
  let a=false
  if(audio){
    const micId=el("micDevice")?.value||""
    a=micId?{deviceId:{exact:micId}}:true
  }
  return {video:v,audio:a}
}
function fillSelect(sel,items,fallbackLabel,defaultLabel){
  if(!sel||typeof document.createElement!=="function"||typeof sel.replaceChildren!=="function")return
  const prev=sel.value||""
  const opts=[]
  const add=(value,label)=>{const o=document.createElement("option");o.value=value;o.textContent=label;opts.push(o)}
  add("",defaultLabel)
  items.forEach((d,i)=>add(d.deviceId||"",d.label||`${fallbackLabel} ${i+1}`))
  sel.replaceChildren(...opts)
  sel.value=items.some(d=>d.deviceId===prev)?prev:""
}
function hostSummary(){
  if(typeof location==="undefined")return {host:"127.0.0.1",loopback:true,proto:"HTTP/WS"}
  const host=location.host||"127.0.0.1"
  const name=(location.hostname||"").toLowerCase()
  const loopback=!name||name==="127.0.0.1"||name==="localhost"||name==="::1"||name==="[::1]"
  const proto=location.protocol==="https:"?"HTTPS/WSS":"HTTP/WS"
  return {host,loopback,proto}
}
function updatePrivacyNotice(){
  const info=hostSummary()
  const target=el("targetHost")
  if(target)target.textContent=info.host
  const notice=el("processingNotice")
  if(notice){
    notice.textContent=info.loopback
      ? "Analiza na lokalnym serwerze ("+info.host+"). Bez usług zewnętrznych i bez zapisu surowych klatek, dźwięku ani dokumentów do Registry lub na dysk. Urządzenia są wyłączone do chwili wyboru."
      : "Analiza na serwerze Duplex ("+info.host+", "+info.proto+"). Bez usług zewnętrznych i bez zapisu surowych klatek, dźwięku ani dokumentów do Registry lub na dysk. Urządzenia są wyłączone do chwili wyboru."
  }
}
async function refreshDevices(){
  if(typeof navigator==="undefined"||!navigator.mediaDevices?.enumerateDevices)return
  const list=await navigator.mediaDevices.enumerateDevices()
  if(!Array.isArray(list))return
  fillSelect(el("cameraDevice"),list.filter(d=>d.kind==="videoinput"),"Kamera","Automatyczna")
  fillSelect(el("micDevice"),list.filter(d=>d.kind==="audioinput"),"Mikrofon","Automatyczny")
}
function suspendSession(reason,{markGap=true,offline=false}={}){
  if(!active)return
  const saved=captureResume(active,{markGap:Boolean(markGap&&active.mic)})
  stop(reason,{keepResume:true,preservedTranscript:saved.priorTranscript,hasGap:saved.hasGap})
  if(saved.hasGap){
    el("transcript")?.setAttribute?.("data-gap","1")
    show("asr","Przerwa — możliwa utrata fragmentu mowy. Użyj Wznów sesję.")
  }
  if(offline&&el("resume"))el("resume").disabled=true
}
function resumeSession(){
  if(!resumeConfig)return
  const cfg={...resumeConfig}
  if(active)stop("Wznawianie sesji…",{keepResume:true,preservedTranscript:cfg.priorTranscript,hasGap:cfg.hasGap})
  for(const k of ["camera","mic","ocr","hog"]){const node=el(k);if(node)node.checked=Boolean(cfg[k==="camera"?"video":k])}
  for(const k of ["facing","cameraDevice","micDevice"]){const node=el(k);if(node)node.value=cfg[k]||""}
  const btn=el("resume");if(btn){btn.hidden=true;btn.disabled=false}
  return start(cfg.demo,{priorTranscript:cfg.priorTranscript,hasGap:cfg.hasGap})
}
async function start(demo,opts={}){
  if(active)return
  const video=demo||el("camera").checked,audio=demo||el("mic").checked
  if(!video&&!audio){setState("Wybierz kamerę lub mikrofon.");return}
  const priorTranscript=opts.priorTranscript||""
  const c=active={id:++generation,abort:new AbortController(),demo,video,ocr:demo||el("ocr").checked,hog:demo||el("hog").checked,
    mic:audio,pcmAt:performance.now(),frame:0,good:0,stale:false,
    sttSeries:[],ocrSeries:[],sent:new Map(),peers:[],text:priorTranscript,seq:0,ack:0,view:0,nextOCR:0,lastFrame:performance.now(),ocrAt:0,hogAt:0}
  el("real").disabled=el("lab").disabled=true;el("stop").disabled=false
  const btn=el("resume");if(btn){btn.hidden=true;btn.disabled=false}
  if(priorTranscript){
    show("transcript",priorTranscript)
    el("transcript")?.setAttribute?.("data-gap",opts.hasGap?"1":"0")
  }
  for(const k of ["camera","mic","ocr","hog","facing","cameraDevice","micDevice"]){const node=el(k);if(node)node.disabled=true}
  el("screen").hidden=!video;el("pause").hidden=!demo
  c.limit=setTimeout(()=>{if(here(c))suspendSession("Osiągnięto limit czasu sesji — kliknij Wznów sesję, aby kontynuować.",{markGap:c.mic})},300000)
  setState(demo?"Ładowanie próbki…":"Oczekiwanie na zgodę urządzenia…")
  try{
    if(audio){c.audio=new AudioContext();await c.audio.resume()}
    if(!here(c))return
    if(demo)await fixture(c)
    else{
      const stream=await navigator.mediaDevices.getUserMedia(mediaConstraints(video,audio))
      if(!here(c)){stream.getTracks().forEach(t=>t.stop());return}
      c.src=stream
      refreshDevices().catch(()=>{})
      for(const t of stream.getTracks())t.onended=()=>{if(!here(c))return;if(t.kind==="audio"){if(!c.closing&&!c.flushing)audioFailure(c,"Utracono mikrofon")}else stop("Utracono kamerę")}
    }
    if(!here(c))return
    if(audio){
      show("asr","Ładowanie Vosk PL…")
      try{
        await c.audio.audioWorklet.addModule("/studio/pcm.js")
        if(!here(c))return
        await speech(c)
      }catch(e){if(!here(c))return;audioFailure(c,e.message);if(!here(c))return}
    }
    if(!here(c))return
    const a=new RTCPeerConnection({iceServers:[]}),b=new RTCPeerConnection({iceServers:[]})
    c.peers=[a,b]
    b.ontrack=e=>{
      if(!here(c))return
      if(e.track.kind==="video"){el("screen").srcObject=new MediaStream([e.track]);framesIn(c)}
      else if(!c.degraded)audioIn(c,e.track).catch(()=>audioFailure(c,"Błąd odbioru PCM"))
    }
    for(const t of c.src.getTracks())if(t.readyState!=="ended")a.addTrack(t,c.src)
    a.onconnectionstatechange=()=>{
      if(!here(c))return
      if(a.connectionState==="connected"&&c.voice&&!c.started){c.started=true;c.voice.start(c.audio.currentTime+0.65)}
      if(a.connectionState==="connected"){clearTimeout(c.loss);c.loss=null}
      if(a.connectionState==="disconnected"&&!c.loss){
        invalidate(c);show("vision","Przerwa WebRTC")
        c.loss=setTimeout(()=>{if(here(c)&&a.connectionState!=="connected")stop("Utracono WebRTC")},3500)
      }
      if(a.connectionState==="failed")stop("Przerwano WebRTC")
    }
    await a.setLocalDescription(await a.createOffer());await negotiate(a,b)
    if(!here(c))return
    await b.setLocalDescription(await b.createAnswer());await negotiate(b,a)
    if(!here(c))return
    c.lastFrame=c.pcmAt=performance.now()
    c.tick=setInterval(()=>{
      if(!here(c))return
      watch(c)
      if(!here(c))return
      if(video)inspect(c).catch(()=>{if(here(c))show("vision","Klatka niedostępna")})
      stats(c).catch(()=>{if(here(c))show("stats","Brak statystyk")})
    },400)
    if(!c.degraded){
      const info=hostSummary()
      const hostLabel=info.loopback?"lokalna":info.host
      setState(demo?"Próbka w pętli • mowa syntetyczna i karta PDF":"Aktywna sesja ("+hostLabel+") • wyniki do ręcznego sprawdzenia")
    }
  }catch(e){if(here(c))stop("Przerwano • "+e.message)}
}
el("analyze").onclick=()=>documentInput(false)
el("pdf").onclick=()=>documentInput(true)
el("real").onclick=()=>start(false)
el("lab").onclick=()=>start(true)
el("pause").onclick=()=>{
  const c=active
  if(!c?.demo)return
  c.paused=!c.paused
  invalidate(c)
  if(!c.paused){c.lastFrame=0;c.lastInspected=c.frame;c.nextOCR=0}
  el("pause").textContent=c.paused?"Wznów obraz próbki":"Wstrzymaj obraz próbki"
  watch(c)
}
el("finish").onclick=finish
el("stop").onclick=()=>stop()
if(el("resume"))el("resume").onclick=()=>resumeSession()
function clear(){
  stop();docToken++;docAbort?.abort()
  resumeConfig=null
  const btn=el("resume");if(btn){btn.hidden=true;btn.disabled=false}
  el("health").setAttribute?.("data-warning","0")
  el("transcript")?.setAttribute?.("data-gap","0")
  for(const k of ["document","fields","readout","transcript","vision","regions","stable","score","meter","timing","health","focus"])show(k,"—")
  el("file").value="";show("docstate","Wyczyszczono")
}
el("clear").onclick=clear
if(typeof window!=="undefined"){
  window.addEventListener?.("pagehide",clear)
  window.addEventListener?.("freeze",()=>{if(active)suspendSession("Karta uśpiona — zwolniono kamerę i mikrofon. Po powrocie kliknij Wznów sesję.",{markGap:active.mic})})
  window.addEventListener?.("offline",()=>{if(active)suspendSession("Utracono sieć — sesja wstrzymana. Po powrocie sieci kliknij Wznów sesję.",{markGap:active.mic,offline:true})})
  window.addEventListener?.("online",()=>{if(resumeConfig&&!active){const btn=el("resume");if(btn){btn.hidden=false;btn.disabled=false}setState("Sieć wróciła — kliknij Wznów sesję, aby kontynuować")}})
}
if(typeof document!=="undefined"){
  document.addEventListener?.("visibilitychange",()=>{if(document.hidden&&active)suspendSession("Karta uśpiona — zwolniono kamerę i mikrofon. Po powrocie kliknij Wznów sesję.",{markGap:active.mic})})
}
updatePrivacyNotice()
refreshDevices().catch(()=>{})
if(typeof navigator!=="undefined")navigator.mediaDevices?.addEventListener?.("devicechange",()=>refreshDevices().catch(()=>{}))
