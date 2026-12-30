# Subactor Duplex 0.9.0

Lokalne laboratorium WebRTC z pulpitem noVNC, równoczesnym obrazem i dwukierunkowym audio oraz sprawdzaniem dziennika Registry. Projekt do dalszego rozwijania w subactor/duplex. Testy korzystają z wygenerowanych kart, figur i dwóch niesłyszalnych na pulpicie sygnałów pomiarowych.

**Zakres 0.9** obejmuje odczyt czterech cyfr z wyznaczonego pola dokumentu, klasyfikację koloru i liczenie narysowanych sylwetek. Analiza korzysta z pikseli po dekodowaniu WebRTC. Wyniki dla materiału z kamery, ogólnego OCR, ludzi w nagraniu, mowy i semantyki dokumentów pozostają nieznane. Aplikacja nie identyfikuje osób. Nie ma podłączonych modeli ani wykonawców.

## 1. Uruchom pulpit testowy

Rozpakuj ZIP. Wszystkie polecenia wykonuj z katalogu subactor-duplex-0.9.0. Potrzebny jest Docker z Compose v2.24 lub nowszym, kontenerami Linux i wolnymi portami 6080 oraz 8045. Pierwsze budowanie pobiera obrazy oraz zależności Debiana i Pythona. Zarezerwuj orientacyjnie 4 GB RAM dla Dockera, minimum 2 rdzenie i zapas miejsca na obrazy. Te wartości są założeniem do pierwszej próby.

~~~bash
docker compose -f compose.lab.yaml config -q
docker compose -f compose.lab.yaml up --build -d
docker compose -f compose.lab.yaml ps
~~~

Kiedy oba kontenery są zdrowe, otwórz **[pulpit noVNC](http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale)**. Alternatywny [bezpośredni panel](http://127.0.0.1:8045/studio/live) uruchamia WebRTC w przeglądarce hosta. Do próby w całości w Dockerze wybierz noVNC. Oba widoki korzystają z tej samej historii, dlatego do zapisu używaj jednego.

1. Wybierz **Połącz**. Poczekaj na rosnący licznik klatek, 620 Hz i 1130 Hz oraz komunikat „AV zgodne”. Sygnały są mierzone po stronie odbierającej. noVNC przesyła obraz pulpitu i sterowanie. Nie usłyszysz sygnałów na komputerze.
2. Przełącz sceny A, B i X według tabeli. Pozostaw każdą na kilka sekund. X powinna zablokować zapis, także gdy audio działa poprawnie.
3. Wróć do B, zaznacz **Pomiń ACK** i wybierz **Zapisz odczyt**. Poczekaj na UNKNOWN. Odznacz pomijanie i wybierz **Ponów zapis**. Licznik ma wzrosnąć o jeden. Sprawdź zapis w sekcji „Dowód i kursor”.
4. Powtórz próbę z A, tym razem po pominięciu ACK wybierz **Przerwij i wznów**. Powstanie nowa para połączeń. Klient odczyta brakujące zdarzenie z dotychczasowego strumienia. Po **Zakończ** zapis jest wyłączony. Sesja ma też limit pięciu minut.

| Scena | Numer | Kolor | Liczba figur | Przy równoczesnym audio |
|---|---|---|---|---|
| A | 1280 | Bursztyn | 1 | Zapisywalny odczyt po trzech zgodnych klatkach |
| B | 1820 | Fiolet | 2 | Zapisywalny odczyt po trzech zgodnych klatkach |
| X | Zasłonięty | — | — | UNKNOWN i blokada zapisu |

Zatrzymanie pozostawia nazwany wolumen. Przed kolejnym trybem zwolnij oba porty.

~~~bash
docker compose -f compose.lab.yaml down
~~~

## 2. Automatyczna kwalifikacja Docker

Najpełniejszą próbę uruchamia jedno polecenie. Skrypt sterujący wymaga wyłącznie Pythona 3.11+ na hoście i Docker Compose. Same testy kodu, przeglądarek i mediów wykonują się w kontenerach. Windows obsługuje odpowiednik py -3.12 -m tools.compose09.

~~~bash
python3 -m tools.verify09
python3 -m tools.compose09
~~~

Skrypt tworzy unikalny projekt, wykonuje regresję, buduje laboratorium i sprawdza widoczny Chromium, drugi klient noVNC, obraz, audio, kanały, ukrytą cyfrę, pominięty ACK, duplikat, wznowienie oraz odświeżenie. Dalej odtwarza sam kontener Studio i niezależnie sprawdza z hosta cały dwuelementowy łańcuch na wolumenie. Na końcu zatrzymuje wyłącznie swój projekt. Zostawia nazwany wolumen testowy, którego nazwę wypisuje. Nie usuwa innych zasobów.

### Wariant bez Pythona na hoście

Użyj nowej nazwy projektu dla każdej próby. Ten wariant kończy się po sprawdzeniu przeładowania strony. Dodatkowe odtworzenie kontenera i niezależną kontrolę wolumenu wykonuje skrypt powyżej.

~~~bash
docker compose -f compose.tests.yaml run --build --rm tests
docker compose -p av09test1 -f compose.lab.yaml -f compose.verify.yaml up --build --abort-on-container-exit --exit-code-from desktop
docker compose -p av09test1 -f compose.lab.yaml -f compose.verify.yaml down
~~~

Oczekiwany końcowy komunikat testu pulpitu to PASS desktop integration. W razie błędu sprawdź logi przed usunięciem kontenerów. W środowisku przygotowania archiwum Docker nie był dostępny. Wyniki rzeczywistej integracji należy dopiero odnotować.

## 3. Tylko Studio

~~~bash
docker compose up --build -d
~~~

Wariant podstawowy na [8045](http://127.0.0.1:8045/) pozostawia przeglądarkę na hoście. Pulpit noVNC włącza wyłącznie compose.lab.yaml. Warianty mają osobne projekty, lecz ten sam port Studio. Przed zmianą wariantu zatrzymaj poprzedni.

## 4. Mapa paczki

- [Raport i ograniczenia 0.9](reports/RESULTS-09.md) · [szczegóły protokołu, źródła i luki](docs/0.9/TESTY.md) · [zmiany](CHANGELOG.md)
- [Przykłady 0.8 i środowisko programistyczne](START-08.md) · [WebRTC 0.7](docs/0.7/WebRTC.md) · [dobór modeli 0.6](docs/0.6/Registry-Studio.md) · [Wellmanifest](docs/0.6/Wellmanifest.md)
- [Indeks 116 projektów](atlas/PROJECTS.md) · [źródła Subactor](atlas/subactor-sources.json) · [walidator Atlas Agent](vendor/atlas_agent/README.md) · [TODO na PC](TODO-PC.md)

Paczka jest przeznaczona do izolowanego testu jednego użytkownika. Nie udostępniaj portów poza localhost. Nie ma uwierzytelnienia VNC ani szyfrowania bazy. Przeglądarka testowa nie ma dostępu do kamery ani mikrofonu. Nie wpisuj prywatnych danych w pulpicie laboratoryjnym.
