# Subactor Duplex 0.8.0

Lokalne laboratorium sesji, dokumentów Registry i rekomendacji. Zawiera kod Pythona, panel Registry Studio, transporty z 0.5.0, nową próbę WebRTC, dokumentację i testy. Docelowa nazwa to subactor/duplex. Bez publikacji, prawdziwych modeli, zarządzania urządzeniami, automatycznego wykonawcy i automatycznego odbioru.

## Start

Rozpakuj ZIP. Wszystkie polecenia wykonuj w subactor-duplex-0.8.0. Zacznij od sprawdzenia oryginalnej paczki przed zmianami. Dla Windows zamiast python3 użyj py -3.12.

~~~bash
python3 -m tools.verify08
docker compose config -q
docker compose up --build -d
docker compose ps
~~~

Do Compose potrzebny jest Docker z Compose v2 i kontenerami Linux. Pierwsze budowanie pobiera obraz i pakiety Pythona. Zależności i wagi modeli nie są dołączone. Alternatywny wariant bez pobierania opisano poniżej. Serwis korzysta z prywatnego projektu subactor-duplex-08, osobnego wolumenu i portu 127.0.0.1:8045. Bez TLS i logowania do kont. Używaj w odizolowanym środowisku testowym.

Otwórz [panel](http://127.0.0.1:8045/) lub [próbę WebRTC](http://127.0.0.1:8045/studio/rtc). Jeśli port jest zajęty, nie zatrzymuj cudzej usługi. Wybierz inny projekt i zmień port hosta w Compose oraz w lokalnym teście.

1. Wybierz **Połącz**. Oczekuj ruchomego obrazu, rosnących liczników odebranych pakietów audio A i B, etykiety CHECK oraz komunikatu o próbce bez zapisu. Nie usłyszysz dźwięku. Obie ścieżki przenoszą syntetyczną ciszę.
2. Przy zaznaczonym pominięciu ACK wybierz **Zapisz próbkę**. To jawny zapis wyłącznie fikcyjnego przypadku. Po wpisie o pominięciu ACK wybierz **Odczytaj stan**. Przy UNKNOWN odczytaj ponownie po chwili. Oczekiwane ADVICE, kursor 2 i NATIVE_FAILURE wynikają z dowodu E-B. To celowa treść próbki.
3. Odznacz pomijanie ACK. Ponowny zapis powinien zwrócić RECORDED_DUP. Sprawdź, że kursor pozostał równy 2. Wybierz **Zakończ**. Próba kończy się również po 60 s.
4. Uruchom docker compose restart studio i poczekaj na zdrowy kontener. Odśwież stronę, wybierz **Odczytaj stan**, odnotuj kursor i wynik. Potem zatrzymaj laboratorium przez docker compose down. Nazwany wolumen ma pozostać. Nie używaj opcji usuwającej wolumeny.

### Bez instalowania pakietów

Otwórz [pierwotną próbę 0.7](examples/webrtc/duplex-loopback.html) jako plik w przeglądarce z WebRTC oraz [symulację przerwań](examples/webrtc/awarie.html). Pierwsza używa dwóch lokalnych połączeń RTC i ustalonej odpowiedzi bez SQLite. Druga jest symulacją. Pełna próba 0.8 wymaga Studio.

## Wariant programistyczny

Python 3.12 w nowym środowisku. Przykłady Bash. W PowerShell utwórz środowisko przez py -3.12 -m venv .venv i korzystaj z .venv\\Scripts\\python.exe. Unikaj współinstalacji 0.5, ponieważ używa tych samych nazw modułów.

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -c constraints.txt -e ".[test]"
python -m pip check
python -m studio check
python -m tools.replay06
python -m duplex.route08 < examples/budget08.json
python -m pytest -q tests/test_rtc08.py tests/test_atlas08.py tests/test_route08.py tests/test_delivery08.py
node tests/rtc08.cjs
node tests/rtc-loop.cjs
~~~

Testy JavaScript potrzebują Node 20 lub nowszego, bez npm install. Oczekiwany kandydat w budget08 to lean. Przykłady zasobów są sztuczne. Sprawdź też pełną regresję przez python -m pytest -q. Część starszych testów uruchamia tymczasowe serwery na pętli lokalnej oraz zapisuje w katalogach tymczasowych. Wykonuj te próby wyłącznie we własnym, odizolowanym środowisku. Bez Compose można wystartować samo Studio przez python -m studio serve. Używa osobnego katalogu .studio-state.

Opcjonalny test prawdziwego Chromium dla działającego już lokalnego Studio wymaga osobnego Playwright. Instalacja pobiera przeglądarkę. Pierwszy test nie żąda zapisu próbki. Drugi zapisuje i ponawia dokładnie jeden identyfikator w lokalnym Registry.

~~~bash
python -m pip install playwright
python -m playwright install chromium
python -m tools.rtc_browser
python -m tools.rtc_browser --save-fixture
~~~

Dla lokalnego katalogu OWNER/REPO uruchom python -m tools.local_inventory --root /sciezka/github.com. Skrypt odczytuje metadane. Nie importuje znalezionych projektów. Zobacz [plan integracji i luk](docs/0.8/INTEGRACJE.md) przed podłączaniem dalszych źródeł.

## Dokumentacja

- [Raport testów 0.8](reports/RESULTS-08.md) · [zmiany](CHANGELOG.md) · [testy i luki](docs/0.8/INTEGRACJE.md)
- [Dobór modeli 0.6](docs/0.6/Registry-Studio.md) · [próby, kod i Wellmanifest](docs/0.6/Wellmanifest.md)
- [WebRTC i ciągłość 0.7](docs/0.7/WebRTC.md) · [przykłady lokalne](examples/webrtc/)
- [Zestaw Studio 0.5](START-05.md) · [API i protokoły](START-04.md) · [Atlas](atlas/PROJECTS.md) · [pochodzenie fragmentów](atlas/subactor-sources.json)
- [Plan na PC](TODO-PC.md) · [historyczna lista luk](docs/GAPS.md) · [licencje składników](duplex/licenses/) · [Atlas Agent](vendor/atlas_agent/README.md)

Dokumentacja 0.5–0.7 opisuje wcześniejsze etapy z ich ograniczeniami i proponowanymi wersjami. Przykładowe nazwy obrazu i ścieżki dawnych archiwów nie obowiązują dla 0.8. Adres startowy i komendy dla bieżącego wydania są na tej stronie. Definicje OpenAPI 0.5 mają charakter historyczny. Bieżące generuje Studio pod /openapi.json.
