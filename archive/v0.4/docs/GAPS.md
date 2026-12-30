# Pozostałe luki • 0.4

**13 PARTIAL, 4 NOT_RUN i 1 FAIL**. D17 i D18 dodano w tej iteracji. Żadna luka nie otrzymała formalnego odbioru. Test negatywny przechodzący poprawnie oznacza, że wykryliśmy problem. Niezgodność natywnego formatu Guard i Doctor pozostaje otwarta.

## Plan kolejnych iteracji

1. **0.4.1** — D18 i D01. Ustalić docelowy profil source i wskazać wersje kompatybilnych producentów. Porównać kanonizację Registry na materiałach z lokalnych checkoutów. Wyjściem powinien być zbiór pozytywnych i negatywnych próbek wraz z niezależnym odczytem.
2. **0.4.2** — D03, D04, D06 i D07. Najpierw kwalifikacja izolacji danych, budżetu dysku i niezależnej kontroli punktów. Następnie MQTT 5 i awaria w trakcie PUBACK. Rozliczać każde RECORDED jako wynik, jawne UNKNOWN lub nadal oczekujące.
3. **0.4.3** — D08, D11, D17. Wymiana tych samych wejść przez przypięte SDK, koszt na długiej historii i porównanie rendererów. Przed tworzeniem kolejnej biblioteki sprawdzić [lokalne pakiety](../../../docs/REUSE.md).
4. **0.5** — D14 po spełnieniu G19. Najpierw etykiety, trafność wyszukiwania i koszt człowieka. Następnie sparowany test rankingów, D1 i modelu generatywnego. Nie wybierać rozmiaru na podstawie samego dopasowania wejścia do kontekstu.
5. **0.6** — D15. Niezależna kontrola wyniku dla konkretnego źródła, konfiguracji i artefaktu. Zmierzyć fałszywe rekomendacje, sprawy ponownie otwarte, czas właściciela i formalny odbiór.

Plany nie zlecają pracy. Formalny stan bazowy pozostaje 0/564, G19 DEFERRED, D1 niepotwierdzone, F3, UR-01 i produkcja HOLD. [Wyniki 0.4](../reports/RESULTS.md) · [poprzedni rejestr](../../v0.3/docs/GAPS.json).

## D01 • Registry i zaufanie

P0 · PARTIAL → **PARTIAL** · `wellmanifest/registry`

**Zmiana**  Dwa weryfikatory projekcji, extraArtifacts, sourceDigests, przypięty katalog i próba na rzeczywistej projekcji FakturApp2. Odrzucenie różnicy dla obu deskryptorów i pliku GBNF.

**Pozostaje**  Brak niezależnego potwierdzenia pochodzenia i pełnej zgodności kanonizacji JSON.

**Próba kwalifikacyjna**  Porównać Python, JS i JCS na wspólnych dokumentach z Unicode i liczbami. Każdy odrzucony dokument przypisać do konkretnej reguły.

## D02 • 116 katalogów

P0 · PARTIAL → **PARTIAL** · `prototypowanie/atlas`

**Zmiana**  Do 116 pozycji dodano osobno 16 wskazań z indeksu DockURI. Odczytano i wykorzystano części trzech nowych archiwów Subactor. Nie zmieniano zbioru Atlasu.

**Pozostaje**  116 par zidentyfikowanych, 39 bez źródłowego SHA. Obecne rewizje i dostępność checkoutów Toma UNKNOWN.

**Próba kwalifikacyjna**  Uruchomić pasywny indeks lokalny. Dla każdej pozycji przypisać wersję, rozbieżność lub wyjaśnione N/A. Nie instalować całego drzewa w ciemno.

## D03 • Tożsamość i izolacja

P0 · NOT_RUN → **NOT_RUN** · `wellmanifest/auth-lifecycle`

**Zmiana**  Bez nowej kwalifikacji w 0.4. Utrzymano wcześniejsze testy w ich pierwotnym zakresie.

**Pozostaje**  ID rozmowy i actor_id nie uwierzytelniają nadawcy. Brak ACL, TLS, izolacji użytkowników i kontroli odbiorców MQTT.

**Próba kwalifikacyjna**  Przed wyjściem poza prywatne laboratorium potwierdzić odrębnymi testami tożsamość i niedostępność cudzych rozmów.

## D04 • Wieloinstancyjność

P0 · PARTIAL → **PARTIAL** · `uritime/uribus`

**Zmiana**  Punkt kontrolny ogranicza ryzyko odtworzenia starszej poprawnej bazy. Odrzucono cofniętą historię i cofnięty kursor.

**Pozostaje**  Jedna aktywna instancja. Brak uzgodnienia między replikami i zaufanego wydawcy punktu kontrolnego.

**Próba kwalifikacyjna**  Test dwóch czytników/producentów w izolacji, kontrolowane duplikaty po 500 i po restarcie na przypiętej wersji. Nie współdzielić aktywnej bazy do czasu kwalifikacji.

