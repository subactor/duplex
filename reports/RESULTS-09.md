# Wyniki kwalifikacji źródeł 0.9.0

Stan laboratorium w chwili przygotowania. Bazą jest subactor-duplex-0.8.0.zip, 307 wpisów, SHA-256 5c636244905f1efc2c0b2ce69f749ec61c60475028cd4b832db76aeef18e4026. Zweryfikowano ZIP i jego manifest. Dziedziczone raporty 0.5–0.8 opisują wcześniejsze wersje.

| Zakres wykonany w środowisku przygotowania | Wynik |
|---|---|
| Kontrakt aplikacji i pamięciowy SQLite | PASS. Ponowienie, konflikt ID, konflikt rewizji, awaria przed wynikiem w starym profilu, odtworzenie obrazu SQLite, nieprawidłowe typy i pola, 6 wariantów uszkodzenia, cofnięcie historii, odczyt 66 zdarzeń w dwóch stronach i kontrola przypiętej rewizji. |
| ASGI bez uruchamiania serwera | PASS. Zasoby UI, blokada urządzeń i obcego origin, typ danych, odmowa dla X, odbiór i ponowienie zapisu oraz kontrola kursora. |
| JavaScript na atrapach | PASS. Po utracie ACK klient odnalazł wpis po ponownym otwarciu, odrzucił zmienioną treść i zatrzymał się po cofnięciu historii. |
| Analiza danych | PASS. 36 syntetycznych wariantów pikseli, pusta klatka i 8 prób widma. Obraz w testach rysuje prosty bufor bez fontów. |
| Rzeczywiste kodeki FFmpeg 7.1.6 | PASS. Po kompresji i dekompresji VP8 15/15 klatek dało poprawny wynik, w tym 5 świadomych odmów. Dla Opus odtworzono 620 i 1130 Hz, po trzy okna na każdy sygnał. Próby kodeków były osobne, bez RTP. |
| Integracja plików | PASS. Składnia Pythona i kodu klienta, cztery dokumenty Compose wobec zapisanego schematu. Kontrola wpisów, CRC i manifestu ZIP. |

Testy Pythona wywołano bezpośrednio w pamięci. Zasoby pakietu odczytywano z bajtów archiwum. Nie są to wyniki pełnego uruchomienia pytest ani pomiarów sprzętu użytkownika.

**NOT_RUN** obejmuje docker compose config z rzeczywistym scaleniem plików, budowę i uruchomienie obrazów, pełny pytest, sesję Xvfb/noVNC, równoczesny strumień w Chromium, WebRTC ICE/DTLS/SCTP/RTP, fizyczny restart kontenera, kamerę, mikrofon, LAN, TURN, zdalne API, modele i analizę nagrań rzeczywistych osób. Docker CLI nie był dostępny. Archiwum zawiera testy do wykonania na PC. Formalny odbiór pozostaje otwarty.
