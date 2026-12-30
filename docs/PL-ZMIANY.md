# MPK4 Mielonka — wersja ostateczna: zmiany Patryka (FULL bez profili) — wyświetlacz + screen bridge + piano roll z auto-zoomem

Ta wersja (`open-mpk4-full`, branch `bez-profili`) łączy w jednym firmware: czytelniejszy wyświetlacz
i wizję „wyświetlacz jak instrument”, screen bridge (lustro ekranu na komputerze), polifoniczny
piano roll z automatycznym zoomem oraz zoom LCD ×2/×4. Profile Roland JUNO-DS61 i Koala Sampler
są celowo usunięte — na nie przyjdzie czas; menu TRACKS ich nie pokazuje.

## Piano roll: AUTOMATYCZNY ZOOM do nagranych nut (domyślnie włączony)

Nagrywasz nuty, a piano roll **sam dopasowuje widok do tego, co jest nagrane** na aktywnym tracku:
- **rzędy (wysokość):** od najniższej do najwyższej nagranej nuty (min. 7 rzędów, maks. 24 = 2 oktawy);
- **kolumny (kroki):** zakres kroków z nutami (min. 8, maks. 16; przy dłuższym zakresie okno podąża
  za kursorem i playheadem);
- kursor (krok i wysokość) zawsze jest w kadrze; po nagraniu nowej nuty okno **płynnie** dojeżdża
  do nowego zakresu, zamiast skakać;
- efekt: kilka nut = wielkie, czytelne komórki na cały ekran, zamiast pustej siatki 16×12.
  W nagłówku widać `AUTO` i zakres kroków, np. `1-8/16`.

![Piano roll z auto-zoomem](pl-piano-roll-auto.png)

![Auto-zoom podczas odtwarzania — playhead w kadrze](pl-piano-roll-auto-play.png)

**Tryb manualny** (stała siatka 16 kroków × 12 rzędów, oktawa kursora): **OCT − i OCT + razem**
w trybie EDIT przełącza AUTO/MANUAL; to samo w menu GLOBAL → **ROLL ZOOM** (AUTO/MANUAL).
W nagłówku widać wtedy `MAN`.

![Piano roll manualny 16×12](pl-piano-roll-manual.png)

## Zoom LCD ×2 / ×4 (powiększenie na samym wyświetlaczu MPK)

- **SHIFT + klik enkodera** przełącza OFF → ×2 → ×4 → OFF (działa na każdym ekranie);
- przesuwanie wycinka: **enkoder** (lewo/prawo) i **− / +** (góra/dół); w menu i w piano rollu
  przesuwa **SHIFT + enkoder** oraz **SHIFT + − / +**, żeby enkoder dalej nawigował/edytował;
- to samo w menu GLOBAL → **ZOOM** (OFF/X2/X4); w rogu ekranu jest plakietka X2/X4 i minimapa pozycji;
- zoom jest tylko na czas sesji (po włączeniu zasilania jest OFF) i nie wpływa na MIDI ani looper;
- **screen bridge pokazuje oryginalny, pełny ekran 160×80** — zoom jest pomocą czytelności małego LCD,
  a na komputerze i tak masz duży obraz.


