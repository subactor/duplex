# Registry Studio 0.5.0 • TODO zależności na PC

**Najpierw PC01–PC05.** Przed zmianą bibliotek ustal pochodzenie lokalnych źródeł i porównaj trzy kontrakty. Dla niezależnej próby samego panelu wystarczą PC01, sprawdzenie Registry i PC06 w izolacji. Pozostałe prace wykonuj na kopiach po potwierdzeniu rozbieżności dla lokalnego commitu.

Ta lista pochodzi z analizy Atlasu r6.82-095004Z, trzech załączonych archiwów Subactor i testów laboratoryjnych. PC Toma nie był odczytywany ani modyfikowany. Żaden wpis nie zezwala na zmianę hosta, repozytorium lub kolejki. Odpowiednik do zaimportowania jako dane to `TODO-PC.json` w ZIP.

**Statusy**. FAIL oznacza odtworzoną niezgodność, DIFF wskazuje różne zachowanie lub profile. OBSERVED oznacza ostrzeżenie. PARTIAL określa zakres ograniczonych testów. NOT_RUN i UNKNOWN nie przesądzają o istnieniu błędu. P0 obejmuje podstawy wiarygodności i izolacji. P1 dotyczy interoperacyjności i pomiarów. P2 obejmuje dalszą kwalifikację platformy. Sprawdzenie zasobów jest potrzebne przed jakąkolwiek inferencją.

## Odczyt w katalogu rozpakowanego ZIP

Polecenia wymagają odrębnego środowiska z zależnościami projektu. Dopasuj ścieżki do układu `katalog/właściciel/repo`. W Windows użyj np. `D:/src`. Wskazane katalogi są odczytywane, pliki raportów powstają przez przekierowanie w bieżącym katalogu. Wybierz wcześniej nieużywane nazwy. PowerShell 7 z UTF-8 lub Bash zachowają czytelność JSON.

```bash
python -m pip check
python -m studio check
python -m tools.pc_audit --github ../src --subactor ../src/subactor --dockuri ../src/dockuri > pc-audit.json
python -m tools.d1_inspect --root ../src/subactor > pc-d1.json
python -m tools.contract_probe
python -m tools.check_log examples/guard.jsonl --diagnostic
```

`pc_audit` sprawdza metadane aktywnego środowiska, wybrane ścieżki, skróty i obecność CLI Dockera. Nie odpytuje demona ani nie instaluje zależności. MISSING i DIFFERENT to wskazania do porównania. `contract_probe` działa na wyodrębnionych funkcjach w ZIP. Po zmianie upstream trzeba powtórzyć te same wektory w jego własnych testach. Zmiany źródłowe prowadź osobno od materiału dowodowego. Każdy wynik powinien mieć wersję, wejście, oczekiwany stan, rzeczywisty wynik i osobnego recenzenta.

## PC01 · P0 · PC i Atlas

- [ ] **UNKNOWN** · D02, D16 · Po wstępnym rozpakowaniu  
  `constraints.txt • atlas/SOURCE-LOCK.json • tools/pc_audit.py`

116 powiązań Atlasu, 39 bez źródłowego SHA. Stan lokalnych checkoutów i sterowników pozostaje nieznany.

**Proponowana zmiana** — W osobnym venv 3.12 porównać wersje i skróty. Do raportu dopisać commit, zmiany robocze, architekturę, dostępny dysk i RAM. Zarchiwizować oryginalną wersję Registry i kopię zamkniętego stanu.

**Warunek odbioru** — 116 wierszy z dowodem lub jawnym UNKNOWN. Każdy użyty fragment ma znaną rewizję. Kopia otwiera się w izolacji.

## PC02 · P0 · subactor/guard-agent ↔ doctor-agent

- [ ] **FAIL** · D18 · Po PC01  
  `guard_agent/events.py • logs-event.schema.v1.json • examples/guard.jsonl`

guard_agent.probe zawiera podkreślenie w pierwszym członie. W próbce 3 błędy wzorca dla 2 unikalnych zdarzeń i 1 duplikatu.

**Proponowana zmiana** — Uzgodnić wersjonowany identyfikator producenta lub nową wersję schematu u konsumenta. Dla wcześniejszych logów rozdzielić surowe bajty od opcjonalnej projekcji zgodności. Nie przeliczać historycznego łańcucha.

