# Registry Studio 0.6 · Próby offline i dokumenty Wellmanifest

[Oryginał](https://chatgpt.com/space/page_e9ff57b4c1cc81919458b1d2f8738457)

**Wynik próby** — w trzech dokumentach po 40 000 B zachowaliśmy oba istotne dowody. Z wycinków 269–274 B dało się odtworzyć odpowiedź reguł. Zaliczone zostały też 22 scenariusze symulatora. W tej próbie żaden model nie wykonał inferencji. Publikacja i niezależny odbiór pozostają otwarte.

# 1. Powtórzenie na Registry Studio 0.5.0

Materiał to źródła do odtworzenia w pamięci, dwa projekty dokumentów do repozytorium i oryginalne wyniki próby. Numer 0.6 identyfikuje badanie. Pakiet bazowy pozostał bez zmian. SHA-256 archiwum DSL-LM Registry Duplex 0.5.0 z Atlasem r6.82-095004Z wynosi `a6f4775c3141fe7e47363e7105dda53d7edd907c758d0e636213e739eafd9e1f`.

W rozpakowanym katalogu `registry-duplex-0.5.0` z zależnościami projektu i Pythonem 3.12 można zapisać poniższy blok jako `replay06.py` i uruchomić `python -B replay06.py`. Skrypt tylko czyta przykłady, sprawdza zamknięty zbiór odpowiedzi i drukuje wyniki. Nie wymaga sieci, klucza, wag ani Dockera.

Parametry symulacji są fikcyjne. `room` to MiB do dyspozycji po rezerwach, `ttl` i `remote_p95` to milisekundy, `age` to sekundy, `price` i `budget` to umowne jednostki. `public`, `paid` i `confirmed` zastępują zewnętrzne potwierdzenia na czas testu. Nie wolno ich odczytywać z odpowiedzi modelu ani używać tego symulatora jako warstwy autoryzacji.

```python
"""Registry Studio 0.6 — próba w pamięci, uruchamiana przy wydaniu 0.5.0."""
import asyncio
import json
from hashlib import sha256
from math import ceil, log
from pathlib import Path
from jsonschema import Draft202012Validator
from duplex.contract import Document, document, encode, parse, digest
from duplex.models import Review

def require(test):
    if not test:
        raise ValueError("fixture mismatch")

def slice_case(raw):
    doc, proof = document(raw.decode("utf-8"))
    h = doc.header
    rows = sorted((r.id, r.topic, r.state) for r in doc.records
                  if (r.asset, r.revision) == (h.asset, h.revision))
    packet = dict(schema="lab.slice/v1", case=h.case_id, asset=h.asset,
                  rev=h.revision, task=h.question, records=rows,
                  sha256=proof["digest"], execution_authority=False)
    require(packet["sha256"] == sha256(raw).hexdigest())
    if not rows or len(encode(packet).encode()) > 600:
        raise ValueError("NEED_EVIDENCE_OR_SMALLER_SCOPE")
    return doc, packet

def choices(packet):
    options = ["ASK", "UNKNOWN", "CONFLICT"] + [
        r[0] for r in packet["records"] if r[1] == "NATIVE_LINK"]
    require(len(options) == len(set(options)) and len(options) <= 8)
    values = [dict(schema="lab.choice/v1", request=digest(encode(packet)),
                   answer=k, execution_authority=False) for k in options]
    validator = Draft202012Validator({"type": "object", "enum": values})
    texts = [encode(x) for x in values]
    grammar = "root ::= " + " | ".join(json.dumps(s) for s in texts)
    return validator, texts, grammar

def probe(path):
    raw = path.read_bytes()
    doc, pkt = slice_case(raw)
    full, _ = asyncio.run(Review().run(doc, "registry-rules"))
    obj = parse(encode(pkt))
    header = dict(schema="lab.registry-case/v0.1", case_id=obj["case"],
        asset=obj["asset"], revision=obj["rev"], question=obj["task"],
        profile="evidence-review/v1", stream="registry.jsonl",
        execution_authority=obj["execution_authority"])
    rows = [dict(id=i, topic=t, state=s, kind="REPORT", asset=obj["asset"],
                 revision=obj["rev"]) for i, t, s in obj["records"]]
    short = Document.model_validate(dict(header=header, records=rows))
    reduced, _ = asyncio.run(Review().run(short, "registry-rules"))
    require(reduced == full and full["reason"] == "NATIVE_FAILURE")
    require(full["evidence_ids"] == ["E-B"] and not full["execution_authority"])
    extra = dict(rows[1], id="new", state="PASS")
    for rev, why in [(7, "CONTRADICTION"), (6, "NATIVE_FAILURE")]:
        test = Document.model_validate(dict(header=header,
            records=rows+[dict(extra, revision=rev)]))
        result, _ = asyncio.run(Review().run(test, "registry-rules"))
        require(result["reason"] == why)
    val, texts, grammar = choices(pkt)
    require(all(val.is_valid(parse(t)) for t in texts))
    literals = grammar.removeprefix("root ::= ").split(" | ")
    require([json.loads(lit) for lit in literals] == texts)
    good = parse(texts[-1])
    bad = [dict(good, answer="E-A"), dict(good, execution_authority=True),
           dict(good, request="0"*64), dict(good, tool_calls=[])]
    require(all(not val.is_valid(t) for t in bad))
    print(path.name, len(raw), len(doc.records), len(encode(pkt).encode()),
          full["reason"], len(texts), len(bad))
    return pkt, grammar

# Wyłącznie fikcyjne budżety i możliwości. Brak wejścia od modelu.
def simulate(*, role="draft", room=6200, age=0, ttl=800, current=True,
             stable=False, lean=False, speech_ok=True, voice_ok=True,
             quality=True, remote=False, confirmed=(), public=False,
             paid=False, online=False, remote_p95=None, price=None, budget=0):
    if not current or ttl <= 0:
        return "STALE"
    if age < 0 or age > 5 or room < 0:
        return "UNKNOWN"
    if role not in ("stt", "tts", "draft", "ar", "desktop"):
        return "UNKNOWN"
    if role == "desktop":
        return "PREVIEW_ONLY"
    if role == "ar":
        return "CACHE_OR_HIDE"
    if role == "stt" and speech_ok and room >= 1000 and ttl >= 180:
        return "LOCAL_STT"
    if role == "tts" and voice_ok and ttl >= 120:
        return "LOCAL_TTS"
    if role == "draft" and quality:
        if room >= 4500 and ttl >= 650 and (not lean or stable):
            return "LOCAL_FULL"
        if room >= 1500 and ttl >= 240:
            return "LOCAL_LEAN"
    if (remote and public and paid and online and role in confirmed
        and remote_p95 is not None and 0 < remote_p95 <= ttl
        and price is not None and 0 <= price <= budget):
        return "REMOTE_CANDIDATE"
    return {"stt":"REPEAT_OR_TYPE", "tts":"CAPTIONS"}.get(role, "ASK")

fixture = dict(remote=True, confirmed=("draft",), public=True, paid=True,
               online=True, room=500, remote_p95=600, price=3, budget=4)
cases = [
    ({}, "LOCAL_FULL"), (dict(room=2400), "LOCAL_LEAN"),
    (dict(lean=True), "LOCAL_LEAN"), (dict(lean=True,stable=True),"LOCAL_FULL"),
    (dict(quality=False), "ASK"), (dict(room=500), "ASK"),
    (dict(age=6), "UNKNOWN"), (dict(role="stt"), "LOCAL_STT"),
    (dict(role="tts"), "LOCAL_TTS"), (dict(role="ar"), "CACHE_OR_HIDE"),
    (dict(role="desktop"), "PREVIEW_ONLY"), (fixture, "REMOTE_CANDIDATE"),
    (dict(fixture,public=False),"ASK"), (dict(fixture,price=None),"ASK"),
    (dict(fixture,price=5),"ASK"), (dict(fixture,online=False),"ASK"),
    (dict(fixture,ttl=400),"ASK"), (dict(fixture,current=False),"STALE"),
    (dict(fixture,role="tts",voice_ok=False),"CAPTIONS"),
    (dict(fixture,role="stt",speech_ok=False),"REPEAT_OR_TYPE"),
    (dict(fixture,role="stt",speech_ok=False,confirmed=("stt",)),"REMOTE_CANDIDATE"),
    (dict(fixture,role="tts",voice_ok=False,confirmed=("tts",)),"REMOTE_CANDIDATE")]
for inputs, expected in cases:
    require(simulate(**inputs) == expected)
print("simulation", len(cases))
files = sorted(Path("profile/fixtures").glob("*-40000.md"))
require(len(files) == 3)
for path in files:
    packet, grammar = probe(path)
print(encode(packet))
print(grammar)

def event(schema):
    obj = dict(schema="wellmanifest.logs/event/v1", eventId="event:lab06-1",
        stream="lab06", sequence=1, eventType="routing.observation",
        severity="INFO", mode="PLAN", occurredAt="2026-12-30T12:00:00Z",
        correlationId="pl-40000", causationId=None, producer="service:lab06",
        source="studio.probe", code=None, subjectRef="urn:example:lab06",
        outcome="OBSERVED", subjectState="simulated", evidence=[],
        inputHash=digest(encode(packet)), receiptRef=None, previousHash="0"*64,
        rawOutputIncluded=False, secretMaterialIncluded=False)
    obj["eventHash"] = digest(encode(obj))
    validator = Draft202012Validator(schema)
    validator.validate(obj)
    invalid = [item for item in Path("examples/guard.jsonl").read_text().splitlines()
               if not validator.is_valid(parse(item))]
    require(len(invalid) == 3)
    print(encode(obj))

event(parse(Path("duplex/logs-event.schema.v1.json").read_bytes()))
for n in [18, 36, 300, 368, 1022, 3000, 3688]:
    print(n, round(100*(1-0.025**(1/n)), 5))
print([ceil(log(0.025) / log(1-cut)) for cut in (0.01,0.001)])
```

## Wynik i ograniczenia

```text
simulation 22
compact-40000.md 40000 435 274 NATIVE_FAILURE 4 4
mix-40000.md 40000 238 270 NATIVE_FAILURE 4 4
pl-40000.md 40000 139 269 NATIVE_FAILURE 4 4
```

Kolejno są to nazwa próbki, bajty pliku, liczba rekordów, bajty wycinka, znaczenie wyniku, liczba poprawnych kształtów i liczba odrzuconych wariantów. Dla każdej próbki reguły wykryły też konflikt dwóch przeciwnych obserwacji z rewizji 7 i zignorowały pozytywny wynik z rewizji 6. Wszystkie trzy dokumenty mają ten sam cel i te same dwie kluczowe obserwacje. To test regresji.

Skrypt zakłada kontrolowaną próbkę w wersji `lab.registry-case/v0.1`. Zewnętrzny system powinien rozwiązać źródło ze sprawdzonego locka, przypiąć sprawę, rozmowę i termin, potem sprawdzić każdą referencję. Hash samego otrzymanego dokumentu nie poświadcza nadawcy.

# 2. Interfejs DSL i ślad dowodowy

**Wycinek dla modelu** z `pl-40000.md` liczy 269 B przy kanonicznym dla laboratorium JSON UTF-8. Pole `sha256` wskazuje surowy dokument. Skrót całego wycinka trafia do `request` w odpowiedzi i `inputHash` w zdarzeniu.

```json
{"asset":"R99","case":"pl-40000","execution_authority":false,"records":[["E-A","ADAPTER_TEST","PASS"],["E-B","NATIVE_LINK","FAIL"]],"rev":7,"schema":"lab.slice/v1","sha256":"d16e04cd1decc5de93492f7394c01f97ad6f23c8e23234d96f61eced452486fe","task":"FIND_NATIVE_BINDING"}
```

**Przykład odpowiedzi**. W tej sprawie reguła wystarcza do znalezienia E-B. Dodatkowe wywołanie modelu byłoby zbędne. Dla niejednoznacznych spraw można zastosować ten sam profil wyboru po przygotowaniu odrębnego słownika.

```json
{
  "answer": "E-B",
  "execution_authority": false,
  "request": "09d17921bc039026adb50a0d355695dee26aea98074c8ed33c38665976e3be1d",
  "schema": "lab.choice/v1"
}
```

**Schema i GBNF**. Funkcja `choices` buduje JSON Schema z `enum` całych obiektów oraz gramatykę ze skończonych literałów na podstawie tej samej listy. Zaliczenie schematu nie ocenia sensu odpowiedzi. Cztery wyjścia strukturalne to ASK, UNKNOWN, CONFLICT i E-B. Wyłącznie E-B wskazuje właściwy dowód w tej próbce. E-A potwierdza test adaptera, bez potwierdzenia integracji.

Sprawdziłem zgodność listy literałów z serializacją i walidatorem. Natywny parser GBNF oraz dekoder modelu mają status NOT_RUN. Przy dłuższych dokumentach należy ograniczać rozmiar i liczbę opcji. Format bajtowy GBNF jest węższy od JSON Schema, która dopuszcza np. inną kolejność pól. [Dokumentacja llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md) opisuje obsługiwany podzbiór i pomijanie nieobsługiwanych cech.

## Wymiana Wellmanifest LLM

Przykład symuluje wyłącznie `artifact.resolve`. URI i czas są fikcyjne. Sprawdziłem oba obiekty przy użyciu schematów [żądania](https://github.com/wellmanifest/llm/blob/main/models/request.schema.json) i [odpowiedzi](https://github.com/wellmanifest/llm/blob/main/models/response.schema.json). Oba przeszły walidację, a skrót treści jest zgodny. Odrzucono cztery zmiany obejmujące zbędny grant, wyłączoną redakcję, brak opisu luki oraz zerowy timeout.

```json
{
  "schema": "wellmanifest.llm-request/v1",
  "requestId": "req-lab06-0001",
  "operation": "artifact.resolve",
  "intent": {
    "schema": "lab.slice/v1",
    "case": "pl-40000",
    "asset": "R99",
    "revision": 7
  },
  "limits": {
    "maxItems": 1,
    "maxBytes": 600,
    "timeoutSeconds": 2
  },
  "authority": "read-only",
  "contextRefs": [
    "artifact://subactor/lab06/pl-40000/r7"
  ]
}
```

```json
{
  "schema": "wellmanifest.llm-response/v1",
  "requestId": "req-lab06-0001",
  "operation": "artifact.resolve",
  "status": "ok",
  "results": [
    {
      "ref": "artifact://subactor/lab06/pl-40000/r7",
      "mediaType": "application/json",
      "digest": "sha256:09d17921bc039026adb50a0d355695dee26aea98074c8ed33c38665976e3be1d"
    }
  ],
  "receipt": {
    "redacted": true,
    "transport": "file",
    "route": "lab06.simulated",
    "model": null,
    "startedAt": "2026-12-30T12:00:00Z",
    "finishedAt": "2026-12-30T12:00:00Z"
  }
}
```

Obiekt `intent` zewnętrznego standardu jest elastyczny. W integracji trzeba dodatkowo narzucić ścisły wewnętrzny typ, zamknięte pola, aktora, wersję, rozmiar i potwierdzony zakres danych. Nie przekazujemy całej koperty do modelu. Po stronie hosta osobno sprawdzamy zgodność requestId, operation, wersji i digest.

## Zdarzenie Logs

Zdarzenie syntetyczne przeszło kontrolę JSON Schema z 0.5.0 Studio i kontraktu [Wellmanifest Logs 0.5.0](https://github.com/wellmanifest/logs/blob/main/contracts/logs.contract.v0.5.json). W drugim teście skorzystałem z obiektu `schemas.event` odczytanego ze standardu. Skrypt powyżej używa lokalnego schematu. Standard zawiera dodatkowe opcjonalne pola `diagnostic` i `continuity`. W obu schematach `guard_agent.probe` z `examples/guard.jsonl` pozostaje odrzucone w trzech wierszach. Nie zmieniono logów historycznych.

```json
{"causationId":null,"code":null,"correlationId":"pl-40000","eventHash":"fdf1d70df60068aa9947a8fc3c3b04014f25340a6837ef7af0b1444d70fcbcc4","eventId":"event:lab06-1","eventType":"routing.observation","evidence":[],"inputHash":"09d17921bc039026adb50a0d355695dee26aea98074c8ed33c38665976e3be1d","mode":"PLAN","occurredAt":"2026-12-30T12:00:00Z","outcome":"OBSERVED","previousHash":"0000000000000000000000000000000000000000000000000000000000000000","producer":"service:lab06","rawOutputIncluded":false,"receiptRef":null,"schema":"wellmanifest.logs/event/v1","secretMaterialIncluded":false,"sequence":1,"severity":"INFO","source":"studio.probe","stream":"lab06","subjectRef":"urn:example:lab06","subjectState":"simulated"}
```

Ten wpis rozpoczyna nowy fikcyjny strumień. W rzeczywistym łańcuchu zachowaj numer sekwencji i skrót poprzednika także po rotacji. Użyj walidatora właściciela, w tym kontroli semantycznej zdarzeń i sekwencji. Pojedynczy test JSON Schema nie zamyka adopcji Logs. Prywatne dane źródłowe zostają u właściciela. Zasady rotacji i retencji opisuje [kontrakt diagnostyczny](https://github.com/wellmanifest/logs/blob/main/docs/information/hourly-diagnostic-storage.md).

# 3. Dokumenty do przeglądu przez właściciela

Proponowany właściciel obu tematów to `oqlos/dsllm`, ponieważ tam utrzymywane są badanie i plan. Teksty mają format [Docs 0.7.0, profil compact v2](https://github.com/wellmanifest/docs/blob/main/docs/standard/POLICY.md). Sprawdziłem zestaw pól, ścieżki, kolejność sekcji i limity. Pierwszy dokument ma 45 linii, 256 słów i 2308 B, drugi 45 linii, 253 słowa i 2323 B bez końcowego znaku LF. Pełny checker i procedura składania dokumentów w repozytorium nie były uruchamiane.

## docs/ANALYSIS/RETRIEVAL_LIMITS_DECISION_COVERAGE.md

```markdown
---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "retrieval-limits-decision-coverage",
  "kind": "analysis",
  "version": 1,
  "title": "Jak wyszukiwanie ogranicza trafność wyboru operacji",
  "status": "proposed",
  "owner": "oqlos/dsllm",
  "scope": "repository",
  "updated": "2026-12-30",
  "source_revision": "9f3b4d59776dfc6bfb060d97cb2d10b8d9fec883",
  "priority": "P2",
  "evidence": [
    "repo://oqlos/dsllm@9f3b4d59776dfc6bfb060d97cb2d10b8d9fec883/performance/evidence/advisory-benchmark.json",
    "repo://oqlos/dsllm@9f3b4d59776dfc6bfb060d97cb2d10b8d9fec883/performance/ranking_comparison_plan.json"
  ]
}
---

# Jak wyszukiwanie ogranicza trafność wyboru operacji

<!-- docs:section summary -->
## Cel i rezultat

Cel to 90% poprawnych rozstrzygnięć wśród wszystkich znanych próśb. Na historycznej próbie MASSIVE trafność selektora ograniczonego do pięciu wyników ma górną granicę 80,5%.

<!-- docs:section details -->
## Zakres i rozwiązanie

Fakty. Poprawna operacja znalazła się w pierwszej piątce w 4047 z 5025 znanych przypadków. Brakowało jej 978 razy. E5 uzyskał 4032 trafienia. Różnica 15 trafień netto nie wystarcza do ustalenia istotności bez par wyników.

Na odrębnej próbie 132 znanych i 18 nieznanych próśb d1:2b z progiem rozpoznał 36 znanych. Zrezygnował w 96 przypadkach. Qwen3.5:4b bez progu rozpoznał 83, pomylił 28 i przyjął 6 nieznanych. Sprzęt i zasady odmowy były inne.

Hipoteza. Ranking łączący zapytania leksykalne i semantyczne, z ponowną oceną dziesięciu pozycji, może poprawić wynik. Przy 97% warunkowo trafnych wskazań potrzeba co najmniej 92,784% pokrycia. Odmowy wliczamy do mianownika.

<!-- docs:section validation -->
## Weryfikacja

Metoda to odczyt performance/evidence/advisory-benchmark.json i porównanie z performance/ranking_comparison_plan.json. Projektowe R0–R4 i V1 mają status NOT_RUN. Wymagany jest wspólny zbiór, niezależne etykiety, ocena na zamrożonym teście i kontrola każdego języka.

<!-- docs:section risks -->
## Ryzyka i następny krok

Właściciel DSLLM powinien najpierw odebrać korpus i plan. Dane domowego asystenta nie rozstrzygają jakości w projektach. Do czasu nowych wyników pozostają reguły i pytanie do użytkownika. Nie zmieniono tras ani uprawnień.
```

## docs/DECISION/SEPARATE_MODEL_SELECTION_FROM_ACCEPTANCE.md

```markdown
---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "separate-model-selection-from-acceptance",
  "kind": "decision",
  "version": 1,
  "title": "Oddzielenie doboru modelu od odbioru wyniku",
  "status": "proposed",
  "owner": "oqlos/dsllm",
  "scope": "repository",
  "updated": "2026-12-30",
  "source_revision": "9f3b4d59776dfc6bfb060d97cb2d10b8d9fec883",
  "priority": "P2",
  "evidence": [
    "repo://oqlos/dsllm@9f3b4d59776dfc6bfb060d97cb2d10b8d9fec883/performance/evidence/advisory-benchmark.json",
    "repo://oqlos/dsllm@9f3b4d59776dfc6bfb060d97cb2d10b8d9fec883/performance/ranking_comparison_plan.json"
  ]
}
---

# Oddzielenie doboru modelu od odbioru wyniku

<!-- docs:section summary -->
## Cel i rezultat

Proponujemy dobór modelu osobno dla każdej roli, z możliwością rezygnacji. Każdy szkic wymaga niezależnej kontroli powiązania ze źródłem.

<!-- docs:section details -->
## Zakres i rozwiązanie

Zespół utrzymuje reguły oraz profile zasobów w wersjonowanym Registry. SubLLM pozostaje właścicielem tras. Zmiana modelu nie zmienia sprawy ani zakresu dostępu. Model otrzymuje wersjonowany wycinek DSL oraz słownik dopuszczalnych wyników. Odpowiedź wskazuje dowód lub zawiera pytanie. Nie wykonuje się operacji.

Wybór zależy od obsługiwanej modalności, języka, świeżości, jakości na danym typie zadania, pozostałego czasu i pamięci. Niedostępny lub zbyt wolny model można zastąpić mniejszym tylko po wcześniejszej kwalifikacji. Droga zdalna wymaga udokumentowanej funkcji dostawcy, zasad transferu i budżetu. Bez nich stosujemy widok lokalny lub pytanie.

Alternatywa jednego dużego modelu upraszcza konfigurację, ale miesza koszty widzenia, mowy i decyzji. Stała kaskada jest niewłaściwa dla poleceń jednoznacznych i krótkich terminów.

<!-- docs:section validation -->
## Weryfikacja

Przed adopcją porównać trasy na tych samych grupach i urządzeniach. Odrzucić wynik po zmianie rewizji. Odebrać osobno testy niewystarczającej pamięci, niedostępnego dostawcy i braku ceny. Status wdrożenia NOT_RUN.

<!-- docs:section risks -->
## Ryzyka i następny krok

Ryzyko to utrata ciągłości po zmianie modelu. Właściciel DSLLM utrzymuje stałe identyfikatory i poprzedni profil. W razie regresji wraca do tej wersji oraz prezentowania pytań.
```

**Proponowane pozycje indeksu** `docs/README.md` dla repozytorium wskazanego przez plan przygotowania.

```markdown
- [Wpływ wyszukiwania na trafność](ANALYSIS/RETRIEVAL_LIMITS_DECISION_COVERAGE.md) — granica pokrycia i plan porównania.
- [Dobór modelu i ocena wyniku](DECISION/SEPARATE_MODEL_SELECTION_FROM_ACCEPTANCE.md) — rozdzielenie roli modelu, zasobów i odbioru.
```

# 4. Wellman i Report

1. Właściciel przypina zatwierdzoną wersję Docs, digest pakietu oraz zaufaną bazę. Przed zapisem docelowym stosuje `wellman docs prepare` z własnym pakietem i ścieżką. [Wellman](https://github.com/wellmanifest/wellman/blob/main/docs/information/artifact-placement.md) pokazuje też starszy układ. Dla nowych plików trzeba jawnie uzyskać plan v2. Jeśli użyta wersja pośrednika go nie potrafi wytworzyć, zweryfikować zgodność ze standardem, nie zmieniać w ciemno wielkości liter.

2. [Procedura Docs](https://github.com/wellmanifest/docs/blob/main/docs/standard/POLICY.md) rozróżnia `--prepare --format v2` i domyślne v1. Każdy temat otrzymuje własny plan. Należy zachować plan, przypisany indeks, skrót i wersję. Po dodaniu dokumentu do projektu zweryfikować indeks i changelog. Właściciel sprawdza wersję dokumentu oraz ryzyko regresji.

3. [Report v2](https://github.com/wellmanifest/report/blob/main/docs/information/report-standard.md) korzysta z dokładnego planu Docs i `plan_sha256`. Osobny plik `.report.json` ma powstać przy kanonicznej analizie dopiero po uzyskaniu planu. `checks` rozróżnia wykonanie rzeczywiste, symulowane i niewykonane. Status przyjęcia ma własne pole. Poniżej jest wyłącznie roboczy wykaz wyników do przełożenia na manifest. Brak planu, przypiętej bazy i odrębnego potwierdzenia wyklucza udawanie gotowego manifestu.

```json
{
  "schema": "lab.observations/v1",
  "authority": "none",
  "checks": [
    [
      "slice-replay",
      "PASS",
      "real",
      3
    ],
    [
      "resource-simulation",
      "PASS",
      "simulated",
      22
    ],
    [
      "wellmanifest-pair",
      "PASS",
      "simulated",
      1
    ],
    [
      "guard-source",
      "FAIL",
      "real",
      3
    ],
    [
      "native-gbnf",
      "NOT_RUN",
      "none",
      0
    ],
    [
      "inference-and-audio",
      "NOT_RUN",
      "none",
      0
    ],
    [
      "provider-readback",
      "NOT_RUN",
      "none",
      0
    ]
  ],
  "coverage": {
    "PASS": 3,
    "FAIL": 1,
    "NOT_RUN": 3
  },
  "acceptance": {
    "state": "not_requested",
    "reference": null
  },
  "delivery": "PENDING_OWNER_PREPARE",
  "execution_authority": false
}
```

4. Porównać liczbę sprawdzeń i wyników, skróty, ograniczenia i status publikacji. [Walidacja Report](https://github.com/wellmanifest/report/blob/main/models/report-manifest.v2.schema.json) wymaga zaufanych wartości spoza raportu. Po niej następuje weryfikacja dostarczenia `wellman docs complete` z oryginalnym potwierdzeniem przygotowania. Odbiór niezależny pozostaje osobną czynnością. Do tej pory żaden plik nie trafił do repozytorium.

## Identyfikatory źródeł

Rewizja DSLLM `9f3b4d59776dfc6bfb060d97cb2d10b8d9fec883` zawiera [dane pomiarowe](https://github.com/oqlos/dsllm/blob/9f3b4d59776dfc6bfb060d97cb2d10b8d9fec883/performance/evidence/advisory-benchmark.json) i [plan](https://github.com/oqlos/dsllm/blob/9f3b4d59776dfc6bfb060d97cb2d10b8d9fec883/performance/ranking_comparison_plan.json). Poniższe identyfikatory blobów rozróżniają odczytane pliki od zmiennych gałęzi.

```json
{
  "Docs policy": "d0b586b6a2d66c3c7f237aabac96dec0776e47fb",
  "Logs contract": "daad12e6693ff071e75776b317a5f19b65801aa8",
  "Wellman placement": "7bc958be048ffcf65a1188e1d21c55dcc74d2c47",
  "Report v2": "ff06c74f438325f887441008d7b98ba279bbab78",
  "LLM request": "6809b18d838dc8d97f6d5dd5d4eddaa6e075ab71",
  "LLM response": "40f9c28466963963ea694cf62dd4c898d5069553",
  "SubLLM policy": "45bc92a24823cefeb1fa305482fc7920e458f5fa",
  "llama.cpp GBNF": "b35946a4afe8e433a3a9fac70bf2cfe925d3e277"
}
```
