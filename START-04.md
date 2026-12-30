# Registry Duplex • instrukcja samodzielnych transportów z wydania 0.4

**Lokalny prototyp programistyczny do rozmów przez wersjonowane dokumenty DSL.** Zawiera kod Pythona, zbudowane koło instalacyjne, klientów, testy, schematy, przykłady 40 KB i indeks dokładnej bazy Atlasu. Pierwszą rozmowę można przeprowadzić bez GPU, klucza API, brokera i modelu neuronowego. Domyślne odpowiedzi generują reguły. Komponent nie uruchamia zadań, poleceń, operacji URI ani zmian uprawnień.

## Co sprawdzić w 0.4

**Otwórz [statyczną kartę](samples/demo/view.html)**. Ten sam wynik jest dostępny jako [SVG](samples/demo/view.svg) i [JSON](samples/demo/view.json). [Manifest](samples/demo/manifest.json) wiąże każdy wariant z jego URN, typem i SHA-256. Karta przedstawia wynik lokalnego wyszukania deskryptora z rzeczywistej projekcji Atlasu. Nie przedstawia danych faktury.

1. [Uruchomienie demonstracji i interfejsów](docs/V04.md) obejmuje funkcje Doctor, Guard, Process Envelope, Twin Graph, URIpack oraz trwałe widoki.
2. [Testy i pomiary](reports/RESULTS.md) pokazują zakres sprawdzenia. Pozostała niezgodność natywnego pola source w logach Guard i Doctor.
3. [Mapa ponownego użycia](docs/REUSE.md) oraz [18 luk 0.4](archive/v0.4/docs/GAPS.md) określają kolejność pracy z lokalnymi źródłami.

