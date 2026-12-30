# Plan redukcji luk

**Iteracja 0.2** daje działającą ścieżkę laboratoryjną. Kolejne iteracje są planem badań, nie zleceniami wykonania. Nie modyfikują 26 bramek Atlasu.

| Iteracja | Zakres | Kryterium przejścia |
|---|---|---|
| 0.3 | D01–D06 oraz D16. Pochodzenie, wersje, utrata wyników i izolacja | Przypięte źródła, kontrola danych i odtworzenie po awarii w laboratorium. Do tego czasu tylko lokalny proces i dane testowe. |
| 0.4 | D07–D13. Rzeczywiste adaptery i obciążenie | Ten sam ślad przez transporty, aktualność, powtórki, p95 i brak zmiany sensu. Porównać rodzime pakiety przed rozbudową adapterów wzorcowych. |
| 0.5 | D14. Badanie rankingu i modeli po spełnieniu G19 | Sparowane wyniki dla reguł, leksykalnego rankingu, zredukowanego AST i kandydatów 0.8B/2B. |
| 0.6 | D15. Niezależny odbiór | Werdykt dotyczy dokładnej rewizji. Raportuje realny rework i czas właściciela. Bez automatycznej zmiany HOLD. |

## D01 • Registry i zaufanie

P0 · PARTIAL · [wellmanifest/registry](https://github.com/wellmanifest/registry)

Lokalnie sprawdzone dwa skróty projekcji, źródło Policy i ID. Brak uwierzytelnienia autora, kompletnej walidacji domenowej i TTL.

**Sprawdzenie.** Zestawić kontrolę z natywnym checkerem na zgodnych i uszkodzonych artefaktach. Wymagać udokumentowanego źródła zaufania.

## D02 • 116 katalogów

P0 · PARTIAL · [prototypowanie/atlas](https://github.com/prototypowanie/atlas)

116 par zidentyfikowanych, 39 bez źródłowego SHA. Obecne rewizje i dostępność checkoutów Toma UNKNOWN.

**Sprawdzenie.** Uruchomić pasywny indeks lokalny. Dla każdej pozycji przypisać wersję, rozbieżność lub wyjaśnione N/A. Nie instalować całego drzewa w ciemno.

## D03 • Tożsamość i izolacja

P0 · NOT_RUN · [wellmanifest/auth-lifecycle](https://github.com/wellmanifest/auth-lifecycle)

ID rozmowy i actor_id nie uwierzytelniają nadawcy. Brak ACL, TLS, izolacji użytkowników i kontroli odbiorców MQTT.

**Sprawdzenie.** Przed wyjściem poza prywatne laboratorium potwierdzić odrębnymi testami tożsamość i niedostępność cudzych rozmów.

## D04 • Wieloinstancyjność

P0 · NOT_RUN · [uritime/uribus](https://github.com/uritime/uribus)

Jedna instancja SQLite. Druga mogłaby błędnie uznać bieżącą pracę pierwszej za przerwaną. Brak dowodu dla aktualnego URI Bus.

**Sprawdzenie.** Test dwóch czytników/producentów w izolacji, kontrolowane duplikaty po 500 i po restarcie na przypiętej wersji. Nie współdzielić aktywnej bazy do czasu kwalifikacji.

## D05 • Odtwarzanie wyników

P0 · PARTIAL · [uritime/urireactor](https://github.com/uritime/urireactor)

W toku po przerwaniu zwracane jest UNKNOWN, bez automatycznego ponowienia. Nie ma niezależnego źródła rozliczającego wynik zewnętrzny.

**Sprawdzenie.** Test przed i po zapisie, zestawienie ze źródłem wyniku i niezależnym receipt. Brak potwierdzenia nie może zmienić się w PASS.

## D06 • Rozmiar danych i retencja

P0 · PARTIAL · [uritime/urtlog](https://github.com/uritime/urtlog)

Limity liczby oczekujących i wejścia są aktywne. Historia, rezultat i WAL nie mają polityki retencji, brak redakcji sekretów.

**Sprawdzenie.** Przed danymi rzeczywistymi ustalić minimalne pola, retencję, budżet dysku i ochronę danych. Zbadać replay po retencji.

## D07 • MQTT 5 i wznowienie

P1 · NOT_RUN · [uritime/uribus-mqtt](https://github.com/uritime/uribus-mqtt)

Testowany broker MQTT 3.1.1 TCP/WS. Tryb v5, expiry, utrata połączenia, ponowna dostawa i ACL niekwalifikowane. ACK ramek nie ma trwałego outboxa.

**Sprawdzenie.** Sprawdzić MQTT 5 na osobnym brokerze z przerwaniem sesji, MQTT PUBACK, powtórkami, wygaśnięciem i stanem retained.

## D08 • MCP 2026

P1 · NOT_RUN · [wellmanifest/llm](https://github.com/wellmanifest/llm)

Klient i serwer testowano z MCP 2025-11-25. Wydanie 2026-07-28 zmienia inicjalizację i wersjonowanie.

**Sprawdzenie.** Testować odrębny adapter 2026, server/discover, _meta i odrzucanie nieobsługiwanej wersji.

## D09 • Ciągłość źródeł

P1 · PARTIAL · [semcod/nxdo](https://github.com/semcod/nxdo)

Czysta projekcja syntetycznych obserwacji jest osobnym modułem. Brak pobierania GitHub i OneDev ani weryfikacji pełnej historii.

**Sprawdzenie.** Porównać dopuszczone migawki z referencyjnym SHA i attempt. Brak zdarzenia oznaczać jako lukę, nie zakładać redostarczenia GitHub.

## D10 • Rozmowa i pamięć

P1 · PARTIAL · [wellmanifest/conversation-protocol](https://github.com/wellmanifest/conversation-protocol)

Każda wiadomość zawiera pełny stan pytania. reply_to oznacza relację, bez automatycznego dołączenia dawnych danych. Brak natywnego importu zdarzeń tematu.

**Sprawdzenie.** Porównać projekcję obu logów i zamknięcie braków seq. Tylko jawnie wskazane zależności tej rewizji mogą tworzyć kontekst.

## D11 • Wydajność transportu

P1 · PARTIAL · [tellmesh/uritransport](https://github.com/tellmesh/uritransport)

Pomiar sekwencyjny lokalnych reguł. Brak p95/p99 sieci, presji wielu klientów i puli trwałych połączeń. Walidacja i SQLite są synchroniczne na pętli.

**Sprawdzenie.** Zmierz 1, 8, 32 klientów dla każdego transportu. Raportuj stratę, opóźnienie ACK, backlog i czas wznowienia. Porównaj z natywnym adapterem.

## D12 • Semantyka DSL

P1 · PARTIAL · [cotutorial/cotutorial](https://github.com/cotutorial/cotutorial)

Dwa profile laboratoryjne i przykłady źródłowe. Natywne AST CoTutorial, Policy DSL i OQL nie są wspólnym parserem tej wersji.

**Sprawdzenie.** Zestawić wynik na wspólnych dokumentach z przypiętymi parserami. Błąd lub utrata pól zamyka ścieżkę.

## D13 • Zgodność REST

P1 · PARTIAL · [semcod/apifit](https://github.com/semcod/apifit)

Działa część Chat Completions. SSE publikuje cały zwalidowany dokument po zakończeniu. Brak tokenowego streamingu, Responses API i pełnego OpenAPI dla ciał JSON.

**Sprawdzenie.** Zestawić korpus żądań rzeczywistych klientów z kontraktami i odrzuceniami. Bez poszerzania funkcji wykonawczych.

## D14 • Jakość modeli

P2 · NOT_RUN · [oqlos/dsllm](https://github.com/oqlos/dsllm)

Adapter lokalny sprawdzono na symulowanym HTTP. Brak rzeczywistej inferencji, etykiet domenowych, LoRA i pomiaru sprzętu Toma.

**Sprawdzenie.** Po G19 i warunkach #28 porównać ranking, 0.8B i 2B na tych samych przypadkach. d1 wymaga osobnego interfejsu.

## D15 • Niezależna ocena

P2 · NOT_RUN · [subactor/twin-bench](https://github.com/subactor/twin-bench)

Wyniki zawsze verified=false. Lokalny test i potwierdzenie transportu nie stanowią atestacji.

**Sprawdzenie.** Wyjaśnić wcześniejszy FAIL powiązania raportu. Powtórzyć na tej samej wersji danych i uzyskać niezależny werdykt.

## D16 • Pochodzenie, wersje i migracje

P1 · PARTIAL · [wellmanifest/semver](https://github.com/wellmanifest/semver)

API v1 i paczka v0.2.0. Brak migracji SQLite i przypięcia wersji selektora dla pierwotnego żądania w fazie new.

**Sprawdzenie.** Oddzielne pliki DB per wersja i konfiguracja. Porównać wznowienie przed zmianą kodu z migrowaną kopią.

Wszystkie 116 projektów mają dodatkowy opis kontroli w [katalogu Atlasu](../../../atlas/PROJECTS.md). Wskazanie repo oznacza miejsce weryfikacji, nie potwierdzoną implementację ani przypisanie pracy.
