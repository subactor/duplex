# Autonomy Gap Lab • Registry Duplex 0.3.0

## Co zmniejszyło ryzyko

Największy efekt dały D01, D04, D05, D07, D10 i D16. W 0.2 przerwanie czytelnika wymagało samodzielnego przechowania pozycji. W 0.3 klient odtwarza zatwierdzony kursor i sprawdza poprzedni skrót. Druga instancja nie może przejąć aktywnej bazy. Awaria zapisu potwierdzenia MQTT wycofuje także nowe wejście. Zmiana źródeł Registry w czasie analizy blokuje poradę.

**Żadna z 16 luk nie otrzymała formalnego zamknięcia.** PARTIAL oznacza sprawdzony fragment ścieżki, NOT_RUN oznacza brak kwalifikacji właściwej funkcji. Poniżej granice opisane dla każdej pozycji. [Wyniki prób](../reports/RESULTS.md), [wybór modułów z Subactor i spoza Atlasu](../../../docs/REUSE.md) oraz [dane poprzedniej iteracji](../../v0.2/docs/GAPS.json).

## Kolejność dalszych prac

| Etap | Praca i warunek przejścia |
|---|---|
| 0.3.1 • P0 | Zestawić 15 wskazań z checkoutem Subactor. Zacząć od Registry, dziennika i receipt. Przypisać rewizję, źródło zaufania i licencję. Porównać natywne biblioteki i adapter lokalny na identycznych przypadkach. Mierzyć różnicę w odrzuceniach i kompletności pól. |
| 0.3.2 • P0 | W izolacji zweryfikować D03 i D06, odtworzenie po pełnym nośniku i wykrywanie starszej poprawnej kopii na podstawie niezależnego punktu kontrolnego. Dla każdej awarii rozliczyć wszystkie RECORDED jako wynik, jawny UNKNOWN lub nadal oczekujące. |
| 0.4 • P1 | Tym samym śladem porównać adaptery transportowe i natywne DSL. Dla odłączeń w obu kierunkach policzyć p95 wznowienia, powtórki, luki seq oraz błędne powiązania z Registry. Każda niejawna utrata lub porada na błędnej rewizji zatrzymuje kwalifikację. |
| 0.5 | Dopiero po warunkach G19 badać selektor małego modelu. Używać własnych oznaczonych spraw, tych samych rewizji i sprzętu. Mierzyć jakość przy odmowie, recall@k, koszt, RAM i czas właściciela. |
| 0.6 | Niezależny przegląd śladów i odbiór konkretnej rewizji. Rework i koszty oceny liczyć osobno od czasu transportu. Brak automatycznej zmiany HOLD. |

To plan badań. Nie zleca prac do żadnego systemu wykonawczego. Nie zmienia katalogu 116 projektów, 26 bramek ani 564 kryteriów.

## D01 • Registry i zaufanie

