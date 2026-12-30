# Obraz i mowa w 0.11

## Ścieżki danych

Dwa obiekty RTCPeerConnection wymieniają media w jednej karcie, bez zewnętrznego sygnalizatora i serwera TURN. Na końcu odbiorczym wideo trafia do canvas, a Web Audio do AudioWorklet. Klatki wybrane do OCR lub HOG idą jako JPEG przez lokalne HTTP. Dźwięk trafia przez WebSocket duplex.audio.v1 do Vosk w lokalnym kontenerze. noVNC pokazuje pulpit testowej przeglądarki. Nie przenosi fizycznych urządzeń. Przykład rozdzielenia zewnętrznej przeglądarki i pulpitu wynika z materiału Atlasu `development/walidacja/r62-probes/voice-capture-path/README.md` oraz ścieżki HI w `native/hi/desktop/pcm-worklet.js`. Używamy też trzech WAV z `native/hi/proby` w teście odtworzeniowym. Brakuje dowodu natywnej interoperacyjności z HI i PageVM.

Zachowano [kontrakty HTTP i WebSocket z 0.10](../0.10/MEDIA.md). Poniższe parametry mają pierwszeństwo dla tej wersji.

| Sygnał | Interpretacja i reguła |
|---|---|
| Obraz | requestVideoFrameCallback potwierdza przedstawienie klatki. Alternatywnie klient śledzi wzrost framesDecoded. Po ponad 1,8 s bez nowej klatki widok oznacza przerwę i czyści hipotezę. Zegar odtwarzacza nie wystarcza. |
| Jakość | Próbka co 6 pikseli, dłuższy wymiar do 1440 px. Bardzo ciemny lub biały kadr, znikoma liczba krawędzi oraz zmiany ponad 12% punktów wstrzymują OCR. Dwa kolejne stabilne kadry otwierają możliwość odczytu. Limity są heurystyczne. |
| OCR | Odstęp co najmniej 1,7 s pomiędzy próbami analizy klatki. Jedna w toku. Spóźniony wynik po zmianie kadru jest pomijany. Dwa zgodne odczyty w czasie poniżej 5,5 s pokazują powtarzalność. Błąd systematyczny może powtórzyć się dwa razy. |
| HOG | Liczenie kandydatów na pełne sylwetki. Bez identyfikowania, śledzenia i wniosków o intencjach. Brak rozpoznania nie wyklucza obecności osoby. |
| PCM | 16 kHz, mono signed 16-bit LE, 3200 próbek na okno z numerem. Poziom poniżej −52 dBFS oznacza sygnał cichy. Co najmniej 16 próbek blisko amplitudy maksymalnej daje ostrzeżenie o przesterowaniu. Miernik mocy nie odróżnia mowy od hałasu. |
| Zamknięcie | Domknij mowę zatrzymuje lokalne źródło, przewiduje 250 ms na odtworzenie i prosi AudioWorklet o końcówkę. Ostatnie niepełne okno zawiera dopełnienie zerami. Dopiero po sygnale flushed klient prosi o final. Przy awarii transportu mogą nadal zginąć pakiety. |
| Przerwa | Po 2,4 s bez PCM wskaźnik zgłasza przerwę. Po 4,5 s od ostatniego okna lub 9,5 s bez pierwszego okna mikrofon zostaje odłączony. W sesji kamery z urządzeniami awaria usługi STT wyłącza dźwięk i czyści tekst. Niezgodny dokument protokołu, błąd całego WebRTC lub awaria próbki przerywają sesję. |
| Opóźnienia | p50/p95 biorą maksymalnie 100 ostatnich obserwacji. STT mierzy od wysyłki okna do powrotu partial albo segment, w tym również odpowiedzi pustych. OCR obejmuje utworzenie JPEG i ewentualny HOG. To nie jest pomiar opóźnienia od wypowiedzenia słowa ani synchronizacji ust i głosu. |
| Wiarygodność | Opcjonalne words i confidence przy segment oraz final agregują oceny Vosk. Brak kompletnych ocen daje null. Należy zmierzyć WER na oddzielonych nagraniach. Żadne z tych pól nie daje autoryzacji lub formalnego odbioru. |

## Odtworzenie i audyt