**Warunek odbioru** — Stary profil nadal zgłasza znaną rozbieżność. Nowy akceptuje zgodnego producenta, odrzuca zły format i konflikt ID. Pozostają 2 rekordy, 1 powtórzenie i nienaruszone oryginały.

## PC03 · P0 · subactor/process-envelope ↔ wellmanifest/registry

- [ ] **DIFF** · D01 · Po PC01  
  `src/process_envelope/registry_loader.py • _semantic_sha256 • reports/contracts.json`

Kontrola z liczbą całkowitą jest zgodna. Zapisy 1.0, -0.0 i para kluczy U+E000 oraz U+10000 dały inny skrót w Python JSON i JCS.

**Proponowana zmiana** — Wersjonować metodę kanonizacji w metadanych. Wydzielić surowy SHA i semantyczny SHA. Porównać wektory w Pythonie, JS i źródłowym narzędziu, nie zastępować historycznych hashy.

**Warunek odbioru** — W obrębie wybranego profilu 4/4 wektory zgodne albo odrzucone zgodnie ze specyfikacją. Zły profil, brak źródła z sourceDigests lub podmiana extraArtifacts zatrzymuje odczyt.

## PC04 · P0 · subactor/process-envelope • klucze D1

- [ ] **DIFF** · D14 · Po PC01  
  `src/process_envelope/decision_d1.py • _short_option_key`

one:local-id oraz two:local_id dają ten sam klucz local_id w wyodrębnionej funkcji. Nie potwierdzono takiej kolizji w danych Toma.

**Proponowana zmiana** — Zachować pełne identyfikatory i bijekcję kodów E01…En związaną ze skrótem żądania. Wykryć kolizje przed utworzeniem słownika.

**Warunek odbioru** — Obie opcje wracają jednoznacznie lub żądanie zostaje jawnie odrzucone. Zmieniona lista opcji unieważnia odpowiedź.

## PC05 · P0 · Process Envelope ↔ Doctor ↔ Guard

- [ ] **DIFF** · D14 · Po PC04  
  `decision_d1.py • d1_advisor.py • duplex/d1.py`

Suma 0,995 przechodzi tolerancję 0,01, lecz nie lokalną 10⁻⁶. Doctor i Process Envelope deklarują d1:2b, Guard d1:3b. Alias nie potwierdza wag.

**Proponowana zmiana** — Przypiąć profil walidatora, identyfikator dostawcy, wersję wag i tokenizera. Uzgodnić tolerancję bez automatycznego normalizowania wyniku. Nie podmieniać 3b na 2b globalnie.

**Warunek odbioru** — Przypadki 1, 0,995, brak klucza, wartość nieliczbowa, remis, abstencja, obcy alias i nieaktualny skrót dają uzgodniony wynik w każdym adapterze.

## PC06 · P0 · Registry Studio • Docker Compose

- [ ] **NOT_RUN** · D19 · Po PC01, PC03  
  `Dockerfile • compose.yaml • constraints.txt`

Sprawdzono specyfikację YAML i lokalne koło. Brakuje pomiaru kontenera na PC. Obraz bazowy ma zmienny tag, a zależności przypięte wersje bez hashy plików.

**Proponowana zmiana** — Przygotować odrębny projekt Compose dla laboratorium, potwierdzić platformę, przypiąć zatwierdzony digest obrazu oraz hashe kół dla niej. Zanotować zużycie pamięci, CPU i miejsca po uruchomieniu.

**Warunek odbioru** — config -q, build, healthy, jeden zapis pod URN, restart i identyczny odczyt. UID 10001 może zapisywać stan. Registry pozostaje tylko do odczytu. Port hosta ograniczony do 127.0.0.1.

## PC07 · P0 · wellmanifest/auth-lifecycle • Koru

- [ ] **NOT_RUN** · D03 · Po PC01  
  `sesja lokalna • REST, WS, MCP, broker`

Identyfikatory rozmowy i deklarowany autor nie uwierzytelniają nadawcy. Lokalny profil nie obsługuje izolacji wielu użytkowników.

**Proponowana zmiana** — Pozostawić prywatny profil. Przed współdzieleniem zaprojektować osobne mapowanie tożsamości, odbiorcy i widoczności Registry w istniejącej warstwie dostępu. Wykluczyć treści prywatne z logów.

