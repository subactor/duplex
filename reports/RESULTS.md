# Kwalifikacja Registry Studio 0.5.0

**141 zaliczonych testów**, Linux x86_64 i CPython 3.12.16. Pozostało ostrzeżenie o wycofaniu modułu crypt w passlib podczas testu MQTT. [Pełny log](pytest.txt) • [środowisko testowe](test-environment.txt) • [instalacja](installation.json) • [inwentaryzacja środowiska laboratoryjnego](cloud-audit.json). Wyniki nie opisują hosta użytkownika.

| Obszar | Dowód i ograniczenie |
|---|---|
| Paczki i graf | Testy pozytywne i negatywne [Studio](../tests/test_studio.py) oraz [narzędzi lokalnych](../tests/test_local_tools.py). Nowy przepływ na kopii, odmowa nadpisania, odrzucenie cyklu, obcej roli, obcego pakietu i zmienionych danych. |
| Dokumenty modeli | D1 zwraca kandydata z syntetycznego przykładu. Zmiana autora, skrótu lub wejścia oraz odpowiedź z wywołaniem narzędzia nie przechodzą walidacji. Trafność D1, generacja swobodna i obsługa audio NOT_RUN. |
| Materiał demonstracyjny | [portal](../demo/portal/portfolio.json) zawiera pięć wyników i szósty węzeł oceny UNKNOWN. [brief](../demo/brief/portfolio.json) zawiera dwa wyniki. [authored](../demo/authored/portfolio.json) podmienia wyłącznie treść szkicu HTML. Kod nie został uruchomiony. |
| Archiwum i transport | Zapis, wznowienie, odczyt części i pełnego URN, sprawdzanie treści. Zachowano testy dupleksu lokalnego, w tym ponowienie po 504 zdarzeniach, rozłączenie i konflikt. Brak pomiaru wspólnego wieloinstancyjnego brokera. |
| Instalacja | Zbudowano wheel. W odrębnym venv zainstalowano go z przygotowanymi lokalnie zależnościami bez indeksu, pip check PASS. Zweryfikowano check, TUI, wynik CLI i dostęp do UI przez ASGI. Składnia JS sprawdzona przez node --check. Ręczna kwalifikacja przeglądarki NOT_RUN. |
| Compose | PASS względem dołączonego schematu i testowanych ustawień. W środowisku brak Docker CLI. docker compose config, budowa obrazu, start, trwałość wolumenu, izolacja w kontenerze oraz pomiar pod limitem 512 MiB NOT_RUN. |
| Guard i Doctor | **FAIL profilu natywnego.** [Wynik diagnostyczny](guard.json) z 0.4, ponownie sprawdzone zachowanie testami. 3 błędy wzorca w próbce. Stare logi pozostają niezmienione. |
| Process Envelope | [Rzeczywiste funkcje na danych syntetycznych](contracts.json). Jeden zgodny wektor i trzy rozbieżności SHA dla odmiennych metod kanonizacji, kolizja skróconego klucza oraz odmienne tolerancje sumy. Nie dowodzi to uszkodzenia konkretnego rejestru na PC. |

## Odtworzenie

```bash
python -m pip check
python -m pytest -q
python -m tools.contract_probe
python -m tools.check_log examples/guard.jsonl --diagnostic
python -m studio check
```

Zestaw testowy używa danych fikcyjnych, tymczasowych baz, lokalnych połączeń zwrotnych i zamkniętego brokera testowego. Nie angażuje zewnętrznych usług ani prawdziwych modeli. [Pomiary 0.4](../archive/v0.4/reports/RESULTS.md), w tym `bench.json`, `transport.json` i `atlas-views.json`, zachowano historycznie. Nie przenosimy czasów z poprzedniej próby na bieżący panel ani PC. Weryfikacja importów i błędów składni przez Ruff obejmuje E4, E7, E9, F, I i B023. Szersza konfiguracja środowiska zgłasza dodatkowe uwagi do stylu i konstrukcji kodu. Nie wykonano masowej automatycznej zmiany kodu źródłowego.

Baza `Scope-Ecosystem-Atlas-r6.82-delta-20261230-095004Z.zip`, 116 katalogów, 256 zadań i 0/564 odebranych kryteriów. D1 niepotwierdzone. G19 DEFERRED. F3, UR-01 i produkcja pozostają HOLD.
