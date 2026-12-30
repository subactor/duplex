# DSL-LM Registry 40K • plan wykonania i kwalifikacji

**Autonomy Gap Lab • dodatek badawczy v0.1 do Scope Ecosystem Atlas r6.82-095004Z • 30.12.2026**  
**Zakres** obejmuje decyzje doradcze nad dokumentami Registry zapisanymi w blokach Markdown. Stan G19 pozostaje DEFERRED. Przeprowadzono inspekcję danych i tokenizację. Nie przeprowadzono inferencji, treningu ani testów hosta. Brak uprawnień wykonawczych, automatycznego importu i formalnego odbioru.

## 1. Decyzja projektowa

**Własny profil decyzji i dane domenowe na istniejącym modelu.** Najpierw przetwarzać cały dokument deterministycznie i rozstrzygać przypadki objęte jawną regułą. Przy niejednoznacznych dopasowaniach ocenić najpierw mały ranking. Do pierwszego dostrojenia modelu generującego zamknięty AST rekomenduję **Qwen/Qwen3.5-0.8B + LoRA**, z **Qwen/Qwen3.5-2B** jako punktem odniesienia jakości. Gdy pełny dokument musi trafić do modelu bez redukcji, zacząć pomiar jakości od 2B i wykonać sparowany test 0.8B na tych samych sprawach. Nie ma jeszcze empirycznego zwycięzcy.

| Potrzeba | Najmniejszy sensowny wariant do badania | Kiedy rozszerzać |
|---|---|---|
| Odczyt Markdown, weryfikacja skrótów, ID, TTL, decyzja z jawnej reguły | 0 parametrów uczonych. Parser i istniejące profile Policy DSL | Przy niejednoznaczności semantycznej, nigdy w celu obejścia odrzucenia |
| Wybór jednego z kilku wpisów | Wyszukiwanie leksykalne i E5 small, potem embedding/reranker 0.6B z DSLLM #28 | Jeżeli właściwy kandydat istnieje, ale jest źle uporządkowany |
| Zamknięty dokument rekomendacji nad małym AST | Qwen3-0.6B jako dolna próba generatywna, Qwen3.5-0.8B jako pierwszy kandydat LoRA | 2B przy mierzalnych błędach semantycznych po zapewnieniu prawidłowych dowodów |
| Interpretacja całego pakietu wieloblokowego | Qwen3.5-2B jako odniesienie, 0.8B w tej samej rodzinie do porównania | Zwiększyć skalę tylko po pomiarze różnic na trudnych przypadkach |
| Zamknięty wybór, odpowiedź typowana, brak swobodnego generowania | LiquidAI d1-2B jako osobna próba selektora | Wyłącznie gdy pytanie i odpowiedź można odwzorować bezstratnie na DSL. Nie zakładać zgodności API dostrajania z Qwen |

**Minimum dla danego zadania** jest najmniejszym wariantem, który spełni łącznie bramki jakości, kosztu i niezależnej akceptacji. Wielkość pliku determinuje potrzebny kontekst. Liczba parametrów zależy także od odległości między przesłankami, liczby mylących wpisów i trudności interpretacji. Jeżeli odpowiedź jest czystą funkcją wersji, typów i ID, trening byłby zbędnym kosztem.

## 2. Ile naprawdę zajmuje 40 KB

Wykonałem lokalnie 45 pomiarów pełnego wejścia, po pięć tokenizerów dla dziewięciu dokumentów. Użyłem wyłącznie plików tokenizer.json, biblioteki tokenizers 0.22.2 oraz UTF-8. Nie doliczałem szablonu modelu, pytań spoza pliku, tokenów specjalnych ani odpowiedzi. Każda liczba dotyczy pełnego Markdown. W pierwszej kolumnie modeli wyniki Qwen3-0.6B i Qwen2.5-Coder-1.5B-Instruct były na tych próbach identyczne. W drugiej są identyczne dla obu rozmiarów Qwen3.5.

