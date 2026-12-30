# Weryfikacja 0.8.0

Baza to DSL-LM-Registry-Duplex-v0.5.0-Atlas-r6.82-095004Z.zip o SHA-256 a6f4775c3141fe7e47363e7105dda53d7edd907c758d0e636213e739eafd9e1f. Pierwotne pliki wyników w tym katalogu dokumentują poprzednie wersje. Do wydania nie dołączono dawnego koła dystrybucyjnego. Zapis 07-check.txt pochodzi z poprzedniej próby.

## Próby w pamięci

- PASS • zgodność 116 par z recenzjami i backlogami osobno dla pełnego Atlasu oraz delty 095004Z. 256 zadań, 564 kryteria, 39 brakujących SHA. Nie wykonano integracji 116 usług.
- PASS • 7 funkcji z test_rtc08.py wykonanych bezpośrednio na modułach 0.8 załadowanych z pamięci. Pliki pakietu wskazywał czytnik pamięciowy. ASGI działało przez transport httpx w procesie. Sprawdzono niewłaściwy typ i wersję, rozbieżność identyfikatora, blokadę obcego origin, pełną kolejkę, uszkodzony wpis, utratę ACK, ponowienie i kursor. Sprawdzono także odtworzenie obrazu SQLite po wyniku i po przerwaniu przed utrwaleniem.
- PASS • 14 dokumentów sesji przy użyciu walidatora i schematu Atlas Agent v2. Walidator działał na oryginalnej treści schematu przekazanej z pamięci. Brak skutków wykonawczych.
- PASS • 16 przypadków funkcji sugestii trasy 0.8 oraz odtworzenie 22 symulacji tras 0.6 i 3 dokumentów po 40 000 B. Brak uruchamiania modeli. 269 B jest rozmiarem wycinka dla polskiej próbki. Rozmiar koperty i narzut transportu są dodatkowe.
- PASS • Node.js sprawdził reguły obu kanałów, nieznane role, bufor, kolejność i TTL. Dodatkowo kompletna logika strony przeszła próbę na atrapach DOM, ścieżek, WebRTC i HTTP, w tym brak zapisu przed kliknięciem, pominięcie ACK, ponowienie i zamknięcie.
- PASS • sprawdzenie składni Pythona i zgodności compose.yaml z dołączonym schematem. Sprawdzenie ZIP obejmuje odczyt każdego wpisu, kontrolę CRC, unikalność nazw i zgodność skrótów z manifestem.

## Pozostaje NOT_RUN

Pełny pytest obejmujący zapisy na dysk i serwery, budowanie nowego obrazu, docker compose up, uruchomienie z wolumenu po restarcie i test rzeczywistej przeglądarki. Nie badano ICE, DTLS, SCTP, RTP, TURN, LAN, LiveKit, prawdziwego audio i kamery, modułów głosowych, cen, wydajności GPU ani zdalnego API. Nie potwierdzono publikacji, działania całego systemu ani niezależnego odbioru. Zakres autoryzacji pozostał bez zmian.
