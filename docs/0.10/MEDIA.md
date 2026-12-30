# Media 0.10 • przepływ i ograniczenia

## Topologia

~~~text
urządzenia po zgodzie lub próbka w Chromium
    → nadajnik WebRTC ⇄ odbiornik WebRTC w tej samej karcie
      ├─ video → canvas → zmiana jasności i ruch → opcjonalne JPEG do OCR / HOG
      └─ audio → AudioWorklet → PCM → lokalny WebSocket → Vosk PL → widok
wybrany plik → lokalny HTTP → warstwa tekstowa PDF lub OCR → widok
pulpit testowy → Xvfb → x11vnc → websockify → noVNC
Registry → oddzielne reguły i historia demonstracyjna /studio/live
~~~

Dwa obiekty RTCPeerConnection używają lokalnej wymiany SDP bez usług ICE innych firm. Media są analizowane po odebraniu i dekodowaniu. Serwer odbiera wybrane klatki i okna PCM. Zdalny rozmówca, zestawianie przez NAT, TURN, transkrypcja zdalna, rozmowa z LLM i sterowanie urządzeniami nie należą do tego profilu. Sieć wewnętrzna Compose i mapowania na loopback ograniczają ekspozycję. Kontenery współdzielą przestrzeń sieciową. Pulpit nie dostaje gniazda Dockera ani urządzeń hosta.

## Plik i kadr

`POST /studio/media/analyze?page=1` przyjmuje bajty pliku. Klient podaje Origin zgodny z lokalnym Host, Content-Type, X-Duplex-Consent o wartości once i X-Duplex-Input według tabeli. To ograniczenie dla klienta przeglądarkowego. Nie zapewnia uwierzytelnienia użytkownika.

| Wartość wejścia | Typ, rozmiar | Wynik |
|---|---|---|
| document | PDF, JPEG, PNG do 6 MiB | subactor.duplex/document-read/v1 |
| camera | JPEG do 1 MiB | subactor.duplex/document-read/v1 |
| silhouettes | JPEG do 1 MiB | subactor.duplex/regions/v1 |

Dla PDF klient przesyła cały plik i wybiera jedną stronę 1–30. Poppler próbuje wydobyć tekst. Poniżej 24 znaków alfanumerycznych przechodzimy do rasteryzacji i Tesseract. W mieszanym dokumencie poprawna warstwa tekstowa może zasłonić treść skanu. Obrazy od 32 pikseli na krótszym boku, do 8000 na dłuższym i 16 mln pikseli ogółem. Wynik pokazuje do 30 000 znaków. Po przekroczeniu limitu stan UNKNOWN i brak proponowanych pól. Zaszyfrowane, błędne i zbyt duże materiały mogą zostać odrzucone. Obsługiwane są wybrane etykiety, daty i waluty, bez klasyfikacji prawnej czy rachunkowej. Zero, jeden lub kilka różnych odczytów pola daje odpowiednio UNKNOWN, CANDIDATE lub CONFLICT.

Kod HTTP 429 sygnalizuje zajęty lokalny analizator, 413 limit rozmiaru, 415 nieobsługiwany typ, 422 nieczytelny dokument, 503 brak silnika. Komendy Popplera i Tesseract działają na stdin/stdout z limitami czasu. Warstwa HTTP nie przyjmuje ścieżek, skryptów ani URL. Używaj zaufanych materiałów. Wielkość odpowiedzi podprocesu jest sprawdzana po jej pobraniu. Pozostaje potrzeba izolacji parserów przed szerszym wdrożeniem.

Widok co około 400 ms wylicza jasność i odsetek zmienionych punktów. Próbkowanie OCR i HOG uruchamia się najwyżej raz na 3 s. Klatka może zostać pominięta, gdy analiza trwa dłużej. Ruch, utrata obrazu, zmiana sesji i przekroczenie czasu ważności unieważniają starsze odczyty. HOG zgłasza liczbę możliwych sylwetek całej osoby. Zasłonięcie lub osoba siedząca mogą dać zero. Bez wykrywania tożsamości i śledzenia.

## Mowa