Skrypt `python3 -m tools.compose011 --report proba-1.json` sprawdza dostęp do Docker Compose, pięć konfiguracji w ich właściwych zestawach, testowy obraz, obraz Studio i pulpit. Osobny etap uruchamia `python -m studio.score011` w obrazie Studio na wygenerowanym pliku WAV. Mierzy czas inicjalizacji, czas rozpoznania okien i WER. Warunek WER < 1 oraz co najmniej jedno słowo to minimalna kontrola przepływu. Nie wystarcza do dopuszczenia modelu do obsługi dokumentów. Próba przeglądarki wymaga jednoczesnego obrazu i mowy, OCR, informacji HOG, poprawnej kwoty z PDF, zmian liczników podczas pauzy, nowego odczytu po wznowieniu i pełnej numeracji przy final. Playwright steruje wewnętrzną stroną, a drugi klient kontroluje połączenie noVNC. Ręczne sterowanie całym interfejsem przez noVNC wymaga dodatkowej próby.

Aby porównać polską wypowiedź z własną referencją, przygotuj w osobnym katalogu `proba` plik `glos.wav` do 60 s i 16 MiB oraz `wzorzec.txt` UTF-8. Użyj danych, do których masz zgodę. Po zbudowaniu obrazu uruchom w powłoce POSIX poniższe polecenie.

~~~bash
docker compose -f compose.lab.yaml -f compose.media.yaml run --rm --no-deps -v "$PWD/proba:/input:ro" --entrypoint python studio -m studio.score011 --wav /input/glos.wav --reference /input/wzorzec.txt
~~~

Skrypt usuwa interpunkcję, ujednolica wielkość liter, zachowuje polskie znaki i liczy odległość edycyjną słów podzieloną przez długość referencji. Zapis „2” i „dwa” pozostaje różny. Raport zawiera miary bez tekstu. To pomiar silnika lokalnego na pliku w tempie zbliżonym do rzeczywistego. Test na żywo wymaga osobnego pomiaru mikrofonu i efektów przeglądarki.

Do powtórki próby Atlasu na Linuxie wymagane są Python 3.11+, Pillow, Node 18+, FFmpeg z VP8 i Opus, Poppler i Tesseract. Archiwum Atlasu jest zewnętrznym wejściem o przypiętej sumie SHA-256.

~~~bash
DUPLEX_OCR_LANG=eng python3 -m tools.replay_atlas011 /sciezka/Scope-Ecosystem-Atlas-r6.82-full-20261230-095004Z.zip
~~~

## Dalsza kwalifikacja

1. **P0.** Zarchiwizuj świeży raport Compose i wersje obrazów na docelowym PC. Sprawdź niezależnie sumę wag Vosk przy pomocy DUPLEX_VOSK_SHA256. Przed dystrybucją przypnij wersje bibliotek i obrazów oraz sprawdź licencje.
2. **P0.** Sprawdź odmowę dostępu, odłączenie mikrofonu, utratę kamery, przerwanie strumienia, anulowanie ładowania i nową sesję. Potwierdź zgaszenie wskaźników urządzeń oraz brak starych wyników i treści w bazie.
3. **P1.** Porównaj wiele osób, odległości od mikrofonu, poziomy hałasu, obrót i ruch kartki. Użyj zestawu spoza strojenia, osobno mierząc WER, błędy nazw i liczb, trafienie pól, odsetek UNKNOWN, czas korekty i opóźnienie pierwszego poprawnego słowa. Zmierz CPU, RSS, zgubione klatki i godziny pracy operatora na tym samym sprzęcie.
4. **P1.** Zbadaj stabilność na dłuższych sesjach w seriach do 5 min, rzeczywistą synchronizację, zablokowaną kartę przeglądarki i obciążenie OCR podczas mowy. Analiza zdalnego uczestnika i pracy przez NAT pozostaje poza próbą. Rozszerzenie wymaga osobnej oceny prywatności.

Źródła techniczne obejmują [requestVideoFrameCallback](https://developer.mozilla.org/en-US/docs/Web/API/HTMLVideoElement/requestVideoFrameCallback), [statystyki WebRTC](https://www.w3.org/TR/webrtc-stats/), [AudioWorklet](https://www.w3.org/TR/webaudio/), [przykład Vosk](https://github.com/alphacep/vosk-api/blob/master/python/example/test_simple.py) i [modele Vosk](https://alphacephei.com/vosk/models).
