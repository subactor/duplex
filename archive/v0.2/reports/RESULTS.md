# Wyniki w izolowanym środowisku roboczym

Python 3.12.16, Linux. Brak podłączenia do hosta Toma, aktywnych kolejek, usług lub modeli zewnętrznych. Lokalne testy sieciowe tworzą tymczasowe gniazda 127.0.0.1 oraz broker testowy. Zamykają je po próbie. [Pełny log testów](pytest.txt) i [wersje bibliotek](test-environment.txt).

**31/31 testów przeszło.** Jedno ostrzeżenie dotyczy wycofywanego modułu crypt używanego pośrednio przez passlib w środowisku testowego brokera. Zweryfikować zależności przed zmianą Pythona. Zbudowano lokalną dystrybucję wheel. Nie jest to wydanie produkcyjne.

| Zakres | Wynik | Co sprawdzono |
|---|---|---|
| WS, gRPC, REST | PASS_LOOPBACK | Pytanie WS, odpowiedź przez gRPC na ten sam wątek, odczyt REST, półzamknięcie gRPC |
| Chat Completions | PASS_SUBSET | Klient OpenAI, lista modeli, JSON i SSE z kompletnym dokumentem |
| MQTT 3.1.1 | PASS_LOOPBACK | Paho i tymczasowy aMQTT, QoS 1, WS i TCP, zapis i zwolnienie outboxa |
| MQTT 5 | NOT_RUN | Flaga klienta, bez testu zgodności |
| MCP Streamable HTTP | PASS_2025_11_25 | Inicjalizacja, wykrycie dwóch narzędzi, wysłanie i odczyt |
| MCP 2026-07-28 | NOT_RUN | Oddzielna kwalifikacja |
| SQLite i kolejki | PASS_LOCAL | Utrata ACK, ponowienie po 504 zdarzeniach i otwarciu bazy, duplikat kursora, konflikt ID, restart new/running, FIFO, pełne bufory |
| URI Bus i Reactor | NOT_RUN | Brak natywnego połączenia, historyczny opis nie przesądza obecnej wersji |
| NXDO #201 / #200 | PASS_SYNTHETIC | Niezależny moduł projekcji, starszy FAIL po bieżącym PASS, TTL, konflikt. Nie jest to odczyt CI. |
| Registry | PASS_STATIC_SAMPLE | Kontrola trzech plików rzeczywistego przykładu POA, JCS, ranking. [Zapis wyniku](poa.json) |
| Katalog Atlasu | PASS_METADATA | 116 par hashy w delcie i pełnej kopii, oddzielny syntetyczny dialog dla każdego ID. Brak uruchamiania repozytoriów. |
| Selekcja przez LLM | MOCK_ONLY / NOT_RUN | Klient lokalny z symulacją HTTP, obcy ID odrzucony. Brak pomiaru jakości modelu. |
| Niezależna akceptacja i produkcja | HOLD | Brak atestacji, bez wpływu na rejestr bazowy |

## Pomiar przebiegu lokalnego

[Surowe wyniki](bench.json) obejmują 50 pomiarów po trzech rozgrzewkach dla każdego dokumentu. Jeden klient, analiza regułami, SQLite na pliku, WAL i FULL. Czas od przekazania obiektu do odebrania wyniku w procesie. Bez sieci, brokera i modelu neuronowego. p95 dla każdego pliku to 48. uporządkowana obserwacja z 50.

| Próbka | p95 przyjęcia w ms | p95 do wyniku w ms | Spraw/s sekwencyjnie |
|---|---:|---:|---:|
| compact-40000 | 24,69 | 32,19 | 48,1 |
| dense-40960 | 7,52 | 11,03 | 116,3 |
| mix-40000 | 9,68 | 12,79 | 98,5 |
| mix-40960 | 10,40 | 14,80 | 90,5 |
| pl-40000 | 8,60 | 13,30 | 104,7 |

Nie jest to pomiar całego systemu w warunkach równoległych. Liczba rekordów i kształt dokumentu wpływają na koszt. Porównanie różnych transportów wymaga osobnego eksperymentu. Wynik nie wyznacza SLA.

Macierz z materiału v0.1 zachowano historycznie pod profile/tests. Liczba 31 dotyczy testów Python v0.2.0. Nie oznacza automatycznego odbioru 24 wcześniejszych scenariuszy ani kwalifikacji wszystkich projektów.
