# Luki 0.5.0

14 PARTIAL, 5 NOT_RUN, 1 FAIL. Odbiór formalny bez zmian. [Lista na PC](../TODO-PC.md) grupuje pracę według komponentów, a poniższy rejestr według luk systemowych. D01–D18 zachowują numerację [poprzedniej wersji](../archive/v0.4/docs/GAPS.md). Wersja JSON zawiera również poprzedni stan. Odtworzenie anomalii w teście nie zamyka luki.

## D01 • Registry i zaufanie • P0 • PARTIAL

**wellmanifest/registry** — Brak niezależnego potwierdzenia pochodzenia i pełnej zgodności kanonizacji JSON.

**Wersja 0.5** — Lock dla pakietów, szablonów i VIEWS_V1, ponowna kontrola przed odczytem. Odtworzono różnicę funkcji skrótu w trzech przypadkach granicznych. PC03.

**Odbiór** — Porównać Python, JS i JCS na wspólnych dokumentach z Unicode i liczbami. Każdy odrzucony dokument przypisać do konkretnej reguły.

## D02 • 116 katalogów • P0 • PARTIAL

**prototypowanie/atlas** — 116 par zidentyfikowanych, 39 bez źródłowego SHA. Obecne rewizje i dostępność checkoutów Toma UNKNOWN.

**Wersja 0.5** — Pasywny audyt wybranych ścieżek z dwóch indeksów, porównanie skrótów dostarczonych fragmentów Subactor. Nie potwierdzono aktualnych wersji na PC.

**Odbiór** — Uruchomić pasywny indeks lokalny. Dla każdej pozycji przypisać wersję, rozbieżność lub wyjaśnione N/A. Nie instalować całego drzewa w ciemno.

## D03 • Tożsamość i izolacja • P0 • NOT_RUN

**wellmanifest/auth-lifecycle** — ID rozmowy i actor_id nie uwierzytelniają nadawcy. Brak ACL, TLS, izolacji użytkowników i kontroli odbiorców MQTT.

**Wersja 0.5** — Lokalny profil Compose ogranicza publikację portu hosta. Brak kwalifikacji wieloużytkownikowej.

**Odbiór** — Przed wyjściem poza prywatne laboratorium potwierdzić odrębnymi testami tożsamość i niedostępność cudzych rozmów.

## D04 • Wieloinstancyjność • P0 • PARTIAL

**uritime/uribus** — Jedna aktywna instancja. Brak uzgodnienia między replikami i zaufanego wydawcy punktu kontrolnego.

**Wersja 0.5** — Regresja w dotychczasowym zakresie. Bez rozszerzenia kwalifikacji komponentu źródłowego.

**Odbiór** — Test dwóch czytników/producentów w izolacji, kontrolowane duplikaty po 500 i po restarcie na przypiętej wersji. Nie współdzielić aktywnej bazy do czasu kwalifikacji.

## D05 • Odtwarzanie wyników • P0 • PARTIAL

**uritime/urireactor** — Brak zewnętrznego źródła odbioru i uzgodnienia nieznanego wyniku. Nie przeprowadzono utraty zasilania ani awarii nośnika.

**Wersja 0.5** — Dodatkowy zapis kompletu szkiców i indeksu w jednej transakcji z weryfikacją powtórnego odczytu. Nie kwalifikuje URIReactor.

**Odbiór** — Test przed i po zapisie, zestawienie ze źródłem wyniku i niezależnym receipt. Brak potwierdzenia nie może zmienić się w PASS.

## D06 • Rozmiar danych i retencja • P0 • PARTIAL

**uritime/urtlog** — Brak polityki retencji, ochrony lokalnej bazy i kompletnego filtrowania danych. Pełny skan historii przy generowaniu i odczycie widoku zwiększa koszt.

**Wersja 0.5** — Regresja w dotychczasowym zakresie. Bez rozszerzenia kwalifikacji komponentu źródłowego.

**Odbiór** — Przed danymi rzeczywistymi ustalić minimalne pola, retencję, budżet dysku i ochronę danych. Zbadać replay po retencji.

## D07 • MQTT 5 i wznowienie • P1 • PARTIAL

