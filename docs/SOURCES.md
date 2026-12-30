# Źródła odniesienia

Bazę określa [BASIS.json](../atlas/BASIS.json). Dwa indeksy archiwów pokazują też, których plików brakuje w delcie. Metadane modelowe i wcześniejsze źródła pochodzą z [profilu Registry 40K](../atlas/SOURCE-LOCK.json). Poniższe SHA to identyfikatory odczytanych blobów GitHub. Nie są pinem całej gałęzi.

- [wellmanifest/conversation-protocol • docs/SPEC.md](https://github.com/wellmanifest/conversation-protocol/blob/main/docs/SPEC.md) • 88c9ee2217143379a32328b286a36b4ea399c994
- [wellmanifest/conversation-atlas • README.md](https://github.com/wellmanifest/conversation-atlas/blob/main/README.md) • 976e8ad2530c39724e93256a889f174acf9728bf
- [tellmesh/uritransport • README.md](https://github.com/tellmesh/uritransport/blob/main/README.md) • ce2f416ba95b47fb6978c01bfcb8e2db691b5735
- [wellmanifest/llm • README.md](https://github.com/wellmanifest/llm/blob/main/README.md) • e4b05ccb9caf1523c8d92d992d42adc36e14eb7e
- [wellmanifest/oql • README.md](https://github.com/wellmanifest/oql/blob/main/README.md) • dcae8335b40362b5f5ba3d941532102f9b1c3cf1
- [wellmanifest/nl-dsl-llm • README.md](https://github.com/wellmanifest/nl-dsl-llm/blob/main/README.md) • 98b6f675b860b280daef38763e3ced86ee20acfc
- [uritime/urtlog • README.md](https://github.com/uritime/urtlog/blob/main/README.md) • 8448dbdd9a0514c735e2220b34a4a4ed492739a4
- [uritime/uribus • docs/usage.md](https://github.com/uritime/uribus/blob/main/docs/usage.md) • cdb2fe3d66b6056bcd9453f98021c45e55e10fee
- [uritime/urireactor • examples/planfile_trial.py](https://github.com/uritime/urireactor/blob/main/examples/planfile_trial.py) • 8fa83dfb8fb37b99d865a66238f6ed3d95131492

- [URI Bus — zakres idempotencji](https://github.com/uritime/uribus/blob/main/docs/usage.md#L60-L75) opisuje historyczny limit 500 zdarzeń po restarcie i niezależne instancje w 0.1.0. Wynik dla obecnej wersji pozostaje UNKNOWN. Test 504 zdarzeń dotyczy wyłącznie lokalnego SQLite.
- [URIReactor — przykład przerwania](https://github.com/uritime/urireactor/blob/main/examples/planfile_trial.py) posłużył jako inspiracja do umieszczenia pauzy między fikcyjnym obliczeniem i trwałym wynikiem. Nie uruchamiano tego skryptu ani jego zadań.
- [GitHub — niedostarczone webhooki](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries). GitHub nie ponawia nieudanych dostaw automatycznie. Nie implementowano nasłuchu ani redostarczenia w tym pakiecie.
- [MCP 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) i [zmiany 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog). Klient z testów negocjuje 2025-11-25. Nowszy protokół wprowadza wersję i możliwości w metadanych każdego żądania oraz server/discover. Nie zakładać zgodności na podstawie samego HTTP.
- [Paho MQTT](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html), [gRPC Python](https://grpc.io/docs/languages/python/basics/), [WebSocket FastAPI](https://fastapi.tiangolo.com/advanced/websockets/), [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk), [Chat Completions](https://platform.openai.com/docs/api-reference/chat/create).

## Materiały dodatkowe dla 0.3

- [SQLite WAL](https://sqlite.org/wal.html) i [PRAGMA locking_mode](https://sqlite.org/pragma.html#pragma_locking_mode) opisują ograniczenia środowiska oraz wyłączną blokadę procesu. [SQLite immutable](https://www.sqlite.org/uri.html#uriimmutable) wymaga faktycznie nieruchomej kopii podczas odczytu.
- [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785) dotyczy kontroli projekcji Registry. Lokalny łańcuch zdarzeń ma jawnie odrębną serializację.
- Próbka [artefaktu POA](https://github.com/wellmanifest/registry/blob/main/examples/generated/poa-registry.json), [sidecaru](https://github.com/wellmanifest/registry/blob/main/examples/generated/poa-registry.json.meta.json) i [polityki](https://github.com/wellmanifest/registry/blob/main/examples/ecosystem.registry.policy) wraz z [wynikiem lokalnym](../archive/v0.3/reports/poa.json). Gałąź main może się zmienić. Przy różnicy skrótów nie zakładać zgodności.
- Załączony map.toon.yaml, sekcje M i D, [skrót i numery wierszy](../atlas/subactor-map.json). [Dodatkowe repozytoria z dostępnych wiadomości](../atlas/past-repositories.json) mają odrębne identyfikatory README. [Zastosowania i ograniczenia](REUSE.md).

## Źródła 0.4

- [Aktualne odczyty poszczególnych blobów GitHub](../atlas/upstream.json) i [moduły z archiwów użytkownika](../atlas/subactor-sources.json). Wykorzystano części implementacji zamiast instalowania całych aplikacji.
- Karta [LiquidAI/d1-2B](https://huggingface.co/LiquidAI/d1-2B) opisuje typ choice, kryteria, wybór i prawdopodobieństwa. Własny interfejs laboratoryjny dodaje identyfikator żądania i kontrole rewizji. Nie potwierdzono przypisania aliasu d1:2b do konkretnej wersji wag.
- [Wellmanifest Registry](https://github.com/wellmanifest/registry/blob/main/spec/REGISTRY_STANDARD.md), [RFC 8141](https://www.rfc-editor.org/rfc/rfc8141) i [przestrzeń przykładów RFC 6963](https://www.rfc-editor.org/rfc/rfc6963). Lokalny prefiks urn:example pozostaje demonstracyjny.
- Scope-Ecosystem-Atlas-r6.82-full-20261230-095004Z.zip, SHA-256 podano w [raporcie](../reports/atlas-views.json). Źródła wewnątrz tego archiwum to development/walidacja/r645/URIFRONT-STANDARD-PLAN.md, r645/adoption/FakturApp2/source/registry-native.json, projection_read.py, projection/ i federation/resolved.json w tym samym katalogu aplikacji oraz r650/adoption/Contract-Configuration/planfile/tickets/dockuri--urifront--atlas-contract-views-draft.json. URIFront ma status DRAFT w tej podstawie.

## Źródła i rozdzielenie zakresu 0.5

Odczytane README i pliki specyfikacji są opisane przez [adres oraz identyfikator bloba](../atlas/upstream-v05.json). Zmienny adres main może prowadzić do późniejszej wersji. Odczyt README nie potwierdza działania programu.

- [Koru](https://github.com/semcod/koru/blob/main/README.md) stanowi punkt odniesienia do sesji i kontroli dostępu. [FlowGuard](https://github.com/semcod/flowguard/blob/main/README.md) jest kandydatem do porównania ograniczeń współbieżności. Nie włączono dyspozycji pracy.
- [URI2Flow](https://github.com/tellmesh/uri2flow/blob/main/README.md) opisuje projekcję dokumentu na graf. W walidacji wykorzystano [schemat](../studio/workflow_graph.schema.json) z pełnej bazy Atlasu pod `development/walidacja/r645/adoption/URI2Flow/source/P01/deps/schemas/workflow_graph.schema.json`. Brak testu natywnego kompilatora.
- [Wellmanifest LLM](https://github.com/wellmanifest/llm/blob/main/README.md) jest odniesieniem dla rozdzielenia profilu, pośrednictwa i dowodu walidacji. [Schemat Compose](https://github.com/compose-spec/compose-spec/blob/main/schema/compose-spec.json) i [licencja](../verification/LICENSE-compose-spec.txt) są dołączone do testów. Weryfikacja schematu nie uruchamia silnika kontenerów.
- Willman występuje w pełnym Atlasie w `development/walidacja/r611/willman/README.md` w kontekście wznowienia, stanu oczekiwania i przekazania. Nie zakładamy tożsamości z innymi, podobnie nazwanymi repozytoriami. Heyasa² opisano w `development/walidacja/r65/gaps-review-1224-26/HEYASA2-SUPERVISION.md` w kontekście lokalnego nadzoru. Natywne interfejsy obu wymagają potwierdzenia. Identyfikator pełnego Atlasu jest w [raporcie projekcji](../reports/atlas-views.json).
- [Porównanie wyodrębnionych funkcji](../reports/contracts.json) wykorzystuje cztery syntetyczne wektory kanonizacji, parę identyfikatorów i jeden rozkład prawdopodobieństwa. Wyniki dotyczą wyłącznie funkcji o pochodzeniu opisanym w [rejestrze wycinków źródłowych](../atlas/subactor-sources.json).