Kanał `ws://127.0.0.1:8045/studio/media/speech` negocjuje podprotokół `duplex.audio.v1`. Pierwszy dokument jest jawny.

~~~json
{"schema":"subactor.duplex/stt-open/v1","rate":16000,"format":"s16le-mono","consent":true,"epoch":1}
~~~

Po ready klient wysyła binarne wiadomości. Pierwsze 4 bajty to numer od 1 w porządku big endian. Kolejne 6400 bajtów zawiera 3200 próbek mono signed 16-bit little endian. Każde okno trwa 200 ms. To 32 020 B/s łącznie z numeracją, przed narzutem WebSocket i WebRTC. Identyfikator epoch odróżnia uruchomienia w obrębie karty. Nie służy do identyfikacji użytkownika. Przy nowym połączeniu nie odtwarzamy surowej mowy.

~~~json
{"schema":"subactor.duplex/stt/v1","epoch":1,"seq":1,"kind":"partial","text":"próba","verified":false,"execution_authority":false}
~~~

Klient rozróżnia zmienny partial, zamknięty segment i końcowy final. Przykład zamknięcia przez klienta poniżej.

~~~json
{"schema":"subactor.duplex/stt-close/v1","epoch":1}
~~~

Jeden aktywny odbiorca transkrypcji, do 300 s, klient kończy po przekroczeniu 12 okien w toku lub 32 000 B w buforze sieciowym. Serwer odrzuca złą długość i luki numeracji. Końcowy wynik wymaga domknięcia i zgodnych numerów. Niewysłana końcówka krótsza niż 200 ms może zniknąć. Odczekaj chwilę ciszy przed domknięciem. Po awarii traktuj niepotwierdzoną część jako UNKNOWN. Sam odbiór bajtów nie potwierdza treści.

## Prywatność i Registry

Przeglądarka trzyma wyniki w pamięci. Ścieżki mediów nie zapisują treści, klatek, dźwięku ani transkrypcji do bazy. Wyczyść wyniki usuwa widok i przerywa oczekiwanie. Rozpoczęty podproces może dokończyć obliczenie. To nie jest gwarancja bezpiecznego wymazania pamięci, cache systemu ani historii przeglądarki. Używaj własnych próbek i osobnego profilu. Lokalny test 0.9 nadal zapisuje wyłącznie swój syntetyczny dziennik. Porównanie skrótów chroni spójność względem zapamiętanego punktu odniesienia. Odbiór i decyzja wymagają oddzielnej kontroli. Treść dokumentu i rozpoznana mowa nie są dokumentami autoryzacji DSL.

## Źródła i zależności

- [WebRTC](https://www.w3.org/TR/webrtc/) i [Media Capture and Streams](https://www.w3.org/TR/mediacapture-streams/) opisują sesje i udostępnianie urządzeń. [noVNC](https://github.com/novnc/noVNC) pokazuje pulpit kontenera.
- [Poppler](https://poppler.freedesktop.org/) i [Tesseract](https://tesseract-ocr.github.io/tessdoc/) czytają PDF i obrazy. [OpenCV HOG](https://docs.opencv.org/4.x/d5/d33/structcv_1_1HOGDescriptor.html) daje hipotezy o sylwetkach.
- [Vosk](https://github.com/alphacep/vosk-api) 0.3.45 i [vosk-model-small-pl-0.22](https://alphacephei.com/vosk/models) pobierany przy budowaniu obrazu. [Katalog wag](https://alphacephei.com/vosk/models/model-list.json) podaje rozmiar i sumę MD5, wykorzystane do wykrywania błędów transferu. MD5 nie zapewnia autentyczności. Zalecane niezależne przypięcie SHA-256 przez DUPLEX_VOSK_SHA256. Budowanie zapisuje obliczony skrót w /opt/vosk/model.sha256. Do kwalifikacji zapisz pochodzenie, licencję i digest obrazu.
- [eSpeak NG](https://github.com/espeak-ng/espeak-ng) generuje testowy WAV. [FFmpeg](https://ffmpeg.org/) obsługuje wspólny test VP8 i Opus w obrazie testowym. Modele, binaria systemowe i materiały Atlasu są poza archiwum kodu.
