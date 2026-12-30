# Kwalifikacja na lokalnym PC

Pierwszy przebieg wykonaj według [README](../../README.md). Używaj zaufanego środowiska. Oddziel próbę automatyczną od rzeczywistej kamery. Test automatyczny uruchamia Chromium w kontenerze oraz drugi proces Chromium sprawdzający widoczność pulpitu przez noVNC. Interakcje kontrolne wykonuje Playwright w pierwszej przeglądarce. Nie bada fizycznej klawiatury, głośników ani synchronizacji audio noVNC.

## Testy i kryteria

| Priorytet | Próba | Oczekiwany dowód |
|---|---|---|
| P0 | python3 -m tools.compose010 | Kod 0, odczyt framebuffer noVNC, oba kierunki sygnału testowego 0.9, brak zapisu zasłoniętej karty, odczyt po utracie ACK, dwa spójne zdarzenia po odtworzeniu Studio. |
| P0 | lab/media_test.py w tym samym przebiegu | PDF i PNG dają 1280.00 PLN. W jednej sesji rosną liczniki wideo i audio, widać 1280 w OCR, informację HOG i przynajmniej jedno oczekiwane słowo. Domknięcie i czyszczenie działają. Ten próg sprawdza przepływ, nie jakość języka. |
| P0 | Panel hosta, pusty pokój, własne nagranie | Przed kliknięciem brak wejścia. Po odmowie, odłączeniu lub zakończeniu urządzenie zwolnione. Brak starej klatki lub starej transkrypcji po ponownym starcie. Odczyt pliku podczas mówienia nie blokuje licznika. |
| P0 | Przerwanie i przeciążenie | Przerwij kanał STT, wstrzymaj odpowiedź, odłącz kamerę, wywołaj dwa odczyty. Oczekuj jawnego błędu lub BUSY, brak final dla niekompletnego audio. Sprawdź, czy stare dane nie wracają po wyczyszczeniu. |
| P1 | 30 uzgodnionych próbek na rodzaj, oddzielne osoby i układy dokumentów do testu | Zapisz liczbę błędnych i nieznanych pól, CER dla tekstu i WER dla wypowiedzi. Oddziel odczyt cyfr i kwot. Dla HOG porównaj wskazania z liczbą ręcznie oznaczonych pełnych sylwetek i próbami bez osób. |
| P1 | Obciążenie z OCR i mową jednocześnie, także po rozgrzaniu | Zapisz wersje, CPU, RSS, RAM, liczbę opuszczonych klatek, opóźnienie powrotu partial/final oraz OCR p50/p95. Przy wolnym CPU najpierw wyłącz HOG i porównaj ten sam zestaw. W razie opóźnienia pozostaw wynik UNKNOWN. |
| P1 | Łańcuch dostaw | Przypnij zweryfikowany SHA-256 modelu Vosk, digest bazowych obrazów i dokładne wersje multimediów po pierwszym udanym teście. Sprawdź licencje przed dystrybucją obrazów. Zaktualizuj klienta testowego Starlette po sprawdzeniu zgodności httpx2. |
| P2 | Integracja z Registry | Przed jakimkolwiek eksportem opracuj redakcję, zgodę i ograniczony schemat odniesień do dowodu. Osobna recenzja człowieka i kontrola rewizji. Surowe media pozostają poza dziennikiem. |

Wyniki porównuj na tym samym zestawie, sprzęcie i wersji modeli. Dla dialogu rzeczywistego zanotuj błędne liczby, czas korekty i czas ręcznego odbioru. Pomiń niepotrzebne dane osobowe. Tryb zdalny i automatyczny fallback nie są włączone.

## Powtórzenie próby Atlasu

Na Linuxie z Pythonem 3.11+, Pillow, Tesseract, Popplerem, FFmpeg z VP8 i Opus oraz Node 18+ uruchom w katalogu wydania poniższe polecenie. Skrypt wymaga dokładnego pełnego ZIP, sprawdza jego SHA-256 i wypisuje zbiorcze liczniki. Wejście historycznej delty ma inny skrót.

~~~bash
DUPLEX_OCR_LANG=eng python3 -m tools.replay_atlas010 /sciezka/Scope-Ecosystem-Atlas-r6.82-full-20261230-095004Z.zip
~~~

Do powtórki z językiem polskim zainstaluj polskie dane Tesseract i ustaw DUPLEX_OCR_LANG=pol+eng. Odnotuj oba wyniki oddzielnie. Brak powiązania semantycznego między parami PDF i WAV, zostały zestawione w kolejności plików jako równoległe wejścia.

## Diagnostyka

Jeśli port jest zajęty, zakończ poprzednią próbę we własnym projekcie. Jeśli nie działa Vosk, sprawdź komunikat budowania, dostępność wag i zgodność sum. Jeśli po utracie kamery odczyt nie wraca, sprawdź panel hosta, zgody oraz stabilność oświetlenia. Przy braku słów z próbki nie oznaczaj całego toru jako PASS. Do diagnozy użyj polecenia poniżej wyłącznie na lokalnych próbkach bez danych poufnych.

~~~bash
docker compose -f compose.lab.yaml -f compose.media.yaml logs --tail 100 studio desktop
~~~
