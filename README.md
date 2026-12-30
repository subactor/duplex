# Subactor Duplex 0.11.0

**Sprawdź jednocześnie obraz, odczyt dokumentu i polską mowę.** Panel pokazuje, czy naprawdę docierają nowe klatki, czy płynie dźwięk oraz ile okien czeka na rozpoznanie. Po przerwaniu obrazu usuwa stary odczyt. Przy domknięciu mowy wysyła również końcówkę niepełnego okna.

**Stan kwalifikacji częściowy.** W [raporcie](reports/RESULTS-011.md) rozdzielono wykonane testy kodu i kodeków od prób wymagających Dockera, noVNC, Chromium, wag Vosk PL i urządzeń. Brakuje potwierdzenia pełnego uruchomienia. To lokalne laboratorium do ręcznej oceny. Nie ma połączenia z wykonawcą zadań.

## 1. Sprawdź wydanie

Rozpakuj ZIP i wejdź do katalogu subactor-duplex-0.11.0. Potrzebne są Python 3.11+, Docker z kontenerami Linux, Compose v2.24+ i wolne porty 6080 oraz 8045. Pierwsze budowanie pobiera obrazy, zależności i wagi. Przygotuj zapas zasobów powyżej limitów 2 CPU i 2 GiB dla każdego z dwóch kontenerów. To limity konfiguracji. Nie zmierzono budżetu na Twoim komputerze.

~~~bash
python3 -m tools.verify011
python3 -m tools.compose011 --report wynik-011.json
~~~

Pod Windows można użyć `py -3` zamiast `python3`. Przy powtórzeniu wybierz świeżą nazwę raportu. Pierwsze polecenie sprawdza pliki przed ich edycją. Drugie tworzy osobny projekt Compose, buduje obrazy, wykonuje testy Pythona i Node, uruchamia polski Vosk na próbce, pulpit noVNC i pętlę WebRTC w Chromium. Sprawdza też ponowny odczyt historii po odtworzeniu kontenera. Kończy testowy projekt, zostawiając odizolowany wolumen z dziennikiem syntetycznym. Raport nie zawiera transkrypcji ani obrazu.

Wymagaj jednocześnie kodu wyjścia 0 i `PASS_LAB`. `INCOMPLETE` oznacza przerwanie. `NOT_RUN` oznacza brak wyniku danego etapu. Próba automatyczna nie obejmuje fizycznych urządzeń.

## 2. Uruchom pulpit noVNC

~~~bash
docker compose -f compose.lab.yaml -f compose.media.yaml config -q
docker compose -f compose.lab.yaml -f compose.media.yaml up --build -d
docker compose -f compose.lab.yaml -f compose.media.yaml ps
~~~

Otwórz [pulpit noVNC](http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale). Każda próba dotyczy jednej sesji lokalnej.

1. Kliknij **Uruchom próbkę**. Wideo pokazuje kartę 1280/2026, a syntetyczny głos po polsku jest kierowany do rozpoznawania. Odtwarzanie w przeglądarce jest wyciszone, by uniknąć sprzężenia.
2. Poczekaj na dwa zgodne odczyty kwoty 1280.00 PLN. Wybierz **Test PDF** podczas rozmowy. Sprawdź licznik pakietów, czas odpowiedzi i odczyt pliku.
3. Kliknij **Wstrzymaj obraz próbki**. Tekst z kadru powinien zniknąć, a licznik okien mowy nadal rosnąć. Kliknij **Wznów obraz próbki** i sprawdź świeży odczyt.
4. Wybierz **Domknij mowę**, zaczekaj na „Zakończono”, potem **Zatrzymaj** i **Wyczyść wyniki**. Wymuszone zatrzymanie przerywa strumień i usuwa widok.

## 3. Kamera i mikrofon komputera

Zatrzymaj próbkę w noVNC. Otwórz [panel w przeglądarce komputera](http://127.0.0.1:8045/studio/media) w aktualnym Chromium. noVNC przesyła pulpit kontenera. Kamera i mikrofon komputera są dostępne w zewnętrznej przeglądarce po wyraźnej zgodzie.

- Używaj urządzeń za zgodą osób w zasięgu. Zaznacz **Kamera** i **Mikrofon**, opcjonalnie **OCR stabilnego obrazu** lub **Szacuj sylwetki**. Kliknij **Włącz wybrane** i potwierdź dostęp w przeglądarce.
- Pokaż czytelny dokument i podyktuj kilka zdań z cyframi. Obserwuj ostrzeżenia o świetle, ruchu i przesterowaniu. Dwa identyczne odczyty nadal wymagają sprawdzenia. Ocena Vosk nie jest gwarancją poprawności.
- Do analizy pliku wybierz PNG, JPEG albo PDF do 6 MiB. Cały plik trafia do lokalnego kontenera. Z PDF wybierasz jedną stronę 1–30. Kliknij **Prześlij i odczytaj**.
- Po utracie rozpoznawania mowy sprawdź komunikat i stan mikrofonu. W razie potrzeby rozpocznij nową sesję. Brakująca wypowiedź wymaga powtórzenia. Sesja ma limit pięciu minut.

Panel działa wyłącznie w lokalnym laboratorium na zaufanym komputerze. Zachowaj mapowania na 127.0.0.1. noVNC jest bez hasła i TLS. Nie udostępniaj portów poza hostem. Używaj własnych materiałów bez wrażliwych treści. Brak automatycznej wysyłki do zewnętrznego API lub zapisu mediów w Registry.

## 4. Zamknij laboratorium

~~~bash
docker compose -f compose.lab.yaml -f compose.media.yaml down
~~~

[Interfejs i dalsza kwalifikacja](docs/0.11/LIVE.md) · [Raport](reports/RESULTS-011.md) · [Zmiany](CHANGELOG.md). Podstawowy plik compose.yaml uruchamia Studio z wyłączonymi mediami. Wcześniejsze instrukcje w START-010.md oraz docs/0.6–0.10 dokumentują wcześniejsze wersje.

## Licencja

Kod projektu: [Apache-2.0](LICENSE). Komponenty zewnętrzne i modele w obrazach zachowują własne licencje, na przykład Poppler jest na GPL.
