# Subactor Duplex · WebRTC i ciągłość sesji · 0.7

[Oryginał](https://chatgpt.com/space/page_a7e151bf30508191ab3ae2bfd03eca77)

**Rekomenduję nazwę Subactor Duplex i organizację [subactor](https://github.com/subactor).** Wspólną częścią rozmowy głosowej, spotkania wideo, okularów AR i terminala jest sesja. Powinna pamiętać, do jakiej sprawy należy odpowiedź, komu można ją pokazać i czy jest jeszcze aktualna. WebRTC przeniesie media i szybkie komunikaty. Zmiana transportu lub modelu zachowa tożsamość sprawy.

**Miejsce na pierwszy moduł** proponuję w [subactor/shell](https://github.com/subactor/shell) pod `src/subactor_shell/duplex/`. Moduł ma działać bez importu terminala, wykonawców i zapisu transkrypcji. Gdy co najmniej dwa niezależne klienty, np. ifURI i Atlas Agent, będą wymagać osobnego cyklu wydań, wydzieliłbym `subactor/duplex`. Nazwa jest propozycją, bez rezerwacji i bez zmian w GitHubie.

**0.7 jest wersją dokumentacji i przykładów.** Punktem odniesienia są [Registry Studio 0.6](../0.6/Registry-Studio.md) i [aneks techniczny](../0.6/Wellmanifest.md), kod 0.5.0 oraz Scope Ecosystem Atlas r6.82-095004Z. Registry Studio zostaje edytorem i przeglądarką artefaktów. Autonomy Gap Lab pozostaje projektem badawczym. Wszystkie dane w przykładach są fikcyjne.

# 1. Kto odpowiada za poszczególne części

Podział wynika z [wellmanifest/llm](https://github.com/wellmanifest/llm#ownership), który przypisuje obserwację, obsługę artefaktów i wybór modeli do Subactor. Według [wellmanifest/scope](https://github.com/wellmanifest/scope) bieżącym adresem projektu pozostanie `scope://github.com/subactor/shell`. Nowy adres `scope://github.com/subactor/duplex` miałby sens po wydzieleniu.

| Projekt | Co wykorzystać | Co wymaga pracy |
|---|---|---|
| [subactor/shell](https://github.com/subactor/shell/blob/main/pyproject.toml) | Sesje, IntentIR, dostęp do interfejsów | Wydzielić sesję doradczą. Dla zakazu zapisu wyłączyć też historię SQLite i logowanie treści lub odmówić obsługi. |
| [subactor/subllm](https://github.com/subactor/subllm) i [oqlos/dsllm](https://github.com/oqlos/dsllm) | Katalog modeli, priorytety i wyszukiwanie operacji | Zwracać wersjonowany dokument z podstawą rekomendacji. Wynik modelu nie zmienia zgód. |
| [tellmesh/uriwebrtc](https://github.com/tellmesh/uriwebrtc) | Adresy sesji, testowa skrzynka sygnałów i koperty URI | Przyjęcie koperty przez pakiet nie potwierdza przesłania mediów ani zapisu na drugim końcu. |
| [if-uri/app](https://github.com/if-uri/app/blob/main/docs/WEBRTC.md) i [tellmesh/uristt](https://github.com/tellmesh/uristt) | Klient przeglądarkowy, sygnalizacja, wzorce adapterów głosu | Rozdzielić kanały, zbadać polskie identyfikatory, przerwanie mowy i działanie bez zewnętrznego STUN. |
| [wellmanifest/atlas-agent](https://github.com/wellmanifest/atlas-agent/pull/7) i [prototypowanie/atlas-agent](https://github.com/prototypowanie/atlas-agent) | Kontrakt widocznego uczestnika i docelowa aplikacja spotkań | Sprawdzić poczekalnię, utratę sesji i zgodę po ponownym wejściu. Oddzielnie opisać kamerę. |

W indeksie r6.82 `prototypowanie/atlas-agent/aa-02`, `onmykey/atlas-audio-bridge/ab-01` i `onitok/onitok/on-voice-01` miały status `SOURCE_GAP`. `tellmesh/urisys-automation-lab/lab-02` miał `MERGED_MATCH_VERIFY_ONLY`. To dobre miejsca na sprawdzenie urządzeń i stosu Docker. Testy tych integracji pozostają `NOT_RUN`. Plik `onmykey/atlas-audio-bridge/docs/research/reuse-map.json` w Atlasie wskazuje już [uriwebrtc w określonej rewizji](https://github.com/tellmesh/uriwebrtc/blob/7b93914e46e607b51d1ce1c9962c5b277c4d1243/README.md).

# 2. Jedna rozmowa, kilka kanałów

Przykład projektowy dla sprawy `R99` w rewizji 7. Użytkownik pyta o sprzeczne wyniki testów. Reguła wskazuje `E-B`, a odpowiedź wraca jako tekst, wypowiedź albo etykieta. Bezpośrednie połączenie dwóch urządzeń sprawdziłbym w pierwszej kolejności. Dla spotkań grupowych osobno sprawdziłbym LiveKit jako serwer przekazujący strumienie uczestników.

```text
Mikrofon  ── audio WebRTC ──► STT lokalny ──► dokument DSL
Ekran     ── dozwolony kadr ► OCR lokalny ──► pola i pochodzenie
                                                  │
                             Subactor Duplex ◄────┘
                                │        │
                   sprawdzenie wersji    └──► reguły → ranking → ewentualnie D1
                                │                                    │
               Registry ◄───────┘                       rekomendacja DSL
                    │                                                │
          odczyt po kursorze ────────────────────────────► kontrola aktualności
                                                                     │
          słuchawki ◄── audio TTS       widok ◄── registry.v1 lub preview.v1
```

| Tor | Przykład na dwóch urządzeniach | Co ma przetrwać przerwę |
|---|---|---|
| Uzgodnienie połączenia | Uwierzytelniona wymiana SDP i ICE. W ifURI istnieje GET/POST /api/webrtc/signal w pamięci. | Po restarcie nowa negocjacja i kontrola uczestnika. Bez archiwizacji SDP, adresów ICE ani kodów dostępu w Registry. |
| Mowa i obraz | Ścieżki audio i wideo WebRTC. Status ścieżki oceniać oddzielnie od kanału danych. | Transmisja bieżąca. Zakaz odtwarzania starych próbek po wznowieniu. |
| registry.v1 | Uporządkowany RTCDataChannel z retransmisją. Małe dokumenty, identyfikator pytania, wersja i potwierdzenie. | Tylko dozwolony, trwale zapisany dokument. Odtworzenie przez kursor. |
| preview.v1 | RTCDataChannel z ordered=false i maxRetransmits=0. Częściowy napis, wskaźnik lub etykieta AR. | Brak odtwarzania. Najnowsza pasująca wersja, ograniczona czasem ważności. |
| Stan sprawy | REST lub istniejący adapter WS, MQTT albo gRPC. MCP udostępnia uzgodniony odczyt zasobów. | Jedna historia sprawy. Po zmianie transportu zachować identyfikator i rozpoznać powtórzenia. |

**Ważna luka w ifURI.** [webrtc_peer.js](https://github.com/if-uri/app/blob/main/src/ifuri_app/web/webrtc_peer.js) przypisuje kolejne kanały do jednego pola `dataChannel`, domyślnie używa publicznego STUN i tworzy `uri`. [voice.js](https://github.com/if-uri/app/blob/main/src/ifuri_app/web/voice.js) może przekazać typ `voice` do `/api/voice/run`. Wariant doradczy wymaga oddzielnej mapy kanałów, zgodności etykiety, parametrów i wersji, odrzucenia duplikatów roli oraz zamknięcia nieuzgodnionego kanału. Zabronić przejścia awaryjnego na `voice`. Tożsamość i uprawnienia trzeba ustalić poza samą etykietą.

**Dokument Registry 40 KiB.** Wysłanie 40 960 bajtów co 100 ms pochłonęłoby 3,28 Mbit/s przed narzutem. Przy hipotetycznym odnośniku 512 B byłoby to 41 kbit/s. Zapisz raz autoryzowany dokument z kontrolą wersji i skrótu. Kanałem wyślij odniesienie, zakres i skrót. Odbiorca sprawdza prawo odczytu, pobiera brakujący fragment i weryfikuje powiązanie ze źródłem. Bez zgody na zapis użyj dozwolonego widoku w pamięci lub odmów wznowienia.

W [LiveKit](https://docs.livekit.io/transport/data/packets/) odpowiednikiem tych ról są tematy i tryby wysyłania pakietów SDK. Dokumentacja wskazuje do 15 KiB dla trybu z retransmisją i zaleca do 1300 B dla stratnego. Poza sesją odbiór nie jest gwarantowany. W bezpośrednim WebRTC obowiązuje wynegocjowany limit `pc.sctp.maxMessageSize`. Przy wzroście `bufferedAmount` usuwaj stare podglądy, zatrzymaj dopływ dokumentów i pokaż stan przeciążenia. Nie oznaczaj ich jako dostarczonych.

# 3. Pięć scenariuszy do sprawdzenia

## Programista przerywa odpowiedź głosową

„Czy R99 przeszedł test?” → lokalne STT → `R99@7` → porównanie `E-A ADAPTER_TEST PASS` i `E-B NATIVE_LINK FAIL` → „Test adaptera przeszedł. Integracja nie działa”. Po „Stop, pokaż tylko E-B” klient natychmiast wycisza wyjście, usuwa oczekujące próbki i otwiera nową turę. Odpowiedź do poprzedniej tury nie może wznowić mowy. Szybka reguła wystarczy. D1 można oceniać, kiedy kilka spraw pasuje do wypowiedzi.

## Pracownik biurowy pokazuje dokument

Telefon odczytuje lokalnie kwotę „1 280,00 PLN”. Registry zawiera „1 820,00 PLN”. Do hosta wystarczą dwa znormalizowane pola, waluta, pochodzenie i numer rewizji. Widok zaznacza różnicę i prosi o sprawdzenie. Bez kwalifikacji kamery testuj wyłącznie wygenerowane karty. Nawet przy dostępnym wideo wysyłanie całego biura byłoby zbędne.

## Okulary lub telefon przechodzą od obiektu A do B

Urządzenie śledzi obiekt lokalnie. Podpowiedź otrzymuje identyfikator sceny, śladu i pytania. Po zmianie obiektu klient natychmiast zdejmuje etykietę. Spóźniona odpowiedź do A odpada, nawet jeśli dotarła niezawodnym kanałem. Odległy model może przygotować rozwinięcie na żądanie. Odświeżanie pozycji etykiety zostaje w urządzeniu.

## Widoczny uczestnik spotkania LiveKit

W poczekalni obserwator ma wyłączone przechwytywanie. Po dopuszczeniu sprawdza zgodę dla każdej ścieżki, subskrybuje wyłącznie dozwolone media i wyświetla swoją rolę. Gdy użytkownik wycofa zgodę, lokalny tor kończy pracę natychmiast. Host po otrzymaniu odmowy odrzuca późniejsze dane. Utrata łączności z kontrolą uprawnień zawiesza odbiór po wygaśnięciu krótkiej ważności potwierdzenia. Ponowne wejście wymaga aktualnego odczytu.

## Konsultacja na pulpicie noVNC

Obraz pulpitu pozostaje w noVNC. Oddzielna rozmowa używa WebRTC. Przy pytaniu „Co oznacza ten błąd?” upoważniony użytkownik wybiera zanonimizowany fragment. Podpowiedź wiąże się z oknem i rewizją. Zmiana okna unieważnia szkic. W tym profilu nie ma wejścia klawiatury, zdalnej myszy, poleceń CDP ani terminala.

**Wspólna reguła modeli.** Przed dopuszczeniem trasy sprawdź zgodę, dostępność, jakość na zadaniu i czas do utraty ważności odpowiedzi. Przy przeciążeniu ogranicz liczbę klatek, wybierz napisy lub krótszą odpowiedź. `api.oqllm.com` traktuj jako trasę dla wyraźnie dozwolonych, zminimalizowanych dokumentów po sprawdzeniu konkretnego modelu. Obsługa strumieni WebRTC, STT i TTS pod tym adresem pozostaje niepotwierdzona.

# 4. Wznowienie i integralność Registry

Wybierz awarię i przejdź przez cztery kroki. Symulacja korzysta z danych fikcyjnych. Nie otwiera połączenia ani mikrofonu.

[Symulacja offline](../../examples/webrtc/awarie.html)

**Odczyt po przerwie.** Rozróżnij otwarcie kanału, przyjęcie do bufora, trwały zapis, odpowiedź powiązaną z pytaniem i niezależny odbiór. Każdy etap wymaga własnego dowodu. Heartbeat mierzy żywotność sesji. Świeżość danych wynika z czasu obserwacji, rewizji i oczekiwanego źródła.

```text
GET /v1/conversations/c7/events?after=41

m42 + ten sam skrót       → rozpoznaj istniejący wpis
m42 + inny skrót           → CONFLICT, zatrzymaj przesunięcie kursora
brak ciągłości lub skrótu  → wstrzymaj widok i uzgodnij stan
zapisano tylko pytanie     → UNKNOWN, odczytaj dowód
starsza rewizja #200 FAIL  → historia, zachowaj bieżące #201 PASS
```

Adres odczytu pochodzi z 0.5.0. Powyższe reakcje to oczekiwania testowe. Porządek rewizji NXDO ustala powiązanie z aktualnym źródłem i jego rewizją. Sam numer PR lub późniejsza godzina doręczenia nie rozstrzygają aktualności. Przy stanie ICE `disconnected` pozwól na krótkie odzyskanie łączności. W stanie `failed` rozważ `restartIce()` z ponowną negocjacją. Po utworzeniu nowego połączenia zmień epokę, zamknij poprzednie kanały i odtwórz wyłącznie dozwolone wpisy od ostatniego spójnego kursora.

# 5. Co udało się potwierdzić

**12 z 12 syntetycznych przypadków dało oczekiwany wynik.** Wywołałem w pamięci [walidator](https://github.com/wellmanifest/atlas-agent/blob/70021868086012a28202bf8ba3674262597d2367/standard/atlas_agent_check.py) z [oryginalnym schematem sesji v2](https://github.com/wellmanifest/atlas-agent/blob/70021868086012a28202bf8ba3674262597d2367/schemas/atlas-agent-session.schema.json). Odwołanie do pliku schematu zastąpiłem odczytem jego treści z pamięci. Wynik dotyczy dokumentów. Uczestnik nie dołączył do pokoju.

| Przypadki | Wynik walidatora | Liczba |
|---|---|---|
| Dozwolone audio, poczekalnia bez przechwytywania, wycofanie ze zatrzymaniem, brak pasującego adaptera | Poprawny dokument stanu | 4 |
| Aktywne przechwytywanie w poczekalni lub po zatrzymaniu | ATAG-006 | 2 |
| Aktywność po wycofaniu, ekran albo zapis bez zgody | ATAG-003 | 3 |
| Ukryty uczestnik albo dodatkowe pole camera | ATAG-001 | 2 |
| Nieobsługiwany wariant adaptera w stanie gotowości | ATAG-002 | 1 |

**Najważniejsza luka dla obrazu.** W v2 są `audio`, `screen`, `storage`. Dodanie nawet `consents.camera=false` łamie zamknięty schemat. Zanim dopuścisz obraz z kamery, potrzebny jest uzgodniony profil lub nowa wersja, z niezależnym zakresem dla kamery, OCR, przechowywania i wysyłki poza urządzenie. Zgoda na ekran nie obejmuje kamery. [README](https://github.com/wellmanifest/atlas-agent) warto uaktualnić, bo wciąż opisuje brak schematu.

Przykładowy dokument przyjęty w teście. To dane wejściowe walidatora bez znaczenia autoryzacyjnego.

```json
{
  "schema": "wellmanifest.atlas-agent/session/v2",
  "sessionId": "synthetic-webrtc-lab",
  "adapter": {
    "kind": "livekit_webrtc",
    "officialSupport": true,
    "roomUrl": "https://rtc.example.invalid/rooms/test-room",
    "accessCodePresent": false,
    "accessCodeLogged": false
  },
  "participant": {
    "identity": "agent:atlas-visible",
    "visible": true,
    "role": "observer",
    "explicitAgentDisclosure": true
  },
  "consents": {
    "audio": true,
    "screen": false,
    "storage": false
  },
  "lobby": {
    "awaitLobby": false,
    "bypassMfa": false
  },
  "capture": {
    "audio": true,
    "screen": false,
    "storage": false
  },
  "llmConnection": {
    "enabled": false,
    "redactedCodes": true,
    "secretKeysForwarded": false
  },
  "status": "ready",
  "urgGapId": null,
  "logs": [],
  "executionAuthorized": false
}
```

# 6. Lokalna próba WebRTC w jednym pliku

Skopiuj cały blok HTML do `duplex-loopback.html`. Otwórz go w przeglądarce z WebRTC, lokalnie lub w zaufanym środowisku localhost, i wybierz **Uruchom próbę**. Dwa końce połączenia w tej samej karcie wymieniają SDP oraz ICE w pamięci. Pierwszy nadaje syntetyczny obraz i dokument `m1`. Drugi odsyła ustalony wynik. Przycisk **Zakończ** zwalnia zasoby. Limit wynosi 30 sekund.

**Warunek powodzenia** obejmuje zmieniający się licznik klatek odebrany w wideo oraz wpis `B → A • E-B • NATIVE_FAILURE`. Każdy tor sprawdź oddzielnie. Brak obrazu lub odpowiedzi to niepełna próba. Przykład porównuje dokładny zapis tekstowy jednej próbki. `lab.rtc/v1` i `lab.rtc-reply/v1` są lokalnymi etykietami demonstracyjnymi poza API 0.5.0. Próba nie używa kamery, mikrofonu, serwera sygnalizacji, zewnętrznego STUN/TURN, modelu ani trwałego zapisu.

```html
<!doctype html>
<html lang="pl">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Subactor Duplex • lokalna próba WebRTC</title>
<style>
body{max-width:760px;margin:5vh auto;padding:0 16px;font:16px/1.5 system-ui;color:#153333}
button{padding:.7em 1em;margin:4px 4px 8px 0}
video{display:block;width:100%;border-radius:12px;background:#102d31;aspect-ratio:3/1}
pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style>
<h1>Subactor Duplex</h1>
<p>Tor wideo i odpowiedź DSL w jednej karcie. Tylko dane fikcyjne.</p>
<button id="go">Uruchom próbę</button>
<button id="end" disabled>Zakończ</button>
<video id="out" muted autoplay playsinline></video>
<canvas id="src" width="720" height="240" hidden></canvas>
<pre id="log" aria-live="polite"></pre>
<script>
const el = id => document.getElementById(id)
const log = s => el("log").textContent += s + "\n"
let active = null
function finish(ctx) {
  if (!ctx || active !== ctx) return
  active = null
  clearInterval(ctx.tick)
  clearTimeout(ctx.limit)
  for (const t of ctx.stream?.getTracks() || []) t.stop()
  ctx.a?.close()
  ctx.b?.close()
  el("out").srcObject = null
  el("go").disabled = false
  el("end").disabled = true
}
function fail(ctx,e) {
  if (active !== ctx) return
  log("Przerwano • " + e.message)
  finish(ctx)
}
async function signal(from,to) {
  // Opis SDP i kandydaci ICE pozostają w tej karcie.
  if (from.iceGatheringState !== "complete") {
    await new Promise((ok,no) => {
      const stop = setTimeout(() => done(Error("Limit czasu ICE")),5000)
      function done(error) {
        clearTimeout(stop)
        from.removeEventListener("icegatheringstatechange",check)
        if (error) no(error)
        else ok()
      }
      function check() {
        if (from.iceGatheringState === "complete") done()
      }
      from.addEventListener("icegatheringstatechange",check)
      check()
    })
  }
  await to.setRemoteDescription(from.localDescription)
}
async function demo(ctx) {
  const a = ctx.a = new RTCPeerConnection({iceServers:[]})
  const b = ctx.b = new RTCPeerConnection({iceServers:[]})
  const src = el("src"), pen = src.getContext("2d")
  let n = 0
  function frame() {
    pen.fillStyle = "#102d31"
    pen.fillRect(0,0,720,240)
    pen.fillStyle = "#8ff1c0"
    pen.font = "24px monospace"
    pen.fillText("R99   /   rewizja 7   /   klatka " + (++n),36,60)
    pen.fillStyle = "#f3fbfc"
    pen.font = "32px sans-serif"
    pen.fillText("Adapter PASS    •    Integracja FAIL",36,134)
    pen.fillStyle = "#8ff1c0"
    pen.fillRect(36,187,(n%50)*12,5)
  }
  ctx.stream = src.captureStream(5)
  frame()
  ctx.tick = setInterval(frame,200)
  a.addTrack(ctx.stream.getVideoTracks()[0],ctx.stream)
  b.ontrack = ev => {
    if (active !== ctx) return
    const view = el("out")
    view.srcObject = ev.streams[0]
    view.onplaying = () => {
      if (active === ctx && view.videoWidth) log("B • odtwarzanie obrazu")
    }
    view.play().catch(e=>fail(ctx,e))
  }
  const doc = {schema:"lab.rtc/v1",id:"m1",asset:"R99",revision:7,
    turn:1,records:[["E-A","ADAPTER_TEST","PASS"],["E-B","NATIVE_LINK","FAIL"]],
    execution_authority:false}
  const wire = JSON.stringify(doc)
  const reply = JSON.stringify({schema:"lab.rtc-reply/v1",reply_to:"m1",
    turn:1,revision:7,evidence:"E-B",state:"NATIVE_FAILURE",
    verified:false,execution_authority:false})
  b.ondatachannel = ev => {
    const ch = ev.channel
    if (ch.label !== "registry.v1" || !ch.ordered ||
        ch.maxRetransmits !== null || ch.maxPacketLifeTime !== null) {
      ch.close()
      return
    }
    ch.onmessage = m => {
      if (active !== ctx || m.data !== wire || ch.readyState !== "open") return
      log("B • rozpoznano ustaloną próbkę m1")
      ch.send(reply)
    }
  }
  const data = a.createDataChannel("registry.v1",{ordered:true})
  data.onopen = () => {
    if (active !== ctx) return
    log("A → B • syntetyczny dokument DSL")
    data.send(wire)
  }
  data.onmessage = m => {
    if (active === ctx && m.data === reply)
      log("B → A • E-B • NATIVE_FAILURE • odbiór otwarty")
  }
  await a.setLocalDescription(await a.createOffer())
  await signal(a,b)
  if (active !== ctx) return
  await b.setLocalDescription(await b.createAnswer())
  await signal(b,a)
}
el("go").onclick = () => {
  if (active) return
  el("log").textContent = ""
  el("go").disabled = true
  el("end").disabled = false
  const ctx = active = {}
  ctx.limit = setTimeout(() => {
    log("Koniec 30-sekundowej próby")
    finish(ctx)
  },30000)
  demo(ctx).catch(e=>fail(ctx,e))
}
el("end").onclick = () => finish(active)
window.addEventListener("pagehide",()=>finish(active))
</script>
</html>
```

## Rozszerzenie próby o dwukierunkowe audio

Podłącz po jednej syntetycznej ścieżce do każdego końca. Każdą można uzyskać przez `ctx.createMediaStreamDestination().stream.getAudioTracks()[0]` w aktywnym `AudioContext`, z kontrolowanym sygnałem testowym na wejściu węzła. Użyj dwóch osobnych elementów `audio` i dwóch niezależnych funkcji kontroli zgody. Zachowaj istniejący odbiornik wideo. Kod poniżej dodaje osobne nasłuchiwanie toru audio. W oryginalnym `b.ontrack` wstaw na początku `if (ev.track.kind !== "video") return`.

```javascript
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
```

Głośniki pozostają wyciszone. Po negocjacji porównaj przyrost `packetsSent` i `packetsReceived` dla obu kierunków audio oraz obecność oczekiwanej ścieżki po przeciwnej stronie. Liczniki nie potwierdzają zrozumiałości mowy. Kod otoczenia ma wywołać `stop()` przy odmowie, błędzie lub końcu próby, zamknąć połączenie i zwolnić źródła oraz konteksty audio. Przerwanie wypowiedzi wymaga też porzucenia starego bufora po stronie TTS. Na atrapach sprawdziłem odmowę przed podłączeniem, rozdział audio i wideo, wyciszenie i dwukrotne zatrzymanie.

# 7. Odrzucanie nieaktualnych podpowiedzi AR

W bezpośrednim połączeniu nadawca może utworzyć `pc.createDataChannel("preview.v1", {ordered:false, maxRetransmits:0})`. Poniższa funkcja pokazuje końcową kontrolę po uwierzytelnieniu i walidacji schematu. Zegar pochodzi z urządzenia wyświetlającego podpowiedź. Przykładowe 250 ms jest granicą ważności. Przy zmianie sceny lub wygaśnięciu czasu interfejs musi sam usunąć widoczną etykietę, również gdy nie nadejdzie kolejna wiadomość.

```javascript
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
```

**Sprawdzone offline.** W Node.js z atrapami przeglądarki przeszedłem ofertę i odpowiedź, obsługę ścieżki, wymianę wzorcowej wiadomości, odrzucenie obcej wiadomości i zamknięcie. Funkcja AR dała `CHECK`, `REPLAY`, `STALE`, `EXPIRED`. Osobne asercje potwierdziły odrzucenie starej epoki, innego pytania, obcej etykiety oraz braku zgody. Sprawdziłem też na atrapach przejścia w czterech scenariuszach symulacji.

# 8. Kolejność prób na docelowym sprzęcie

| Priorytet | Próba | Warunek przejścia |
|---|---|---|
| P0 | Zgodność ifURI, zmiana kanału, typ voice, zapis wyłączony, cofnięcie zgody | Zero wywołań /api/voice/run, zero treści w trwałym zapisie przy zakazie, brak wznowienia bez zgody |
| P0 | Utrata ACK, duplikat kursora, konflikt treści, pełny bufor, restart przed wynikiem | Jeden logiczny wpis, konflikt widoczny, brak przesunięcia przez lukę, wynik bez dowodu pozostaje UNKNOWN |
| P1 | Jedna karta, dwa urządzenia LAN, wymuszony TURN w odizolowanej próbie, zmiana Wi-Fi, LiveKit | Osobne wyniki dla obrazu, dźwięku, danych, odzyskania sesji i właściwego uczestnika |
| P1 | Polska rozmowa, przerwanie i ruch w AR | Cele robocze z 0.6 obejmują p95 do 1,5 s dla rozmowy, zatrzymanie do 200 ms, lokalną etykietę p95 do 150 ms i zero starych etykiet |
| P2 | Lokalne STT, TTS i ranking przy obciążeniu oraz dozwolona trasa zdalna | Te same wejścia, oddzielne p50/p95/p99, RAM i VRAM, koszt minuty, trafność pól, korekty i czas użytkownika |

Zbieraj minimalne statystyki `getStats()` dla wybranej pary ICE, RTT, utraty pakietów, jittera i zdekodowanych klatek. Mierz też czas odzyskania poprawnej odpowiedzi, wiek źródła i zajętość bufora. Osobno raportuj trafność rekomendacji oraz formalny odbiór przez drugą osobę. Bez zapisywania treści rozmów i danych sieciowych uczestników w raportach.

**Status `NOT_RUN`** obejmuje rzeczywiste ICE, DTLS, SCTP, RTP, odtwarzanie w przeglądarce, audio, urządzenia, LAN, TURN, LiveKit, Docker i modele. Nie uruchomiono usług ani wykonawców. Nie ma wyniku kwalifikacji wydania.

**Dokumentacja pierwotna** · [WebRTC W3C](https://www.w3.org/TR/webrtc/) · [RFC 8831 o kanałach danych](https://www.rfc-editor.org/rfc/rfc8831.html) · [RFC 8834 o mediach](https://www.rfc-editor.org/rfc/rfc8834.html) · [captureStream](https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/captureStream) · [restartIce](https://developer.mozilla.org/en-US/docs/Web/API/RTCPeerConnection/restartIce) · [bufferedAmount](https://developer.mozilla.org/en-US/docs/Web/API/RTCDataChannel/bufferedAmount) · [LiveKit Data Packets](https://docs.livekit.io/transport/data/packets/).
