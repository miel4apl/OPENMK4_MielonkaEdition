# MPK4 Mielonka — wersja ostateczna (FULL bez profili, custom pady i custom knoby)

Firmware do Akai MPK mini IV łączący: czytelniejszy wyświetlacz („wyświetlacz jak instrument”),
screen bridge (lustro ekranu na komputerze), polifoniczny piano roll z **automatycznym zoomem
do nagranych nut** oraz zoom LCD ×2/×4.
Profile Roland JUNO-DS61 i Koala Sampler są w tej wersji **celowo usunięte** — na nie przyjdzie
czas. Menu TRACKS ich nie pokazuje, nic nie trzeba wyłączać.
Projekt otwarty (MIT), niepowiązany z Akai/inMusic — wgrywasz na własną odpowiedzialność.
Bootloader Akai zostaje nietknięty; powrót do stock i recovery SHIFT+UNDO przy podłączaniu działają.

**Wersja ostateczna z 30 grudnia 2026 r.** Zawiera: czytelniejszy wyświetlacz, piano roll z auto-zoomem, zoom LCD ×2/×4, KEY VELOCITY, zakładki PADS/KNOBS (custom pady NOTE/CC banki A/B, custom knoby K1–K8), screen bridge Python/HTML oraz flashowanie przez HTML (`tools/flash.html`, Chrome/Edge, WebHID).

## Auto-zoom piano rolla
Nagrywasz nuty, a piano roll sam dopasowuje widok do nagranych nut aktywnego tracka: rzędy od
najniższej do najwyższej nuty (7–24 rzędów), kolumny na zakresie kroków z nutami (8–16; dłuższy
zakres podąża za kursorem i playheadem). Kursor zawsze w kadrze, okno dojeżdża płynnie po edycji.
Kilka nut = wielkie komórki na cały ekran. W nagłówku `AUTO` + zakres, np. `1-8/16`.
Tryb manualny 16×12: **OCT − i OCT + razem** w trybie EDIT albo menu GLOBAL → **ROLL ZOOM**.

Obsługa piano rolla (EDIT: SHIFT + klawisz EDIT): enkoder = kroki, **−/+ = rząd wysokości**
(półton w dół/górę; enkoder wciśnięty+obrót działa tak samo), klik enkodera i pady
włączają/wyłączają nutę kursora w kroku (polifonia do 8 nut), klawisze ustawiają nuty/akordy,
OCT −/+ = kursor o oktawę, **SHIFT+−/+ = strona 8 kroków**, SHIFT+enkoder = długość tracka.
**Przytrzymaj klawisz (np. C1) i kręć enkoderem**: w prawo klocek nuty wydłuża się o kroki,
w lewo skraca (min. 1 krok, maks. do końca tracka; popup `NOTE LEN`). Gate jest wspólny dla
całego kroku, więc akord wydłuża się cały naraz.
**SHIFT+UNDO w piano rollu kasuje wszystko z aktywnego tracka** jednym ruchem — UNDO przywraca.

## Zoom LCD ×2/×4
SHIFT + klik enkodera: OFF → ×2 → ×4 → OFF (każdy ekran). Przesuwanie: enkoder i −/+;
w menu i piano rollu SHIFT+enkoder i SHIFT+−/+. Menu GLOBAL → ZOOM. Screen bridge pokazuje
oryginalny pełny ekran 160×80. Zoom tylko na czas sesji.

## Menu: pięć zakładek TRACKS · ARP · GLOBAL · PADS · KNOBS
Przyciski − / + przełączają zakładki na dole ekranu menu. Obok GLOBAL są dwie nowe pozycje:
**PADS** (PAD COLOR, PAD MODE i cała custom konfiguracja padów) oraz **KNOBS** (KNOB MODE
i custom konfiguracja pokręteł K1–K8). W GLOBAL zostały m.in. KEY VELOCITY, ZOOM i ROLL ZOOM.
Wszystkie opcje zapisywane w pamięci urządzenia.

