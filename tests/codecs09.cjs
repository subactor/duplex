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
const {spawnSync}=require("node:child_process")
function ff(args,input){
  const res=spawnSync("ffmpeg",["-nostdin","-loglevel","error",...args,"pipe:1"],
    {input,maxBuffer:40*1024*1024})
  if(res.error)throw res.error
  if(res.status)throw Error(res.stderr.toString())
  return res.stdout
}
const frames=[], expected=[]
for(const [scene,truth] of [["A",{code:"1280",figures:1,swatch:"amber"}],
    ["B",{code:"1820",figures:2,swatch:"violet"}],["X",null]]){
  for(let i=0;i<5;i++){
    P.paint(canvas,scene,i*7)
    frames.push(Buffer.from(frame))
    expected.push(truth)
  }
}
const encoded=ff(["-f","rawvideo","-pix_fmt","rgba","-video_size","800x400",
  "-framerate","12","-i","pipe:0","-pix_fmt","yuv420p","-c:v","libvpx","-threads","1",
  "-b:v","450k","-deadline","realtime","-f","ivf"],Buffer.concat(frames))
const video=ff(["-f","ivf","-i","pipe:0","-f","rawvideo","-pix_fmt","rgba"],encoded)
assert.equal(video.length,frames.length*frame.length)
for(const [i,truth] of expected.entries()){
  const data=video.subarray(i*frame.length,(i+1)*frame.length)
  assert.deepEqual(P.analyze(data),truth)
}
console.log("PASS VP8 • 15 klatek po kodowaniu i dekodowaniu")
for(const hz of [620,1130]){
  const audio=ff(["-f","lavfi","-i","sine=frequency="+hz+":sample_rate=48000:duration=1.25",
    "-c:a","libopus","-b:a","32000","-f","ogg"])
  const samples=ff(["-i","pipe:0","-ar","48000","-ac","1","-f","f32le"],audio)
  for(const start of [4800,16800,36000]){
    const spectrum=new Float32Array(1024).fill(-120)
    for(let k=1;k<120;k++){
      let re=0,im=0
      for(let n=0;n<2048;n++){
        const a=2*Math.PI*k*n/2048, v=samples.readFloatLE((start+n)*4)
        re+=v*Math.cos(a);im+=v*Math.sin(a)
      }
      spectrum[k]=20*Math.log10(Math.hypot(re,im)/2048)
    }
    assert.equal(P.frequency(spectrum,48000,2048),hz)
  }
  console.log("PASS Opus • "+hz+" Hz • 3 okna")
}
