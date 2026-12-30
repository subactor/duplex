# 0.9.0 • laboratorium mediów

- Dodano /studio/live i osobny profil compose.lab.yaml z Chromium, Xvfb, x11vnc i websockify. Poprzedni /studio/rtc pozostaje dostępny.
- Sygnał w każdą stronę ma inną częstotliwość. Kod odbiorczy mierzy widmo i liczniki RTP, a obraz po dekodowaniu wykorzystuje do odczytu pola, koloru i sylwetek.
- Dodano wznawianie przez nową parę WebRTC, kontrolę epoki i tury, jawne ponowienie zapisu oraz odczyt po kursorze.
- Oddzielny strumień syntetycznych obserwacji ma przypiętą rewizję Registry, kontrolę znanego profilu, poprzedni skrót, limit i ochronę przed konfliktami. Stare API i tabele pozostają dostępne. Do prób użyj nowego projektu Compose.
- Dodano testy kontraktu, awarii, pikseli, kodeków, klienta, pełnego pulpitu oraz odtworzenia kontenera. Zestaw testowy nie wystawia portu VNC 5900.
