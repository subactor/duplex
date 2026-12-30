# Od intencji użytkownika do niezależnego odbioru

## Dlaczego dwa poziomy

Właściciel chce z jednego miejsca prosić o złożone wyniki i wracać do nich przez terminal, WWW lub głos. Przykładowo chce dostać kartę widoku faktur, powiązany opis DSL i kod do dalszej pracy, a później zmienić tylko kartę. W tym celu każda rola musi znać dokładną wersję danych i swój odcinek pracy. Wynik jednej roli staje się wejściem kolejnej przez URN. Decyzję można wtedy zweryfikować niezależnie od sposobu komunikacji.

**Studio 0.5** tworzy i sprawdza dokumenty, układa graf i przechowuje podglądy. **Duplex** utrzymuje osobno historię wymiany wersjonowanych ramek, korelację i odtwarzanie po przerwaniu. Nie ma automatycznego przesyłania pakietów Studio na kanały Duplex. Połączenie obu dzienników z zewnętrznymi agentami wymaga kwalifikacji mapowania tożsamości i dowodów. Dzięki temu archiwizacja podglądu nie udaje zakończenia rozmowy.

```text
GUI, TUI, dokument STT
        │    case_id + conversation_id + project
        ▼
Brief DSL ─────► Registry paczek + katalog VIEWS_V1
        │                    │
        ├──► wybór D1 ◄──────┤  odpowiedź dostarczona do porównania
        │    PROPOSE_ONLY    │
        ▼                    ▼
Jawny wybór flow ─────► graf zależności zgodny ze schematem URI2Flow
                             │
                ┌────────────┴─────────────┐
          żądania LLM/SLM          lokalne szablony
          związany szkic ──────────► treść jako dane
                                          │
                             URN części i całego zestawu
                                          │
                             archiwum SQLite + tekst TTS
                                          │
                             Twin Graph • odbiór UNKNOWN
```

**Przykład zmiany.** W `portal` węzeł `spec` jest wejściem `graphic`, `module` i `reader`. `web` zależy od `spec` i `graphic`. Zmiana zaakceptowanego strukturalnie szkicu grafiki zmienia jej URN i skrót nowego żądania HTML. Stara odpowiedź HTML nie pasuje. Zmiana tylko szkicu HTML pozostawia URN pozostałych czterech elementów bez zmian. Zmiana samego briefu lub całego locka celowo unieważnia więcej wejść.

## Co można wymieniać w Registry

| Pakiet | Co edytować | Granica obsługi |
|---|---|---|
| [models](../registry/packages/models.json) | Nazwy i przypisania portów, rodzinę i model_ref w ramach profilu | reader, chooser, author, designer, checker, ears i voice opisują role. Nie zawierają adresów, kluczy i uprawnień. D1 ma profil d1:2b. |
| [cards](../registry/packages/cards.json) | Kolory, format, limit bajtów i odwołanie do pliku | Lokalne szkice SVG, HTML, JS, Python i DSL. W przykładzie do 4096 B na część. |
| [portal](../registry/packages/portal.json) / [brief](../registry/packages/brief.json) | Cel, źródłowy URN, porty, zależności, identyfikatory i autorzy | 2–13 przepływów w Registry, 1–16 węzłów na przepływ i do 8 poprzedników na węzeł. |
| [szablony](../registry/templates/) | Zawartość plików UTF-8 | Pola HTML/SVG są cytowane, dane JS/Python/DSL korzystają ze slotów JSON. Szablon sam w sobie wymaga przeglądu. |
| [katalog referencyjny](../samples/faktury/) | Stała rewizja sześciu plików VIEWS_V1 | Zmiana rzeczywistej projekcji wymaga kwalifikacji adaptera i przypięcia nowego PIN. Zmiana JSON flow nie nada uprawnień do nowego źródła. |

Przy starcie odczytywane są pliki `packages/*.json` i `templates/*.txt`. Maksymalnie 64 pliki po 32 KiB. Nazwa pakietu odpowiada identyfikatorowi. Graf musi być acykliczny, autor ma rolę writer, a krytyk inną rolę. Wspólna rewizja jest skrótem kanonicznie zserializowanego locka z listą SHA-256 bajtów oraz pinem VIEWS_V1. Odczyt weryfikuje rozejście plików z migawką. Własny pin z odrębnego, zaufanego miejsca można podać przez `python -m studio --pin SKROT check`. Sam lock obok plików pozwala wykryć niespójność, ale nie poświadcza autora. Aktywna rewizja 0.5.0 to `d9807e840ed9372aaad093cb8ad7b9e2ee12542f416b2161d62c25e1fac466ea`.