**uritime/uribus-mqtt** — MQTT 5, expiry, utrata sesji podczas PUBACK, rzeczywiste ACL i dostarczenie do odłączonego odbiorcy poza dziennikiem pozostają NOT_RUN. ACK błędów nie są trwałe.

**Wersja 0.5** — Regresja w dotychczasowym zakresie. Bez rozszerzenia kwalifikacji komponentu źródłowego.

**Odbiór** — Sprawdzić MQTT 5 na osobnym brokerze z przerwaniem sesji, MQTT PUBACK, powtórkami, wygaśnięciem i stanem retained.

## D08 • MCP 2026 • P1 • NOT_RUN

**wellmanifest/llm** — Klient i serwer testowano z MCP 2025-11-25. Wydanie 2026-07-28 zmienia inicjalizację i wersjonowanie.

**Wersja 0.5** — Regresja w dotychczasowym zakresie. Bez rozszerzenia kwalifikacji komponentu źródłowego.

**Odbiór** — Testować odrębny adapter 2026, server/discover, _meta i odrzucanie nieobsługiwanej wersji.

## D09 • Ciągłość źródeł • P1 • PARTIAL

**semcod/nxdo** — Czysta projekcja syntetycznych obserwacji jest osobnym modułem. Brak pobierania GitHub i OneDev ani weryfikacji pełnej historii.

**Wersja 0.5** — Regresja w dotychczasowym zakresie. Bez rozszerzenia kwalifikacji komponentu źródłowego.

**Odbiór** — Porównać dopuszczone migawki z referencyjnym SHA i attempt. Brak zdarzenia oznaczać jako lukę, nie zakładać redostarczenia GitHub.

## D10 • Rozmowa i pamięć • P1 • PARTIAL

**wellmanifest/conversation-protocol** — Brak natywnej wymiany logów ze standardem conversation-protocol. Brak trwałego potwierdzenia lokalnych efektów czytelnika w jednej transakcji z serwerem. Wymagana idempotencja odbiorców.

**Wersja 0.5** — Brief, dokument wyboru i szkice powiązane przez sprawę, rozmowę i skróty. Osobne dzienniki Studio i Duplex.

**Odbiór** — Porównać projekcję obu logów i zamknięcie braków seq. Tylko jawnie wskazane zależności tej rewizji mogą tworzyć kontekst.

## D11 • Wydajność transportu • P1 • PARTIAL

**tellmesh/uritransport** — Jedna seria na wariant, bez stałej presji nadawców oraz pomiarów długoterminowych, sprzętu użytkownika i MQTT 5.

**Wersja 0.5** — Regresja w dotychczasowym zakresie. Bez rozszerzenia kwalifikacji komponentu źródłowego.

**Odbiór** — Powtórzyć co najmniej trzy serie na tym samym hoście. Oddzielić koszt połączenia, odczytu kontrolnego, potwierdzenia, skanowania i renderowania. Raportować p95, p99, czas po przerwaniu i zużycie pamięci.

## D12 • Semantyka DSL • P1 • PARTIAL

**cotutorial/cotutorial** — Dwa profile laboratoryjne i przykłady źródłowe. Natywne AST CoTutorial, Policy DSL i OQL nie są wspólnym parserem tej wersji.

**Wersja 0.5** — Ścisłe dokumenty i kontrola grafu względem schematu z Atlasu. Nowy przepływ z osobnej propozycji Registry bez zmiany kodu.

**Odbiór** — Zestawić wynik na wspólnych dokumentach z przypiętymi parserami. Błąd lub utrata pól zamyka ścieżkę.

## D13 • Zgodność REST • P1 • PARTIAL

**semcod/apifit** — Działa część Chat Completions. SSE publikuje cały zwalidowany dokument po zakończeniu. Brak tokenowego streamingu, Responses API i pełnego OpenAPI dla ciał JSON.

**Wersja 0.5** — Przykładowy format żądania i walidacja odpowiedzi autora oraz test ASGI Studio. Brak porównania z aktywnym dostawcą.

**Odbiór** — Zestawić korpus żądań rzeczywistych klientów z kontraktami i odrzuceniami. Bez poszerzania funkcji wykonawczych.

