# registry.duplex/1

[Wydanie 0.4](V04.md) dodaje odczyt przez gRPC z kontrolą treści przez REST oraz nowe dokumenty DSL. Wydanie 0.3.0 rozszerza protokół v1 o parę previous_hash i event_hash oraz [trwałe pozycje odbiorców i profil odtwarzania](CONTINUITY.md). Klient odrzucający nieznane pola wymaga kwalifikacji przed aktualizacją. Zmieniono format bazy danych.

## Przebieg rozmowy

1. Klient otwiera WS albo gRPC i najpierw przekazuje `{"conversation_id":"c-01","after":0}`. Kursor jest wyłączny. Samo otwarcie nie tworzy zdarzenia.
2. Klient przekazuje [ramkę](../examples/request.json). W polu document można umieścić Markdown UTF-8 z dwoma ściśle oznaczonymi blokami lub obiekt header + records. Osobną gałęzią jest [zapytanie do przypiętej projekcji](../examples/lookup.json). Używany jest dokument DSL, bez interpretacji prozy przez model.
3. Po sprawdzeniu formatu zapisujemy wejście i pozycję inbox w jednej transakcji. ACK typu RECORDED wskazuje numer wejścia. Dla storage=memory zapis znika z procesem. Domyślna CLI używa SQLite WAL i synchronous=FULL.
4. Subskrybenci otrzymują input i advice lub error. Strumień i ACK działają niezależnie. ACK nie jest wskaźnikiem postępu historii i może przyjść w innym porządku. Potwierdzaj każdy kolejny seq i event_hash po przetworzeniu przez lokalnego czytelnika. Zapisuj największy ciągły seq. Nie zwiększaj kursora na podstawie ACK lub heartbeat.
5. Druga strona może odpowiedzieć przez dowolny obsługiwany transport. Nadaje nowy message_id, swój actor_id, kind=reply, reply_to z istniejącego zdarzenia i pełną nową obserwację. Nie importujemy domyślnie treści ze starszych rewizji ani pamięci modelu. Równolegle trwa odczyt. W gRPC zamknięcie połowy nadawczej czeka na wynik ostatniej nowej ramki do 60 s. Dłuższy dialog wymaga otwartego strumienia albo ponowienia odczytu po kursorze.
6. Przy rozłączeniu odczytać historię od ostatniego zapisanego seq. Ta sama wiadomość z tym samym ID i równoważną znormalizowaną ramką zwraca duplicate=true. Nie tworzy drugiego wyniku. Zmiana tekstu Markdown pod tym samym ID, nawet o spację, może dać ID_CONFLICT. Nie mylić transportowego ponowienia ze zmianą obserwacji.

## Tożsamość i integralność

- Kluczem jest para conversation_id i message_id. Pierwsze wejście przypina project, registry_id i registry_revision do rozmowy. Zmiana tej trójki wymaga osobnej rozmowy. Identyfikatory srv: są zastrzeżone dla odpowiedzi. reply_to musi istnieć w bieżącej rozmowie.
- Tryb bez --catalog pozwala na lokalne identyfikatory laboratoryjne i nie sprawdza ich u wystawcy. Z --catalog każde nowe wejście musi zawierać projection_id i artifactSha256. Wskaźnik projektu służy powiązaniu z Atlasem, nie uwierzytelnia klienta.
- Wykorzystano pojęcia ID, sekwencji i rewizji z [conversation-protocol](https://github.com/wellmanifest/conversation-protocol/blob/main/docs/SPEC.md). Ten profil ma własne typy i nie jest natywnym logiem tego standardu. Nie emituje decyzji o zgodzie.
- Dokument Markdown wymaga LF, jawnego domknięcia, dokładnych nazw json file=registry.json i jsonl file=registry.jsonl na najwyższym poziomie. Inne bloki i proza nie są danymi wejściowymi. Rejestrowane są skróty i numery wierszy. Pliki nie są zapisywane pod nazwami podanymi w treści. Brak wykonywania OQL, shell, URI i kodu z dokumentu.
- Maksymalnie 1 024 rekordy i 262 144 bajty ramki oraz zdarzenia. Znormalizowana odpowiedź może być większa od wejścia. Zdarzenie przekraczające limit jest odrzucane. Ograniczenia zewnętrznych klientów oraz narzut serializacji mogą dodatkowo zmniejszyć dopuszczalny rozmiar.

## Kolejka i błędy

Repozytorium SQLite w jednym procesie przechowuje zdarzenia, oczekujące sprawy, powiązania wyników i opcjonalny outbox brokera. Domyślnie dwaj konsumenci i 128 spraw. FIFO dotyczy rozpoczęcia i zakończenia analiz w jednej rozmowie. Nowe wejście może zostać zapisane przed odpowiedzią na poprzednie. Zdarzenia łącz przez reply_to, bez zakładania naprzemiennych par numerów.

| Zdarzenie | Zachowanie klienta |
|---|---|
| QUEUE_FULL lub OUTBOX_FULL | Ograniczyć wysyłanie, odczytać /health, ponowić z tym samym ID po zwolnieniu miejsca. REST 429. |
| ID_CONFLICT lub REGISTRY_CONFLICT | Sprawdzić oryginał. Brak nadpisania. REST 409. |
| CURSOR_AHEAD | Sprawdzić bazę i ID, bez domyślnego pomijania zdarzeń. |
| INTERRUPTED_OUTCOME_UNKNOWN | Przy restarcie element running ma nieustalony rezultat. Zapisany jest błąd bez ponowienia wywołania. Potrzebny niezależny dowód. |
| MODEL_TIMEOUT lub MODEL_UNAVAILABLE | Brak rekomendacji. Nie przełączać samoczynnie na innego dostawcę. |
| UNBOUND_ANSWER | Odpowiedź selektora nie odpowiada sprawie lub wskazuje obcy identyfikator. |

Trwały outbox zdarzeń MQTT włączany jest jawnie. Dla wejścia MQTT obejmuje też pozytywne ACK aplikacji. Błąd odrzucenia jest wysyłany bez gwarancji odtworzenia. Może ponowić wiadomość między PUBACK a usunięciem wpisu, dlatego odbiorca deduplikuje po ID oraz seq. Próg nacisku to 4 × capacity dla nowych wejść przy aktywnym moście. Wcześniej przyjęte odpowiedzi mogą chwilowo przekroczyć próg. PUBACK nie gwarantuje zapisu u odbiorcy końcowego. Brak gwarancji exactly-once. Przy ponownym podłączaniu źródłem historii jest kursor, nie retained. Stosować wyłącznie dedykowany broker bez publikacji retained na wejściu.

## Zdrowie, świeżość i dowód

Heartbeat informuje o bezczynnej, działającej subskrypcji WS/gRPC. Wartość --heartbeat przyjmuje 0,05–3600 s. Nie uruchamia modelu. Moduł duplex/observations.py oddzielnie porównuje spodziewaną rewizję, numer próby, czas źródła, obserwacji i TTL. Nie jest podłączony do GitHub. Plik examples/nxdo-observations.jsonl opisuje syntetyczne zdarzenia. Późniejsze dostarczenie FAIL ze starszej rewizji nie obniża aktualnego PASS. Po upływie TTL aktualny wynik jest UNKNOWN, nawet przy zdrowym heartbeat. Rzeczywiste integracje muszą używać zweryfikowanego SHA, a nie numeru PR jako porządku wersji.

Wszystkie zdarzenia wejściowe i wyniki mają verified=false oraz execution_authority=false. Zaufany odbiorca może sprawdzić wynik niezależnie poza tym profilem. Nie ma ścieżki podnoszenia statusów.