### Zmiana kopii i wycofanie

1. Wykonaj [przykład tworzenia registry-next](../README.md#nowy-przepływ-bez-edycji-pythona). To lokalna kopia bez automatycznej aktywacji.
2. W `registry-next/packages/karta.json` podnieś wersję np. do `1.1.0`. Usuń element `reader`, pozostawiając `spec`, `graphic`, `web` i `module`. Zmień `accent` na `ink`. Pozostaw `execution_authority` równe false. Każdy odnośnik `needs` musi mieć istniejący cel.
3. Oblicz nowy lock do osobnego, nieistniejącego pliku. Z katalogu głównego można użyć tej samej komendy w Bash i PowerShell.

```bash
python -c "from studio.registry import Registry; import json; f=open('proposal.lock.json','x',encoding='utf-8'); json.dump(Registry('registry-next',candidate=True).lock,f,indent=2); f.close()"
```

4. Porównaj pliki i lock z wersją bazową. Po przeglądzie zastąp **wyłącznie w kopii** `registry-next/registry.lock.json` treścią `proposal.lock.json`. Uruchom `python -m studio --root registry-next check` i `python -m studio --root registry-next preview examples/studio.json --flow karta --out karta-v2`. Spodziewane są cztery elementy. Wygeneruj nowy dokument decyzji. Odpowiedzi ze starej rewizji tracą ważność.
5. Druga instancja lokalna do osobnej próby to `python -m studio --root registry-next serve --state .studio-next --port 8046`. Do prób Compose lepiej skopiować cały katalog do osobnego projektu, umieścić sprawdzoną kopię pod `registry`, nadać odrębną nazwę przez `docker compose -p registry-trial` i nie zajmować jednocześnie tego samego portu. Nie podmieniaj plików w czynnym procesie. Powrót wymaga poprzedniej wersji aplikacji, pakietów, projekcji, locka i odpowiadających danych.

## Interfejsy i praca z modelami

```bash
python -m studio decision examples/studio.json
python -m studio compare examples/studio.json examples/decision-synthetic.json
python -m studio voice examples/voice.json
```

| Warstwa | Dokument albo API | Znaczenie |
|---|---|---|
| Wybór | POST `/studio/decision` i `/studio/compare` | Brief zawiera identyfikatory i intencję. D1 dostaje opcje i skróty grafów, źródła oraz dwóch rewizji. Kody opcji należą do jednego żądania. Sprawdzenie odpowiedzi zwraca kandydata, zgodność intencji i graf do przeglądu. |
| Autor | POST `/studio/writers/web/request` z [preview.json](../examples/preview.json) | Zwraca [treść żądania](../examples/writer-request.json) dla zewnętrznego API typu Chat Completions. Używa wyłącznie dokumentu wersjonowanego. Nie wysyła żądania do dostawcy. |
| Odpowiedź | POST `/studio/writers/web/decode` z [writer-decode.json](../examples/writer-decode.json) | Dozwolony jest pojedynczy szkic określonej roli, węzła i skrótu żądania, bez wywołań narzędzi. Wpisz wynik jako element `drafts`. Zgodność faktycznego dostawcy wymaga osobnego testu. |
| Podgląd i zapis | POST `/studio/preview`, POST `/studio/archive`, GET `/studio/archive/{urn}` | Dane wejściowe według [Build](../protocol/Build.schema.json). Zapis kontroluje ponowny odczyt. URN identyfikuje zestaw lub część w lokalnej przestrzeni demonstracyjnej. |
| Głos | POST `/studio/voice` z [voice.json](../examples/voice.json) | Syntetyczny dokument STT zawiera identyfikator źródła, intencję i confidence. Jeden kandydat daje REVIEW_ONLY. Confidence nie jest zgodą. Pole speech w zestawie zawiera tekst do ewentualnego TTS. |
| Interfejsy | WWW, `python -m studio tui`, CLI i REST | Formularz demo ma stały projekt i rozmowę. W CLI i API brief jawnie podaje projekt z listy 116. TUI pokazuje graf i URN. Nie steruje aplikacjami innych dostawców. |

`/v1/chat/completions` w Duplex jest lokalnym interfejsem ograniczonego profilu rozmowy Registry. Nie jest serwerem generującym odpowiedzi na żądania autora Studio. `/studio/*` obsługuje dokumenty JSON. Do ekstrakcji Markdown z JSON lub JSONL służy warstwa Duplex. Zanim materiał posłuży do sprawy Studio, trzeba osobno powiązać identyfikator sprawy, dane z wejścia i rewizję. Obsługa pełnych gramatyk CoTutorial, Policy, OQL i OQLOS pozostaje w PC11.

## Ścieżka do użytkowania jako host

1. **Wspólna sprawa.** Ujednolicić identyfikację sesji, źródła i rewizji pomiędzy Koru, Willmanem i interfejsami Heyasa². Wymagane są odczyty dokumentów stanu, w tym oczekiwania i wznowienia. W razie braku dowodu zachować UNKNOWN.
2. **Rekomendacja.** Działa stale tylko lekki obserwator i kontrola świeżości. W docelowym eksperymencie reguły obsługują jednoznaczne zdarzenia. D1 dostaje tylko przypadki niejednoznaczne po zawężeniu do dopuszczonych źródeł. Zmiana planu jest kolejnym dokumentem do oceny. W tej wersji nie podłączono obserwacji hosta.
3. **Praca wieloautorska.** Każdy autor ma zwracać mały, walidowalny dokument zależny od konkretnych wejść. Na razie autor zmienia tytuł i podsumowanie, a format kodu jest określony szablonem. Docelowo dla bardziej złożonych treści trzeba osobno zakwalifikować AST każdego formatu, cytowanie źródeł, wersje parserów, jakość semantyczną i budżet. Nie należy traktować poprawnego JSON jako potwierdzenia działania kodu.
4. **Niezależna kontrola.** Zestaw ma pięć części o statusie PASS dla poprawnego złożenia i osobną ocenę UNKNOWN. Właściciel lub niezależny recenzent musi związać ocenę z konkretnym dowodem, wersją i URN. Ten sam agent nie powinien sam sobie potwierdzać jakości ani rozszerzać uprawnień. Przyjęcie przez transport, trwały zapis, rekomendacja oraz formalny odbiór pozostają odrębnymi zdarzeniami.
5. **Decyzja o dalszym zakresie.** Po PC07–PC15 można ocenić, które istniejące narzędzia pokrywają wymagania sterowania. Do tego czasu brak połączeń wykonawczych, dyspozytora i automatycznego przełączania narzędzi. Projekt nie wprowadza drugiego systemu uprawnień ani osobnego brokera zadań.

## Eksploatacja laboratorium

Jeden proces na katalog stanu. Compose publikuje na hoście jedynie `127.0.0.1:8045`. Proces w kontenerze nasłuchuje na wszystkich interfejsach kontenera. Utrzymuj osobną zaufaną sieć projektu. Brak uwierzytelniania, szyfrowania bazy i gwarancji izolacji innych lokalnych użytkowników. Nie montuj gniazda Docker, katalogu domowego, kluczy ani czynnych baz. Używaj zanonimizowanych lub syntetycznych spraw.

W `/state` znajdują się osobne `history.db` i `studio.db`. Przy zatrzymanej instancji archiwizuj cały wolumen wraz z plikami pobocznymi SQLite, oryginalnym ZIP i każdą używaną rewizją Registry. Odtwarzaj do odrębnego wolumenu i kontroluj odczyt URN po restarcie. Same pliki JSON z ekranu nie odtwarzają całej historii. `/studio/index` pokazuje do 20 ostatnich zestawów bieżącej rewizji. Wcześniejszy stan wymaga odpowiadającej wersji. Zapełnienie wolumenu i odtwarzanie na PC są jeszcze do sprawdzenia.

Wbudowane wskazania `/health` i healthcheck `/studio/index` oceniają dostępność. Nie dowodzą aktualności rejestrów ani poprawności decyzji. Osobno obserwuj wiek ostatniego źródła i luki sekwencji, opóźnienie powrotu po awarii, czas do poprawnego szkicu, koszt w tokenach i minutach właściciela, ponowne otwarcia oraz liczbę niezależnie odebranych wyników. Ograniczenia 1 CPU, 512 MiB i 96 procesów w Compose to ustawienia próby samego panelu. Brak pomiaru dla bieżącego sprzętu, modeli i jednoczesnego audio.
