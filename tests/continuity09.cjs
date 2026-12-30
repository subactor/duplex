"use strict"
const assert=require("node:assert/strict")
const fs=require("node:fs"),vm=require("node:vm"),crypto=require("node:crypto")
const script=p=>fs.readFileSync(__dirname+"/../studio/ui/"+p,"utf8")
const html=script("live.html")
const elements=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(x=>[x[1],{textContent:""}]))
const zero="0".repeat(64),state=new Map()
let calls=0, rows=[], broken=false
const expected={stream:"stream09",revision:"a".repeat(64),profile:"b".repeat(64),storage:"sqlite",
    execution_authority:false,verified:false}
const localStorage={getItem:k=>state.get(k)??null,setItem:(k,v)=>state.set(k,v)}
async function fake(url){
  calls++
  const uri=new URL(url,"http://127.0.0.1")
  assert.equal(uri.pathname,"/studio/live/events")
  const after=Number(uri.searchParams.get("after"))
  const prior=rows[after-1]?.hash||zero
  if(after>rows.length||prior!==uri.searchParams.get("anchor"))
    return {ok:false,status:409,json:async()=>({code:"LIVE_CURSOR"})}
  const out=structuredClone(rows.slice(after))
  if(broken && out.length)out[0].event.scene="X"
  return {ok:true,json:async()=>({...expected,height:rows.length,tip:rows.at(-1)?.hash||zero,events:out})}
}
const run=()=>{
  const context=vm.createContext({document:{getElementById:name=>elements[name]},window:{addEventListener(){}},
      clearTimeout,setTimeout,TextEncoder,AbortSignal,crypto:crypto.webcrypto,
      performance,localStorage,fetch:fake})
  vm.runInContext(script("rtc-policy.js"),context)
  vm.runInContext(script("live.js"),context)
  return code=>vm.runInContext(code,context)
}
const tick=()=>new Promise(r=>setImmediate(r))
;(async()=>{
  let evaluate=run()
  await tick()
  assert.equal(evaluate("head.seq"),0)
  assert.equal(state.size,0)
  let wire
  const channel={readyState:"open",bufferedAmount:0,send:raw=>{wire=raw}}
  const c={id:1,hello:true,reg:channel,scene:"A",analysis:{figures:1,code:"1280",swatch:"amber"},
    hz:[620,1130],live:[performance.now(),performance.now(),performance.now()],count:4,received:performance.now()}
  evaluate("(obj)=>{ctx=obj}")(c)
  evaluate("send(false)")
  assert(wire)
  const saved=JSON.parse(state.values().next().value)
  assert.deepEqual(saved.pending,JSON.parse(wire))
  clearTimeout(c.wait)
  const tag=await evaluate("hash(pending)")
  rows=[{event:JSON.parse(wire),hash:tag}]
  // New tab state restores the pending document after a lost ACK.
  evaluate=run()
  for(let n=0;n<100&&evaluate("reading");n++)await new Promise(r=>setTimeout(r,5))
  assert.equal(evaluate("head.seq"),1)
  assert.equal(evaluate("pending"),null)
  assert.equal(evaluate("head.tag"),tag)
  const d={...JSON.parse(wire),id:"1".repeat(32),seq:2,previous:tag}
  rows.push({event:d,hash:await evaluate("hash")(d)})
  broken=true
  await evaluate("sync()")
  assert.equal(evaluate("fault"),true)
  assert.equal(evaluate("head.seq"),1)
  assert.equal(JSON.parse(state.values().next().value).seq,1)
  broken=false
  await evaluate("sync()")
  assert.equal(evaluate("head.seq"),2)
  rows.pop()
  await evaluate("sync()")
  assert.equal(evaluate("fault"),true)
  assert.equal(evaluate("head.seq"),2)
  console.log("PASS • utrata ACK, ponowne otwarcie, błędna treść i cofnięcie historii",calls)
})().catch(err=>{console.error(err);process.exitCode=1})