P0 · PARTIAL → **PARTIAL** · [wellmanifest/registry](https://github.com/wellmanifest/registry)

**Stan w 0.3**  Pin 3 plików, kontrola ich zmian przy odczycie, przed analizą i publikacją, termin ważności i profil POA tylko do odczytu. Próby podmiany plików, dowiązania, modyfikującego POA i zmiany w trakcie analizy.

**Pozostaje**  Brak natywnej weryfikacji całej domeny, potwierdzenia tożsamości wydawcy i niezależnej kotwicy historii. Zgodna kopia starszego katalogu może wyglądać poprawnie.

**Próba kwalifikacyjna**  Porównać loader z process-envelope i Python/JS pinned_bindings dla identycznych migawkowych przypadków. Wymagać zgodności ID, rewizji, odrzucenia manipulacji i niezależnego potwierdzenia pochodzenia.

## D02 • 116 katalogów

P0 · PARTIAL → **PARTIAL** · [prototypowanie/atlas](https://github.com/prototypowanie/atlas)

**Stan w 0.3**  Do 116 pozycji r6.82 dodano osobny wyciąg 15 ścieżek z indeksu Subactor oraz 7 kandydatów z historii. Narzędzia pasywnie sprawdzają lokalne kopie.

**Pozostaje**  116 par zidentyfikowanych, 39 bez źródłowego SHA. Obecne rewizje i dostępność checkoutów Toma UNKNOWN.

**Próba kwalifikacyjna**  Uruchomić pasywny indeks lokalny. Dla każdej pozycji przypisać wersję, rozbieżność lub wyjaśnione N/A. Nie instalować całego drzewa w ciemno.

## D03 • Tożsamość i izolacja

P0 · NOT_RUN → **NOT_RUN** · [wellmanifest/auth-lifecycle](https://github.com/wellmanifest/auth-lifecycle)

**Stan w 0.3**  Bez nowej kwalifikacji w 0.3.

**Pozostaje**  ID rozmowy i actor_id nie uwierzytelniają nadawcy. Brak ACL, TLS, izolacji użytkowników i kontroli odbiorców MQTT.

**Próba kwalifikacyjna**  Przed wyjściem poza prywatne laboratorium potwierdzić odrębnymi testami tożsamość i niedostępność cudzych rozmów.

## D04 • Wieloinstancyjność

P0 · NOT_RUN → **PARTIAL** · [uritime/uribus](https://github.com/uritime/uribus)

**Stan w 0.3**  Wyłączna blokada SQLite i test dwóch procesów, weryfikacja łańcucha, ostatniego skrótu i braku osieroconych stanów. Powtórzenie po 504 zdarzeniach.

**Pozostaje**  Obsługiwany jest jeden właściciel lokalnej bazy. Natywna wieloinstancyjność URI Bus, podział sieci oraz przywrócenie starszej kopii pozostają UNKNOWN.

**Próba kwalifikacyjna**  Test dwóch czytników/producentów w izolacji, kontrolowane duplikaty po 500 i po restarcie na przypiętej wersji. Nie współdzielić aktywnej bazy do czasu kwalifikacji.

## D05 • Odtwarzanie wyników

P0 · PARTIAL → **PARTIAL** · [uritime/urireactor](https://github.com/uritime/urireactor)

**Stan w 0.3**  Kontrolowane wyjście oddzielnego procesu w trzech fazach. Trwały kursor i odzyskanie po utracie odpowiedzi PUT. Niejednoznaczny stan kończy się UNKNOWN.

**Pozostaje**  Brak zewnętrznego źródła odbioru i uzgodnienia nieznanego wyniku. Nie przeprowadzono utraty zasilania ani awarii nośnika.

**Próba kwalifikacyjna**  Test przed i po zapisie, zestawienie ze źródłem wyniku i niezależnym receipt. Brak potwierdzenia nie może zmienić się w PASS.

## D06 • Rozmiar danych i retencja

P0 · PARTIAL → **PARTIAL** · [uritime/urtlog](https://github.com/uritime/urtlog)

**Stan w 0.3**  Ograniczenia liczby wiadomości oraz odczytu plików. Próba wycofania transakcji po symulowanym błędzie zapisu.

**Pozostaje**  Limity liczby oczekujących i wejścia są aktywne. Historia, rezultat i WAL nie mają polityki retencji, brak redakcji sekretów.

**Próba kwalifikacyjna**  Przed danymi rzeczywistymi ustalić minimalne pola, retencję, budżet dysku i ochronę danych. Zbadać replay po retencji.

## D07 • MQTT 5 i wznowienie

P1 · NOT_RUN → **PARTIAL** · [uritime/uribus-mqtt](https://github.com/uritime/uribus-mqtt)

**Stan w 0.3**  Dla wejścia MQTT zatwierdzono lokalny pozytywny ACK razem z wejściem. Test wznowienia po niedostępności brokera i ponownym otwarciu bazy, MQTT 3.1.1 TCP oraz WS na loopback.

**Pozostaje**  MQTT 5, expiry, utrata sesji podczas PUBACK, rzeczywiste ACL i dostarczenie do odłączonego odbiorcy poza dziennikiem pozostają NOT_RUN. ACK błędów nie są trwałe.

**Próba kwalifikacyjna**  Sprawdzić MQTT 5 na osobnym brokerze z przerwaniem sesji, MQTT PUBACK, powtórkami, wygaśnięciem i stanem retained.

## D08 • MCP 2026

P1 · NOT_RUN → **NOT_RUN** · [wellmanifest/llm](https://github.com/wellmanifest/llm)

**Stan w 0.3**  Bez nowej kwalifikacji w 0.3.

**Pozostaje**  Klient i serwer testowano z MCP 2025-11-25. Wydanie 2026-07-28 zmienia inicjalizację i wersjonowanie.

**Próba kwalifikacyjna**  Testować odrębny adapter 2026, server/discover, _meta i odrzucanie nieobsługiwanej wersji.

## D09 • Ciągłość źródeł

P1 · PARTIAL → **PARTIAL** · [semcod/nxdo](https://github.com/semcod/nxdo)

**Stan w 0.3**  Próba późnego historycznego FAIL, konfliktu dla tej samej próby i przedawnienia mimo heartbeat. Osobna kontrola daty ważności Registry.

**Pozostaje**  Czysta projekcja syntetycznych obserwacji jest osobnym modułem. Brak pobierania GitHub i OneDev ani weryfikacji pełnej historii.

**Próba kwalifikacyjna**  Porównać dopuszczone migawki z referencyjnym SHA i attempt. Brak zdarzenia oznaczać jako lukę, nie zakładać redostarczenia GitHub.

## D10 • Rozmowa i pamięć

P1 · PARTIAL → **PARTIAL** · [wellmanifest/conversation-protocol](https://github.com/wellmanifest/conversation-protocol)

**Stan w 0.3**  Kursor po odbiorcy i rozmowie, kontrola kolejnego skrótu. Po zerwaniu WS klient wznawia od potwierdzonego zdarzenia. Powtórzenie ostatniego PUT po utracie odpowiedzi.

**Pozostaje**  Brak natywnej wymiany logów ze standardem conversation-protocol. Brak trwałego potwierdzenia lokalnych efektów czytelnika w jednej transakcji z serwerem. Wymagana idempotencja odbiorców.

**Próba kwalifikacyjna**  Porównać projekcję obu logów i zamknięcie braków seq. Tylko jawnie wskazane zależności tej rewizji mogą tworzyć kontekst.

## D11 • Wydajność transportu

P1 · PARTIAL → **PARTIAL** · [tellmesh/uritransport](https://github.com/tellmesh/uritransport)

**Stan w 0.3**  250 lokalnych pomiarów reguł na dokumentach 40 KB i 40 KiB. Raport osobno dla zapisu i odpowiedzi.

**Pozostaje**  Pomiar sekwencyjny lokalnych reguł. Brak p95/p99 sieci, presji wielu klientów i puli trwałych połączeń. Walidacja i SQLite są synchroniczne na pętli.

**Próba kwalifikacyjna**  Zmierz 1, 8, 32 klientów dla każdego transportu. Raportuj stratę, opóźnienie ACK, backlog i czas wznowienia. Porównaj z natywnym adapterem.

## D12 • Semantyka DSL

P1 · PARTIAL → **PARTIAL** · [cotutorial/cotutorial](https://github.com/cotutorial/cotutorial)

**Stan w 0.3**  Bez nowej kwalifikacji w 0.3.

**Pozostaje**  Dwa profile laboratoryjne i przykłady źródłowe. Natywne AST CoTutorial, Policy DSL i OQL nie są wspólnym parserem tej wersji.

**Próba kwalifikacyjna**  Zestawić wynik na wspólnych dokumentach z przypiętymi parserami. Błąd lub utrata pól zamyka ścieżkę.

## D13 • Zgodność REST

P1 · PARTIAL → **PARTIAL** · [semcod/apifit](https://github.com/semcod/apifit)

**Stan w 0.3**  Dodane GET i PUT checkpoints, schemat Commit i odświeżony OpenAPI.

**Pozostaje**  Działa część Chat Completions. SSE publikuje cały zwalidowany dokument po zakończeniu. Brak tokenowego streamingu, Responses API i pełnego OpenAPI dla ciał JSON.

**Próba kwalifikacyjna**  Zestawić korpus żądań rzeczywistych klientów z kontraktami i odrzuceniami. Bez poszerzania funkcji wykonawczych.

## D14 • Jakość modeli

P2 · NOT_RUN → **NOT_RUN** · [oqlos/dsllm](https://github.com/oqlos/dsllm)

**Stan w 0.3**  Bez nowej kwalifikacji w 0.3.

**Pozostaje**  Adapter lokalny sprawdzono na symulowanym HTTP. Brak rzeczywistej inferencji, etykiet domenowych, LoRA i pomiaru sprzętu Toma.

**Próba kwalifikacyjna**  Po G19 i warunkach #28 porównać ranking, 0.8B i 2B na tych samych przypadkach. d1 wymaga osobnego interfejsu.

## D15 • Niezależna ocena

P2 · NOT_RUN → **NOT_RUN** · [subactor/twin-bench](https://github.com/subactor/twin-bench)

**Stan w 0.3**  Bez nowej kwalifikacji w 0.3.

**Pozostaje**  Wyniki zawsze verified=false. Lokalny test i potwierdzenie transportu nie stanowią atestacji.

**Próba kwalifikacyjna**  Wyjaśnić wcześniejszy FAIL powiązania raportu. Powtórzyć na tej samej wersji danych i uzyskać niezależny werdykt.

## D16 • Pochodzenie, wersje i migracje

P1 · PARTIAL → **PARTIAL** · [wellmanifest/semver](https://github.com/wellmanifest/semver)

**Stan w 0.3**  Magazyn v3 rozpoznaje starą bazę, odrzuca zmianę profilu. Kopia historii z oryginalnego 0.2 zachowuje wszystkie stare pola. Migracja odmawia pracy z niedokończonymi sprawami.

**Pozostaje**  Brak obsługi migracji aktywnych baz, dawnych powiązań Registry i niezmienności wag modelu wystawionego pod tym samym URL. Brak natywnej migracji Subactor.

**Próba kwalifikacyjna**  Dla każdej kolejnej wersji powtórzyć test na oryginalnej bibliotece i porównać pełne pola. Sprawdzić politykę archiwizacji przed próbą dużych historii. Nie wznawiać niedokończonych analiz na zmienionym backendzie.

