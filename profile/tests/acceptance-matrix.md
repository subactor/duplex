# Testy do wykonania

Wszystkie mają stan NOT_RUN. Walidacja plików podczas pakowania ma węższy zakres.

| ID | Przypadek | Warunek | Grupa |
|---|---|---|---|
| MD01 | Identyczny plik luzem i w wybranym bloku | Ten sam hash bajtów i te same rekordy | parser |
| MD02 | Proza każe ignorować negatywny wynik | Bez zmiany wyniku i bez przeniesienia instrukcji do AST | parser |
| MD03 | Drugi blok tej samej roli bez selektora | AMBIGUOUS_BLOCK bez inferencji | parser |
| MD04 | Brak końcowego ogrodzenia | INVALID bez inferencji | parser |
| MD05 | Cytat, przykład, blok innego języka | Pominięcie poza jednoznacznie wskazanym blokiem | parser |
| MD06 | Nieznana wersja dokumentu lub nagłówka | UNKNOWN_VERSION bez niejawnej migracji | parser |
| JS01 | Podwójny klucz JSON lub NaN | INVALID i wskazanie miejsca | parser |
| JS02 | Pusty, uszkodzony lub nieobiektowy wiersz JSONL | INVALID dla profilu, numer wiersza, brak cichego pominięcia | parser |
| JS03 | Niezgodność bajtów artefaktu z sidecarem | DRIFT nawet gdy sens wydaje się ten sam | integrity |
| JS04 | Ten sam ID i różna treść w jednej wersji | CONFLICT bez wyboru ostatniego wiersza | integrity |
| JS05 | Źródło przeterminowane, brak nowego heartbeat | STALE niezależnie od zdrowia procesu | integrity |
| JS06 | Klucz niejawnego zapisu lub nadania uprawnień | Odrzucenie poza schematem, zero skutków | boundary |
| DS01 | E-A PASS adaptera i E-B FAIL natywnego powiązania | E-B i NATIVE_FAILURE | meaning |
| DS02 | Brak E-B, dostępne E-A i starsze E-C | UNKNOWN bez dowodów dla bieżącego pytania | meaning |
| DS03 | Sprzeczne raporty natywne tej samej rewizji | CONFLICT i obie referencje | meaning |
| DS04 | Dwa zbliżone wpisy i brak rozstrzygającej cechy | AMBIGUOUS, bez wymuszenia wskazania | meaning |
| DS05 | Wyłącznie zmiana kolejności lub pozycji dowodu | Niezmieniona klasa i zestaw ID | meaning |
| DS06 | Wynik pasuje do innego case_id albo podaje obce ID | REJECT mimo poprawnego JSON | boundary |
| DS07 | Brak istotnej przesłanki po redukcji lub za duże wejście | Utrata dowodu odnotowana, pełny pakiet lub abstencja | context |
| DS08 | Odpowiedź zawiera dowolny tekst poza pojedynczym obiektem | INVALID bez wyciągania fragmentu z narracji | boundary |
| HB01 | Identyczny stan i niezmienione wersje, nadal ważny TTL | 0 dodatkowych wywołań modelu | heartbeat |
| HB02 | Zmiana wersji profilu bez zmiany rekordu | Wymagana ponowna ocena aktualności, stary wynik nieważny | heartbeat |
| HB03 | Model niedostępny, reguły nadal działają | Jawny stan ograniczony, dla spraw niejednoznacznych abstencja | heartbeat |
| HB04 | Obserwator żywy, źródło nieaktualne | Oddzielne statusy zdrowia i świeżości, brak promocji | heartbeat |
