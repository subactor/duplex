# Registry Studio 0.5.0 · DSL-LM Registry Duplex

**Jeden opis sprawy może dać pięć małych szkiców.** W przykładzie `portal` najpierw powstaje specyfikacja DSL widoku, dalej ilustracja SVG, moduł JS i czytnik Python. Strona HTML zależy od specyfikacji i ilustracji. Wariant `brief` ogranicza zestaw do DSL i SVG. Oba udostępniają też tekst do TTS. Przełączanie wariantu, dobór ról, zależności i szablony są opisane w [Registry](registry/packages/).

0.5.0 jest lokalnym laboratorium planowania i przygotowywania artefaktów. D1 może zaproponować jeden ze znanych grafów w wymianie dokumentowej. Autorzy LLM i SLM dostają osobne dokumenty z przypisaniem roli, wersji i wejść. Dołączone odpowiedzi są syntetyczne. Panel przyjmuje szkice pól, a wynikowy kod składa z lokalnych szablonów i wyświetla jako tekst. **Nie ma aktywnego modelu, mikrofonu, zlecania pracy agentom, uruchamiania kodu ani automatycznego odbioru.**

## Pierwsze uruchomienie przez Docker Compose

Rozpakuj ZIP, przejdź do katalogu `registry-duplex-0.5.0`. Potrzebny jest Docker z Compose v2 w trybie kontenerów Linux. Pierwszy build wymaga dostępu do obrazu Python i źródła zależności. Zarezerwuj lokalny port 8045 i użyj odrębnego projektu testowego. W środowisku przygotowania paczki sprawdzono schemat Compose, instalację i interfejs ASGI. Uruchomienie obrazu oczekuje na próbę z Dockerem.

```bash
docker compose config -q
docker compose up --build -d
docker compose ps
```

Otwórz [panel na 127.0.0.1](http://127.0.0.1:8045/). Poczekaj na stan `healthy`.

1. Pozostaw domyślne pola. W zakładkach obejrzyj pięć treści, dokumenty autorów i manifest. Wybierz **Zapisz pod URN**. Pobierz zestaw JSON.
2. W sekcji **Dokumenty modeli** obejrzyj pakiet D1 i wklej [odpowiedź do tego przykładu](examples/decision-synthetic.json). Wybierz **Sprawdź odpowiedź**. Spodziewana propozycja to `portal` w stanie `REVIEW_ONLY`.
3. W polu szkiców wklej zawartość [przykładowego dokumentu autora](examples/author-synthetic.json) otoczoną nawiasami `[` i `]`. Utwórz podgląd, sprawdź różnicę w HTML i zapisz wersję. Po zmianie briefu stary szkic powinien być odrzucony. Ustaw `[]`, żeby wrócić do samych szablonów.
4. Przełącz flow na **Skrót głosowy** i cel na `summarize-catalog`. Sprawdź dwa elementy i zakładkę **Głos**. Otwórz wcześniejszy URN z archiwum. Po restarcie i odświeżeniu strony sprawdź ten sam zapis.

```bash
docker compose restart studio
docker compose ps
docker compose down
```

Ostatnia komenda zatrzymuje projekt po próbie. Nazwany wolumen `studio_state` ma zachować stan. Korzystaj z tego samego katalogu i nazwy projektu. Nie usuwaj wolumenu. [Opis kopii i ograniczeń](docs/ARCHITECTURE-05.md). W przypadku zajętego portu lub niezgodnego wolumenu przerwij próbę i wybierz odrębne środowisko. Nie udostępniaj portów poza prywatnym laboratorium. Brak uwierzytelniania i szyfrowania bazy.

## Wariant programistyczny bez Dockera

Do szybkiego obejrzenia wyników wystarczy [gotowy zestaw](demo/portal/portfolio.json), [wersja ze szkicem autora](demo/authored/portfolio.json) lub [obserwacja D1](demo/decision-observation.json). Do zmian w kodzie użyj Pythona 3.12. Poniżej Bash. Dla PowerShell odpowiednik dwóch pierwszych linii to `py -3.12 -m venv .venv` i `.venv\Scripts\Activate.ps1`. Można też wskazywać `.venv\Scripts\python.exe` bez aktywacji.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -c constraints.txt -e ".[test]"
python -m pip check
python -m studio check
python -m studio preview examples/studio.json --flow portal --out moja-karta
python -m studio preview examples/studio.json --flow portal --draft examples/author-synthetic.json --out moja-karta-2
python -m studio tui
```

Eksport wymaga nowego katalogu. TUI przyjmuje numer flow, potem np. `examples/studio.json`. Klawisz `q` kończy wybór. Własny panel uruchom przez `python -m studio serve` **po zatrzymaniu wariantu Compose**. Stan trafia do `.studio-state`. Sam wheel w [dist](dist/) zawiera biblioteki i UI. Foldery Registry, danych, narzędzi i przykładów są w ZIP. Pracuj z jego katalogu głównego. Nie dołączono kół wszystkich zależności ani wag.

## Nowy przepływ bez edycji Pythona

```bash
python -m tools.flow_proposal --from-flow portal --name karta --purpose review-invoices --label "Karta lokalna" --out registry-next
python -m studio --root registry-next check
python -m studio --root registry-next preview examples/studio.json --flow karta --out karta-v1
```

Powstaje rozdzielna kopia. Możesz w niej zmienić `packages/karta.json`, szablony i profile autorów. [Instrukcja zmiany i weryfikacji](docs/ARCHITECTURE-05.md) opisuje odnowienie locka. Skopiowany cel ma teraz dwa warianty, zatem rozpoznanie samej intencji głosowej daje UNKNOWN. Wybór flow pozostaje jawny.

## Dokumentacja i odbiór

- [TODO dla lokalnego PC](TODO-PC.md) i [17 wpisów JSON](TODO-PC.json) obejmują biblioteki, defekty kontraktów, odtwarzanie, zasoby i odbiór.
- [Architektura i ścieżka do roli hosta](docs/ARCHITECTURE-05.md) • [OpenAPI Studio](protocol/studio-openapi.json) • [schemat pakietu](protocol/Package.schema.json).
- [Raport testów](reports/RESULTS.md) • [mapa 20 luk](docs/GAPS.md) • [źródła](docs/SOURCES.md) • [ponowne użycie istniejących projektów](docs/REUSE.md).
- [Samodzielny Duplex na 8018](START-04.md) • [wznowienie komunikacji](docs/CONTINUITY.md) • [protokół](docs/PROTOCOL.md) • [D1 i widoki](docs/V04.md).
- [Baza Atlasu](atlas/BASIS.json) • [116 pozycji](atlas/PROJECTS.md) • [plan modelu i danych](atlas/CURRENT-PLAN.md). Ujęcie projektu w indeksie nie potwierdza jego instalacji. Formalny odbiór pozostaje 0/564.
