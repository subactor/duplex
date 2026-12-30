"use strict"
const assert=require("node:assert/strict")
const P=require("../studio/ui/pixels.js")
const frame=new Uint8ClampedArray(800*400*4)
let circle
function fill(x,y,w,h,color,condition=()=>true){
  const rgb=color.slice(1).match(/../g).map(s=>parseInt(s,16))
  for(let i=y;i<y+h;i++)for(let n=x;n<x+w;n++)if(condition(n,i)){
    const o=(i*800+n)*4
    frame[o]=rgb[0];frame[o+1]=rgb[1];frame[o+2]=rgb[2];frame[o+3]=255
  }
}
const canvas={
  fillRect(x,y,w,h){fill(x,y,w,h,this.fillStyle)},
  fillText(){},beginPath(){},arc(x,y,r){circle={x,y,r}},
  fill(){const {x,y,r}=circle;fill(x-r,y-r,2*r,2*r,this.fillStyle,(a,b)=>(a-x)**2+(b-y)**2<r*r)}
}
for(const [scene,expected] of [
  ["A",{code:"1280",figures:1,swatch:"amber"}],
  ["B",{code:"1820",figures:2,swatch:"violet"}],
  ["X",null]]){
  for(const i of [1,8,15,32,49,60]){
    P.paint(canvas,scene,i)
    assert.deepEqual(P.analyze(frame),expected)
    for(let n=0;n<frame.length;n++)frame[n]+=(n*31+i)%29-14
    assert.deepEqual(P.analyze(frame),expected)
  }
}
assert.equal(P.analyze(frame.fill(0)),null)
for(const n of [44100,48000]){
  for(const hz of [620,1130,1800,0]){
    const spectrum=new Float32Array(1024).fill(-110)
    spectrum[Math.round(hz*2048/n)]=-28
    assert.equal(P.frequency(spectrum,n,2048),hz===620||hz===1130?hz:0)
  }
}
console.log("PASS • 36 obrazów, pusta klatka, 8 prób widma")
