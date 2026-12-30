# Odzyskiwanie rozmowy i spójność Registry

System obserwuje rozmowę po identyfikatorach. Nie planuje działań. Dupleks polega na tym, że jedna strona może stale czytać zdarzenia, podczas gdy druga wysyła nowy dokument dowolnym obsługiwanym transportem. Każda strona może też pisać bez zamykania strumienia WS lub gRPC. Heartbeat pozostaje niezależny od selektora i biegu analizy.

W 0.4 odbiornik może wybrać WS lub gRPC. Przed przekazaniem treści odbiorcy porównuje ją z odczytem kontrolnym REST. Dodatkowe wymagania dla sourceDigests i extraArtifacts, sposób przypięcia archiwalnego punktu oraz przykład VIEWS_V1 opisano w [instrukcji wydania](V04.md).

## Próba lokalna bez modelu i brokera

Po instalacji z [README](../README.md) uruchom trzy terminale z aktywnym środowiskiem. Wybierz nową bazę. Pierwszy terminal utrzymuje wyłącznie lokalny prototyp.

```bash
python -m duplex --db exercise-v03.sqlite3 --heartbeat 5
```

Drugi terminal odbiera zdarzenia. Jeden identyfikator konsumenta jest przeznaczony dla jednego czynnego czytelnika danej rozmowy.

```bash
python examples/resume.py --consumer viewer-1 --conversation c-01
```

W trzecim terminalu wyślij pierwsze wejście i poczekaj na dwa zdarzenia w drugim terminalu. Odczytaj trwały kursor. Gdy osiągnie 2, przerwij odczyt w drugim terminalu za pomocą Ctrl+C.

```bash
URL=http://127.0.0.1:8018
curl -s "$URL/v1/messages" -H "Content-Type: application/json" --data-binary @examples/request.json
curl -s "$URL/v1/checkpoints/viewer-1/c-01"
```

Przy zatrzymanym czytelniku nadaj kolejną obserwację. Uruchom ponownie drugie polecenie z tym samym identyfikatorem. Oczekiwane są numery 3 i 4. Powtórzenie niezmienionego wejścia z tym samym ID nie zwiększa licznika. Drugi konsument o odrębnym ID zaczyna od 1.

```bash
python -c 'import json; d=json.load(open("examples/request.json")); d["message_id"]="m2"; print(json.dumps(d))' | curl -s "$URL/v1/messages" -H "Content-Type: application/json" --data-binary @-
curl -s "$URL/v1/conversations/c-01/events?after=2"
```

## Znaczenie potwierdzeń

| Sygnał | Czego można być pewnym | Czego nadal brakuje |
|---|---|---|
| MQTT PUBACK | Konkretny etap QoS 1 się zakończył | Dowód zapisu u odbiorcy końcowego |
| ACK RECORDED | W trybie plikowym zatwierdzono lokalny zapis wejścia i inbox. Przy wejściu MQTT powstał też zapis ACK w outbox | Wynik analizy |
| advice albo error | Istnieje powiązany wynik lub jawny brak rozstrzygnięcia | Niezależny odbiór wyniku |
| Potwierdzony kursor | Czytelnik zgłosił przyjęcie określonej pary seq i hash | Tożsamość czytelnika i treść jego lokalnego zapisu |
| heartbeat | Strumień odpowiedział w okresie bezczynności | Świeżość logów, integralność źródeł i trafność decyzji |

Klient pobiera `GET /v1/checkpoints/{consumer}/{cid}` i żąda przez WS zdarzeń po `after`. Po udanym przetworzeniu przekazuje `PUT /v1/checkpoints` z polami [Commit](../protocol/Commit.schema.json). Stan początkowy to 0 i 64 zera. Identyczny lub wcześniejszy poprawny zapis jest idempotentny. Luka albo inny skrót dają 409. Brak trwałego potwierdzenia po błędzie odbiorcy. Domyślne oczekiwanie po błędzie transportu rośnie od 0,25 do 8 s. Ustaw timeout czytelnika powyżej heartbeat z zapasem. Przykład zakłada 45 s bezczynności i domyślny heartbeat 15 s.

W działającym procesie klient powtarza przerwany PUT z tym samym skrótem. Po awarii procesu między lokalnym przyjęciem a zapisem kursora możliwe jest powtórzenie zdarzenia. Czytelnik powinien zapisać rezultat i klucz `conversation_id, seq, event_hash` w jednej własnej transakcji i zgłosić konflikt przy innym skrócie pod tą samą pozycją. Gwarancja exactly-once dla całej ścieżki pozostaje niepotwierdzona. Wznowienie przez inne transporty wymaga jawnego użycia REST lub kursora. Nie zaimplementowano automatycznego ponownego łączenia dla każdego SDK.

## Restart po przerwaniu