## Opcje sprzętowe
- **KEY VELOCITY** (zakładka GLOBAL) — krzywa velocity klawiatury: SOFT / NORMAL (domyślna) / HARD / FIXED;
  wartość dla FIXED ustawiasz w **VEL FIXED** (1–127, domyślnie 100). FULL LEVEL nadal daje 127.
- **PAD COLOR** (zakładka PADS) — kolor LED padów: THEME (domyślny, z motywu) / RED / ORANGE / YELLOW / GREEN /
  CYAN / BLUE / PURPLE / PINK / WHITE. Pady są RGB, paleta pełna.
- **KNOB MODE** (zakładka KNOBS) — tryb pokręteł K1–K8: ABS (dokładny, bez akceleracji; CC jako wartość 0–127),
  REL (domyślny; edycja z akceleracją, CC jako 64+delta), STEP (krokowy: jeden tick = zmiana
  o 1 bez akceleracji, np. MIDI channel tracka 1→2→3 bez uciekania wartości).

## Custom pady (PAD MODE = CUSTOM)
Zakładka **PADS** → **PAD MODE** ustaw na `CUSTOM`. Dwa banki **A i B** przełącza przycisk **BANK**
(SHIFT + BANK nadal daje sloty patternów). Każdy pad ustawiasz osobno:
**PAD EDIT** (A1–A8, B1–B8), **PAD TYPE** (NOTE albo CC), **PAD NOTE/CC** (numer 0–127),
**PAD CHANNEL** (1–16 albo TRACK = kanał aktywnego tracka; tylko TRACK nagrywa do loopera),
**PAD VEL/ON** (NOTE: HIT = velocity z uderzenia albo stała 1–127; CC: wartość ON),
**PAD CC OFF** (wartość OFF przy zwolnieniu), **PAD TOGGLE** (MOMENTARY / TOGGLE),
**PAD LED** (własny kolor LED pada). Domyślnie bank A: nuty 36–43, bank B: 44–51.

## Custom knoby K1–K8 (warstwa PLUGIN/DAW)
Włącz warstwę przyciskiem PLUGIN/DAW. Każde pokrętło ustawiasz osobno w zakładce **KNOBS**:
**KNOB EDIT** (K1–K8), **KNOB CC** (numer 0–127), **KNOB CHANNEL** (1–16 albo TRACK),
**KNOB MIN / KNOB MAX** (zakres dla ABS/STEP), **KNOB C-MODE** (ABS / REL / STEP / GLOBAL),
**KNOB INVERT** (odwrócenie kierunku). Domyślnie CC 24–31, TRACK, 0–127, GLOBAL.

## Screen bridge
`python tools/screen_bridge/screen_bridge.py` (szczegóły: tools/screen_bridge/README.md).
Most działa z tym firmware od razu, bez zmian po stronie komputera.

