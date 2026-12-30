// Po stronie odbiornika AR. Czas jest lokalny, w milisekundach.
function receivePreview(current, msg, now) {
  if (!current?.permitted || msg?.schema !== "lab.preview/v1") return "BLOCKED"
  if (msg.session !== current.session || msg.epoch !== current.epoch ||
      msg.scene !== current.scene || msg.request !== current.request ||
      msg.track !== current.track) return "STALE"
  const age = now - current.observedAt
  if (!Number.isFinite(age) || age < 0 || age >= 250) return "EXPIRED"
  if (!Number.isSafeInteger(msg.seq) || msg.seq <= current.lastSeq) return "REPLAY"
  if (!["CHECK", "MISMATCH"].includes(msg.label)) return "UNKNOWN"
  current.lastSeq = msg.seq
  return msg.label
}
const view = {session:"s7",epoch:2,scene:"B",track:4,request:"q8",
              lastSeq:0,permitted:true,observedAt:1000}
const frame = {schema:"lab.preview/v1",session:"s7",epoch:2,scene:"B",
               track:4,request:"q8",seq:2,label:"CHECK"}
console.log(receivePreview(view, frame, 1100))                   // CHECK
console.log(receivePreview(view, frame, 1110))                   // REPLAY
console.log(receivePreview(view, {...frame,scene:"A"}, 1120))    // STALE
console.log(receivePreview(view, {...frame,seq:3}, 1250))        // EXPIRED