## D14 • Jakość modeli • P2 • NOT_RUN

**oqlos/dsllm** — Brak pomiaru inferencji, przypięcia wag, niezależnych etykiet, optymalizacji progów i kosztu na docelowym CPU lub GPU.

**Wersja 0.5** — Porównanie wyboru D1 i przyjęcie sztucznej odpowiedzi autora. Wykryto kolizję kluczy i rozbieżność tolerancji na funkcjach źródłowych. Jakość modeli nadal niezmierzona.

**Odbiór** — Po G19 i warunkach #28 porównać ranking, 0.8B i 2B na tych samych przypadkach. d1 wymaga osobnego interfejsu.

## D15 • Niezależna ocena • P2 • NOT_RUN

**subactor/twin-bench** — Wyniki zawsze verified=false. Lokalny test i potwierdzenie transportu nie stanowią atestacji.

**Wersja 0.5** — Graf sprawdzeń kończy się osobnym węzłem review z brakiem dowodu. Niezależny odbiór pozostaje otwarty.

**Odbiór** — Wyjaśnić wcześniejszy FAIL powiązania raportu. Powtórzyć na tej samej wersji danych i uzyskać niezależny werdykt.

## D16 • Pochodzenie, wersje i migracje • P1 • PARTIAL

**wellmanifest/semver** — Brak obsługi migracji aktywnych baz, dawnych powiązań Registry i niezmienności wag modelu wystawionego pod tym samym URL. Brak natywnej migracji Subactor.

**Wersja 0.5** — Wersjonowane obiekty package, lock, opcjonalny pin, powiązanie grafu i szkicu, test kopii. Brak potwierdzenia pochodzenia przez niezależny podmiot.

**Odbiór** — Dla każdej kolejnej wersji powtórzyć test na oryginalnej bibliotece i porównać pełne pola. Sprawdzić politykę archiwizacji przed próbą dużych historii. Nie wznawiać niedokończonych analiz na zmienionym backendzie.

## D17 • URN i zgodność widoków • P1 • PARTIAL

**dockuri/urifront** — Brak natywnego SDK, kwalifikacji migracji renderera i dowodu zgodności semantycznej widoków w innych środowiskach.

**Wersja 0.5** — Zestaw i pięć formatów tekstowych pod lokalnymi URN. Powtórny odczyt względem tej samej wersji Registry. Brak testu natywnego renderera.

**Odbiór** — Porównać dwie niezależne implementacje dla tej samej wersji i warstwy źródłowej. Sprawdzić nierozpoznany URN, starszy poprawny plik i niespójny typ.

## D18 • Zgodność Guard z Doctor • P0 • FAIL

**subactor/guard-agent** — Potrzebna jest uzgodniona wersja pola source i reguły interpretacji starych zdarzeń.

**Wersja 0.5** — Powtórzono test odrzucenia. PC02 określa migrację bez modyfikacji historii. FAIL pozostaje otwarty.

**Odbiór** — Powtórzyć test bez wyjątku diagnostycznego na zgodnej parze wersji. Zachować oryginalne skróty historycznych rekordów. Wykluczyć błędne przejście dla zmienionej treści lub luki.

## D19 • Lokalny Docker Compose • P0 • PARTIAL

**Registry Studio** — Brak uruchomienia obrazu i potwierdzenia odtwarzania wolumenu na docelowym PC.

**Wersja 0.5** — Oficjalny schemat Compose, testy instalacji wheel i kontrola zasobów UI w czystym środowisku.

**Odbiór** — PC06 i PC16. Powtórzyć build, healthcheck, zapis, restart, odczyt i pomiar zasobów.

## D20 • Sesje agentów i VUI • P1 • NOT_RUN

**Koru / Willman / Heyasa²** — Brak połączenia z rzeczywistymi dostawcami głosowymi i agentami. Brak kwalifikacji wznowienia między narzędziami.

**Wersja 0.5** — Lokalny TUI i GUI, dokument STT i szkic TTS, porty ról. Brak zdalnego sterowania.

**Odbiór** — PC13–PC14. Ta sama sprawa na trzech interfejsach, odrzucenie obcych wersji, ocena przez osobnego odbiorcę.

