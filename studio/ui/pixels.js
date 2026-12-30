"use strict"
// 800 × 400 laboratory card. The receiver uses pixels only, never scene metadata.
const Pixels=(()=>{
  const patterns=["1111110","0110000","1101101","1111001","0110011","1011011","1011111","1110000","1111111","1111011"]
  const lines=[[7,0,34,8],[40,6,8,36],[40,50,8,36],[7,84,34,8],[0,50,8,36],[0,6,8,36],[7,42,34,8]]
  function paint(g,scene,i) {
    const rect=(color,...args)=>{g.fillStyle=color;g.fillRect(...args)}
    const text=(x,y,t,c="#24474d",font="bold 20px sans-serif")=>{g.fillStyle=c;g.font=font;g.fillText(t,x,y)}
    const dot=(color,x,y,r)=>{g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fillStyle=color;g.fill()}
    rect("#092d35",0,0,800,400)
    rect("#fcfaf3",24,24,370,350)
    text(55,76,"DOKUMENT    /    LAB 09")
    rect("#bccbc4",55,96,301,3)
    text(55,134,"Numer kontrolny",undefined,"18px sans-serif")
    const value=scene==="A"?"1280":"1820"
    for(let n=0;n<4;n++)lines.forEach(([x,y,w,h],k)=>{
      if(patterns[+value[n]][k]==="1")rect("#112939",65+74*n+x,160+y,w,h)
    })
    rect("#dce4df",55,285,270,5)
    rect("#dce4df",55,301,221,5)
    rect("#dce4df",55,317,245,5)
    text(444,73,"SYLWETKI", "#ebf6f1")
    rect(scene==="A"?"#f7ac24":"#ae79fa",695,44,61,44)
    const actors=scene==="A"?[593]:[523,669]
    const c="#48e2dd"
    for(const a of actors) {
      const x=a+Math.round(11*Math.sin(i/9))
      dot(c,x,147,23)
      rect(c,x-27,181,54,76)
      rect(c,x-39,190,78,30)
      rect(c,x-39,216,9,38)
      rect(c,x+30,216,9,38)
      rect(c,x-24,252,19,51)
      rect(c,x+5,252,19,51)
    }
    rect("#335c61",444,329,309,4)
    rect("#9af0c1",444,329,12+(i*7)%297,4)
    text(444,362,"KLATKA "+i,"#a5c9cc","16px monospace")
    if(scene==="X")rect("#939795",49,150,313,117)
  }
  function analyze(rgba){
    if(rgba.length!==800*400*4)return null
    function rgb(x,y){
      const o=4*(y*800+x)
      return [rgba[o],rgba[o+1],rgba[o+2]]
    }
    let code=""
    for(let n=0;n<4;n++){
      let bits=""
      for(const [x,y,w,h] of lines){
        let dark=0,light=0
        for(let i=-2;i<=2;i++)for(let j=-2;j<=2;j++){
          const [r,g,b]=rgb(65+74*n+x+w/2+i,160+y+h/2+j)
          if(r+g+b<295)dark++
          if(r+g+b>585)light++
        }
        bits+=dark>=20?"1":light>=20?"0":"?"
      }
      const digit=patterns.indexOf(bits)
      if(digit<0)return null
      code+=digit
    }
    const cyan=(x,y)=>{
      const [r,g,b]=rgb(x,y)
      return g>150 && b>145 && r<153 && g-r>50
    }
    function runs(y){
      const out=[]
      let start=0
      for(let x=423;x<=779;x++){
        if(cyan(x,y)){if(!start)start=x}
        else if(start){if(x-start>=5)out.push([start,x-start]);start=0}
      }
      return out
    }
    const heads=runs(147),shoulders=runs(202),legs=runs(280)
    if(![1,2].includes(heads.length) || heads.length!==shoulders.length || legs.length!==heads.length*2)
      return null
    for(const [i,[x,w]] of heads.entries()){
      const [a,b]=shoulders[i]
      if(w<37 || w>55 || b<70 || b>85 || Math.abs(x+w/2-a-b/2)>6)return null
      for(const [left,width] of legs.slice(i*2,i*2+2))
        if(width<14 || width>24 || left<a || left+width>a+b)return null
    }
    const [r,g,b]=rgb(725,63)
    const swatch=r>205 && g>125 && b<110?"amber":b>195 && b-r>32 && g<170?"violet":null
    return swatch?{code,figures:heads.length,swatch}:null
  }
  function frequency(spectrum,rate,fftSize){
    let peak=-Infinity,bin=-1
    for(let i=1;i<spectrum.length;i++){
      if(spectrum[i]>peak){peak=spectrum[i];bin=i}
    }
    const hz=bin*rate/fftSize
    if(peak < -60 || !Number.isFinite(hz))return 0
    return [620,1130].find(f=>Math.abs(hz-f)<35)||0
  }
  return {paint,analyze,frequency}
})()
if(typeof module!=="undefined")module.exports=Pixels
