# Czytelniejszy wyświetlacz — Open MPK4 (oryginał giusmarci/open-mpk4)

Ta gałąź pracy bierze **oryginalne** repozytorium
[giusmarci/open-mpk4](https://github.com/giusmarci/open-mpk4) (branch `main`)
i poprawia **wyłącznie czytelność wyświetlacza 160×80**. Logika muzyczna,
looper, MIDI, mapowanie padów/pokręteł, format zapisu, bootloader i `tools/`
są bez zmian.

## Co zmieniono

### Kontrast motywów (`firmware/src/gfx.c`)
- `dim` rozjaśniony w motywach ciemnych (EMBER, OP NEON, AMBER, PHOSPHOR)
  i przyciemniony w jasnych (LCD OLIVE, PAPER, DMG).
- `line` wzmocniony we wszystkich motywach — dzielniki i ramki są wyraźniejsze.
- `dim` zostaje tylko dla elementów naprawdę nieaktywnych.

### Etykiety w `ink` zamiast `dim`
- Pasek statusu: numer ekranu, „BPM” i stan zegara (INT/EXT) w `ink`.
- Stopka: etykiety kolumn w `ink` (wartości jak wcześniej).
- HOME: napis „BAR” i nieaktywne pady w `ink`.
- TRACKS: nieaktywne etykiety T1–T8 w `ink` (wyciszone w `dim`),
  numery kanałów w `dim` zamiast `line`, paski nut wyższe (5 px zamiast 3 px).
- CHORD: stopień/typ akordu oraz „NEXT” i następny akord w `ink`.
- STEP: numery kroków i linia zakresu padów w `ink`, kropki stron w `dim`,
  pusty krok to czytelny kwadrat 3×3 zamiast jednego piksela.
- ARP: linia ścieżki i etykiety „OCT” w `ink`.
- MENU: niewybrane wiersze i zakładki w `ink`, pasek przewijania szerszy (2 px)
  i w `dim` zamiast `line`.
- WHEEL/picker: „PLAY A CHORD”, nazwy efektów i „RELEASE SHIFT TO PLAY” w `ink`.

### Popup pokrętła (`firmware/src/ui/ui.c`)
- Nazwa parametru w skali 2, gdy mieści się w szerokości (inaczej skala 1),
  zawsze w `ink`.
- Jednostka i identyfikator pokrętła (K1–K8) w `ink`.
- Pod dużą wartością pasek wartości (ramka + wypełnienie w kolorze akcentu),
  zsynchronizowany z pierścieniem pokrętła.
- Popup tracka/efektu/wiadomości: linie pomocnicze („CH …”, „EFFECT …”,
  nagłówek wiadomości) w `ink`.

Układ ekranów bez zmian: nagłówek (pasek statusu) / treść / stopka.

## Zrzuty ekranów

Wygenerowane z prawdziwego kodu UI przez screen bridge (niżej), motyw EMBER:

![HOME](img/pl-ekran-home.png)
![TRACKS](img/pl-ekran-tracks.png)
![STEP](img/pl-ekran-step.png)
![MENU](img/pl-ekran-menu.png)
![Popup pokrętła](img/pl-ekran-popup-pokretla.png)

Wszystkie ekrany we wszystkich motywach:
![Ekrany i motywy](img/pl-ekrany-wszystkie-motywy.png)

## Screen bridge (opcjonalny, tylko na komputerze)

`docs/screen-bridge/screen_bridge.py` kompiluje istniejący harness UI
(`firmware/test/ui/harness.c`) razem z kodem `gfx`/`ui` firmware'u
kompilatorem hosta i kopiuje wybrane zrzuty PNG do `docs/img/`
(rekompresja przez Pillow, jeśli jest dostępny). Nie zmienia zachowania
firmware'u na urządzeniu.

```sh
python3 docs/screen-bridge/screen_bridge.py
```

Wymaga `cc`/`gcc`/`clang` w PATH.

## Budowanie i testy

```sh
cd firmware
make            # pakiet aplikacji: build/openmpk4_app_package.bin
make test       # testy core + app (na niektórych hostach trzeba dodać -lm)
python3 ../tools/selftest.py
```

Uwaga: na tym komputerze `make test` zatrzymuje się na linkowaniu testów core
(`undefined reference to 'pow'`) — to brak `-lm` w oryginalnym Makefile,
niezwiązany z tą zmianą. Te same testy uruchomione ręcznie z `-lm` przechodzą:
core 1 635 669 sprawdzeń OK, app 49 testów OK, `tools/selftest.py`: ALL PASSED.

## Bezpieczne wgranie (na własnym komputerze, z klawiaturą)

Firmware jest zbudowany i przetestowany, ale **niewgrany**. Wgranie wykonaj
sam, według procedury z README oryginału:

1. Kopia zapasowa programów: `python3 tools/mpk4_backup.py`
2. Dry-run (nic nie wysyła): `python3 tools/mpk4_flash.py flash firmware/build/openmpk4_app_package.bin`
   — musi wypisać **„image OK”**.
3. Dopiero wtedy: `python3 tools/mpk4_flash.py flash firmware/build/openmpk4_app_package.bin --write`
4. Powrót do stock: `python3 tools/mpk4_flash.py flash stock` (dry-run),
   potem to samo z `--write`.
5. Recovery: odłącz klawiaturę, przytrzymaj **SHIFT + UNDO**, podłącz —
   ekran pokaże „Upgrade” i flasher może pracować dalej.

## Wizja — wyświetlacz jak instrument

Drugi krok po czytelności: własny język wizualny ekranu, zaprojektowany jak
panel instrumentu, a nie menu ustawień. Zasady:

- **Jedna siatka, trzy rozmiary pisma.** Margines 4 px, strefa główna
  y 8–70 między paskiem statusu a stopką. Wielkie liczby (tempo, wartość
  pokrętła), średnie nazwy (tonacja, skala, styl), małe etykiety.
- **Akcent znaczy „gra teraz”.** Kolor akcentu występuje tylko tam, gdzie
  coś brzmi albo jest aktywne: nuta pod playheadem, grający pad, miernik
  aktywności, wskazówka gauge'a. Reszta to `ink` (treść), `dim` (tło
  informacyjne) i `line` (siatka). Dzięki temu wzrok sam znajduje muzykę.
