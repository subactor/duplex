# Zakres i kryteria odbioru 0.8

Wydanie źródłowe do testów prywatnych. Brak uwierzytelnienia wielu użytkowników. Praca jednego procesu z jednym właścicielem SQLite. Nie wystawiać serwera poza pętlę lokalną. Nie podłączać kont, danych spotkania ani urządzeń produkcyjnych.

## Co już współpracuje

- Dane r6.82-095004Z obejmują 116 katalogów, 256 zadań i 564 kryteria. Sprawdzono skróty obu dokumentów każdego projektu wobec delty i pełnego archiwum. W 39 wpisach brak przypiętego SHA repozytorium. To niezależne od formalnego odbioru 0/564.
- Wbudowane [fragmenty Subactor](../../atlas/subactor-sources.json) obejmują logikę d1_advisor.py z Doctor i Guard, decision_d1.py z process-envelope oraz sprawdzanie lokalnego Registry. Ich pochodzenie i licencje zachowano z 0.5. Natywne integracje na komputerze właściciela pozostają do potwierdzenia.
- Walidator wellmanifest/atlas-agent z rewizji 70021868086012a28202bf8ba3674262597d2367 dostarczono w katalogu vendor. Kontrakt v2 obejmuje audio, ekran i przechowywanie. Materiał z kamery wymaga innego profilu, odrębnej decyzji i oceny transferu. Testy przekazują fikcyjne dokumenty do niezmienionego kodu.
- Próbka oqlos/dsllm korzysta z istniejącego parsera ogrodzonych bloków Markdown i dwóch typów rekordów istotnych dla R99. To próbka laboratoryjna. Ranking, rzeczywiste wagi oraz natywne biblioteki CoTutorial, Policy DSL i OQL nadal wymagają kwalifikacji.
- Repozytoria if-uri/app, tellmesh/uriwebrtc, subactor/shell i subactor/subllm są odniesieniami spoza zamrożonego indeksu 116 projektów. Nie są wymagane do uruchomienia. Protokół kanałów jest lokalnym rozszerzeniem. Istniejący odbiornik voice może uruchomić obsługę poleceń, więc nie podłączać go do tej próbki.

## Macierz regresji

| Luka | Zmiana | Co nadal sprawdzić |
|---|---|---|
| D01, D05, D16 | Podwójna kontrola rekordu, pin źródła, ograniczenie do jednej sprawy na rewizję, wykrycie konfliktu i dryfu. | Zaufany pin z niezależnego źródła. Manifest nie chroni przed wspólną podmianą plików i skrótów. Przywracanie pliku po awarii fizycznej. |
| D02 | Ponowny audyt delty i pełnego Atlasu. | Wersje lokalne wszystkich repo oraz 39 brakujących SHA. |
| D06, D11 | 40 000 B lokalnie, 269 B w wycinku. Limit koperty 1024 B, bufor aplikacyjny 8192 B. | Rejestr wciąż zapisuje pełne syntetyczne zdarzenie. Zaplanować retencję, limit miejsca i kontrolę czasu przy długiej historii. Pełne sprawdzenie księgi kosztuje liniowo względem jej długości. |
| D07, D08 | Testy MQTT i MCP zachowane osobno. | Przerwanie brokera, MQTT 5 i wersje negocjowane z prawdziwymi odbiorcami. |
| D10, D20 | Rozdzielone kanały i kontrola epoki. Walidator zgód działa na dokumentach. | Natywne RTC na dwóch urządzeniach, wygasanie zgody po wznowieniu, TURN, LiveKit i jakość mowy. |
| D14, D15 | Porównanie kandydatów według RAM, VRAM, czasu, kosztu i dozwolonego zakresu danych. | Jakość na sprawach Atlasu, formalny odbiór i pomiary hosta. |
| D18 | Zachowane testy reprodukują rozbieżności Guard i Doctor. | Historyczny FAIL wymaga wspólnych reguł, korekty w źródłach i osobnego odbioru. |
| D19 | Jeden obraz i nowy projekt Compose. Walidacja schematu oraz testy aplikacji w pamięci. | Sprawdzić build, zapis, ponowienie i restart wolumenu na PC. |

Pozostałe D03, D04, D09, D12, D13 i D17 zachowują ograniczenia z [rejestru luk](../GAPS.md). W żadnym przypadku lokalna próba nie znosi HOLD.

