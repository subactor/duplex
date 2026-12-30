"use strict"
// 200 ms at 16 kHz. Average each input interval, preserve timing across render blocks.
class PCM extends AudioWorkletProcessor{
  constructor(){
    super()
    this.data=new DataView(new ArrayBuffer(6400))
    this.n=0; this.phase=0; this.sum=0; this.samples=0
    this.done=false
    this.port.onmessage=e=>{
      if(this.done||e.data!=="flush")return
      this.done=true
      if(this.samples)this.append(this.sum/this.samples)
      const tail=this.n
      if(tail)this.publish()
      this.port.postMessage({kind:"flushed",tail})
    }
  }
  publish(){
    const buffer=this.data.buffer
    this.port.postMessage(buffer,[buffer])
    this.data=new DataView(new ArrayBuffer(6400));this.n=0
  }
  append(v){
    this.data.setInt16(this.n*2,Math.round(Math.max(-1,Math.min(1,v))*32767),true)
    if(++this.n===3200)this.publish()
  }
  process(inputs){
    if(this.done)return false
    const channel=inputs[0]?.[0]
    if(!channel)return true
    for(const v of channel){
      this.sum+=v;this.samples++;this.phase+=16000
      if(this.phase>=sampleRate){
        this.phase-=sampleRate
        const s=Math.max(-1,Math.min(1,this.sum/this.samples))
        this.sum=0;this.samples=0
        this.append(s)
      }
    }
    return true
  }
}
registerProcessor("duplex-pcm",PCM)