**Warunek odbioru** — Na fikcyjnych użytkownikach odczyt cudzej rozmowy i obcego URN jest odrzucony. Wygaśnięcie sesji unieważnia wznowienie. Brak automatycznej zmiany uprawnień.

## PC08 · P0 · URI Bus • URIReactor • URTLog

- [ ] **PARTIAL** · D04, D05, D06, D09 · Po PC01, PC02  
  `uribus/docs/usage.md • urireactor/examples/planfile_trial.py • uriloop/eventstore.py`

Historyczne ograniczenie URI Bus 0.1.0 przy wielu instancjach i po 500 rekordach. Obecna wersja UNKNOWN. Pomyślna próba lokalnej bazy nie rozstrzyga zachowania magistrali.

**Proponowana zmiana** — Porównać trwałą tożsamość zdarzenia, pozycję konsumenta i zapis wyniku po restarcie na kopii. Oddzielić retencję od checkpointów. Zestawić lukę webhooków z odczytem stanu źródła.

**Warunek odbioru** — Ponowienie po 504 zdarzeniach, utrata ACK, konflikt identyfikatora, bufor pełny, stary cursor i brak wyniku po przerwaniu są rozliczone. Spóźniony NXDO #200 FAIL nie zastępuje #201 PASS.

## PC09 · P1 · paxlet • URIpack • URIFront

- [ ] **PARTIAL** · D01, D17 · Po PC03, PC08  
  `paxlet/{store,resolver,receipt}.py • uripack_refactor/journal.py • studio/archive.py`

Studio odtwarza dane przy tej samej wersji Registry. Natywne rozwiązanie URN, retencja starych rewizji i równoważność rendererów są niepotwierdzone.

**Proponowana zmiana** — Przypisać URN do niezmiennej migawki źródła, szablonów, locka i wersji renderera. Zweryfikować odczyt wersji N po przejściu na N+1, łącznie z indeksami.

**Warunek odbioru** — Każdy z pięciu wariantów zgadza się bajtowo po odtworzeniu N. Uszkodzenie treści, indeksu, źródła lub deskryptora jest wykryte. N+1 nie zmienia N.

## PC10 · P1 · URITransport • uribus-mqtt • wellmanifest/llm

- [ ] **NOT_RUN** · D07, D08, D11, D13 · Po PC07, PC08  
  `MQTT 5 • MCP 2026-07-28 • REST/SSE • gRPC`

Dotychczasowe próby obejmują MQTT 3.1.1 i MCP 2025-11-25. Brakuje testu nowszych profili i długotrwałego obciążenia.

**Proponowana zmiana** — Przypiąć zgodne pary klient i serwer. Uzgodnić metadane możliwości MCP, czas życia sesji i zasady ponowień. Rozdzielić opóźnienie transportu i odczytu dowodu.

**Warunek odbioru** — Na tym samym wejściu 40 kB i tej samej maszynie zebrać p50/p95, utraty, duplikaty, czas wznowienia i RSS. Utrata PUBACK nie duplikuje przyjęcia. Nieznana wersja daje jawny brak zgodności.

## PC11 · P1 · URI2Flow • CoTutorial • Policy DSL • OQL/OQLOS

- [ ] **PARTIAL** · D12, D16 · Po PC03, PC05  
  `studio/workflow_graph.schema.json • registry/packages/*.json`

Sprawdzany jest graf i lokalny profil dokumentów. Brak potwierdzenia pełnej semantyki źródłowych parserów i kompilatora.

**Proponowana zmiana** — Na przypiętych wersjach porównać AST i relacje wejść z projekcją Studio. Oddzielić obsługę dokumentu Markdown/JSONL od modelu. Jawnie mapować wersje i typy.

**Warunek odbioru** — Testy poprawnego dokumentu, nieznanej wersji, błędnego bloku, osierocenia, cyklu i dwuznacznego odwołania. Żadna swobodna rozmowa nie staje się decyzją.

## PC12 · P1 · subactor/queue-agent

- [ ] **UNKNOWN** · D09, D14 · Po PC05, PC08  
  `src/queue_agent/{d1_advisor,urtlog_bridge}.py`

Pozycje wynikają z mapy. Brakuje źródła równoważnego dostarczonym archiwom Doctor, Guard i Process Envelope.

**Proponowana zmiana** — Przeprowadzić odczyt ścieżek i AST bez importowania pakietu. Porównać fallback, korelację i znaczenie obserwacji kolejki z profilem D1.