## Plan na PC

1. Zweryfikuj archiwum, uruchom testy Pythona i Node, a potem Compose według README. Nie podłączaj starego wolumenu.
2. Przeprowadź próbę przeglądarkową bez zapisu. Sprawdź brak prośby o dostęp do urządzeń, licznik klatek, oba liczniki audio i odpowiedź kanału danych. Odtwórz zapis, pominięcie ACK, jawne ponowienie i odczyt po restarcie.
3. Porównaj stan lokalny narzędziem local_inventory. Zbadaj subactor, dockuri i wersje kontraktów według [TODO-PC](../../TODO-PC.md). Następnie osobno kwalifikuj współdzielenie kanałów ifURI, role Atlas Agent i obsługę przerwania w atlas-audio-bridge.
4. Dla każdej próby utrwal wersję, sprzęt, liczbę przypadków, odsetek błędów, p50/p95/p99, peak RAM/VRAM, koszt, rework i czas właściciela. Nie zapisuj SDP, ICE, haseł, surowych mediów ani prywatnych transkrypcji. Odbiorca sprawdza wynik niezależnie.

## Kontrakt lokalnej próbki

GET /studio/rtc/sample przygotowuje zamknięty dokument. POST /studio/rtc/record przyjmuje wyłącznie tę próbkę w application/json. Odbiorca porównuje normalizowaną treść, odtwarza źródło ze stałego zasobu i używa Hub.submit. Nie przyjmuje adresów ani instrukcji. Pole actor_id jest etykietą. Każdy klient z dostępem do serwera może przesłać próbkę. Odseparuj środowisko.

GET /studio/rtc/state ponawia kontrolę źródła i spójności SQLite. ABSENT oznacza brak pytania, UNKNOWN brak bezpiecznego wyniku, ADVICE wynik reguły wraz z otwartym odbiorem. Stan RECORDED rozróżnia pamięć i SQLite. Potwierdzenie próbki SAMPLE_OK w ogóle nie powoduje zapisu. Nie ma gwarancji exactly-once na poziomie transportu. Przyjęcie powtórki wynika z identyfikatora, skrótu i kontroli dziennika.

Dla tego przykładu dialog ma najwyżej dwa wpisy. Odczyt sprawdza oba od początku. Dłuższy dialog obsługuje istniejące API po kursorze i mechanizm checkpoint z [opisu wznowienia](../CONTINUITY.md). REST, WS, MQTT i gRPC mają osobne adaptery. Pokój LiveKit i transport WebRTC nie są brokerem MQTT.

Konfiguracja RTC korzysta z dwóch lokalnych RTCPeerConnection z pustym iceServers. Nie dotyka mikrofonu, kamery ani danych ekranu. Lokalni kandydaci ICE mogą zależeć od sieci i zasad przeglądarki. A wysyła testowy obraz, oba końce nadają ciszę. SCTP registry.v1 wymaga ordered i pełnych retransmisji. preview.v1 używa ordered=false i maxRetransmits=0. Oba negocjują duplex.v1. Etykieta wygasa po 250 ms według monotonicznego czasu tej samej karty. Nie przenoś wspólnej mapy czasu bezpośrednio na dwa urządzenia. Przy rozłączeniu trzeba nacisnąć Połącz i ponowić odczyt. Wersja 0.8 nie implementuje automatycznego ICE restart ani własnej sieci sygnalizacji.

## Modele

route08 jest czystą funkcją pracującą na zaufanym lokalnym opisie możliwości. Przykład zawiera fikcyjne pomiary i flagi. Dla zasobów trzeba podawać budżet po odjęciu rezerwy, dla TTL pozostały czas, dla kosztu milionowe części jednej waluty. Każdy kandydat musi być oceniony dla zadania i dostępny. Preferowany jest lokalny wariant, potem mniejszy koszt i krótszy czas. Na granicy pamięci wynik może być ASK. Po przekroczeniu wieku 5 s stan staje się STALE. Źródła czasu i jakości trzeba w produkcji uwierzytelnić. Pola pliku niczego nie autoryzują. Nie przekazuj do tej funkcji deklaracji zgody pochodzącej od modelu. api.oqllm.com jest wyłącznie nazwą trasy. Nie połączono zdalnego API.
