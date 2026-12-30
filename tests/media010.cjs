"use strict"
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict")
const src=k=>fs.readFileSync(__dirname+"/../studio/ui/"+k,"utf8")
const html=src("media.html")
const dom=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(x=>[x[1],{value:"",checked:false,disabled:false,textContent:""}]))
let stopped=0,devices=0,waiting,oldResponse,signal,lastConstraints
const next=()=>new Promise(r=>setImmediate(r))
const fakeStream={getTracks:()=>[{stop(){stopped++}}]}
const window={addEventListener(){}}
const env={AbortController,performance,window,setTimeout,clearTimeout,clearInterval,
    document:{getElementById:key=>dom[key]},
    navigator:{mediaDevices:{getUserMedia:c=>{lastConstraints=c;return new Promise(ok=>{devices++;waiting=ok})}}},
    fetch:async(url,options)=>{
      signal=options.signal
      assert.equal(options.headers["X-Duplex-Consent"],"once")
      assert.equal(options.headers["X-Duplex-Input"],"document")
      return new Promise(ok=>{oldResponse=ok})
    }}
vm.createContext(env)
vm.runInContext(src("quality.js"),env)
vm.runInContext(src("media.js"),env)
;(async()=>{
  assert.equal(devices,0)
  await dom.real.onclick()
  assert.equal(devices,0)
  dom.camera.checked=true
  dom.facing.value="environment"
  const p=dom.real.onclick()
  assert.equal(devices,1)
  assert.equal(lastConstraints.video.facingMode.ideal,"environment")
  assert.equal(lastConstraints.audio,false)
  assert.equal(dom.facing.disabled,true)
  assert.equal(dom.cameraDevice.disabled,true)
  assert.equal(dom.micDevice.disabled,true)
  dom.stop.onclick()
  waiting(fakeStream);await p
  assert.equal(stopped,1)
  assert.equal(dom.camera.checked,false)
  assert.equal(dom.facing.disabled,false)
  assert.equal(dom.cameraDevice.disabled,false)
  assert.equal(dom.micDevice.disabled,false)
  dom.facing.value="user"
  assert.equal(vm.runInContext("mediaConstraints(true,true).video.facingMode.ideal",env),"user")
  assert.equal(vm.runInContext("mediaConstraints(true,true).audio",env),true)
  dom.cameraDevice.value="cam-2";dom.micDevice.value="mic-2"
  const explicit=vm.runInContext("mediaConstraints(true,true)",env)
  assert.equal(explicit.video.deviceId.exact,"cam-2")
  assert.equal(explicit.video.facingMode,undefined)
  assert.equal(explicit.audio.deviceId.exact,"mic-2")
  dom.cameraDevice.value="";dom.micDevice.value="";dom.facing.value=""
  assert.equal(vm.runInContext("mediaConstraints(true,false).video.facingMode",env),undefined)
  dom.file.files=[{size:1024,type:"application/pdf"}];dom.page.value="1"
  const pending=dom.analyze.onclick()
  await next()
  dom.clear.onclick()
  assert(signal.aborted)
  oldResponse({ok:true,json:async()=>({schema:"subactor.duplex/document-read/v1",
    execution_authority:false,verified:false,text:"delayed"})})
  await pending
  assert.equal(dom.document.textContent,"—")
  assert.equal(dom.fields.textContent,"—")
  assert.equal(dom.transcript.textContent,"—")
  env.location={host:"127.0.0.1:8045"}
  let ws
  env.WebSocket=class{
    constructor(){ws=this;this.readyState=1}
    close(){this.readyState=3}
    send(){}
  }
  async function connect(){
    const pending=vm.runInContext("active={id:7,abort:new AbortController(),peers:[],ack:0,seq:0,text:''};speech(active)",env)
    answer("ready",0)
    await pending
    vm.runInContext("active.seq=1",env)
  }
  function answer(kind,seq,epoch=7){
    ws.onmessage({data:JSON.stringify({kind,seq,epoch,schema:"subactor.duplex/stt/v1",text:"próba",verified:false,execution_authority:false})})
  }
  await connect()
  answer("partial",1)
  assert.equal(dom.transcript.textContent,"próba")
  answer("partial",1)
  assert.equal(dom.transcript.textContent,"—")
  assert.equal(ws.readyState,3)
  await connect()
  answer("partial",1,6)
  assert.equal(ws.readyState,3)
  await connect()
  answer("final",1)
  assert.equal(ws.readyState,3)
  await connect()
  answer("segment",1)
  dom.finish.onclick()
  answer("final",1)
  assert.equal(dom.asr.textContent,"Zakończono")
  dom.stop.onclick()
  assert.equal(dom.transcript.textContent,"—")
  vm.runInContext(`active={id:9,video:true,mic:true,peers:[],frame:4,lastFrame:1,view:0,lastRead:{at:1},sent:new Map(),
    src:{getAudioTracks(){return [{stop(){globalThis.micStopped=true}}]},getTracks(){return []}},
    abort:new AbortController(),pcmAt:3000,ocrAt:2500,hogAt:2500,seq:7,sttSeries:[],ocrSeries:[]}`,env)
  dom.health.setAttribute=()=>{}
  env.performance={now:()=>3100}
  vm.runInContext('show("stable","old");watch(active)',env)
  assert.equal(dom.stable.textContent,"—")
  assert(dom.health.textContent.includes("Obraz przerwa · PCM płynie"))
  vm.runInContext('active.lastFrame=3040;watch(active);audioFailure(active,"STT")',env)
  assert.equal(env.micStopped,true)
  assert.equal(vm.runInContext("active.video && active.degraded",env),true)
  assert.equal(dom.transcript.textContent,"—")
  dom.stop.onclick()
  for(const k of ["regions","stable","score","meter","timing","health","focus"])dom[k].textContent="stale"
  dom.clear.onclick()
  for(const k of ["regions","stable","score","meter","timing","health","focus"])assert.equal(dom[k].textContent,"—")
  const busyP=vm.runInContext("active={id:10,abort:new AbortController(),peers:[],ack:0,seq:0,text:''};speech(active)",env)
  ws.onclose({code:1013})
  await assert.rejects(busyP,/zajęte przez inną sesję/)
  dom.stop.onclick()
  vm.runInContext(`active={id:11,video:true,mic:true,peers:[],socket:{readyState:3,close(){}},sent:new Map(),
    src:{getAudioTracks(){return [{stop(){}}]},getTracks(){return []}},abort:new AbortController()};completeSpeech(active)`,env)
  assert.equal(vm.runInContext("active.degraded",env),true)
  assert(dom.asr.textContent.includes("Brak połączenia STT"))
  dom.stop.onclick()
  console.log("PASS MEDIA011 • stale frames cleared, independent media failure")
  console.log("PASS STT010 • stale, duplicate, early final rejected and clean close")
  console.log("PASS MEDIA010 • opt-in, late device release, cancellation, stale document")
})().catch(err=>{console.error(err);process.exitCode=1})