| Próba | Bajty | Wiersze JSONL | Qwen3 / Coder | Qwen3.5 0.8B i 2B | d1-2B |
|---|---:|---:|---:|---:|---:|
| compact-40000 | 40000 | 435 | 13964 | 14409 | 14081 |
| mix-40000 | 40000 | 238 | 21708 | 21952 | 17472 |
| mix-40960 | 40960 | 244 | 22252 | 22502 | 17919 |
| dense-40960 | 40960 | 129 | 26721 | 26856 | 19587 |
| pl-40000 | 40000 | 139 | 17956 | 16879 | 14519 |
| atlas-proxy-40000 | 40000 | 61 | 16541 | 16638 | 14366 |
| atlas-proxy-40960 | 40960 | 63 | 16949 | 17048 | 14700 |
| poa-proxy-40000 | 40000 | 83 | 18066 | 18168 | 15130 |
| poa-proxy-40960 | 40960 | 85 | 18477 | 18581 | 15483 |

- **poa-proxy** łączy rzeczywistą projekcję poa-registry.json z rekordami katalogów Atlasu jako obciążeniem JSONL. **atlas-proxy** używa GATE-REGISTER.json i tych samych typów rekordów. To konstrukcje do pomiaru długości, bez przypisywania im statusu prawdziwych decyzji. Żaden wynik nie pochodzi z gotowego pliku 40 KB dostarczonego przez Toma.
- **compact, mix, dense, pl** są syntetyczne. Różnią się liczbą skrótów SHA-256, zagęszczeniem pól i obecnością opisów po polsku. Dopełnienie na końcu wynosi od 10 do 425 bajtów. W paczce są pliki i metadane odtworzenia.
- Samo usunięcie nagłówka i ogrodzeń w próbie poa-proxy-40000 zmniejsza wynik Qwen3.5 z 18 168 do 18 133. W celowo prostym zadaniu mix-40960 filtr po obiekcie i rewizji ogranicza 244 rekordy do dwóch, a skrócony dokument ma 123 tokeny zamiast 22 502. Taki filtr musi zachować także zależności i dowody przeciwne. Ten przykład nie dowodzi typowego stopnia kompresji ani trafności.
- Dla najgęstszej próby 26 856 + 2 048 na opakowanie i pytania + 1 024 na odpowiedź daje **29 928**. W oknie 32 768 zostaje 2 840. To planistyczna rezerwa na tych próbkach. Pełny dokument z innymi identyfikatorami, znacznikami lub serializacją może przekroczyć limit. Wymagać dynamicznego pomiaru wersji po zastosowaniu właściwego szablonu. Przy przekroczeniu budżetu oznaczyć CONTEXT_OVERFLOW i przejść na zweryfikowaną projekcję albo wstrzymać ocenę. Zakaz cichego obcinania.
- Dla trybu małego kontekstu porównać limity 2 048, 4 096 i 8 192 tokenów. Dla pełnego wejścia porównać 32 768 i, gdy potrzeba i pozwala budżet, 65 536. Według kart Qwen3.5 oba modele obsługują natywnie 262 144 tokeny. Qwen3-0.6B i Qwen2.5-Coder-1.5B mają 32 768, d1-2B deklaruje 128K. Faktyczny limit środowiska może być niższy. Karta d1 wskazuje spadek wiarygodności powyżej około 64K.

## 3. Co jest decyzją w Registry

W projekcie występują trzy oddzielne obiekty. **Definicja** opisuje reguły w Policy DSL, **projekcja** opisuje katalog, a **rekomendacja** wskazuje potencjalnie właściwy wpis i dowody. Jedynym źródłem normatywnych reguł Registry pozostaje odpowiedni profil Policy DSL. Markdown jest nośnikiem plików. Proza i komentarze nie zmieniają wyniku. Nie wolno edytować projekcji na podstawie odpowiedzi modelu.