Fork projektu [open-mpk4](https://github.com/giusmarci/open-mpk4) (MIT) — otwarte firmware do Akai MPK mini IV.
Wyświetlacz ma 160×80 px, więc „czytelniej" znaczy tu: większy/kontrastowszy tekst tam, gdzie się mieści,
a nie nowy font. Model nut nie wymagał zmian: looper od początku trzyma do 8 nut na krok
(`LOOP_STEP_NOTES`), brakowało tylko widoku siatki i edycji pojedynczych wysokości.

## Co zmieniono

### Ekran (czytelność)
- Motywy: jaśniejszy kolor `dim` i wyraźniejsze linie siatki w motywach ciemnych, ciemniejszy `dim`
  w jasnych (EMBER, OP NEON, LCD OLIVE, AMBER, PAPER, PHOSPHOR) — opisy drugoplanowe przestały znikać.
- Pasek statusu i stopka: etykiety w kolorze `ink` zamiast przygaszonego `dim`.
- HOME: nazwa stylu i „co gra teraz" w skali 2, gdy się mieszczą; etykiety padów w `ink`.
- TRACKS: wyższe paski nut (5 px zamiast 3), podświetlony wiersz aktywnego tracka, jaśniejsze etykiety.
- MENU: niewybrane wiersze w `ink` zamiast `dim`.
- STEP: nagłówek i kursor w skali 2 (patrz niżej).

### Polifoniczny step editor (piano roll w stylu FL Studio)
Widok STEP to teraz siatka **16 kroków × 12 rzędów wysokości** (oktawa kursora, najwyższa nuta na górze):
- każda nuta kroku to wypełniona komórka — akordy widać od razu (do 8 nut na krok);
- rzędy czarnych klawiszy są przyciemnione, co 4 kroki jest separator ćwierćnuty;
- grający krok jest podświetlony kolumną, wybrany krok ma pomarańczowy pasek u dołu;
- komórka kursora jest obramowana; nuty spoza pokazanej oktawy mają marker na górnej/dolnej krawędzi kolumny;
- stopka: `CUR` (wysokość kursora), `VEL`, `GATE`, `NTS` (ile nut ma krok, np. 4/8).
- Pady świecą jasno, gdy krok zawiera wysokość kursora, słabiej, gdy ma tylko inne nuty.

![Piano roll](pl-piano-roll.png)

## Obsługa piano rolla (tryb EDIT: SHIFT + klawisz EDIT)

| Kontrola | Działanie |
|---|---|
| Enkoder (obrót) | ruch kursora po krokach (kolumny) |
| − / + | ruch kursora po wysokościach (rzędy, półtony): **+** rząd wyżej, **−** rząd niżej |
| Enkoder wciśnięty + obrót | to samo co − / + (rzędy, półtony) |
| Enkoder (klik) | włącz/wyłącz nutę kursora w wybranym kroku |
| Pady 1–8 | włącz/wyłącz nutę kursora w kroku pada (strona 8 kroków); inne nuty kroku zostają |
| Klawisze | ustaw nutę kroku; przytrzymane kilka = akord; kursor przeskakuje na zagraną wysokość |
| Przytrzymany klawisz + obrót enkodera | **długość klocka nuty**: w prawo wydłuża o kroki, w lewo skraca (min. 1 krok, maks. do końca tracka); klocek rośnie w siatce na kolejne kolumny, popup `NOTE LEN` pokazuje długość w krokach |
| OCT − / OCT + | przesunięcie kursora o oktawę (w trybie EDIT zamiast oktawy grania) |
| OCT − + OCT + razem | przełączenie auto-zoomu piano rolla AUTO/MANUAL |
| SHIFT + − / + | poprzednia/następna strona 8 kroków (strony padów) |
| SHIFT + UNDO | **usuń wszystko z piano rolla**: kasuje cały aktywny track jednym ruchem; UNDO przywraca (jak SHIFT + REC / CLEAR) |
| K1 / K2 / K3 / K4 / K5 / K6 / K7 | transpozycja kroku / velocity / gate / probability / ratchet / accent / swing |
| K8 | tempo (jak wszędzie) |
| SHIFT + enkoder | długość tracka w krokach |

Uwagi: velocity, gate, probability, ratchet i accent są wspólne dla całego kroku (tak trzyma je model
loopera) — pojedyncze nuty kroku nie mają osobnych wartości, więc wydłużanie klocka przytrzymanym
klawiszem wydłuża wszystkie nuty tego kroku (cały akord) naraz. Długość 1 krok = gate 50%, każdy
kolejny krok dokłada 100% (2 kroki = 150% itd.); stopka pokazuje to jako `GATE`. Usunięcie ostatniej
nuty kasuje krok.
Każda edycja jest „take'iem", więc UNDO działa jak wcześniej.

## Budowanie i testy

```sh
cd firmware
make test        # testy hostowe core + app (wymaga arm-none-eabi-gcc do ostatniego kroku)
make             # pakiet aplikacji: build/openmpk4_app_package.bin
```

(W tym forku Makefile linkuje testy hostowe z `-lm`, czego brakowało upstreamowi na Linuksie.)

Do builda firmware potrzebny jest toolchain Arm GNU (`arm-none-eabi-gcc`) i `make`.

## Bezpieczne wgranie (na Twoim komputerze, z podłączoną klawiaturą)

Nigdy nie wgrywaj bez dry-runa. Bootloader Akai nie jest ruszany, powrót do oryginału jest zawsze możliwy.

```sh
python3 -m pip install mido python-rtmidi hidapi
python3 tools/fetch_stock.py            # oryginalny obraz Akai, zweryfikowany; ma skończyć się "stock image OK"
python3 tools/mpk4_backup.py            # kopia zapasowa Twoich programów
python3 tools/mpk4_flash.py flash firmware/build/openmpk4_app_package.bin          # DRY RUN: musi pokazać "image OK"
python3 tools/mpk4_flash.py flash firmware/build/openmpk4_app_package.bin --write  # dopiero teraz zapis; nie odłączaj klawiatury
```

Powrót do firmware Akai:

```sh
python3 tools/mpk4_flash.py flash stock          # dry run
python3 tools/mpk4_flash.py flash stock --write
```

Recovery, gdyby coś poszło nie tak: odłącz klawiaturę, przytrzymaj **SHIFT + UNDO**, podłącz ponownie —
ekran pokaże „Upgrade" i flasher zadziała od nowa. Jeśli którakolwiek komenda pokaże `REFUSED`/`FAILED`
albo coś nieoczekiwanego: zatrzymaj się i nie omijaj zabezpieczeń.

## Opcje sprzętowe (FULL bez profili)

Menu ma pięć zakładek na dole ekranu: **TRACKS · ARP · GLOBAL · PADS · KNOBS**
(przyciski − / + przełączają zakładki). KEY VELOCITY jest w GLOBAL, PAD COLOR i custom pady
w zakładce **PADS**, a KNOB MODE i custom knoby w zakładce **KNOBS**. Wszystkie opcje
zapisywane w pamięci urządzenia:

- **KEY VELOCITY** — krzywa velocity klawiatury: `SOFT` (lekki dotyk już gra głośno),
  `NORMAL` (jak grasz, domyślna), `HARD` (trzeba mocniej uderzyć), `FIXED` (stała wartość
  z opcji **VEL FIXED**, 1–127, domyślnie 100). FULL LEVEL nadal wygrywa (127).
- **PAD COLOR** (zakładka PADS) — kolor LED padów: `THEME` (kolor motywu ekranu, domyślny) albo `RED`,
  `ORANGE`, `YELLOW`, `GREEN`, `CYAN`, `BLUE`, `PURPLE`, `PINK`, `WHITE`. Pady są RGB
  (3 kanały po 0–31), więc paleta jest pełna; kolor zastępuje kolor bazowy padów, stany
  (aktywny track, kolejka, zaznaczenie) nadal widać po jasności i kolorze ostrzegawczym.
- **KNOB MODE** (zakładka KNOBS) — tryb pokręteł K1–K8, trzy osobne funkcje:
  - `ABS` — absolutny: edycja parametrów dokładna, bez akceleracji; w warstwie CC wysyła
    wartość 0–127.
  - `REL` — relative (domyślny, dotychczasowe czucie): edycja z akceleracją przy szybkim
    kręceniu; w warstwie CC wysyła `64 + delta`.
  - `STEP` — krokowy: jeden tick pokrętła = zmiana parametru o 1, bez akceleracji i bez
    skalowania do zakresu — np. MIDI channel tracka zmienia się 1→2→3 i nie ucieka.
    W warstwie CC wartość zmienia się krokowo o 1.

## Custom pady i custom knoby (FULL bez profili)

Custom pady edytujesz w zakładce **PADS**, custom knoby w zakładce **KNOBS**;
wszystko zapisywane w pamięci urządzenia:

- **PAD MODE** (zakładka PADS) — tryb padów: `CHORDS` / `NOTES` / `CC` / `PROG CHNG` / **`CUSTOM`**.
- **Custom pady** (PAD MODE = CUSTOM): dwa banki **A i B** przełączane przyciskiem **BANK**
  (SHIFT + BANK nadal daje sloty patternów). Każdy pad ustawiasz osobno: **PAD EDIT** wybiera
  pad (A1–A8, B1–B8), potem:
  - **PAD TYPE** — `NOTE` albo `CC`;
  - **PAD NOTE/CC** — numer nuty MIDI albo numer kontrolera CC (0–127);
  - **PAD CHANNEL** — kanał MIDI 1–16 albo `TRACK` (kanał aktywnego tracka; tylko wtedy
    pad nagrywa się do loopera);
  - **PAD VEL/ON** — dla NOTE: `HIT` (velocity z siły uderzenia) albo stała 1–127;
    dla CC: wartość ON wysyłana przy wciśnięciu;
  - **PAD CC OFF** — wartość OFF wysyłana przy zwolnieniu (tylko CC);
  - **PAD TOGGLE** — `MOMENTARY` (działa, póki trzymasz) albo `TOGGLE` (wciśnięcie przełącza
    ON/OFF; pad świeci, gdy jest ON);
  - **PAD LED** — własny kolor LED pada (`THEME` = kolor z PAD COLOR / motywu).
  Domyślnie: bank A nuty 36–43, bank B nuty 44–51, kanał TRACK, velocity z uderzenia.
- **Custom knoby K1–K8** (zakładka KNOBS, warstwa PLUGIN/DAW): **KNOB EDIT** wybiera pokrętło (K1–K8), potem:
  - **KNOB CC** — numer kontrolera 0–127;
  - **KNOB CHANNEL** — kanał 1–16 albo `TRACK` (tylko wtedy nagrywa się jako automatyzacja);
  - **KNOB MIN / KNOB MAX** — zakres wartości dla trybów ABS i STEP;
  - **KNOB C-MODE** — tryb tego pokrętła: `ABS` / `REL` / `STEP` albo `GLOBAL`
    (podąża za opcją KNOB MODE; domyślnie);
  - **KNOB INVERT** — odwrócenie kierunku kręcenia.
  Domyślnie: CC 24–31, kanał TRACK, zakres 0–127, tryb GLOBAL — czyli jak dotychczas.

## Flashowanie przez HTML

`tools/flash.html` — strona do wgrywania firmware z przeglądarki Chrome/Edge (WebHID), offline, po polsku. Najpierw lokalny dry-run z tymi samymi bramkami weryfikacji obrazu co `mpk4_flash.py` (wersja, sha256, plan zapisu); zapis dopiero po wyraźnym potwierdzeniu. Recovery: SHIFT+UNDO przy podłączaniu USB. Powrót do stocka Akai przez ten sam interfejs.

## Wersja ostateczna (2026-12-30)

MPK4 Mielonka w ostatecznym kształcie: czytelniejszy wyświetlacz, piano roll z auto-zoomem, zoom LCD ×2/×4, KEY VELOCITY, zakładki PADS/KNOBS z custom padami (NOTE/CC, banki A/B) i custom knobami K1–K8, screen bridge Python/HTML, flashowanie HTML. Profile JUNO-DS61 i KOALA celowo usunięte — na nie przyjdzie czas.
