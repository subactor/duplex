# Subactor Duplex 0.10.0

**Lokalna analiza dokumentów, obrazu i polskiej mowy w jednym panelu.** Podczas sesji audio i wideo można odczytać stronę PDF, sfotografowaną fakturę lub zrzut ekranu. Wyniki służą do ręcznej oceny. Nie wydają poleceń, nie aktualizują Registry i nie nadają uprawnień.

**Stan wydania** • testy komponentów zaliczone w zakresie opisanym w [raporcie](reports/RESULTS-010.md). Docker Compose, noVNC, WebRTC w Chromium, fizyczne urządzenia, HOG i Vosk PL wymagają potwierdzenia na komputerze testowym. W archiwum są kod, konfiguracja, testy i generatory próbek. Pierwsze budowanie pobiera obrazy, pakiety i wagi.

## 1. Sprawdź całą instalację

Rozpakuj archiwum i przejdź do katalogu subactor-duplex-0.10.0. Użyj Dockera z kontenerami Linux, Compose v2.24+ i Pythona 3.11+. Porty 6080 i 8045 muszą być wolne. Studio i pulpit mają osobne limity po 2 GiB oraz po 2 CPU. Zapewnij zapas dla systemu, budowania i przeglądarki. To budżety konfiguracyjne. Brakuje pomiarów zużycia sprzętu docelowego.

~~~bash
python3 -m tools.verify010
python3 -m tools.compose010
~~~

Drugie polecenie sprawdza konfigurację, buduje obrazy, wykonuje testy Pythona i Node, otwiera pulpit w noVNC, sprawdza media w Chromium i odtwarza dziennik po odtworzeniu kontenera. Korzysta z próbek i osobnego projektu Compose. Kończy kontenery i zostawia izolowany wolumen testowy z dwoma zdarzeniami syntetycznymi po pomyślnej próbie. Wypisuje jego nazwę. Błąd dowolnego etapu kończy test z błędem. Szukaj końcowego komunikatu **PASS duplex010-check-…**. Test automatyczny nie potrzebuje dostępu do Twojej kamery, mikrofonu ani dokumentów.

## 2. Uruchom pulpit do ręcznego testu

~~~bash
docker compose -f compose.lab.yaml -f compose.media.yaml config -q
docker compose -f compose.lab.yaml -f compose.media.yaml up --build -d
docker compose -f compose.lab.yaml -f compose.media.yaml ps
~~~

Otwórz [noVNC](http://127.0.0.1:6080/vnc.html?autoconnect=1&resize=scale). Połącz się i wybierz **Test PDF**, potem **Uruchom próbkę**. W oknie powinny pojawić się numer 1280/2026, kwota 1280.00 PLN, rosnące liczniki klatek i pakietów, odczyt kadru i polskie słowa. Próbka przedstawia kartę testową i głos syntetyczny. **Domknij mowę** kończy tylko dźwięk. **Zatrzymaj** zwalnia urządzenia i czyści wyniki strumienia. **Wyczyść wyniki** dodatkowo usuwa widok pliku i anuluje oczekiwanie na odczyt.

## 3. Sprawdź prawdziwą kamerę i mowę

1. Zatrzymaj próbkę w noVNC. Otwórz [panel na komputerze](http://127.0.0.1:8045/studio/media) w aktualnym Chromium. noVNC pokazuje pulpit kontenera. Nie przekazuje sprzętu ani plików hosta.
2. Upewnij się, że masz zgodę osób w zasięgu. Zaznacz **Kamera**, **Mikrofon**, opcjonalnie **OCR obrazu co 3 s** lub **Szacuj sylwetki**. Kliknij **Włącz wybrane** i potwierdź dostęp w przeglądarce. Odczyty kadru i głosu są przetwarzane lokalnie.
3. Pokaż czytelny dokument w stabilnym oświetleniu. Powiedz kilka zdań z liczbami po polsku. Sprawdź cyfry i słowa na ekranie. Podczas rozmowy wybierz własny PDF, PNG lub JPEG, wskaż stronę PDF i kliknij **Prześlij i odczytaj**. Dla obrazów użyj strony 1. Sprawdź, czy liczniki nadal rosną.
4. Odłóż dokument, zakończ mowę, zatrzymaj sesję i wyczyść wyniki. Skontroluj wskaźnik sprzętowy. Po utracie urządzenia lub dłuższej przerwie rozpocznij nową sesję. Brakująca wypowiedź wymaga powtórzenia.

Pulpit służy wyłącznie do lokalnych testów na zaufanym komputerze. Nie wystawiaj portów publicznie. noVNC nie ma hasła ani TLS. Nie podłączaj poufnych dokumentów lub danych osób postronnych. Profil podstawowy uruchomiony poleceniem `docker compose up` pozostawia funkcje multimedialne wyłączone.

## 4. Zatrzymaj laboratorium

~~~bash
docker compose -f compose.lab.yaml -f compose.media.yaml down
~~~

[Interfejsy i przerwania](docs/0.10/MEDIA.md) · [Kwalifikacja i dalsze prace](docs/0.10/TESTY.md) · [Wyniki](reports/RESULTS-010.md) · [Zmiany](CHANGELOG.md). Zachowana [instrukcja 0.9](START-09.md) dotyczy poprzedniej wersji. Do pracy z 0.10 używaj poleceń powyżej.
