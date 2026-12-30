"use strict"
const assert = require("node:assert/strict")
const policy = require("../studio/ui/rtc-policy.js")
function channel(label, ordered, maxRetransmits, protocol="duplex.v1"){
  return {label,ordered,maxRetransmits,protocol,maxPacketLifeTime:null,bufferedAmount:0,
          readyState:"open",close(){this.closed=true},send(raw){this.raw=raw}}
}
const channels=new Map()
const r=channel("registry.v1",true,null)
assert(policy.accept(channels,r))
assert(policy.accept(channels,channel("preview.v1",false,0)))
for (const c of [channel("voice",true,null),channel("uri",true,null),
    channel("registry.v1",true,null),channel("preview.v1",false,0)]) {
  assert(!policy.accept(channels,c))
  assert(c.closed)
}
for (const c of [channel("registry.v1",false,null),channel("preview.v1",false,3),
    channel("registry.v1",true,null,"unsupported")]) assert(!policy.accept(new Map(),c))
assert.equal(channels.size,2)
assert(policy.send(r,"abc"))
assert(!policy.send(r,"ą".repeat(513)))
r.bufferedAmount=8192
assert(!policy.send(r,"xyz"))
assert.equal(r.raw,"abc")
const v={sent:new Map([[2,1],[3,2]]),epoch:2,scene:"B",lastSeq:0}
const m={schema:"lab.preview/v1",epoch:2,scene:"B",label:"CHECK",seq:2}
assert(policy.fresh(v,m,240))
assert(!policy.fresh(v,m,241))
for (const x of [{epoch:1},{scene:"A"},{label:"OTHER"},{seq:4}])
  assert(!policy.fresh(v,{...m,seq:3,...x},242))
assert(!policy.fresh(v,{...m,seq:3},252))
assert(policy.fresh(v,{...m,seq:3},251))
console.log("PASS • dwa kanały, obce role, bufor, kolejność i TTL")
