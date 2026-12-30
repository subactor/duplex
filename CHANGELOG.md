# Zmiany w 0.11.0

- Osobne wskaźniki nowych klatek, okien PCM, kolejki odpowiedzi i opóźnień. Przerwa w obrazie usuwa stary odczyt. Przy awarii kanału STT kamera w trybie urządzeń może pozostać aktywna.
- Ocena światła, krawędzi i ruchu przed OCR, porównanie pól z kolejnych odczytów i wykrywanie zmiany kwoty. Odczyt pliku może krótko poczekać na zajęty analizator.
- Końcowe, niepełne okno PCM jest dopełniane zerami i wysyłane przed żądaniem final. Dodano poziom dBFS, informację o przesterowaniu oraz opcjonalne oceny słów Vosk.
- Nowe testy granic ramek, klienta, utraty obrazu i czasu odpowiedzi. Testy Compose uwzględniają Vosk PL, noVNC, odczyt równoległy, przerwę w obrazie oraz raport bez treści rozmowy.
- Weryfikacja 0.11 korzysta z nowej nazwy projektu i nie migruje starych wolumenów. Kod źródłowy bazuje na 0.10.0 o skrócie SHA-256 `7a9e7b770659ead625f87385340912e33b7ceef067c3edef3b77aef5767fd85a`.

[Historia 0.10](docs/0.10/CHANGELOG.md) · [Instrukcja 0.11](README.md)