## D05 • Odtwarzanie wyników

P0 · PARTIAL → **PARTIAL** · `uritime/urireactor`

**Zmiana**  Pozycja wspólna dla WS i gRPC, kontrola treści przed odbiorem. Osobna transakcja widoku i powtarzalny eksport po restarcie.

**Pozostaje**  Brak zewnętrznego źródła odbioru i uzgodnienia nieznanego wyniku. Nie przeprowadzono utraty zasilania ani awarii nośnika.

**Próba kwalifikacyjna**  Test przed i po zapisie, zestawienie ze źródłem wyniku i niezależnym receipt. Brak potwierdzenia nie może zmienić się w PASS.

## D06 • Rozmiar danych i retencja

P0 · PARTIAL → **PARTIAL** · `uritime/urtlog`

**Zmiana**  Limity plików projekcji i wejścia kontrolnego. D1 pomija opisy, a diagnostyka agentów nie kopiuje treści błędów.

**Pozostaje**  Brak polityki retencji, ochrony lokalnej bazy i kompletnego filtrowania danych. Pełny skan historii przy generowaniu i odczycie widoku zwiększa koszt.

**Próba kwalifikacyjna**  Przed danymi rzeczywistymi ustalić minimalne pola, retencję, budżet dysku i ochronę danych. Zbadać replay po retencji.

## D07 • MQTT 5 i wznowienie

P1 · PARTIAL → **PARTIAL** · `uritime/uribus-mqtt`

**Zmiana**  Bez nowej kwalifikacji w 0.4. Utrzymano wcześniejsze testy w ich pierwotnym zakresie.

**Pozostaje**  MQTT 5, expiry, utrata sesji podczas PUBACK, rzeczywiste ACL i dostarczenie do odłączonego odbiorcy poza dziennikiem pozostają NOT_RUN. ACK błędów nie są trwałe.

**Próba kwalifikacyjna**  Sprawdzić MQTT 5 na osobnym brokerze z przerwaniem sesji, MQTT PUBACK, powtórkami, wygaśnięciem i stanem retained.

## D08 • MCP 2026

P1 · NOT_RUN → **NOT_RUN** · `wellmanifest/llm`

**Zmiana**  Bez nowej kwalifikacji w 0.4. Utrzymano wcześniejsze testy w ich pierwotnym zakresie.

**Pozostaje**  Klient i serwer testowano z MCP 2025-11-25. Wydanie 2026-07-28 zmienia inicjalizację i wersjonowanie.

**Próba kwalifikacyjna**  Testować odrębny adapter 2026, server/discover, _meta i odrzucanie nieobsługiwanej wersji.

## D09 • Ciągłość źródeł

P1 · PARTIAL → **PARTIAL** · `semcod/nxdo`

**Zmiana**  Sprawdzanie ciągłości pojedynczej migawki Guard. Rozdzielono świeżość, zgodność schematu i skrót. Syntetyczny przypadek NXDO nadal w regresji.

**Pozostaje**  Czysta projekcja syntetycznych obserwacji jest osobnym modułem. Brak pobierania GitHub i OneDev ani weryfikacji pełnej historii.

**Próba kwalifikacyjna**  Porównać dopuszczone migawki z referencyjnym SHA i attempt. Brak zdarzenia oznaczać jako lukę, nie zakładać redostarczenia GitHub.

## D10 • Rozmowa i pamięć

P1 · PARTIAL → **PARTIAL** · `wellmanifest/conversation-protocol`

**Zmiana**  Wspólny kursor i sprawdzenie treści po REST. Gwarantowany w teście brak odbioru zmienionej wiadomości. Wznowienie przez gRPC i przełączenie gRPC na WS.

**Pozostaje**  Brak natywnej wymiany logów ze standardem conversation-protocol. Brak trwałego potwierdzenia lokalnych efektów czytelnika w jednej transakcji z serwerem. Wymagana idempotencja odbiorców.

**Próba kwalifikacyjna**  Porównać projekcję obu logów i zamknięcie braków seq. Tylko jawnie wskazane zależności tej rewizji mogą tworzyć kontekst.

## D11 • Wydajność transportu

P1 · PARTIAL → **PARTIAL** · `tellmesh/uritransport`

**Zmiana**  Próba 1, 8 i 32 lokalnych czytelników przy historii 40 KB dla WS i gRPC. Osobne 250 pomiarów reguł.

**Pozostaje**  Jedna seria na wariant, bez stałej presji nadawców oraz pomiarów długoterminowych, sprzętu użytkownika i MQTT 5.

**Próba kwalifikacyjna**  Powtórzyć co najmniej trzy serie na tym samym hoście. Oddzielić koszt połączenia, odczytu kontrolnego, potwierdzenia, skanowania i renderowania. Raportować p95, p99, czas po przerwaniu i zużycie pamięci.

