"use strict"
// Pure functions for live and replay samples. No storage or networking.
const Quality=(()=>{
  function visual(data,w,h,previous){
    if(w<16||h<16||data.length!==4*w*h)throw Error("FRAME_SIZE")
    let sum=0,dark=0,light=0,diff=0,edges=0
    const small=[]
    const gray=i=>(data[i]*3+data[i+1]*6+data[i+2])/10
    for(let y=3;y<h-2;y+=6)for(let x=3;x<w-2;x+=6){
      const i=4*(y*w+x),v=gray(i)
      sum+=v
      if(v<24)dark++
      if(v>240)light++
      if(Math.max(Math.abs(v-gray(i+8)),Math.abs(v-gray(i+8*w)))>24)edges++
      if(previous&&Math.abs(previous[small.length]-v)>28)diff++
      small.push(v)
    }
    const n=small.length,motion=diff/n
    let state="OK"
    if(dark/n>.95)state="DARK"
    else if(light/n>.995)state="WHITE"
    else if(motion>.12)state="MOVING"
    else if(edges/n<.001)state="FLAT"
    return {small,motion,luma:Math.round(sum/n),edge:edges/n,state}
  }
  function sound(buffer){
    const d=new DataView(buffer)
    if(d.byteLength!==6400)throw Error("PCM_SIZE")
    let sum=0,clip=0
    for(let i=0;i<6400;i+=2){
      const v=d.getInt16(i,true)/32768
      sum+=v*v
      if(Math.abs(v)>=.995)clip++
    }
    const db=Math.max(-96,Math.round(10*Math.log10(sum/3200)))
    return {db,state:clip>=16?"CLIP":db< -52?"LOW":"SIGNAL"}
  }
  function sample(series,value){
    if(!Number.isFinite(value)||value<0)return null
    if(series.length===100)series.shift()
    series.push(Math.round(value))
    const sorted=series.slice().sort((a,b)=>a-b)
    return {n:series.length,p50:sorted[Math.ceil(.50*series.length)-1],
            p95:sorted[Math.ceil(.95*series.length)-1]}
  }
  function health(now,s){
    return {video:s.video?(now-s.lastFrame>1800?"STALE":"OK"):"OFF",
      audio:s.mic&&!s.closing?(now-s.pcmAt>2400?"STALE":"OK"):"OFF",
      ack:s.pending&&now-s.oldest>1800?"LATE":"OK"}
  }
  function consensus(last,fields,now){
    const labels={id:"Numer",amount:"Kwota",date:"Data"}
    const fresh=last&&now-last.at<5500&&now>=last.at
    const values={},lines=[]
    for(const key of Object.keys(labels)){
      const f=fields?.[key]
      if(f?.status==="CONFLICT"){lines.push(labels[key]+" · sprzeczne dane");continue}
      if(f?.status!=="CANDIDATE"||typeof f.value!=="string"||!f.value)continue
      values[key]=f.value
      const same=fresh&&last.values[key]===f.value
      const changed=fresh&&last.values[key]&&!same
      lines.push(labels[key]+" · "+f.value+" · "+(same?"dwa zgodne odczyty":changed?"zmiana, sprawdź":"pierwszy odczyt"))
    }
    return {at:now,values,summary:lines.join("\n")||"—"}
  }
  return {visual,sound,sample,health,consensus}
})()
