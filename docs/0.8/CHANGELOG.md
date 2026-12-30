# 0.8.0 • Subactor Duplex

- Zachowano moduły i interfejsy duplex, studio i narzędzia laboratorium 0.5.0. Dystrybucja nosi nazwę subactor-duplex. Identyfikator projektu jest propozycją organizacyjną.
- Dodano pełne teksty 0.6, aneks Wellmanifest, 0.7 oraz działające lokalne przykłady źródłowe. Zewnętrzną symulację zastępuje odpowiednik offline.
- Do Studio dodano stronę WebRTC z oddzielną obsługą danych, audio i syntetycznego obrazu. Kontrola roli kanału, epoki i wieku podglądu jest niezależna od historii.
- Odczyt stanu sprawdza pin, spójność historii i wynik reguł. Powtórzenie nie dostaje potwierdzenia po wykryciu uszkodzenia wpisu. Testy obejmują awarię w trakcie wyniku oraz odtworzenie obrazu SQLite.
- Wprowadzono doradczą funkcję doboru trasy na danych syntetycznych, 14 testów dokumentów Atlas Agent v2 i opcjonalny test Chromium. Dodatkowe stanowisko do testu LAN pozostaje do przygotowania.
- Archiwalne raporty są opisane wersją 0.5. Kod źródłowy zastępuje stary wheel. Nie wydano pakietu w PyPI ani repozytorium zdalnym.