Magazyn rozmów zachowuje wersję SQLite 3 i profil 0.3. Do pierwszych prób użyj nowej bazy albo kompletnej zamkniętej kopii bez oczekujących analiz. Nowy katalog ze sprawdzaniem Process Envelope wymaga osobnego profilu bazy. Nie otwieraj bezpośrednio pliku 0.2. Zobacz [procedurę migracji](docs/CONTINUITY.md#migracja-02).

## 1. Pierwsza rozmowa

Zalecane środowisko testowe to Python 3.12. Rozpakuj ZIP i wejdź do katalogu registry-duplex-0.5.0. Instalacja pobiera zależności z indeksu pakietów, jeśli nie ma ich w lokalnym cache. Dla wdrożenia całkiem offline trzeba wcześniej przygotować zależności dla własnej platformy. W ZIP jest wheel projektu, z wybranymi fragmentami źródeł, bez kompletu zależności i wag.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[test]"
python -m pytest -q
python -m tools.urn_demo moja-proba-04
python -m duplex --db lab.sqlite3 --heartbeat 10
```

W Windows PowerShell aktywacja środowiska to `.venv\Scripts\Activate.ps1`. Zostaw pierwszy terminal otwarty. W drugim terminalu aktywuj to samo środowisko w tym samym katalogu.

```bash
python examples/dialogue.py
python examples/grpc_dialogue.py
python examples/mcp_dialogue.py
```

Pierwszy przykład wysyła pytanie przez WS, odbiera dowód NATIVE_FAILURE, po czym drugi rozmówca odpowiada przez REST nowym stanem HOLD. Pierwsze połączenie nadal odbiera odpowiedź. To cztery trwałe zdarzenia, dwa wejścia i dwie odpowiedzi. Osobne ACK mają numer już zapisanego wejścia. Pole reply_to wskazuje poprzednika. Stan HOLD nie jest automatycznie rozstrzygany przez model. Zatrzymanie procesu przez Ctrl+C kończy test. Użyj jednego procesu na plik SQLite i osobnych baz dla różnych konfiguracji.

**Granica stosowania.** Wyłącznie własne, izolowane środowisko, dane syntetyczne lub uprzednio oczyszczone. Wiązanie interfejsów do 127.0.0.1. Brak uwierzytelniania klientów i ochrony treści SQLite, identyfikator nie stanowi poświadczenia. Nie wystawiać serwera, portów ani bazy do internetu. Domyślnie brak MQTT i wywołań modelu. Żaden wynik nie ma znaczenia zgody.

## 2. Interfejsy

| Transport | Adres lub kanał | Jak pracuje |
|---|---|---|
| WebSocket | ws://127.0.0.1:8018/v1/ws | Stałe niezależne czytanie i pisanie. Pierwsza ramka to kursor. |
| gRPC | 127.0.0.1:50158 • registry.v1.Dialogue/Exchange | Dwukierunkowy strumień protobuf BytesValue. Wartość to JSON UTF-8. |
| MQTT przez WS | 127.0.0.1:9001/mqtt po włączeniu | Pub/sub QoS 1, wejście, ACK i wyjście na osobnych tematach. |
| MQTT TCP | Flaga --mqtt-tcp i własny port | Ten sam profil logiczny. |
| MCP | http://127.0.0.1:8018/mcp/ | Streamable HTTP, narzędzia registry_submit i registry_read. Klient pobiera kolejne zdarzenia po kursorze. |
| REST | /v1/messages oraz /v1/conversations/{cid}/events?after=0 | 202 po zapisie i odczyt etapami po maks. 20 zdarzeń. |
| API modeli | /v1/models oraz /v1/chat/completions | Podzbiór zgodny z przetestowanym SDK OpenAI. JSON lub SSE. |
| Pozycja odbiorcy | GET /v1/checkpoints/{consumer}/{cid} i PUT /v1/checkpoints | Po udanym przyjęciu zdarzenia. Kursor i hash są zapisywane razem. |
| Zdrowie | /health | Liczba konsumentów, kolejka, outbox, broker, model i interwał. Nie ocenia aktualności danych. |

WS i gRPC utrzymują prawdziwe strumienie dwukierunkowe. MQTT daje asynchroniczną wymianę przez brokera. REST i MCP udostępniają tę samą historię przez żądania. Nie tunelujemy protokołów jeden w drugim.

```bash
curl -s http://127.0.0.1:8018/health
curl -s http://127.0.0.1:8018/v1/models
curl -s http://127.0.0.1:8018/v1/chat/completions -H "Content-Type: application/json" --data-binary @examples/chat.json
curl -s "http://127.0.0.1:8018/v1/conversations/c-01/events?after=0"
```

API modeli odczytuje ostatni komunikat user. Jego content jest tekstową serializacją całej [ramki DSL](examples/request.json). Wcześniejsze pozycje messages nie są przekazywane do modelu. Dozwolone są temperature=0, response_format typu json_object i stream. SSE zwraca jedną kompletną, zwalidowaną odpowiedź i zakończenie, bez częściowych rekomendacji. Brak funkcji tools, realizacji poleceń i generowania ze swobodnej rozmowy.

Próbę zerwania i odtworzenia kanału można przeprowadzić z `python examples/resume.py --consumer viewer-1 --conversation c-01`. Zatrzymaj tylko klienta, wyślij nową wiadomość tej rozmowy z nowym message_id i uruchom go z tym samym identyfikatorem. [Pełna instrukcja i warunki awarii](docs/CONTINUITY.md).

## 3. Trzy warianty modelu

- **registry-rules** ocenia raporty dla konkretnego asset i revision. Test adaptera nie zastępuje testu wiązania natywnego. UNKNOWN, AMBIGUOUS i CONFLICT zatrzymują wniosek.
- **registry-auto** najpierw używa reguł. Opcjonalny selektor może wyłącznie zaproponować ID do przeglądu w niejednoznacznym przypadku BINDING lub REVIEW. Nie przekształca go w potwierdzenie. Bez skonfigurowanego selektora nie ma połączenia z modelem.
- **registry-lookup** jest dostępny po przypięciu lokalnego katalogu. Filtruje wpisy po systemie, rodzaju i ID. Punktuje pokrycie słów z wagami odwrotnej częstości w katalogu. Zwraca maksymalnie pięć identyfikatorów, remis albo brak dopasowania. Punktacja nie jest prawdopodobieństwem. Nie ma wywołania odnalezionego URI.

### Podłączenie lokalnego Registry

W paczce jest sześć plików projekcji VIEWS_V1 z Atlasu. Skorzystaj z [kompletnego przykładu z katalogiem](docs/V04.md#registry-i-widoki) i polecenia `python -m tools.catalog_pin --help`. Gdy w metadanych znajdują się extraArtifacts albo sourceDigests, potrzebny jest również jawny katalog `--catalog-root` wraz z wymienionymi w nim plikami. Przy braku pełnego źródła sprawdzanie zatrzymuje się. Starsza próbka `examples/lookup.json` dotyczy historycznej projekcji POA z 0.3.

### Opcjonalny selektor neuronowy

Adapter LocalSelector obsługuje podzbiór lokalnego Chat Completions na 127.0.0.1, bez automatycznych powtórek i bez przekierowania do chmury. Przykład konfiguracji dla już dostępnego, dopuszczonego serwera modelu to `python -m duplex --db selector.sqlite3 --selector-port 8080 --selector-model NAZWA_LOKALNA`. Nazwa musi pasować do rzeczywistego endpointu. Sprawdzić warunki G19 i DSLLM #28 przed jakąkolwiek inferencją.

W pakiecie nie ma treningu ani wag neuronowych. Wariant Qwen3.5-0.8B z LoRA oraz porównanie 2B są następnym etapem. D1 ma oddzielny interfejs typowanych dokumentów i porównania dostarczonych wyników. Brak podłączenia do działającego modelu. [Plan modelowy v0.1](atlas/CURRENT-PLAN.md) opisuje cele, nie stan implementacji.

## 4. MQTT przez WebSocket

Wymagany własny, odizolowany broker testowy. Harness jest klientem i nie uruchamia brokera. W pierwszym terminalu uruchom `python -m duplex --db mqtt-lab.sqlite3 --mqtt-port 9001 --mqtt-path /mqtt`. Po mqtt_ready=true w /health uruchom `python examples/mqtt_dialogue.py --port 9001`. Dla MQTT TCP użyj --mqtt-tcp i portu właściwego dla nasłuchu TCP. MQTT 3.1.1 jest wersją testowaną. Flaga --mqtt5 jest eksperymentalna.

- Nadawanie — lab/registry/v1/{conversation_id}/in
- Potwierdzenie aplikacyjne lub błąd — lab/registry/v1/{conversation_id}/ack
- Historia obu kierunków — lab/registry/v1/{conversation_id}/out

Wiadomość wejściowa ma QoS 1 i retain=false. Klient musi odróżniać ACK brokera od odpowiedzi aplikacji i zachować ID przy ponowieniu. Włączenie mostu kieruje wszystkie nowe zdarzenia tej instancji do jej dedykowanego brokera, także zdarzenia wprowadzone przez REST, WS i MCP. Nie używać współdzielonego brokera ani bazy z obcymi danymi.

## 5. Integracja z katalogami Atlasu

[Mapa projektów](atlas/PROJECTS.md) zawiera wszystkie 116 pozycji r6.82, proponowane kontrole i odnośniki źródłowe. [Indeks maszynowy](duplex/projects.json) obejmuje 256 identyfikatorów zadań, liczbę kryteriów, role, rewizje i skróty. W [atlas/reference](atlas/reference/) są 21 przykładów DSL i schematów z pełnej kopii, wyłącznie jako dane referencyjne. Poniższe polecenia wykonują odczyt. Nie klonują kodu, nie instalują pakietów projektów i nie uruchamiają skryptów repozytoriów.

```bash
python tools/check_subactor.py --root "$HOME/github/subactor" > subactor-local.json
python tools/local_inventory.py --root "$HOME/github" > local-inventory.json
python tools/atlas_index.py /ścieżka/Scope-Ecosystem-Atlas-r6.82-delta-20261230-095004Z.zip
python -m tools.bench --n 50
```

Indeks lokalny sprawdza zwykły HEAD i luźne referencje oraz skróty manifestów. Nie potwierdza czystego drzewa, submodułów, packed-refs ani instalacji. Dla pełnego Atlasu wskaż katalog development/github.com jako --root lub oryginalny ZIP full do atlas_index. Brak źródeł w delcie nie jest dowodem braku integracji. **Nie dołączono klonów 116 repozytoriów.**

## 6. Co czytać dalej

- [Protokół i kolejka](docs/PROTOCOL.md) · [Schemat wejścia](protocol/Frame.schema.json) · [gRPC](protocol/dialogue.proto) · [OpenAPI](protocol/openapi.json)
- [Plan iteracji i luki](docs/GAPS.md) · [wersja JSON](docs/GAPS.json) · [testy i pomiary](reports/RESULTS.md)
- [Źródła](docs/SOURCES.md) · [materiały 40 KB](profile/fixtures/) · [bazowy Atlas](atlas/BASIS.json)

Zakres formalny Atlasu bez zmian. 0/564 odebranych, G19 DEFERRED, D1 niepotwierdzone, F3, UR-01 i produkcja HOLD. Laboratorium nie ma uprawnień wykonawczych.
