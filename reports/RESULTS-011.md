# Kwalifikacja Subactor Duplex 0.11.0

**Częściowa kwalifikacja komponentów.** Uruchomienie skryptu Compose zakończyło się na sprawdzeniu dostępności Dockera. [Raport wstępny](compose-011-preflight.json) dotyczy ścieżki kontenerowej. Poniższe wyniki uzyskano niezależnie od niej.

## Co sprawdzono

| Próba | Odczyt | Ograniczenie |
|---|---|---|
| Pliki z pełnego Atlasu r6.82-095004Z | Tekst na 12/12 pierwszych stron PDF. Jeden zrzut ekranu dał niepusty OCR. Numer i kwota zgodne w 3/3 parach PDF i raster. | Przykładowe faktury. Raster i tekst z jednego oryginału, bez zewnętrznego odbioru. |
| Jednoczesne VP8 i Opus w WebM | Trzy pary obrazu strony i WAV. Po dekodowaniu na trzech pierwszych klatkach test jakości zwrócił OK. Odczyt 6/6 sprawdzanych pól był zgodny z PDF. Czas samej analizy JPEG wyniósł 369–503 ms. | Test plikowy FFmpeg. Pary zestawione według kolejności w archiwum. Bez zdalnego rozmówcy i bez pomiaru opóźnienia kamery. |
| PCM z trzech ścieżek Opus | 29 pełnych okien przed domknięciem i 32 po domknięciu. Dodatkowe fragmenty zawierały 2319, 736 oraz 2729 próbek, razem 5784, czyli 361,5 ms próbek przy 16 kHz. | Czas nie obejmuje zer dodanych do ostatnich okien. W odzyskanych próbkach może być cisza. Nie mierzono liczby odzyskanych słów. |
| Klient i obsługa błędów | Zaliczono 9 skryptów Node, w tym 15 prób granicznych przy 44,1/48/96 kHz, usuwanie starej klatki, zgodne i zmienione pola, niezależną awarię STT, pomiar p50/p95, odrzucanie duplikatów i niepełnego final. | DOM, WebSocket i zegar w próbach klienta były symulowane. Testy kodeków korzystają z lokalnego FFmpeg. |
| ASGI i Python | 12 PDF i JPEG przez API, brak zapisów mediów w archiwum i dzienniku. Obsługa protokołu, błędnej zgody, limitów, WER i ocen, wymuszonej zajętości. Weryfikacja raportu odrzuciła próbę bez metryk oraz WER równy 1. | Podstawione rozpoznawanie i kontrolowane dane wejściowe w próbach protokołu. Test raportu podstawia wyjście Compose. |
| Ciągłość i zgodność | Testy cofnięcia dziennika, kursora, zmian rewizji, utraty odpowiedzi, powtórzeń i konfliktów. 14 prób atlas_agent, kontrola zakresu i reguły doboru. Walidacja plików Compose osobno względem schematu. | Restart symulowany w pamięci. Walidacja YAML nie zastępuje działania CLI i uruchomienia stosu. |

[Liczniki Atlasu i skrót źródła](atlas-011.json) • Linux, Python 3.12, Node.js, Pillow, Poppler, Tesseract eng i FFmpeg. Zawartość ZIP i wybrane testy zostały załadowane w pamięci, z dostępnymi lokalnie zależnościami i Registry. Nie wykonano pełnego pytest po czystej instalacji. Biblioteka Starlette sygnalizowała przyszłą zmianę klienta testowego httpx.

## Co pozostaje niepotwierdzone

Docker CLI i gniazdo silnika były niedostępne. Nie było noVNC, fizycznej kamery i mikrofonu, modułów Vosk i cv2 dla Pythona ani polskich danych Tesseract. Status NOT_RUN obejmuje budowanie obrazów, pełne testy Compose, Playwright w Chromium, prawdziwe połączenie WebRTC, HOG, Vosk PL i OCR pol+eng. Nie podajemy WER dla głosu użytkownika, wydajności na jego hoście ani gotowości produkcyjnej.

[Procedura testu](../README.md) · [Ograniczenia i plan kwalifikacji](../docs/0.11/LIVE.md)
