# Wyniki 0.3.0

**61 testów zaliczonych** w środowisku laboratoryjnym Linux i Python 3.12.16. [Pełny log](pytest.txt) zawiera jedno ostrzeżenie zależności passlib o wycofywanym module crypt. [Zestaw wersji](test-environment.txt) dotyczy środowiska próby. Przypadki używają lokalnych, krótkotrwałych połączeń 127.0.0.1, syntetycznych dokumentów i tymczasowych baz. Nie uruchamiano rzeczywistego modelu, zadań, produkcyjnego brokera ani integracji z kontami użytkownika.

## Co sprawdzono

| Próba | Obserwacja | Ograniczenie |
|---|---|---|
| Zerwanie WS | Automatyczny powrót i ciąg 1, 2, 3, 4 bez luki w scenariuszu | Jeden klient na identyfikator czytelnika |
| PUT kursora | Przerwanie przed zapisem i po zapisie. W obu testach wywołanie czytelnika raz, dwie próby tego samego PUT. Odmowa przy luce, obcym skrócie i brak zapisu po błędzie odbiorcy | Powtórka możliwa po awarii całego procesu klienta |
| Restart procesu z bazą | new podlega analizie, running kończy się UNKNOWN, done zachowuje wynik. Próba drugiego właściciela kończy się DATABASE_BUSY | Brak próby fizycznej utraty zasilania |
| Deduplikacja i obciążenie | Zagubiony ACK, 504 zdarzenia, restart, konflikt ID, nasycenie wejścia i outbox, wycofanie po błędzie zapisu | Dotyczy lokalnej implementacji, bieżący URI Bus UNKNOWN |
| MQTT 3.1.1 | Dwa testy pełnego obiegu oraz dwa testy wznowienia na TCP i WS. Przy braku brokera syntetyczne wejście podano do aplikacji bezpośrednio. Po ponownym otwarciu bazy subskrybent otrzymał wejście, ACK i wynik z trwałego outbox | Brak próby przerwania w trakcie PUBACK, brak MQTT 5 |
| Historia i Registry | Wykryte zmiany treści, brak zdarzenia, końca historii i inbox, uszkodzony outbox, drift każdego z trzech plików, upływ ważności, dowiązanie i modyfikująca operacja POA. Zmiana w trakcie oceny zatrzymuje poradę | Brak niezależnej atestacji, pełnych parserów i świadectwa pochodzenia |
| Dane spoza fixtur | [Trzy pliki przykładu POA](poa.json) i [syntetyczna historia z oryginalnej biblioteki 0.2](migration.json) sprawdzone oddzielnie od pytest | Po stronie POA otrzymano wyłącznie kandydata |
| Zdarzenia diagnostyczne | Syntetyczny NXDO #200 OneDev FAIL po #201 PASS pozostaje historyczny. Po TTL stan UNKNOWN pomimo heartbeat | Bez weryfikacji bieżącego CI |
| Pozostałe interfejsy | gRPC, REST, SSE, lokalne Chat Completions, MCP 2025-11-25 i adresowanie 116/116 identyfikatorów projektu | Nie przesądza o działaniu natywnych repo, MCP 2026 ani zgodności każdego SDK |
| Subactor | Pasywny odczyt na testowych plikach, brak importu i odrzucenie dowiązań | 15 wskazań z mapy ma status INDEX_ONLY |

## Pomiary 40 KB

[Pełne dane](bench.json) obejmują 50 kolejnych odczytów na plik po trzech rozgrzewkach. Włączono analizę regułami i lokalny SQLite WAL FULL. Mierzono od przekazania obiektu do zapisu oraz do uzyskania wyniku w tym samym procesie. Pięć niezależnych p95, każde jako 48. uporządkowana obserwacja z 50. Wyłączone były sieć, broker, dodatkowy katalog POA i model neuronowy.

| Dokument | B | Zapis p95, ms | Całość p50, ms | Całość p95, ms | Sprawy/s szeregowo |
|---|---:|---:|---:|---:|---:|
| compact-40000.md | 40000 | 22.907 | 20.062 | 34.892 | 45.1 |
| dense-40960.md | 40960 | 11.061 | 10.149 | 15.881 | 91.8 |
| mix-40000.md | 40000 | 14.424 | 14.734 | 22.442 | 64.1 |
| mix-40960.md | 40960 | 24.455 | 14.535 | 44.082 | 59.0 |
| pl-40000.md | 40000 | 9.337 | 11.048 | 15.659 | 85.5 |

Czasy nie są pomiarem hosta Toma ani gwarancją dostępności. Nie porównywano tempa z wcześniejszym wydaniem na kontrolowanym sprzęcie. Brak pomiaru wymagań RAM/CPU przy realnym ruchu oraz jakości decyzji na niezależnie ocenionych sprawach.

## Warunki zamknięcia

Wymagany jest odrębny przegląd śladu przez właściciela dowodu. Niezależnie raportować połączenie, liczbę spraw oczekujących, świeżość i rewizję źródła, błędne porady, odsetek UNKNOWN, czas powtórnych prac i liczbę formalnie odebranych kryteriów. Wszystkie odpowiedzi obserwatora pozostają verified=false i execution_authority=false. Formalny stan bazowy to 0/564.