**Warunek odbioru** — Raport ze skrótem pliku, listą symboli i różnicami. Brak pliku lub brak modelu nie generuje pozytywnego wyniku ani zapisu do kolejki.

## PC13 · P1 · Koru • Willman • FlowGuard • Heyasa²

- [ ] **UNKNOWN** · D10, D20 · Po PC07, PC08, PC11  
  `sesje • checkpoint • TUI/GUI/VUI • atlas/upstream-v05.json`

Różne projekty opisują pokrewne funkcje. Zgodność wymiany dokumentów i wznowień jest nieustalona.

**Proponowana zmiana** — Porównać mapowanie sprawa → rozmowa → rola → wejściowe URN → szkic → dowód. Wybrać jeden autorytatywny dziennik. Najpierw wczytywać fikcyjne potwierdzenia, bez wywoływania narzędzi.

**Warunek odbioru** — Po przerwaniu wszystkie interfejsy odczytują ten sam stan. Stary autor, nieznana rola i obcy skrót są odrzucane. Oczekiwanie pozostaje widoczne.

## PC14 · P1 · Heyasa² • STT/TTS • modele autorów

- [ ] **NOT_RUN** · D14, D20 · Po PC05, PC07, PC11  
  `registry/packages/models.json • examples/voice.json • studio/ports.py`

Warstwa VUI ma dokument wejściowy i wyjściowy. Brak pomiaru dźwięku, dialektów, odmów i realnych dostawców.

**Proponowana zmiana** — Przypisać wersje dostawców do portów i mierzyć osobno STT, rozpoznanie intencji, generowanie szkicu i TTS na dozwolonych próbkach polskich.

**Warunek odbioru** — Zmierzyć WER, trafność intencji, czas do pierwszego dźwięku, poprawność DSL i koszt korekty. Cisza, odwołanie, niepewność i powtórzenie nie zmieniają procesu automatycznie.

## PC15 · P1 · DSLLM • Twin Bench • Twin Graph

- [ ] **NOT_RUN** · D14, D15 · Po PC03, PC05, PC11  
  `atlas/TOKEN-COUNTS.json • demo/decision.json • niezależny zbiór spraw`

G19 odroczone. Publikacja bibliotek, poprawność formatu i zgodność wygenerowanego grafu nie pozwalają ocenić trafności decyzji.

**Proponowana zmiana** — Najpierw odtworzyć natywne powiązanie Twin Bench. Utworzyć niezależne etykiety, rozdzielić rodziny spraw i czas. Porównać reguły, ranking, D1 i małego autora na wspólnej próbie.

**Warunek odbioru** — Raport zawiera Recall@k, trafność i pokrycie po abstencji, błędne rekomendacje, ponowne otwarcia, czas właściciela, koszt oraz formalny odbiór z identyfikatorem oceniającego.

## PC16 · P2 · HostGuard • Fixmem • Fixswap • FixOS

- [ ] **UNKNOWN** · D06, D11, D19 · Po PC06, PC08  
  `obserwacje zasobów • reports/installation.json`

Historyczny snapshot nie opisuje aktualnego PC. Brak dowodu natywnej integracji oraz budżetu przy równoczesnej inferencji.

**Proponowana zmiana** — Zestawić tylko odczytane metryki gospodarza i kontenera na spoczynku oraz w próbie. Ustalić zapas RAM, miejsce dla WAL, retencję i warunek odstąpienia od próby.

**Warunek odbioru** — Raport z czasem i źródłem pomiaru, bez operacji naprawczych. Brak aktualnego pomiaru pozostawia budżet UNKNOWN.

## PC17 · P2 · Środowisko testowe Python

- [ ] **OBSERVED** · D16, D19 · Po PC01, PC06  
  `amqtt • passlib/utils/__init__.py • pytest`

Na Pythonie 3.12.16 test MQTT sygnalizuje wycofanie crypt w passlib. Nie oznacza to awarii produkcyjnego klienta MQTT.

**Proponowana zmiana** — Sprawdzić zgodne wersje brokera testowego w osobnym środowisku 3.13+. Pozostawić zależności testowe poza obrazem runtime.

**Warunek odbioru** — Porównać pełne testy TCP/WS na obu wersjach. Brak wymuszonej globalnej aktualizacji lub ukrywania ostrzeżeń.

