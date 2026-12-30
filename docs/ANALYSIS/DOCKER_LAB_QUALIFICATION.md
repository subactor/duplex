---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "docker-lab-qualification",
  "kind": "analysis",
  "version": 1,
  "title": "Laboratorium 0.11.0 przechodzi pełny test w Dockerze",
  "status": "proposed",
  "owner": "subactor/duplex",
  "scope": "repository",
  "updated": "2026-12-30",
  "source_revision": "ce887f183e99a4a9817f948bbc74d73bf72c0bf9",
  "priority": "P2",
  "evidence": [
    "repo://subactor/duplex@ce887f183e99a4a9817f948bbc74d73bf72c0bf9/tools/compose011.py",
    "repo://subactor/duplex@ce887f183e99a4a9817f948bbc74d73bf72c0bf9/compose.lab.yaml",
    "repo://subactor/duplex@708cf06cbe1f0710c2c051086bdbe4d038c81b45/reports/compose-011-lab.json"
  ]
}
---

# Laboratorium 0.11.0 przechodzi pełny test w Dockerze

<!-- docs:section summary -->
## Cel i rezultat

Raport [RESULTS-011](../../reports/RESULTS-011.md) z paczki 0.11.0 oznaczył Docker, noVNC, WebRTC w Chromium i Vosk PL jako NOT_RUN. Te próby wykonano 2026-12-30 na jednym komputerze z wynikiem `PASS_LAB`. Fizycznej kamery i mikrofonu nie testowano, a dokładności mowy nie oceniono.

<!-- docs:section details -->
## Zakres i rozwiązanie

Paczka 0.11.0 bez zmian nie przeszła testu. Rewizja źródłowa zawiera poprawki:

- **Limit procesów pulpitu.** Przy `pids_limit: 384` websockify zgłosił `Resource temporarily unavailable`, a noVNC zerwało połączenie. Przy limicie 768 test przeszedł, a zmierzony szczyt wyniósł 419.
- **Oczekiwanie w testach pulpitu.** `lab/desktop.py` i `lab/media_test.py` odpytują stronę z Pythona zamiast przez `page.wait_for_function`. Prawdopodobny powód to CSP strony. Nie sprawdzono tego osobno.
- **Sieć laboratorium.** Usunięto `internal: true`, więc kontenery mają dostęp do internetu. Porty nadal są mapowane tylko na 127.0.0.1.
- **Raport JSON.** `tools/compose011.py` dopisywał dosłowne `\n`, przez co plik nie był poprawnym JSON-em.

<!-- docs:section validation -->
## Weryfikacja

Uruchomiono kroki `tools.compose011` na Dockerze 29.1.3. Porty hosta zmieniono na 18945 i 16980, bo domyślne były zajęte. Pełne liczby: [compose-011-lab.json](../../reports/compose-011-lab.json).

| Próba | Wynik |
|---|---|
| Testy w kontenerze | 174 pytest i 9 skryptów Node, PASS |
| noVNC, WebRTC, OCR PDF i PNG, przerwa w obrazie | PASS |
| Odczyt dziennika po odtworzeniu kontenera | PASS, 2 zdarzenia |
| Odpowiedź STT w przeglądarce | p50 21 ms, p95 56 ms, n=65 |
| OCR kadru | p50 366 ms, p95 436 ms, n=3 |
| Vosk PL, jedna próbka syntetyczna | 3 błędy na 9 słów, WER 0,33 |
| Kamera i mikrofon | NOT_RUN |

Osobno sprawdzono panel w Chrome 157 na hoście, bez uprawnień do urządzeń. Próbka, mowa, PDF w trakcie sesji, przerwa i czyszczenie zadziałały. Strona zgłosiła jeden błąd 404 o nieustalonym źródle. Ta próba nie ma zapisanego artefaktu w repozytorium.

<!-- docs:section risks -->
## Ryzyka i następny krok

- Jedna próbka mowy i trzy odczyty OCR nie pozwalają ocenić dokładności ani opóźnień w typowym użyciu.
- Wynik dotyczy jednego, mocno obciążonego hosta i wskazanej rewizji. Późniejsze zmiany wymagają powtórzenia testu.
- Wynik nie oznacza gotowości produkcyjnej i nie nadaje uprawnień.

Następny krok właściciela: ręczna próba z kamerą i mikrofonem według [instrukcji](../../README.md) oraz pomiar WER na własnych nagraniach.