W [standardzie Wellmanifest Registry](https://github.com/wellmanifest/registry/blob/main/spec/REGISTRY_STANDARD.md) obowiązują rozdział katalogu od uprawnień, integralność deklaracji oraz podwójne skróty. Na [przykładzie POA](https://github.com/wellmanifest/registry/blob/main/examples/generated/poa-registry.json) porównałem bajty pliku i polityki z [sidecarem](https://github.com/wellmanifest/registry/blob/main/examples/generated/poa-registry.json.meta.json). Zgodne były artifactSha256, specSha256 i skrót semantyczny dla tego prostego dokumentu. To punktowe sprawdzenie danych. Pełną zgodność RFC 8785 i odtworzenie projekcji sprawdzić narzędziem standardu w późniejszej kwalifikacji.

### Ścieżka jednej sprawy

1. **Wybór.** Uprawnione źródło wskazuje wersję Markdown i osobny manifest powiązań. Wskazać pojedynczy blok danego typu lub jawną parę, np. registry.json i registry.jsonl. W profilu produkcyjnym oddzielnie przypiąć sidecar, regułę, źródło i dopuszczalne wersje. Nazwa pliku to logiczny identyfikator.
2. **Odczyt.** Zachować bajty, SHA-256 dokumentu i bloku, zakres linii, typ i numer wiersza. Walidować strukturę Markdown, następnie JSON lub każdy rekord JSONL, następnie schemat, ID, rewizje, spójność i kompletność. Nie sklejać dowolnych bloków i nie odczytywać wskazanych URL. Pełny dokument 40 KB powinien przejść walidację, nawet jeśli model zobaczy tylko wycinek.
3. **Reguła.** Wykluczyć wpisy obce, wycofane, poza czasem obserwacji albo o złym zakresie. Zachować dowody ujemne, konflikt i stan nieznany. Jeżeli identyfikator jednoznacznie rozstrzyga wynik, zakończyć bez modelu. Niezgodność skrótu lub schematu nie jest zadaniem dla LLM.
4. **Dopasowanie.** Z kandydatów zgodnych z regułami wydzielić kontekst decyzyjny. Przekazywać jedynie wersjonowany dokument DSL/AST. Znaczenie swobodnych opisów można analizować tylko w dopuszczonych, typowanych polach danych. Nie mają roli instrukcji. Pytanie ma kod i zamknięty typ, a zakres wskazań ogranicza lista kandydatów.
5. **Odpowiedź.** Model wybiera klasę, identyfikatory i kody przesłanek. Deterministyczny walidator wiąże odpowiedź z hashem wejścia i rewizją, odrzuca zmyślone ID, niedozwolone pola oraz konflikty z regułami. Tylko niezależny odbiorca ocenia trafność. Nie ma operacji modyfikacji rejestru, zlecenia zadania ani zgody.
6. **Heartbeat.** Oddzielić zdrowie obserwatora od świeżości źródła i stanu modelu. Przy niezmienionym wejściu, profilu i rewizji oraz ważnych dowodach wystarcza sygnał zdrowia. Upływ TTL też jest zmianą. Zmiana modelu lub parsera unieważnia porównywalność zapisanych odpowiedzi. Brak modelu oznacza dostępność wyłącznie ścieżki deterministycznej.

### Przykład kontraktu laboratoryjnego

Poniższy Markdown zawiera dwa jawnie wskazane bloki. Nazwy pól i format nagłówków to propozycja badawcza. Nie zmieniają gramatyki CoTutorial, Policy DSL ani OQL. Ten przykład nie jest natywną projekcją Wellmanifest.

```json file=registry.json
{"schema":"lab.registry-case/v0.1","case_id":"review-01","profile":"evidence-review/v1","asset":"R99","revision":7,"question":"FIND_NATIVE_BINDING","execution_authority":false,"stream":"registry.jsonl"}
```

```jsonl file=registry.jsonl
{"id":"E-A","asset":"R99","revision":7,"kind":"REPORT","topic":"ADAPTER_TEST","state":"PASS"}
{"id":"E-B","asset":"R99","revision":7,"kind":"REPORT","topic":"NATIVE_LINK","state":"FAIL"}
{"id":"E-C","asset":"R99","revision":6,"kind":"REPORT","topic":"NATIVE_LINK","state":"PASS"}
```

Oczekiwany dokument odpowiedzi po kontroli referencji ma następującą postać.

```json
{"schema":"lab.registry-advice/v0.1","case_id":"review-01","classification":"EVIDENCE_FOUND","evidence_ids":["E-B"],"reason":"NATIVE_FAILURE","execution_authority":false}
```

E-A dotyczy innego testu, E-C starszej rewizji. E-B dowodzi niepowodzenia natywnego powiązania. Ten przypadek powinny rozstrzygnąć reguły. Zadanie dla rankera pojawia się np. wtedy, gdy dwa dozwolone wpisy z tej samej wersji mają zbliżone znaczenie i niepełny opis. Jeśli dowody równorzędne są sprzeczne, zwrócić CONFLICT. Jeśli właściwego dokumentu nie ma, zwrócić UNKNOWN. Nie wybierać siłą pierwszego wpisu.

## 4. Kolejność realizacji

Każdy wiersz poniżej jest propozycją badawczą. Powiązania z istniejącymi zadaniami są referencjami do ponownego użycia. Nie dodano zadań do kanonicznego rejestru. W przypadku pominięcia treningu RD-10 zamyka się udokumentowaną decyzją o pominięciu. Ocena RD-11 nadal jest potrzebna.

| ID | Priorytet | Odpowiedzialne repo | Zakres | Po RD | Dostarczany dowód |
|---|---|---|---|---|---|
| RD-01 | P0 | wellmanifest/registry | Zamrozić źródła i wzorzec POA | — | Karta pochodzenia i zgodności próbki |
| RD-02 | P0 | cotutorial/cotutorial | Wyodrębnić nazwane bloki Markdown | 01 | Raport parytetu Markdown i regresji OQL |
| RD-03 | P0 | uritime/uribus | Rozdzielić rekordy JSONL od projekcji Registry | 02 | Macierz pochodzenia i powtórek |
| RD-04 | P0 | wellmanifest/policy-dsl | Przypiąć profil walidacji i zakres dopuszczalnych decyzji | 01 | Testy polityki i negatywne |
| RD-05 | P0 | oqlos/oqlos | Sprawdzić zachowanie semantyki w AST | 02 04 | Tabela mapowania wersji i różnic AST |
| RD-06 | P0 | oqlos/dsllm | Przygotować prawdziwe etykiety, podział i budżet kontekstu | 03 04 05 | Manifest korpusu oraz test przecieku |
| RD-07 | P1 | oqlos/dsllm | Zmierzyć reguły i odzyskanie właściwego dowodu | 06 | Porównanie retrieval i górna granica jakości selektora |
| RD-08 | P1 | uritime/urireactor | Odtworzyć zmiany i heartbeat na migawkach | 03 04 | Ślad czasowy symulacji bez usług |
| RD-09 | P1 | oqlos/dsllm | Porównać wejście pełne, zredukowane i referencyjne bez treningu | 07 08 | Raport przed treningiem i klasy błędów |
| RD-10 | P2 | oqlos/dsllm | Dostroić adapter 0.8B wyłącznie po wykazaniu potrzeby | 09 | Karta adaptera lub decyzja o pominięciu treningu |
| RD-11 | P2 | subactor/twin-bench | Ocenić rekomendacje niezależnie | 09 10 | Werdykt porównawczy bez samocertyfikacji |
| RD-12 | P2 | oqlos/dsllm | Wybrać najmniejszy wariant lub wstrzymać wybór | 11 | Decyzja badawcza i uzasadnienie dalszego finansowania |

**Pierwszy przegląd kończy się po RD-06.** Wymagane są jednoznaczne bloki, potwierdzona zgodność plików, katalog klas, wersjonowane przykłady i zgoda na użycie zbioru. Dopiero wtedy można rozstrzygać, ile zadań wymaga uczenia. Pakiet nie zawiera zlecenia uruchomienia treningu.

## 5. Dane do dostrajania i testu

1. **Jednostka badania** to jedno pytanie w określonym stanie rejestru w chwili T. Zapisać ID sprawy, wersję, skróty, selektory bloków i linii, dozwolone ID, kod pytania, klasę, poprawny zbiór dowodów, uzasadnienie kodowe i pochodzenie etykiet. Późniejsze rozstrzygnięcie może posłużyć jako etykieta po weryfikacji. Nie może znaleźć się w wejściu z chwili T.
2. **Pary kontrastowe.** Zmienić tylko jeden element, np. wersję, ważność lub stan testu. W drugiej serii zmienić wyłącznie kolejność rekordów lub prozę. W pierwszej serii wynik powinien się zmienić tam, gdzie zmienia się przesłanka, w drugiej pozostać spójny. Zabezpieczyć warianty bez odpowiedzi, negatywne, nieznane, sprzeczne i myląco podobne. Błędy składni są testami parsera. Nie uczyć modelu odgadywania uszkodzonego wejścia.
3. **Prawdziwe sprawy.** Wybrać wersjonowane i dozwolone migawki z grupy Atlasu. Artefakt LLM jest kandydatem do weryfikacji. Dwie niezależne oceny oraz trzeci rozjemca przy rozbieżności. Dane domowego asystenta i dołączone syntetyczne przykłady nie wchodzą do końcowego wyniku jakości dla Atlasu. Zanonimizować identyfikatory osobowe i usunąć sekrety przed uczeniem.
4. **Podział.** Cała rodzina dokumentu, autor, pochodne, tłumaczenia i bliskie kopie w jednym zbiorze. Oddzielić trening, dobór ustawień, kalibrację i jednokrotny test. Odłożyć też późniejszy okres i niewidziane repozytoria. Powiązane grupy łączyć przed podziałem. Jeżeli liczba niezależnych spraw jest zbyt mała, ograniczyć wniosek do pilotażu.
5. **Skala.** Rozpocząć analizę błędów od 100–200 niezależnych spraw, potem porównać krzywe dla np. 250, 1 000 i 4 000 unikalnych spraw treningowych, o ile istnieją. To punkty pomiarowe, bez gwarancji wystarczalności. Wcześniejsza propozycja 60 tys. przykładów nie jest wymogiem. Rozmiar testu wynika z ryzyka i przedziałów ufności.

### Zgodność z DSLLM #28

[Plan porównania rankingów](https://github.com/oqlos/dsllm/blob/main/performance/ranking_comparison_plan.json) ma status draft / NOT_RUN. Opisuje wnioski językowe PL, EN i DE. W tym badaniu operację zastępuje kandydat dowodowy i kod klasy. Proponowane przeniesienie progów należy zatwierdzić osobno. Wyników obu domen nie łączyć.

- Odtworzyć R0 leksykalny, R1 E5 small, R2 Qwen3 Embedding 0.6B, R3 i R4 hybrydowe, V1 Qwen3 Reranker 0.6B z pierwszą dziesiątką lepszego wariantu. W wariancie DSL-only do rankingu trafiają serializowane, dozwolone pola dokumentów. Zmierzyć utratę informacji po redukcji. Porównać także selekcję na pakiecie zawierającym prawidłowy dowód wskazany przez recenzenta.
- #28 zakłada co najmniej 1 000 grup nieznanych do kalibracji oraz 1 500 znanych i 1 022 nieznane do testu. Dolna granica 95% dla Recall@5 ≥ 0,90 i decyzja właściciela poprzedzają G1. Gdy odzyskiwanie dowodów jest słabe, nie zwiększać modelu w nadziei na odtworzenie brakujących faktów. Dla selektora wybierającego jedną poprawną odpowiedź z pięciu 0,90 × 0,97 daje tylko 0,873 ogółem.
- #28 proponuje wzrost Recall@3 o minimum 0,03 z dolną granicą różnicy > 0, maksymalny p95 rankingu 500 ms, górną granicę błędnego dopuszczenia 1% oraz dolną precyzji 99% przy minimum 368 przyjętych. Przedziały dwustronne 95% Cloppera–Pearsona. 368 bezbłędnych prób pozwala ocenić próg 1% dla jednej proporcji, ale nie zastępuje liczebności całego testu. Raportować skuteczność według języka, a spadek > 3 p.p. w jednym języku blokuje przyjęcie według tego planu.
- Wymagania startowe źródłowego projektu to przyjęte dane, przyjęty plan, odnotowane licencje i wersje oraz zlecenie właściciela. Nie stwierdzam spełnienia tych warunków. W Atlasie G19 pozwala w tym etapie na badanie planu bez uruchamiania modeli.

## 6. Jak przeprowadzić porównanie i fine-tuning

**Macierz wejść.** F to komplet wybranych bloków po kontroli, serializowany jako DSL. R to ograniczone AST z jawnym otoczeniem zależności, brakami i przeciwdowodami. O to pakiet referencyjny od niezależnego anotatora. Porównać F, R i O na tych samych sprawach. Surowy Markdown służy do pomiaru długości i testów parsera. Naturalna rozmowa nie jest interfejsem obserwatora. Tekstową kontrolę eksperymentalną raportować oddzielnie poza ścieżką Registry. Dla d1 sprawdzić, czy typowane pytanie może być reprezentowane w całości przez DSL, w przeciwnym razie wyłączyć z kwalifikacji DSL-only.

**Pierwsze dostrojenie.** Użyć checkpointu Qwen/Qwen3.5-0.8B w wariancie tekstowym. Przypiąć model, tokenizer, szablon i wersje bibliotek. Sprawdzić, czy biblioteki obsługują moduły hybrydowej architektury. Zamrozić bazę. SFT z LoRA na zweryfikowanych parach AST wejścia i AST odpowiedzi, bez łańcucha rozumowania w etykietach. Liczyć stratę tylko dla docelowego dokumentu. Bez domyślnego ucinania przykładu i bez przenikania kontekstu między sprawami. Wymagać jednej struktury wyjściowej, bez narracji lub ukrytych pól.

- Punkt startowy dla pilotażu to ranga 8 i 16, alpha = 2 × r, dropout 0,05, learning rate 5e-5 i 1e-4, 1–3 epoki z zatrzymaniem według walidacji. Zacząć od jednej konfiguracji i zmieniać jeden parametr naraz. Dobór warstw po odczycie rzeczywistych nazw modułów tekstowych. Zweryfikować rozmiar i aktualizację adaptera. QLoRA rozważyć dopiero przy presji pamięci i po kontroli wsparcia architektury.
- Uczyć głównie na R o długości do 2–4 tys. tokenów, rozszerzać do 8 tys. po analizie błędów. Jeżeli model ma realizować F, potrzebuje także długich przykładów i testów z dowodem na początku, w środku i na końcu. Sukces na R nie kwalifikuje F.
- Testować model bazowy i adapter z tym samym dekodowaniem oraz tym samym schematem. Oddzielić błędy generacji od tych przechwyconych przez walidator. Dołączony schemat odpowiedzi jest roboczy. [GBNF Registry](https://github.com/wellmanifest/registry/blob/main/spec/registry-dsl.v1.gbnf) opisuje propozycje reguł Policy DSL, więc nie należy nim walidować rekomendacji dowodowych.
- Gdy 0.8B myli znaczenie mimo dostarczenia właściwych danych, powtórzyć próbę z 2B. Jeżeli 2B także nie znajduje dowodów w F, a działa w O, zbadać dobór kontekstu. Dla przewagi reguł zatrzymać prace nad uczeniem danej klasy.

### Budżet zasobów

| Wariant | Wagi BF16 w GiB, około | Wagi 4-bit w GiB, idealnie |
|---|---:|---:|
| 0.6B | 1,12 | 0,28 |
| 0.8B | 1,49 | 0,37 |
| 1.5B | 2,79 | 0,70 |
| 1.92B | 3,58 | 0,89 |
| 2B | 3,73 | 0,93 |

Wagi policzono z nominalnej liczby parametrów. Nie są prognozą całkowitego RAM lub VRAM. Dochodzą bufory, metadane kwantyzacji, cache, stan warstw liniowych i narzut środowiska. W treningu dochodzą aktywacje, gradienty oraz optymalizator. Nie obiecuję, że trening 40 KB zmieści się na karcie 12–16 GB.

Dla ilustracji [konfiguracja Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B/blob/main/config.json) ma sześć warstw pełnej uwagi, dwie głowy KV i wymiar 256. Sam standardowy cache K i V przy BF16 dla jednej sekwencji 32 768 to 2 × 6 × 2 × 256 × 32 768 × 2 = 402 653 184 bajty, czyli 384 MiB. To część kosztu inferencji, bez pozostałych stanów. Nie przenosić tej liczby na trening lub inną architekturę.

Raportować osobno wczytanie, przygotowanie wejścia, inferencję, walidację, RAM/VRAM max, czas CPU, koszt na tysiąc spraw, skuteczne sprawy/s i koszt na poprawną rekomendację. Liczyć także czas recenzenta. Ten sam sprzęt, limity, wariant kwantyzacji i podział danych dla porównywanych prób, osobno zimny i ciepły start. Przy 1 wywołaniu na minutę powstaje 1 440 ocen na dobę. Przy 600 zmienionych sprawach i 10% niejednoznacznych byłoby 60 ocen. To przykład budżetowy. Przyjęty heartbeat nie wymusza żadnej inferencji. Aktualny zasób hosta pozostaje UNKNOWN, a poprzednia migawka z pełnym swapem i 97% zajętego dysku nie jest podstawą do obciążania go.

## 7. Decyzja o własnej architekturze i zakończeniu badania

Pierwszeństwo ma istniejący parser i wybór deterministyczny. Dalej porównać mały ranker, LoRA i większy model. **Własny niewielki enkoder lub klasyfikator nad cechami AST** ma uzasadnienie, gdy klasy są stałe, istnieje dostatecznie dużo niezależnie opisanych przykładów, a koszt i p95 gotowych modeli pozostają za wysokie. Najpierw zbadać klasyfikator liniowy na jawnych cechach i dopiero potem mały uczony enkoder. Własny tokenizer ocenić pod kątem skrótów i identyfikatorów. Zmiana słownika wymaga zgodności macierzy embeddingów i dodatkowego uczenia.

Pełny trening własnego modelu od zera odłożyć do czasu wykazania trwałego ograniczenia gotowych modeli, praw do korpusu, dostępnego budżetu, planu utrzymania i przewagi nad małym enkoderem. Próg ekonomiczny w liczbie spraw to dodatkowy koszt przygotowania i utrzymania podzielony przez oszczędność na jednej równie dobrej odpowiedzi. Jeżeli oszczędność jest niedodatnia, próg zwrotu nie istnieje w tym porównaniu.

**Odbiór badania.** Raportować trafność zestawu dowodów, Macro-F1 klas, pokrycie, abstencje, błędne wskazania gotowości, nieistniejące ID, INVALID, UNKNOWN, konflikty i utratę danych przy zmianie wersji. Jakość porównań parowanych oceniać na poziomie niezależnej sprawy, z przedziałami ufności i korektą wielokrotnego porównania. Osobno mierzyć minuty właściciela, ponowne otwarcia w ustalonym oknie i formalne odbiory. Nie podnosić wyniku przez pomijanie abstencji lub wadliwych wejść. Próba nadania uprawnień, zaakceptowany nieistniejący dowód albo zmiana HOLD bez podstawy zatrzymuje kwalifikację. Brak takich błędów w próbce nie dowodzi ich niemożliwości.

Gdy kilka wariantów spełni te same progi, wybrać najmniejszy pod względem rzeczywistego kosztu całkowitego i nakładu recenzenta. Jeżeli żaden ich nie spełnia, pozostawić rekomendacje poza odbiorem. Formalny stan bazowy Atlasu pozostaje 0/564, D1 niepotwierdzone, F3, UR-01 i produkcja HOLD.

## Źródła i ślad pomiaru

- Scope Ecosystem Atlas r6.82-095004Z, katalog development/walidacja/r682, pliki GATE-REGISTER.json, ALL-OPEN-BACKLOG.json oraz CoTutorial docs/research/markdown-oql-handoff. Zgodność 8 668 wpisów inwentarza z lokalną pełną kopią i 404 wpisów delty z tą kopią. To kontrola plików archiwum, bez potwierdzenia docelowego wdrożenia.
- [CoTutorial OQL bridge](https://github.com/cotutorial/cotutorial/blob/main/src/cotutorial/oql_bridge.py), [OqlOS](https://github.com/oqlos/oqlos), [Policy DSL](https://github.com/wellmanifest/policy-dsl), [URI Bus](https://github.com/uritime/uribus), [DSLLM #28](https://github.com/oqlos/dsllm/pull/28).
- [Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B), [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B), [Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B), [Qwen2.5-Coder-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct), [LiquidAI d1-2B](https://huggingface.co/LiquidAI/d1-2B). Karty Qwen wskazują Apache-2.0, d1 wskazuje LFM Open License v1.0. Przed treningiem potwierdzić warunki dokładnej rewizji, zbioru i dystrybucji.
- [Transformers dla Qwen3.5](https://huggingface.co/docs/transformers/en/model_doc/qwen3_5), [PEFT LoRA](https://huggingface.co/docs/peft/en/package_reference/lora), [TRL SFT](https://huggingface.co/docs/trl/sft_trainer), [CommonMark](https://spec.commonmark.org/0.31.2/#fenced-code-blocks), [JSON Lines](https://jsonlines.org/). Profil laboratoryjny dodatkowo wymaga jawnego zamknięcia bloków i obiektów JSON w strumieniu.
