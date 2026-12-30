"use strict"
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict")
const src=k=>fs.readFileSync(__dirname+"/../studio/ui/"+k,"utf8")
const html=src("media.html")
const dom=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(x=>[x[1],{value:"",checked:false,disabled:false,textContent:"",setAttribute(){}}]))
let now=1000,sendResult,fetches=0
let pixels=Uint8Array.from({length:64*64*4},(_,i)=>Math.floor(i/16)%2?35:210)
dom.capture.getContext=()=>({drawImage(){},getImageData(){return {data:pixels}}})
dom.capture.toBlob=fn=>fn({type:"image/jpeg",size:777})
Object.assign(dom.screen,{readyState:2,videoWidth:64,videoHeight:64})
let last
const sent=[]
class FakeSocket{
  constructor(){last=this;this.readyState=1;this.bufferedAmount=0}
  send(packet){sent.push(packet)}
  close(){this.readyState=3}
}
let flush,sourceStopped=false
class Worklet{
  constructor(){this.port={postMessage:s=>{flush=s}}}
  connect(){}
  disconnect(){}
}
const env={AbortController,performance:{now:()=>now},window:{addEventListener(){}},
  setTimeout,clearTimeout,clearInterval,WebSocket:FakeSocket,location:{host:"127.0.0.1:8045"},
  MediaStream:class{},AudioWorkletNode:Worklet,
  document:{getElementById:key=>dom[key],createElement(){return {}}},
  fetch:async(_,opts)=>{
    assert.equal(opts.headers["X-Duplex-Input"],"camera")
    fetches++
    return new Promise(ok=>{sendResult=()=>ok({ok:true,json:async()=>({
      schema:"subactor.duplex/document-read/v1",verified:false,execution_authority:false,
      fields:{amount:{status:"CANDIDATE",value:"1280.00 PLN"}},text:"1280"})})})
  }}
vm.createContext(env)
const run=s=>vm.runInContext(s,env)
run(src("quality.js"))
run(src("media.js"))
const tick=()=>new Promise(ok=>setImmediate(ok))
const reply=(kind,seq,text="")=>last.onmessage({data:JSON.stringify({kind,seq,epoch:1,text,schema:"subactor.duplex/stt/v1",verified:false,execution_authority:false})})
;(async()=>{
 const c=run(`active={id:1,video:true,mic:true,ocr:true,peers:[],frame:1,lastFrame:1000,pcmAt:1000,
    abort:new AbortController(),view:0,good:0,ocrAt:0,hogAt:0,ack:0,seq:0,text:"",sent:new Map(),
    sttSeries:[],ocrSeries:[],nextOCR:0}`)
 c.src={getAudioTracks(){return [{stop(){sourceStopped=true}}]},getTracks(){return []}}
 c.audio={createMediaStreamSource(){return {connect(){}}},createGain(){return {gain:{},connect(){}}},close:async()=>{}}
 const pending=run("speech(active)")
 reply("ready",0)
 await pending
 await run("audioIn(active,{})")
 const frame=()=>{c.frame++;c.lastFrame=now;return run("inspect(active)")}
 await frame()
 assert.equal(fetches,0)
 const late=frame()
 await tick()
 assert.equal(fetches,1)
 const stream=c.worklet.port
 stream.onmessage({data:new Int16Array(3200).fill(4600).buffer})
 now+=80
 reply("partial",1,"test")
 assert.equal(dom.transcript.textContent,"test")
 pixels.fill(0)
 await frame()
 sendResult()
 await late
 assert.equal(dom.readout.textContent,"—")
 assert.equal(dom.stable.textContent,"—")
 pixels=Uint8Array.from(pixels,(_,i)=>Math.floor(i/16)%2?35:210)
 now+=2000
 await frame()
 await frame()
 for(let i=0;i<2;i++){
   const pending=frame()
   await tick()
   now+=130;sendResult();await pending
   now+=2000
 }
 assert.equal(fetches,3)
 assert(dom.stable.textContent.includes("dwa zgodne"))
 assert.equal(c.ocrTime.p50,130)
 assert.equal(c.sttTime.p95,80)
 dom.finish.onclick()
 assert(sourceStopped)
 assert.equal(sent.length,1)
 await new Promise(ok=>setTimeout(ok,310))
 assert.equal(flush,"flush")
 stream.onmessage({data:new Int16Array(3200).fill(55).buffer})
 stream.onmessage({data:{kind:"flushed",tail:277}})
 assert.equal(sent.length,3)
 assert.equal(new DataView(sent[1].buffer).getUint32(0,false),2)
 assert.equal(JSON.parse(sent[2]).schema,"subactor.duplex/stt-close/v1")
 reply("segment",2,"test");reply("final",2,"jeden")
 assert.equal(c.sent.size,0)
 assert.equal(dom.transcript.textContent,"test jeden")
 assert.equal(c.final,true)
 dom.stop.onclick()
 assert.equal(dom.stable.textContent,"—")
 assert.equal(dom.transcript.textContent,"—")
 console.log("PASS concurrent camera + audio • late frame dropped, two readings, flush before close, latency")
})().catch(err=>{console.error(err);process.exitCode=1})
