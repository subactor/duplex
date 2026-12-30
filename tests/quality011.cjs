"use strict"
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict")
const src=k=>fs.readFileSync(__dirname+"/../studio/ui/"+k,"utf8")
const Q=vm.runInNewContext(src("quality.js")+"\nQuality")
const test=(data,w,h,prev)=>Q.visual(data,w,h,prev)
const flat=new Uint8Array(64*64*4)
assert.equal(test(flat,64,64).state,"DARK")
assert.equal(test(flat.fill(255),64,64).state,"WHITE")
assert.equal(test(flat.fill(120),64,64).state,"FLAT")
const bars=Uint8Array.from(flat,(_,i)=>Math.floor(i/16)%2?35:210)
const prior=test(bars,64,64)
assert.equal(prior.state,"OK")
assert.equal(test(bars,64,64,prior.small).state,"OK")
assert.equal(test(bars.map(x=>255-x),64,64,prior.small).state,"MOVING")
const sound=new Int16Array(3200)
assert.equal(Q.sound(sound.buffer).state,"LOW")
assert.equal(Q.sound(sound.fill(32767).buffer).state,"CLIP")
assert.equal(Q.sound(sound.fill(5000).buffer).state,"SIGNAL")
const series=[]
for(let i=1;i<=200;i++)Q.sample(series,i)
const q=Q.sample(series,201)
assert.equal(q.p50,151);assert.equal(q.p95,196);assert.equal(q.n,100)
const c={video:true,mic:true,lastFrame:1,pcmAt:3000,pending:1,oldest:200}
const h=Q.health(3100,c)
assert.equal(h.video,"STALE");assert.equal(h.audio,"OK");assert.equal(h.ack,"LATE")
assert.equal(Q.health(3100,{...c,lastFrame:3000,pcmAt:0}).audio,"STALE")
console.log("PASS visual, audio, timeouts, separate clocks and p95")
function processPCM(rate,input){
  let Unit
  const out=[]
  class Processor{constructor(){this.port={postMessage:b=>out.push(b)}}}
  vm.runInNewContext(src("pcm.js"),{sampleRate:rate,AudioWorkletProcessor:Processor,registerProcessor:(_,k)=>Unit=k})
  const w=new Unit()
  for(let i=0;i<input.length;i+=128)w.process([[input.subarray(i,i+128)]])
  const before=out.length
  w.port.onmessage({data:"flush"});w.port.onmessage({data:"flush"})
  assert.equal(w.process([[input]]),false)
  const ack=out.pop()
  assert.equal(ack.kind,"flushed")
  const expected=Math.ceil(input.length*16000/rate)
  assert.equal(ack.tail,expected%3200)
  assert.equal(out.length,Math.ceil(expected/3200))
  assert.equal(before,Math.floor(input.length*16000/rate/3200))
  const raw=Buffer.concat(out.map(x=>Buffer.from(x)))
  for(let i=expected*2;i<raw.length;i++)assert.equal(raw[i],0)
  return {raw,tail:ack.tail,before,after:out.length,levels:out.map(x=>Q.sound(x).state)}
}
for(const rate of [44100,48000,96000])for(const extra of [0,1,128,777,rate/5-1]){
  const pcm=new Float32Array(rate/5+extra).fill(0.625)
  const d=processPCM(rate,pcm)
  assert(d.raw.readInt16LE(0)>0)
  if(d.tail)assert(d.raw.readInt16LE(d.raw.length-6400+2*d.tail-2)>0)
}
console.log("PASS 15 boundaries • final PCM, zero padding and idempotent flush")
if(process.argv.includes("--frame")){
  const [w,h]=process.argv.slice(-2).map(Number)
  const data=fs.readFileSync(0)
  const frame=test(data,w,h)
  console.log(JSON.stringify({state:frame.state,luma:frame.luma,edge:Math.round(frame.edge*10000)/10000}))
}
if(process.argv.includes("--stream")){
  const bytes=fs.readFileSync(0)
  const input=new Float32Array(bytes.length/4)
  for(let i=0;i<input.length;i++)input[i]=bytes.readFloatLE(i*4)
  const {before,after,tail,levels}=processPCM(48000,input)
  console.log(JSON.stringify({before,after,tail,signal:levels.filter(x=>x==="SIGNAL").length,clip:levels.filter(x=>x==="CLIP").length}))
}

const invoice=amount=>({amount:{status:"CANDIDATE",value:amount}})
const first=Q.consensus(null,invoice("100 PLN"),40)
assert(Q.consensus(first,invoice("100 PLN"),1540).summary.includes("dwa zgodne"))
assert(Q.consensus(first,invoice("101 PLN"),1540).summary.includes("zmiana"))
assert(Q.consensus(first,invoice("100 PLN"),5540).summary.includes("pierwszy"))
assert(!Q.consensus(first,{amount:{status:"CONFLICT"}},100).values.amount)