## D12 • Semantyka DSL

P1 · PARTIAL → **PARTIAL** · `cotutorial/cotutorial`

**Zmiana**  Przeczytano realne artefakty Wellmanifest Registry z Policy i plikiem GBNF. Kontrola dodatkowych bajtów nie stanowi testu działania parsera.

**Pozostaje**  Dwa profile laboratoryjne i przykłady źródłowe. Natywne AST CoTutorial, Policy DSL i OQL nie są wspólnym parserem tej wersji.

**Próba kwalifikacyjna**  Zestawić wynik na wspólnych dokumentach z przypiętymi parserami. Błąd lub utrata pól zamyka ścieżkę.

## D13 • Zgodność REST

P1 · PARTIAL → **PARTIAL** · `semcod/apifit`

**Zmiana**  Nowe interfejsy odczytu dowodu, punktu, agentów, D1 oraz opcjonalnych widoków z URN. Zachowano poprzednią ścieżkę Chat Completions.

**Pozostaje**  Działa część Chat Completions. SSE publikuje cały zwalidowany dokument po zakończeniu. Brak tokenowego streamingu, Responses API i pełnego OpenAPI dla ciał JSON.

**Próba kwalifikacyjna**  Zestawić korpus żądań rzeczywistych klientów z kontraktami i odrzuceniami. Bez poszerzania funkcji wykonawczych.

## D14 • Jakość modeli

P2 · NOT_RUN → **NOT_RUN** · `oqlos/dsllm`

**Zmiana**  Sprawdzono rzeczywiste fragmenty Doctor, Guard i Process Envelope na syntetycznej odpowiedzi. Wynik jakości modelu nadal NOT_RUN.

**Pozostaje**  Brak pomiaru inferencji, przypięcia wag, niezależnych etykiet, optymalizacji progów i kosztu na docelowym CPU lub GPU.

**Próba kwalifikacyjna**  Po G19 i warunkach #28 porównać ranking, 0.8B i 2B na tych samych przypadkach. d1 wymaga osobnego interfejsu.

## D15 • Niezależna ocena

P2 · NOT_RUN → **NOT_RUN** · `subactor/twin-bench`

**Zmiana**  Twin Graph pokazuje zależności i wymusza UNKNOWN dla brakującego odbioru w przykładzie. Odbiór zewnętrzny nadal NOT_RUN.

**Pozostaje**  Wyniki zawsze verified=false. Lokalny test i potwierdzenie transportu nie stanowią atestacji.

**Próba kwalifikacyjna**  Wyjaśnić wcześniejszy FAIL powiązania raportu. Powtórzyć na tej samej wersji danych i uzyskać niezależny werdykt.

## D16 • Pochodzenie, wersje i migracje

P1 · PARTIAL → **PARTIAL** · `wellmanifest/semver`

**Zmiana**  Format magazynu 3 pozostawiony bez zmiany. Osobny profil weryfikacji Process Envelope, magazyn widoków i rejestr wersji wyciągów źródłowych.

**Pozostaje**  Brak obsługi migracji aktywnych baz, dawnych powiązań Registry i niezmienności wag modelu wystawionego pod tym samym URL. Brak natywnej migracji Subactor.

**Próba kwalifikacyjna**  Dla każdej kolejnej wersji powtórzyć test na oryginalnej bibliotece i porównać pełne pola. Sprawdzić politykę archiwizacji przed próbą dużych historii. Nie wznawiać niedokończonych analiz na zmienionym backendzie.

## D17 • URN i zgodność widoków

P1 · NEW → **PARTIAL** · `dockuri/urifront`

**Zmiana**  Własny profil demonstracyjny na podstawie planu URIFront DRAFT. Trzy reprezentacje, kontrola odczytu, atomowy zapis i próba po restarcie.

**Pozostaje**  Brak natywnego SDK, kwalifikacji migracji renderera i dowodu zgodności semantycznej widoków w innych środowiskach.

**Próba kwalifikacyjna**  Porównać dwie niezależne implementacje dla tej samej wersji i warstwy źródłowej. Sprawdzić nierozpoznany URN, starszy poprawny plik i niespójny typ.

## D18 • Zgodność Guard z Doctor

P0 · NEW → **FAIL** · `subactor/guard-agent`

**Zmiana**  Guard tworzy source=guard_agent.probe. Schemat z Doctor zabrania podkreślenia w pierwszym członie. W trybie diagnostycznym oryginalny łańcuch przechodzi mimo błędu schematu.

**Pozostaje**  Potrzebna jest uzgodniona wersja pola source i reguły interpretacji starych zdarzeń.

**Próba kwalifikacyjna**  Powtórzyć test bez wyjątku diagnostycznego na zgodnej parze wersji. Zachować oryginalne skróty historycznych rekordów. Wykluczyć błędne przejście dla zmienionej treści lub luki.

