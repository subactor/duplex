"use strict"
const fs=require("node:fs"),vm=require("node:vm"),assert=require("node:assert/strict")
const source=fs.readFileSync(__dirname+"/../studio/ui/pcm.js","utf8")
function test(rate,audio){
  let Unit
  const received=[]
  class Processor {
    constructor(){this.port={postMessage:b=>received.push(new Uint8Array(b))}}
  }
  vm.runInNewContext(source,{AudioWorkletProcessor:Processor,sampleRate:rate,
    registerProcessor:(name,obj)=>{assert.equal(name,"duplex-pcm");Unit=obj}})
  const worklet=new Unit()
  for(let n=0;n<audio.length;n+=128)worklet.process([[audio.subarray(n,n+128)]])
  assert.equal(received.length,Math.floor(audio.length*5/rate))
  assert(received.every(b=>b.byteLength===6400))
  const bytes=Buffer.concat(received)
  let energy=0
  for(let i=0;i<bytes.length;i+=2)energy+=Math.abs(bytes.readInt16LE(i))
  assert(energy>0)
  return received.length
}
if(process.argv.includes("--stream")){
  const bytes=fs.readFileSync(0)
  const pcm=new Float32Array(bytes.length/4)
  for(let i=0;i<pcm.length;i++)pcm[i]=bytes.readFloatLE(i*4)
  console.log(test(48000,pcm))
}else{
  for(const rate of [44100,48000,96000]){
    const f=new Float32Array(rate*2)
    for(let i=0;i<f.length;i++)f[i]=0.1*Math.sin(2*Math.PI*620*i/rate)
    assert.equal(test(rate,f),10)
  }
  console.log("PASS PCM010 • 44.1/48/96 kHz, 200 ms, mono S16LE")
}