- **Ruch jest muzyczny, nie dekoracyjny.** Playheady płyną w podkrokach,
  puls ćwierćnuty miga tylko na beacie, wskazówka pokrętła „goni” wartość
  z wygładzeniem. Nic nie migocze bez powodu.

### HOME — scena
Tempo jest liczbą-bohaterem (skala 4) z pulsem beatów pod spodem. Obok
tonacja, skala i styl (skróty średnie, pełne nazwy małe) oraz aktywny track.
Pod spodem to, co gra teraz (akcent) i licznik taktu. Środek ekranu to
**heatmapa**: 8 tracków × 16 kroków bieżącego taktu każdego tracka — nuty
aktywnego tracka w `ink`, pozostałych w `dim`, legato pół wysokości,
wyciszone w `line`, nuta pod własnym playheadem tracka w akcencie.
Postęp taktu to górna krawędź heatmapy wypełniana akcentem. Na dole
kompaktowy pasek padów akordowych, grający pad w ramce akcentu.

### TRACKS — mikser
Wiersze tracków na siatce beatów (linie co 8 kroków), aktywny wiersz na
powierzchni z akcentową krawędzią. Pod numerem kanału każdego tracka
**miernik aktywności**: pełny przy ataku nuty, opada przez krok, połowa
przy legato — miks czyta się jednym rzutem oka. Playhead aktywnego tracka
płynie w podkrokach z delikatną poświatą.

### STEP — siatka kroków
Grupy beatów 1–4 i 9–12 na powierzchni, słupki wysokości rosną z linii
pięciolinii z linią oktawy, główki nut wyraźniejsze. Playhead to ramka
kolumny z płynną linią wewnątrz kroku; zaznaczenie zachowuje nawiasy
w kolorze ostrzeżenia.

### Popup pokrętła — gauge
Łuk 270° z kropek (akcent do wartości), znaczniki ćwiartek, wskazówka
z piastą w akcencie i identyfikator pokrętła pod spodem. Obok wielka
wartość, pasek z podziałką ćwiartek oraz minimum/maksimum pod paskiem.

### MENU
Wybrany wiersz zachowuje jasny pasek czytelności, ale dostaje akcentową
krawędź; aktywna zakładka ma akcentowe podkreślenie. Ten sam język:
akcent = „tu jesteś”.

Wizja działa we wszystkich 7 motywach, bo używa wyłącznie ról kolorów
(`bg/surf/line/dim/ink/accent/warn`), a nie konkretnych barw. Zrzuty wyżej
(EMBER) i arkusz wszystkich motywów generuje screen bridge.
