# Architektura i ryzyka 0.9

## Co gdzie działa

Przeglądarka użytkownika łączy się z websockify na 127.0.0.1:6080. noVNC renderuje pulpit Xvfb, na którym działa Chromium. x11vnc nasłuchuje wewnętrznie na 5900. Studio i pulpit dzielą przestrzeń sieciową. Połączenie HTTP z rejestrem używa 127.0.0.1:8045. Brak montowania Docker socket, katalogu domowego i urządzeń hosta. Dane laboratorium trafiają do osobnego wolumenu Studio. Obraz pulpitu ma tymczasowy profil. Otwarcie nowej sesji pustego pulpitu musi zacząć się od odczytu serwera.

Dwa RTCPeerConnection w tej samej karcie wymieniają SDP i ICE w pamięci, bez zewnętrznego STUN/TURN. Obraz idzie od A do B, sygnały audio w obie strony. Nie ma walidacji sieci rozległej. Kanał registry.v1 jest uporządkowany i używa retransmisji. Drugi kanał preview.v1 korzysta z maxRetransmits=0. Oba wymagają duplex.v1. Kod wykorzystuje RTCPolicy z 0.8. Nie ma przejścia na obsługę poleceń voice.

Źródło tworzy kartę 800 × 400 z częstotliwością około 12 klatek/s. Odbiornik czyta piksele elementu wideo przez requestVideoFrameCallback. Zlicza segmenty cyfr i sprawdza spójność przekrojów narysowanych głów, ramion i nóg. Porównanie ze wzorcem występuje dopiero po analizie. Odczyt niekompletny pozostaje UNKNOWN. Stała geometria jest kontrolą regresji kodeków. Dla dowolnego dokumentu potrzebna będzie niezależna kwalifikacja OCR i detektora obiektów.

Odbiorniki audio korzystają z AudioContext i FFT o rozmiarze 2048. Warunki robocze obejmują tolerancję 35 Hz, próg −60 dB i postęp wszystkich trzech liczników w ostatnich 1900 ms. Ścieżki są wyciszone na wyjściu. Odbiornik usuwa spóźnione podpowiedzi po 400 ms. Warunkiem zapisu są co najmniej trzy zgodne próbki, odczyt obrazu młodszy niż 550 ms, aktualne sygnały i otwarty kanał danych. Progi dotyczą lokalnej próby, bez kwalifikacji urządzeń.

## Integralność

- GET /studio/live/events zwraca stronę do 64 zdarzeń. Podaj after i anchor, czyli sekwencję i skrót ostatniego potwierdzonego zdarzenia. Początek ma kursor zero i 64 zera. Każdy odczyt sprawdza spójność historii i jej końca w SQLite.
- POST /studio/live/record przyjmuje wyłącznie application/json z zamkniętym schematem subactor.duplex/av-observation/v1. Dozwolone pola i warianty określa studio/live.py oraz studio/live-profile.json. Nie ma treści audio, klatek, tożsamości ludzi ani adresów do wykonania. Niezgodność profilu lub kursora skutkuje 409, niepotwierdzone pola 422, limit dziennika 429.
- Aplikacja zapisuje lokalnie w przeglądarce tylko jeden oczekujący dokument przy jawnym żądaniu zapisu. Brak miejsca, odmowa localStorage albo konflikt innej karty zatrzymują postęp. Po restarcie odczyt sprawdza skróty i odnajduje identyczną wiadomość. Jeśli jej nie ma i kursor nadal pasuje, można ponowić ręcznie. Ponowienie dotyczy oryginalnego pomiaru, nie bieżącej klatki.
- SQLite zapisuje zdarzenie i końcowy skrót w jednej transakcji. Limit to 4096 wpisów na strumień. Identyczny klucz i treść zachowują jeden wpis. Inna treść z tym samym ID powoduje konflikt. Pole verified jest zawsze fałszywe. Hash obejmuje deterministyczny JSON zamkniętego podzbioru ASCII i liczb całkowitych. Nie zakłada się ogólnej zgodności z JCS.
- Skrót chroni przed przypadkową zmianą przy znanym punkcie odniesienia. Dostęp do całej bazy i do lokalnej kopii kursora pozwala zmienić oba stany. Nie ma zewnętrznego zaufanego rejestru ani potwierdzenia tożsamości klienta. Klient znający schemat może przesłać syntetyczne wartości. Potwierdzenie RECORDED dotyczy zapisu, bez dowodu rzeczywistej transmisji.
- Narzędzie tools.compose09 odczytuje końcówkę po ponownym utworzeniu kontenera, porównuje z wynikiem z osobnego procesu i przelicza cały łańcuch testowy. Uruchamiaj na lokalnym Dockerze i wolnych portach. Nie trzeba udostępniać gniazda Dockera kontenerom.

## Kolejność dalszych prób

| Priorytet | Luka i właściciel | Odbiór |
|---|---|---|
| P0 | D19 · lab i Docker | Zbudować obrazy, wykonać pełny skrypt i zanotować CPU, RAM, wersje, wynik w każdym środowisku. Przypiąć sprawdzone obrazy digestami. |
| P0 | D01, D05 · Registry | Niezależny punkt odniesienia, odcięcie zasilania w środowisku testowym, trwałość po odtworzeniu i kontrola przestrzeni. |
| P0 | D03, D20 · Atlas Agent | Zatwierdzony profil kamery, zgody na zapis i analizę oraz niezależna tożsamość. Do tego czasu wyłącznie próbki. |
| P1 | D07, D10, D11 · ifURI i uriwebrtc | Dwa urządzenia, TURN, zanik jednego kierunku audio, jitter, utrata pakietów, roaming i ponowna negocjacja. Pomiary błędów, p95 i kosztu CPU. |
| P1 | D12, D14, D15 · DSLLM | Test dokumentów spoza szablonu, zmiany oświetlenia i kadru, język polski, WER, jakość pól, błędne podpowiedzi, niepewność i odbiór przez drugą osobę. |

## Diagnozowanie próby

Przy pustym pulpicie odczytaj docker compose -f compose.lab.yaml logs desktop studio. Sprawdź stan obrazu, dostępność 6080, połączenie WebSocket w noVNC i czy instancja działa w trybie interaktywnym. Przy braku audio sprawdź osobno obie częstotliwości i postęp pakietów. Przy nieruchomym obrazie sprawdź licznik framesDecoded. Przy konflikcie Registry zachowaj dane, odczytaj historię i porównaj kursor. Nie usuwaj wolumenu ani nie nadpisuj kursora, aby uzyskać zielony wynik.

Źródła projektu obejmują Atlas r6.82-095004Z, [użyte fragmenty Subactor](../../atlas/subactor-sources.json), [walidator Atlas Agent](../../vendor/atlas_agent/README.md), [noVNC 1.3](https://github.com/novnc/noVNC/tree/v1.3.0), [WebRTC](https://www.w3.org/TR/webrtc/), [Web Audio](https://www.w3.org/TR/webaudio/), [Compose](https://docs.docker.com/reference/compose-file/). Przeglądarka i pakiety obrazu są zależnościami instalowanymi w czasie budowy. Rzeczywista wersja klienta noVNC zależy od repozytorium Debiana.
