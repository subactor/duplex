# Ponowne użycie istniejących projektów

## Subactor • kod wykorzystany w 0.4

| Archiwum | Moduły wykorzystane w paczce | Co zostaje do wykonania lokalnie |
|---|---|---|
| doctor-agent.zip | Opis opcji i kontrola odpowiedzi z d1_advisor.py, schemat logs-event.schema.v1.json | Porównać sqlite_event_store.py, fingerprint.py i zasady deduplikacji. Nie importować surowych danych. |
| guard-agent.zip | Agregacja liczb z d1_advisor.py i obliczanie skrótów z events.py | Wyjaśnić niezgodność pola source z Doctor. Rozważyć kontrolę miejsca z resilience.py bez uruchamiania czyszczenia. |
| process-envelope.zip | D1DecisionClient.build_decide_packet, walidacja prawdopodobieństw oraz verify_projection_strict | Porównać typy odpowiedzi z klientem lokalnym. Zmierzyć zgodność semantycznego SHA na wszystkich znanych wersjach. |

[Lista fragmentów i skróty źródłowe](../atlas/subactor-sources.json). W ZIP są wyłącznie potrzebne fragmenty. Dołączone archiwa wejściowe traktowano jako dane. Pominięto ich CLI, konfigurację, cache, programy naprawcze i usługi. Kod użytkownika przewidziano do użytku lokalnego. Przed redystrybucją sprawdzić licencje.

[Źródła GitHub](../atlas/upstream.json) obejmują wykorzystane funkcje subactor/twin-graph i dockuri/uripack. Ich wyodrębnione części z informacjami o modyfikacjach i licencjach są w duplex/native_graph.py, duplex/native_journal.py i [duplex/licenses](../duplex/licenses/). Nie jest to kwalifikacja całych aplikacji. Projekt digitaltwin-run/artifact2dsl pozostaje kandydatem do kontroli semantycznej SVG. Nie wolno utożsamiać zgodności XML z poprawnością przekazanego znaczenia.

## DockURI • nowy indeks

Nowy map.toon.yaml opisuje 4 231 wpisów, a nie zawartość wszystkich paczek. [16 wskazań z numerami wierszy](../atlas/dockuri-map.json) obejmuje również warianty dopasowane po ścieżkach w Atlasie lub GitHub. Nie zakładam identycznej rewizji. W katalogu 0.4 wykonaj pasywną inwentaryzację. Wartość SYMBOL_TEXT nie dowodzi kompatybilności.

```bash
python tools/check_subactor.py --root /lokalny/subactor
python -m tools.d1_inspect --root /lokalny/subactor
python tools/check_subactor.py --dockuri --root /lokalny/dockuri
```

| Priorytet | Ścieżka w indeksie | Luka | Zastosowanie |
|---|---|---|---|
| P0 | `uriloop/src/uriloop/eventstore.py` | D04 | Porównać append, tail, put_artifact i wykrycie cofnięcia dziennika. |
| P0 | `paxlet/paxlet/store.py` | D01 | Sprawdzić kontrolę wersji, integralność pakietu i dowiązania przy przeniesieniu archiwum. |
| P0 | `paxlet/paxlet/resolver.py` | D01 | Zestawić lokalne rozwiązywanie URN z wersją przypiętego pakietu. |
| P0 | `paxlet/paxlet/receipt.py` | D05 | Porównać pola receipt transportu i odrębnego odbioru. |
| P0 | `uripack/uripack/src/uripack_refactor/journal.py` | D05 | Włączono Journal i verify_chain z repo DockURI. Dopasować plik lokalny do identyfikatora GitHub. |
| P0 | `willapx/apps/faktury/registry.py` | D17 | Sprawdzić widoki i mapę wersji na przykładzie FakturApp2. |
| P1 | `willapx/apps/faktury/report_render.py` | D17 | Zbadać współdzielenie stałego szablonu HTML. Wykluczyć komponenty wysyłki. |
| P1 | `uriloop/src/uriloop/ai/decision.py` | D14 | Porównać typy opcji D1 i jawne odmowy, bez uruchamiania inferencji. |
| P1 | `dockuri/python/dockuri_uri_client.py` | D14 | Sprawdzić sygnatury i mapowanie identyfikatorów URI Bus, bez zdalnych wywołań. |
| P1 | `uri-process-router/uri_process_router/backends.py` | D14 | Zestawić ABI propozycji z wersją modelu i schematem odpowiedzi. |
| P1 | `urirun-flow/urirun_flow/env_selection.py` | D14 | Porównać odmowę przy braku dopasowania oraz obsługę pojedynczej opcji. |
| P1 | `mcp/src/dockuri_mcp/registry.py` | D08 | Zweryfikować zamknięte schematy MCP i wersję protokołu. |
| P1 | `mcp/src/dockuri_mcp/decision.py` | D08 | Zweryfikować ograniczenia formatów obsługiwanych lokalnie. |
| P1 | `urirun/adapters/python/urirun_node/_artifacts.py` | D17 | Porównać jawny zestaw MIME i limit rozmiaru. Nie zapisywać nazw dostarczonych w danych. |
| P2 | `willops/willops/artifact.py` | D17 | Sprawdzić put/get z tą samą wersją i niezmiennością zawartości. |
| P2 | `procache/src/procache/cache.py` | D06 | Porównać obsługę wygasłych odpowiedzi i limitów miejsca. Nie przechowywać w cache autoryzacji. |