| Ostatni trwały stan | Zachowanie przy starcie |
|---|---|
| Przed commit wejścia | Brak RECORDED. Nadawca ponawia dokładną ramkę z tym samym ID. |
| new | Wznawiana jest jeszcze nierozpoczęta analiza związana z dotychczasową konfiguracją. |
| running | `INTERRUPTED_OUTCOME_UNKNOWN`. Brak automatycznego powtórzenia analizy. |
| Zapisana odpowiedź | Odczyt tego samego wyniku po ID, bez nowej analizy. |
| Niedostarczony outbox | Ponowna publikacja po dostępności brokera. Możliwa powtórka przy awarii między potwierdzeniem a usunięciem rekordu. |
| Konflikt pliku, konfiguracji lub łańcucha | Uruchomienie albo wydanie porady zostaje zatrzymane. Zachować kopię do niezależnego audytu. |

SQLite używa jednego procesu, WAL, synchronous=FULL i wyłącznej blokady lokalnego pliku. Drugi właściciel jest odrzucany. Nie używać współdzielonego systemu sieciowego. Tryb `:memory:` traci stan po wyjściu. Przy starcie wykonywany jest quick_check oraz skan historii, końców łańcuchów, powiązań wejść i odpowiedzi, kursorów i sum outbox. Koszt rośnie wraz z historią. Brak polityki automatycznego usuwania danych.

Każde zdarzenie zawiera previous_hash oraz własny SHA-256 liczony z serializacji `duplex.contract.encode([zdarzenie_bez_event_hash, fp])`. Pole fp obejmuje znormalizowane wejście, dla wyniku jest puste. Serwer sprawdza treść względem zapisu. Czytelnik porównuje ciągłość i potwierdzany skrót, bez niezależnej rekonstrukcji prywatnego fp. To kontrola spójności wewnątrz pliku. Zastąpienia całej bazy poprawną starszą kopią lub przeliczenia całej historii przez podmiot mający prawo zapisu nie wykrywa zewnętrzny świadek. Brakuje niezależnego, chronionego punktu odniesienia.

## Przypięcie Registry

1. Ustal wersję i pochodzenie artefaktu JSON, sidecaru i Policy niezależnie od samego katalogu. Zobacz [procedurę](../README.md#podłączenie-lokalnego-registry). `tools.catalog_pin` oblicza kandydata. Automatyczne przyjęcie wartości z tej samej kopii nie ustala zaufania.
2. Przekaż wszystkie trzy pliki w tej kolejności oraz `--catalog-pin`. Pin łączy dokładne bajty przez SHA-256 zakodowanej listy trzech skrótów z prefiksem sha256. Rewizją przesyłaną w ramce pozostaje skrót **samego artefaktu**. Sprawdzenia projekcji wykorzystują także RFC 8785. Zmiana spacji w Policy również zmienia pin.
3. Dla statycznej migawki można określić `--catalog-until` jako wyłączny termin w sekundach Unix UTC. Bez niego status PIN_MATCH mówi wyłącznie o zgodności plików. Dynamiczny TTL źródła jest poza profilem. UNBOUND wyklucza wyszukiwanie w katalogu. SNAPSHOT_ONLY dotyczy konstruktora biblioteki bez przekazanego oczekiwanego skrótu.
4. Sprawdzaj `/health`. Przy przyjęciu, analizie i przed zapisaniem porady następuje ponowna kontrola. Zmiana podczas analizy powoduje SOURCE_DRIFT i brak porady. Stary zapis pozostaje historyczny. To okresowe odczyty trzech plików, bez transakcji z systemem plików. Używaj niezmiennej kopii i jednej wersji na bazę.
5. Przy zmianie katalogu, terminu, trybu MQTT, konfiguracji brokera lub nazwy i adresu selektora wybierz osobną bazę. CONFIG_DRIFT chroni przed niezamierzoną zmianą interpretacji po restarcie. Tożsamość wag pod tą samą nazwą nie jest przypięta.

## Migracja 0.2

Najprościej zacząć z pustą bazą. Gdy historia jest potrzebna, pracuj wyłącznie na osobnej, kompletnej i zamkniętej kopii plikowej ze znanego źródła, ze zwykłego profilu bez Registry, bez otwartych wiadomości i publikacji. Nie usuwaj ręcznie WAL ani SHM. Jeżeli pozostały, zatrzymaj migrację. Docelowy plik musi być nowy. Wymagany system plików obsługujący dowiązania twarde.

```bash
python -m tools.migrate_v02 /path/closed-copy-v02.db /path/new-v03.db
```

Kopiowanie czyta migawkę jako immutable i sprawdza jej skrót przed oraz po. Zachowuje czas i kolejność, oznacza legacy_source i dodaje nowe skróty. Nie ponawia analizy i nie podnosi statusu dowodów. Wejścia registry-lookup są odrzucane. Stara baza nie zawiera kompletnego profilu, więc pochodzenie pozostałych wejść musi być znane właścicielowi. [Wynik próby z oryginalną biblioteką 0.2](../archive/v0.3/reports/migration.json).
