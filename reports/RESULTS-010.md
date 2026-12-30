# Wyniki kwalifikacji 0.10.0

**Stan ogólny PARTIAL.** Próby komponentów w pamięci na Linuxie z Pythonem 3.12, Node.js, Popplerem, Pillow, FFmpeg i Tesseract eng. W trybie tylko do odczytu kod z archiwum trafił do modułów w pamięci i wybranych funkcji testowych. Dołączenie wcześniej dostępnych zależności i Registry korzystało z lokalnej bazy projektu. Nie wykonano pełnego pytest w świeżym obrazie.

| Obszar | Wynik w zakresie próby | Co dokładnie sprawdzono |
|---|---|---|
| Atlas r6.82 pełny | PASS | Pierwsze strony 12/12 PDF miały tekst. Zrzut ekranu dał niepusty OCR. Brak ręcznej oceny kompletności tekstu. |
| Trzy testowe faktury onitok-com | PASS | Po rasteryzacji strony numer i kwota zgodziły się z warstwą tekstową w 3/3 parach. Ten sam oryginał, bez niezależnej próby skanów. |
| Obraz i audio jednocześnie | PASS offline | Trzy pary faktura i WAV z voice-capture-path → jeden WebM na parę z VP8 i Opus → pierwsza zdekodowana klatka JPEG i audio. OCR zgodny dla 6/6 pól. 12, 6 i 11 pełnych okien PCM, tyle samo co przed kodowaniem. Bez pomiaru synchronizacji ust i mowy. |
| Czas obliczeń | jedna próba | Tekst strony 25–44 ms, OCR JPEG po zdekodowaniu 327–411 ms. Czasy wyłącznie funkcji analizy, poza etapem sieci i kodeków. [Surowe liczniki](atlas-010.json). |
| Karta testowa | PASS | PNG, JPEG i obrazowy PDF dały zgodny numer, kwotę i datę. W osobnym teście po VP8 i Opus odzyskano kwotę i niezerowy dźwięk. |
| Lokalne API ASGI | PASS | Dwanaście PDF i JPEG w trybie camera. Bez zdarzeń w bazie i kolejce. Odrzucono m.in. obce Origin, brak deklaracji, zły format i za duży plik. |
| PCM i transmisja | PASS z atrapą rozpoznawania | Próby 44,1/48/96 kHz, klient i serwer. Numeracja, luki, duplikaty, obca sesja, zamknięcie i zbyt wczesny final. Opóźniona zgoda na kamerę zwolniła strumień. Spóźniony wynik dokumentu po anulowaniu został pominięty. |
| Zgodność i ciągłość | PASS w zakresie próby | 14 przypadków kontraktu atlas_agent, kontrola zakresu Atlasu i reguł doboru. Powtórzenie po utracie ACK, niepełny zapis, konflikt ID, limit, dryf Registry, uszkodzenie dziennika i cofnięcie względem kursora. Testy restartu w pamięci. |
| Konfiguracja | PASS statyczny | Walidacja plików Compose osobno według dołączonego schematu. Złożenie nakładek przez CLI nie zostało uruchomione. |
| Docker Compose, noVNC, WebRTC w Chromium | NOT_RUN | Brak Dockera, gniazda silnika i pulpitu noVNC. Brak wyniku uruchomienia kontenerów, Playwright i odtworzenia wolumenu na dysku. |
| Kamera, mikrofon, HOG, Vosk PL i OCR pol+eng | NOT_RUN | Brak urządzeń, wag, OpenCV i języka polskiego OCR w środowisku testowym. WER, CER, p95 opóźnienia i użycie RAM/CPU urządzenia docelowego są nieznane. |

Źródło testów to pełny Atlas r6.82-095004Z, skrót w [JSON](atlas-010.json). Dane źródłowe nie wchodzą do ZIP. Dokumenty są autentycznymi plikami projektu, w tym przykładowymi fakturami. Nagrania testowe wykorzystano do próby toru audio. Nie zweryfikowano ich transkrypcji. Próba nie daje podstaw do automatycznego zatwierdzania kwot, obecności osób ani wypowiedzi. Obserwacja techniczna nie zmienia statusu odbioru Atlasu.