## Subactor • indeks 0.3

Pierwszy załącznik map.toon.yaml ma 19 697 pozycji w sekcji M i 95 katalogów najwyższego poziomu. Katalog nie musi być osobnym repozytorium. Przeanalizowano metadane oraz eksportowane symbole z sekcji D. W 0.4 dwa moduły Process Envelope i dwa osobne warianty d1_advisor są już sprawdzone ze źródeł ZIP. Źródła queue-agent wciąż nie ma. Poniższe numery wierszy odnoszą się do pierwszego indeksu. Nie uruchamiano poleceń, instrukcji ani fragmentów z załącznika. W paczce jest tylko [wyciąg techniczny](../atlas/subactor-map.json), bez pełnej mapy.

| Luka | Ścieżka w Subactor | Wiersze indeksu M i D | Zalecana próba |
|---|---|---|---|
| D01 | `registry/src/pinned_bindings.py` | 15576 / 32679 | Porównać pin, typ i exact version. Zbiór zgodnych i błędnych przypadków użyć wspólnie z JS. |
| D01 | `registry/src/pinned-bindings.mjs` | 15575 / 33631 | Sprawdzić parytet kanonizacji JS i Python, zwłaszcza dla Unicode i liczb. |
| D01 | `process-envelope/src/process_envelope/registry_loader.py` | 14688 / 42784 | Najpierw sprawdzić, czy może zastąpić lokalny loader. Porównać podmianę sidecar, zmianę polityki i katalog nadrzędny będący symlinkiem. |
| D12 | `platform/src/registry/verify-dsl-registry.mjs` | 14582 / 52546 | Odrębnie potwierdzić reguły domenowe konektorów i odrzucanie dowiązań. |
| D04 | `observability/services/analytics/src/durable-event-journal.mjs` | 8153 / 41330 | Skonfrontować zachowanie po urwaniu zapisu, ponowieniu ID i nieciągłości. |
| D05 | `orchestrator/src/resolution-engine/access-evidence-outbox.mjs` | 10905 / 54111 | Sprawdzić walidację kompletności łańcucha na fikcyjnych rekordach bez zmiany zasad dostępu. |
| D07 | `validator-agent/src/validator_agent/usage_outbox.py` | 18645 / 35673 | Porównać zachowanie przy kolizji ID i przepełnieniu trwałego bufora. |
| D05 | `contracts/schemas/message-delivery-receipt.schema.v1.json` | 2569 / — | Porównać pola receipt z RECORDED, wynikiem i oddzielną atestacją. |
| D10 | `contracts/schemas/message-route-contract.schema.v1.json` | 2570 / — | Sprawdzić zachowanie identyfikatorów stron i korelacji między transportami. |
| D16 | `registry/src/sqlite-registry-store.mjs` | 15583 / 33650 | Sprawdzić granice transakcji i migracji. Używać wyłącznie osobnych kopii baz. |
| D09 | `queue-agent/src/queue_agent/urtlog_bridge.py` | 15046 / 42852 | Sprawdzić projekcję diagnostyczną dla URTLog, bez wysyłania zdarzeń do czynnych kanałów. |
| D14 | `queue-agent/src/queue_agent/d1_advisor.py` | 15045 / 45578 | Sprawdzić format odpowiedzi niejednoznacznych i odmowę przy niedostępności modelu. |
| D14 | `process-envelope/src/process_envelope/decision_d1.py` | 14684 / 35986 | Przed tworzeniem kolejnego adaptera d1 porównać ograniczony wybór i walidację prawdopodobieństw. Bez uruchamiania napraw. |
| D11 | `llm-harness-bench/examples/task-dedupe.json` | 7688 / — | Rozważyć przeniesienie przypadku deduplikacji po usunięciu kontekstu wykonawczego. |
| D05 | `runtime/src/message-delivery-process.mjs` | 15952 / 42237 | Porównać typy pokwitowań bez uruchamiania dostawy. |

Do odczytu lokalnej kopii użyj polecenia `python tools/check_subactor.py --root /ścieżka/do/subactor`. Nie importuje znalezionych modułów. Wynik SYMBOL_TEXT oznacza wystąpienie nazwy w tekście. Nadal potrzebne są przypięta rewizja, kontrola licencji, test zgodności i zgoda na użycie danych. Najpierw porównaj loader i obie wersje pinned bindings, potem dziennik oraz outbox.

