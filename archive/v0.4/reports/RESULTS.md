# Wyniki kwalifikacji 0.4.0

**105 testów zaliczonych** na Pythonie 3.12.16 w tymczasowym środowisku laboratoryjnym. Jedno ostrzeżenie passlib o wycofywanym module crypt. [Log całego przebiegu](pytest.txt) i [wersje bibliotek](test-environment.txt). Wcześniejszy stan 0.3 obejmował 61 testów. Liczba testów nie jest pomiarem jakości decyzji modelu.

## Najważniejsze ustalenia

| Obszar | Wynik i zakres |
|---|---|
| Guard → Doctor | **FAIL zgodności natywnej**. Pierwszy test ujawnił rozbieżność pola source. Oczekujemy odrzucenia surowej próbki w trybie ścisłym. [Diagnostyka](../../../reports/guard.json) wykrywa 3 wystąpienia, 2 unikalne zdarzenia i 1 duplikat. Nie zmienia bajtów. Wykrywa także lukę, konflikt ID, zmianę treści i niedozwolone pola. |
| D1 | PASS ograniczonego kontraktu i sprawdzania odpowiedzi syntetycznych przez funkcje z trzech dostarczonych ZIP-ów. Próby obcej rewizji, brakujących i nadmiarowych opcji, innej nazwy modelu, niedozwolonego uprawnienia, remisu oraz odmów. Wagi, inferencja, skuteczność i dostrojenie NOT_RUN. |
| Registry | PASS na VIEWS_V1. Natywne kontrole z Process Envelope, JCS, kontrola SHA-256 projekcji, metadanych i Policy. Dodatkowo GBNF i dwa deskryptory. Zmiana każdego z trzech plików dodatkowych jest wykrywana. |
| Źródłowy Atlas | [Odrębne sprawdzenie archiwum](../../../reports/atlas-views.json). Zgodność SHA-256 36/36 obiektów bazowych oraz 6/6 reprezentacji z warstwy rewizji. Tylko 17 z 36 deskryptorów deklaruje własne executionAuthority=false. Brak pola nie stanowi zgody. Nie wykonywano kodu aplikacji źródłowej. |
| URN | PASS lokalnego profilu trzech wariantów. Pełne wycofanie próby przerwanej między zapisami, idempotencja na tej samej historii, odczyt po zamknięciu i wznowieniu, odmowa przy obcym URN, uszkodzonym manifeście albo zmienionym HTML. Brak kwalifikacji natywnego URIFront. |
| Historia i transport | PASS w warunkach testu. Zerwanie WS, przerwanie strumienia gRPC zasymulowane po pierwszym odczycie, przełączenie gRPC → WS, niezgodność bajtów z odczytem REST przed odbiorcą, cofnięcie kursora i starsza poprawna baza. |
| Poprzednie interfejsy | Regresja MQTT 3.1.1 TCP/WS, REST, MCP 2025-11-25, SSE, lokalne Chat Completions, awaria procesu w trzech fazach, powtórzenie po 504 zdarzeniach. 116 identyfikatorów sprawdzonych jako metadane. MQTT 5 oraz MCP 2026 NOT_RUN. |

## Odbiór przy współbieżności

[Źródło wyników](../../../reports/transport.json) · `python -m tools.transport_probe`. Jeden przebieg na wariant. Każdy czytelnik otwiera połączenie, odbiera utrwalone wejście i odpowiedź, sprawdza dowód REST oraz zapisuje dwie pozycje. Jeden dokument źródłowy 40 000 B na grupę, brak uruchamiania LLM. Łącznie 164/164 oczekiwanych odczytów, 82 czytelników w sześciu oddzielnych grupach. p95 liczony po czytelnikach w grupie, przy jednym czytelniku to pojedynczy czas. Nie wyprowadzać z tego rankingu protokołów ani gwarancji SLA.

| Transport | Czytelnicy | Odebrane zdarzenia | Cała seria, ms | p95 czytelnika, ms |
|---|---:|---:|---:|---:|
| ws | 1 | 2 | 230.43 | 230.32 |
| ws | 8 | 16 | 362.98 | 362.8 |
| ws | 32 | 64 | 1249.98 | 1241.86 |
| grpc | 1 | 2 | 227.53 | 227.31 |
| grpc | 8 | 16 | 358.28 | 358.09 |
| grpc | 32 | 64 | 1773.46 | 1719.63 |

## Przetwarzanie lokalne

[250 pomiarów](../../../reports/bench.json) · `python -m tools.bench --n 50`. SQLite WAL FULL i reguły, jeden klient, trzy rozgrzewki na dokument. Od przekazania obiektu do odebrania wyniku w procesie. Bez sieci, brokera, katalogu zewnętrznego, tworzenia widoku i inferencji.

| Plik | Bajty | Zapis p95, ms | Wynik p95, ms | Sprawy/s |
|---|---:|---:|---:|---:|
| compact-40000.md | 40000 | 20.618 | 37.16 | 51.3 |
| dense-40960.md | 40960 | 8.098 | 13.405 | 106.6 |
| mix-40000.md | 40000 | 14.936 | 22.731 | 64.1 |
| mix-40960.md | 40960 | 15.482 | 34.089 | 79.7 |
| pl-40000.md | 40000 | 9.382 | 13.872 | 100.3 |

Nie mierzono sprzętu Toma, czasu reakcji na rzeczywiste przerwanie brokera podczas PUBACK, bezpieczeństwa wielodostępu ani oceny wyników domenowych. Dane przykładowe i badanie źródeł nie uprawniają do zmiany statusów Atlasu.
