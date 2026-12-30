"use strict"
// No dynamic dispatch, arbitrary labels or legacy voice handling.
const RTCPolicy = Object.freeze({
  accept(channels, ch) {
    const reliable = ch.label === "registry.v1"
    if ((!reliable && ch.label !== "preview.v1") || channels.has(ch.label) ||
        ch.ordered !== reliable || ch.maxPacketLifeTime !== null ||
        ch.maxRetransmits !== (reliable ? null : 0) || ch.protocol !== "duplex.v1") {
      ch.close()
      return false
    }
    channels.set(ch.label, ch)
    return true
  },
  send(ch, raw) {
    const size = new TextEncoder().encode(raw).length
    if (!ch || ch.readyState !== "open" || size > 1024 || ch.bufferedAmount + size > 8192)
      return false
    ch.send(raw)
    return true
  },
  fresh(view,msg,now) {
    if (!view || !msg || msg.schema !== "lab.preview/v1" || view.epoch !== msg.epoch ||
        view.scene !== msg.scene || !Number.isSafeInteger(msg.seq) ||
        msg.seq <= view.lastSeq || msg.label !== "CHECK" || !view.sent.has(msg.seq))
      return false
    const age = now - view.sent.get(msg.seq)
    if (!Number.isFinite(age) || age < 0 || age >= 250) return false
    view.lastSeq = msg.seq
    return true
  }
})
if (typeof module !== "undefined") module.exports = RTCPolicy