## Atlas r6.82

- [wellmanifest/registry](https://github.com/wellmanifest/registry/blob/main/spec/REGISTRY_STANDARD.md) dostarcza schematy oraz zasady REG-DET-001, REG-DRIFT-001 i REG-DOM-004. Wykorzystano trzy pliki wzorcowe POA, sprawdzono ich skróty i powtórzono lokalne wyszukanie. Loader obsługuje podzbiór zasad.
- [wellmanifest/conversation-protocol](https://github.com/wellmanifest/conversation-protocol/blob/main/docs/SPEC.md) wskazuje kolejność bez luk, tożsamość i powtórki. Profil lokalny wymusza te własności bez udawania pełnej zgodności ze słownikiem typów standardu.
- [uritime/urireactor](https://github.com/uritime/urireactor/blob/main/examples/planfile_trial.py) dostarcza wzorzec oddzielenia efektu od zapisu. Test 0.3 przerywa oddzielny proces przed i po zapisie fikcyjnego wyniku.
- [uritime/uribus](https://github.com/uritime/uribus/blob/main/docs/usage.md#L60-L75) i uritime/uribus-mqtt wyznaczają próby deduplikacji po 500 zdarzeniach, drugiej instancji i transportu MQTT. Nie uruchamiano ich bieżących wersji. Natywne wyniki pozostają UNKNOWN.
- Wykorzystano wszystkie 116 wpisów [katalogu Atlasu](../atlas/PROJECTS.md) i sprawdzono adresowanie syntetycznej wiadomości dla każdej pozycji. 39 pozycji nie ma SHA źródłowego w bazie. To nie jest deklaracja 116 działających integracji.

## Inne projekty z dostępnych wcześniejszych wiadomości

Wzmianki potwierdzono w wiadomościach użytkownika, a opis zestawiono z odczytanym README każdego projektu. Nie udało się uzyskać dostępu do ogólnej wyszukiwarki historii wszystkich projektów konta. Poniższe wyniki są częściowe. Nie kopiowano treści rozmów ani ich identyfikatorów. Daty to ślad przykładowej wzmianki. [Rejestr odczytanych blobów](../atlas/past-repositories.json).

| Priorytet | Repo i data | Co można wykorzystać | Granica |
|---|---|---|---|
| P0 | [semcod/welllint](https://github.com/semcod/welllint/blob/main/README.md) · 2026-12-28 | Kontrola wersji standardu i zgodności polityki przed jej przyjęciem. Sprawdzić na trzech wersjach fixture. | Nie zastępuje walidacji danych ani źródła zaufania. |
| P0 | [wellmanifest/report](https://github.com/wellmanifest/report/blob/main/README.md) · 2026-12-29 | Powiązać raport integralności, braki dowodów i wynik odbioru z konkretną rewizją. | README opisuje inicjalizację standardu. Nie zakładać dojrzałego wydania. |
| P1 | [semcod/grapholog](https://github.com/semcod/grapholog/blob/main/README.md) · 2026-12-28 | Sprawdzić podobieństwo nowych modułów ledger i registry do lokalnych implementacji Subactor przed ekstrakcją wspólnej paczki. | Wykorzystać raport podobieństwa. Nie generować zleceń ani migracji kodu. |
| P2 | [wellmanifest/slm](https://github.com/wellmanifest/slm/blob/main/README.md) · 2026-12-29 | Zapożyczyć regułę ograniczania kontekstu i kontroli każdej propozycji osobnym przypadkiem testowym. | Profil dotyczy zmian kodu. Przeniesienie na decyzje Registry wymaga osobnego eksperymentu. |
| P2 | [wellmanifest/triz](https://github.com/wellmanifest/triz/blob/main/README.md) · 2026-12-29 | Porównać konflikt niskiej latencji i trwałości, mierząc czas synchronizacji i liczbę utraconych potwierdzeń. | Metoda analizy kompromisów, bez wprowadzania zależności wykonawczej. |
| P2 | [semcod/mcp](https://github.com/semcod/mcp/blob/main/README.md) · 2026-12-29 | Przyjrzeć się przykładom QA i rozdzielenia klientów. Zestawić odczyt danych z własnym testem MCP. | Nie podpinać proxy Git i operacji refaktoryzacji. Nie jest to dowód zgodności z nową specyfikacją MCP. |
| POZA ZAKRESEM | [dockuri/urirun-work](https://github.com/dockuri/urirun-work/blob/main/README.md) · 2026-12-28 | Pomocne rozróżnienie między współbieżną analizą wiadomości i planowaniem pracy. | Scheduler wykonawców jest poza zakresem. Nie podłączono go. |
