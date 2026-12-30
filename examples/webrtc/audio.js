// Wariant dla niezależnych, syntetycznych ścieżek z laboratorium.
// Podłącz przed createOffer(). Każdy koniec posiada własną ścieżkę.
function bindAudio(pc, source, player, consent) {
  if (source.kind !== "audio" || source.readyState !== "live" ||
      !consent()) throw Error("Tor niedozwolony")
  let closed = false
  player.muted = true
  const sender = pc.addTrack(source, new MediaStream([source]))
  function receive(ev) {
    if (closed || ev.track.kind !== "audio" || !consent()) return
    player.srcObject = new MediaStream([ev.track])
  }
  pc.addEventListener("track", receive)
  function mute() {
    player.muted = true
    player.pause()
  }
  async function stop() {
    if (closed) return
    closed = true
    mute()
    pc.removeEventListener("track", receive)
    player.srcObject = null
    source.stop()
    await sender.replaceTrack(null)
  }
  return { mute, stop }
}
// Przykład wywołania w teście z dwoma końcami połączenia
// const dev = bindAudio(a, testAudioA, speakerA, allowedA)
// const host = bindAudio(b, testAudioB, speakerB, allowedB)
// dev.mute()                       // przerwanie wypowiedzi
// await Promise.allSettled([dev.stop(),host.stop()])  // koniec próby