## Wgranie (bezpiecznie, krok po kroku)
Na Windows komendy zaczynaj od `py`, na macOS/Linux od `python3`. Ścieżki poniżej w wersji
windowsowej (ukośniki odwrotne); na macOS/Linux zamień `\` na `/`.

1. Zainstaluj zależności (raz): `py -m pip install mido python-rtmidi hidapi`
2. Pobierz obraz stock (raz; flasher składa z niego pełny obraz w pamięci):
   `py tools\fetch_stock.py` — musi pokazać „stock image OK”.
   Kopia zapasowa programów `py tools\mpk4_backup.py` działa tylko na firmware Akai;
   skoro masz już Open MPK4, ten krok pomijasz.
3. Dry-run — MUSI pokazać `image OK` (nic jeszcze nie jest wysyłane):
   `py tools\mpk4_flash.py flash firmware\openmpk4_app_package.bin`
4. Dopiero po `image OK` wgrywaj:
   `py tools\mpk4_flash.py flash firmware\openmpk4_app_package.bin --write`
   Flasher zapyta raz o potwierdzenie (`yes`). MPK podłącz bezpośrednio USB, nie przez hub;
   zamknij FL Studio i screen bridge, żeby port MIDI był wolny.
5. Nie odłączaj USB podczas wgrywania. Po restarcie MPK wstaje z nowym firmware;
   wzorce i ustawienia zostają.
6. Recovery w razie problemów: przytrzymaj SHIFT+UNDO przy podłączaniu USB (ekran „Upgrade”),
   wgraj ponownie albo wróć do stocka: `py tools\mpk4_flash.py flash stock --write`.

## Wgranie z przeglądarki (WebHID, tylko Chrome/Edge)
Alternatywa bez Pythona przy samym wgrywaniu: otwórz **`FLASHOWANIE.html`** z tej paczki
(ta sama strona co `tools/flash.html`) w Chrome albo Edge. Bootloader MPK mini IV to USB HID
(09E8:005D), więc strona używa WebHID (nie Web Serial); Firefox/Safari/iOS tego nie mają.
Strona nigdy nie flashuje sama: najpierw dry-run lokalnie, potem odczyt trybu urządzenia,
a zapis dopiero po zaznaczeniu zgody, wpisaniu `TAK` i dodatkowym potwierdzeniu.

1. Wskaż firmware: `firmware/openmpk4_app_package.bin` oraz obraz stock
   `MPKminiIV_v1.41_stock.bin` (pobrany raz przez `tools/fetch_stock.py`, zwykle w `~/.openmpk4/`;
   strona go nie pobiera i weryfikuje przypiętym sha256). Dry-run musi pokazać „image OK”,
   wersję i sha256 obrazu oraz plan zapisu — te same bramki co `mpk4_flash.py`.
2. Wejdź w tryb aktualizacji: odłącz USB, przytrzymaj **SHIFT+UNDO**, podłącz USB (ekran „Upgrade”)
   — albo użyj przycisku SysEx na stronie, gdy klawiatura pracuje normalnie.
3. Kliknij „Połącz z MPK mini IV…”, wybierz urządzenie; strona pokaże tryb bootloadera i wersję.
4. Zaznacz zgodę, wpisz `TAK`, kliknij FLASHUJ i potwierdź. Nie odłączaj USB; pasek pokazuje postęp.
   Przerwanie przed ostatnim pakietem jest bezpieczne: klawiatura zostaje w trybie aktualizacji.
5. Po zapisie strona sprawdza wersję (C4) i kończy (C3); klawiatura wstaje z nowym firmware.
   Recovery jak wyżej (SHIFT+UNDO). Powrót do stocka też ze strony: wskaż stock i kliknij
   „Użyj wskazanego stocka jako obrazu”.
6. Bez sprzętu możesz najpierw przejść całość na wbudowanym symulatorze bootloadera (bez USB).

Uwaga: strona nie była testowana na fizycznej klawiaturze — pierwszy zapis zrób świadomie,
z kablem bezpośrednio w komputerze (nie hub) i zamkniętym FL Studio/screen bridge.
Droga pythonowa powyżej zostaje drogą referencyjną.

Plik firmware: `firmware/openmpk4_app_package.bin` (116408 B, wersja 40.07,
sha256 c902efc976ff8084ba0d874596d5354916c5a0df5487fcc48842074e307bd8e5).

## Dokumentacja (jak w oryginalnym repo)
Ta paczka zawiera dokumentację jak oryginalne repo giusmarci/open-mpk4, zaktualizowaną o nasze
zmiany: `README.md` (przegląd + sekcja wersji FULL bez profili), `docs/MANUAL.md` (pełna
instrukcja obsługi, w tym zakładki PADS i KNOBS) oraz cały folder `docs/` — m.in.
`docs/PL-ZMIANY.md` (zmiany Patryka po polsku), `docs/PL-WYSWIETLACZ.md` (wyświetlacz i screen
bridge), `docs/ARCHITECTURE.md`, `docs/hardware/` i zrzuty ekranów w `docs/img/`.
