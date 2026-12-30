"use strict"
// Exercise UI state transitions on doubles. No WebRTC implementation or HTTP server.
const assert=require("node:assert/strict")
const fs=require("node:fs"), vm=require("node:vm")
const script=p=>fs.readFileSync(__dirname+"/../studio/ui/"+p,"utf8")
const html=script("rtc.html")
const dom=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],{textContent:""}]))
const track=()=>({stop(){}})
const stream={getTracks:()=>[track()],getVideoTracks:()=>[track()],getAudioTracks:()=>[track()]}
dom.canvas.getContext=()=>({fillRect(){},fillText(){}})
dom.canvas.captureStream=()=>stream
dom.lost.checked=true
dom.save.disabled=true
let writes=0,ended=0
const peers=[]
class FakePC {
  constructor(arg){
    assert.equal(arg.iceServers.length,0)
    this.iceGatheringState="complete";this.channels=[]
    peers.push(this)
  }
  addTrack(){}
  async createOffer(){return {type:"offer"}}
  async createAnswer(){return {type:"answer"}}
  async setLocalDescription(x){this.localDescription=x}
  async setRemoteDescription(x){
    if(x.type!=="answer")return
    const other=peers[peers.indexOf(this)+1]
    other.ontrack({track:{kind:"video"},streams:[stream]})
    for(const c of this.channels){
      const remote={...c}
      other.ondatachannel({channel:remote})
      c.send=data=>remote.onmessage({data})
      remote.send=data=>c.onmessage({data})
      c.onopen?.()
    }
  }
  createDataChannel(label,p){
    const c={label,maxRetransmits:null,maxPacketLifeTime:null,readyState:"open",bufferedAmount:0,
             close(){throw Error("unexpected channel")},...p}
    this.channels.push(c)
    return c
  }
  async getStats(){return new Map()}
  close(){ended++}
}
class Audio {
  async resume(){}
  createMediaStreamDestination(){return {stream}}
  createConstantSource(){return {offset:{},connect(){},start(){},stop(){}}}
  async close(){}
}
const sample={schema:"subactor.duplex/rtc-sample/v1",message_id:"m",conversation_id:"c",
  registry_revision:"r",turn:1,execution_authority:false}
async function request(path,o){
  let body
  if(path==="/studio/rtc/sample")body=sample
  else if(path==="/studio/rtc/record"){
    assert.equal(o.body,JSON.stringify(sample))
    body={...sample,stage:"RECORDED",duplicate:writes++>0,verified:false}
  }else if(path==="/studio/rtc/state"){
    body={...sample,stage:"ADVICE",cursor:2,document:{reason:"NATIVE_FAILURE"}}
  }else throw Error(path)
  return {ok:true,json:async()=>body}
}
const context=vm.createContext({document:{getElementById:k=>dom[k]},window:{addEventListener(){}},
  setTimeout,clearTimeout,setInterval,clearInterval,performance,TextEncoder,AbortSignal,
  AudioContext:Audio,RTCPeerConnection:FakePC,fetch:request})
vm.runInContext(script("rtc-policy.js"),context)
vm.runInContext(script("rtc.js"),context)
const next=()=>new Promise(r=>setImmediate(r))
;(async()=>{
  try{
    dom.go.onclick(); await next()
    assert.equal(writes,0)
    assert.equal(dom.save.disabled,false)
    dom.save.onclick();await next()
    assert.match(dom.log.textContent,/Pominięto ACK/)
    dom.lost.checked=false
    dom.save.onclick();await next()
    assert.match(dom.log.textContent,/RECORDED_DUP/)
    await dom.poll.onclick()
    assert.equal(dom.state.textContent,"ADVICE")
    assert.equal(writes,2)
    dom.end.onclick()
    assert.equal(ended,2)
    assert.equal(dom.save.disabled,true)
    assert.equal(dom.video.srcObject,null)
    console.log("PASS • UI, dwa kanały, brak automatycznego zapisu, utrata ACK i duplikat")
  }finally{dom.end.onclick()}
})().catch(err=>{console.error(err);process.exitCode=1})
