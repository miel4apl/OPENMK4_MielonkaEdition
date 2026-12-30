# OPEN MPK4 — screen bridge (lustrzany ekran na komputerze)

Pokazuje ekran Akai MPK mini IV z firmware Open MPK4 w oknie na komputerze:
LCD 160×80 w ciemnej obudowie jak MPK (bezel, pasek statusu pod ekranem),
skalowane całkowite ×4/×5/×6 (domyślnie ×5 = okno 840×475), te same motywy
i font 3×5 co firmware. Plakietka **LIVE FB** (kropka + tekst) mieszka
w pasku statusu obudowy razem z motywem, tempem i FPS mostu — nie zasłania
już pikseli LCD. Delikatna siatka LCD (przyciemnienie co 5. kolumny/wiersza
do 82%) jest domyślnie włączona, bo łamie ostre kwadraty ×5 i wygląda jak
prawdziwy wyświetlacz; klawisz **G** przełącza ją na czyste piksele 1:1.

## Dwa tryby — przeczytaj, zanim zaczniesz

**1. Tryb pasywny — działa z Twoim obecnym firmware, bez ponownego wgrywania.**
Obecny firmware **nie wysyła zawartości ekranu** (framebuffera) przez USB.
Wysyła natomiast strumień diagnostyczny SysEx `F0 7D 4F …` (HELLO co 5 s,
STATUS co 1 s, WHEELFX przy zmianie efektu — format: `firmware/src/midi.h`)
oraz zwykłe MIDI (CLOCK 24 impulsy/ćwierćnutę, START/STOP, nuty, CC).
Most nasłuchuje tego i **rekonstruuje stan**: tempo z zegara, beat/takt,
aktywny track, efekt mod wheel i jego wartość, aktywność nut na kanałach
tracków, FPS/uptime/drop z telemetrii. To wierny podgląd stanu urządzenia,
ale nie piksel w piksel kopia LCD (nie zobaczysz np. menu ani piano rolla).

**2. Tryb framebuffer (LIVE FB) — dokładne piksele LCD, wymaga patcha.**
W tym repo jest opcjonalny patch firmware (`diag.c: diag_screen`, ramki
`DBG_SCREEN 0x20`): po komendzie hosta `F0 7D 4F 42 01 F7` firmware
strumieniuje tylko zmienione wiersze ekranu (RLE; maks. **32 wiersze
i 1280 bajtów SysEx na klatkę**, najpierw wiersze długo czekające, potem
świeżo zmienione; wiersz, który nie zmieścił się w kolejce USB, jest
ponawiany w następnej klatce, a nie gubiony), a most pokazuje je 1:1
z plakietką `LIVE FB` w pasku statusu obudowy.

**Uczciwie o płynności: 60 fps pełnego ekranu przez USB MIDI SysEx nie
będzie.** Wiersze idą tym samym USB co nuty, CC i zegar (kolejka TX
firmware to 2048 B, endpoint 64 B), więc firmware celowo ogranicza strumień
ekranu do 1280 B/klatkę, żeby nie zagłodzić MIDI. Przy typowych zmianach
(animacje UI, kilka–kilkadziesiąt wierszy) daje to ok. **20–30 fps**
odświeżania lustra; pełne przerysowanie 80 wierszy rozkłada się na ~3
klatki. Most renderuje tylko, gdy coś się zmieniło (nowe wiersze FB, beat,
zmiana stanu), z sufitem ~30 fps i pollem MIDI co 8 ms — statyczny ekran
nie obciąża procesora (render co 0,5 s dla paska statusu, stąd niski
„RENDER FPS” przy bezruchu to oszczędność, nie zacięcie).

**Płynność wymaga nowego firmware z tej paczki/repo.** Starszy firmware
z patchem (limit 8 wierszy/klatkę, gubienie wierszy przy pełnej kolejce
USB) dalej działa z nowym mostem, tylko wolniej i z artefaktami — wygląd
okna poprawi się od razu po podmianie samego `screen_bridge.py`, ale
płynność dopiero po wgraniu nowego firmware (dry-run „image OK”, potem
`--write`, jak niżej). Strumieniowanie
jest **domyślnie wyłączone** — bez komendy mostu firmware zachowuje się
dokładnie jak wcześniej (ważne przy synchronizacji z FL Studio).
Żeby z niego skorzystać, trzeba **ponownie wgrać firmware** zbudowany z tego
repo — najpierw kopia zapasowa i dry-run (`tools/mpk4_backup.py`,
`tools/mpk4_flash.py` bez `--write`, wynik „image OK”), dopiero potem
`--write`. Bootloadera i narzędzi flashowania patch nie rusza; powrót do
stock i recovery SHIFT+UNDO działają jak wcześniej.

Most sam wysyła komendę framebuffera przy starcie. Na firmware bez patcha
komenda jest po prostu ignorowana i most zostaje w trybie pasywnym.
`--no-fb` wyłącza wysyłanie komendy (czysto pasywny nasłuch, nic nie idzie
do urządzenia).

## Instalacja

Wymagany Python 3.10+. Do prawdziwego portu MIDI:

```
pip install mido python-rtmidi
```

Okno używa `tkinter` (biblioteka standardowa; na Linuxie czasem trzeba
doinstalować pakiet systemowy `python3-tk`). Tryb demo działa bez mido.

## Uruchomienie

Windows (PowerShell / cmd), macOS i Linux tak samo:

```
cd tools/screen_bridge
python screen_bridge.py --demo            # najpierw sprawdź bez sprzętu
python screen_bridge.py --demo-fb         # demo z symulowanym framebufferem
python screen_bridge.py --list-ports      # jakie porty MIDI widzi komputer
python screen_bridge.py                   # auto: port z "OPEN MPK4" / "MPK"
python screen_bridge.py --port "OPEN MPK4"
python screen_bridge.py --scale 4         # mniejsze okno (672×380 z obudową)
python screen_bridge.py --scale 6         # większe okno (1008×570)
python screen_bridge.py --no-grid         # bez siatki LCD (czyste piksele)
```

Skala jest całkowita ×4/×5/×6: `--scale 4.6` zaokrągli do ×5, a wartości
spoza zakresu zostaną przycięte (niecalkowita skala rozmywałaby piksele).

Klawisze w oknie: **T** — kolejny motyw (EMBER, OP NEON, LCD OLIVE, AMBER,
PAPER, DMG, PHOSPHOR), **G** — siatka LCD wł./wył., **L** — przełącz widok
LIVE FB / stan, **F** — poproś o pełną klatkę framebuffera, **+ / −** —
skala ×4/×5/×6, **Q / Esc** — koniec (most wysyła wtedy komendę stopu
strumienia).

Po pierwszej ramce framebuffera widok zostaje w LIVE FB także przy statycznym
ekranie MPK: firmware wysyła tylko zmienione wiersze, więc brak ramek nie
znaczy końca strumienia. Most sam co 5 s ponawia komendę włączenia FB
i prośbę o pełną klatkę, jeśli przez ten czas nic nie przyszło.

## Rozwiązywanie problemów

- **„BRAK TELEMETRII" / puste okno** — most słucha złego portu albo urządzenie
  nie wysyła na USB. Sprawdź `--list-ports` i wybierz `--port`. Pamiętaj, że
  CLOCK OUT w menu MPK może być ustawiony tylko na DIN — telemetria SysEx
  idzie zawsze po USB, ale tempo/beat most liczy z CLOCK, więc do pełnego
  podglądu ustaw CLOCK OUT na USB albo BOTH.
- **Port zajęty / błąd otwarcia (Windows)** — FL Studio (i inne DAW) potrafią
  trzymać port MIDI na wyłączność. Zamknij FL albo w FL wyłącz ten port
  w Options → MIDI settings na czas testu. Na macOS/Linux port zwykle da się
  współdzielić.
- **W monitorze MIDI zalew CLOCK i SysEx** — to normalne: CLOCK to zegar
  master (24 impulsy/ćwierćnutę), SysEx `F0 7D 4F…` to telemetria Open MPK4.
  W monitorze włącz filtr CLOCK/SysEx; most właśnie z tych komunikatów żyje.
- **Tempo skacze / wariuje** — most liczy BPM z okna 4 ćwierćnut z odrzucaniem
  outlierów i znacznikami czasu sterownika, więc przy stałym zegarze odczyt
  powinien stać w miejscu (±0,1 BPM). Jeśli nadal skacze o kilka BPM albo
  pokazuje ok. 2× tempo, prawdopodobnie idą **dwa zegary naraz** (MPK na
  INTERNAL i FL Studio z master sync): zostaw jeden master — FL jako master
  i MPK na FOLLOW, albo MPK jako master i wyłącz sync w FL.
- **LIVE FB nie pojawia się** — firmware bez patcha albo strumień zatrzymany.
  Wciśnij **F**; jeśli dalej nic, wgraj firmware z patchem (patrz wyżej)
  albo zostań w trybie pasywnym.
- **Pojedynczy wiersz LCD wygląda na stary** — na starym firmware wiersz
  mógł przepaść przy pełnej kolejce USB. Wciśnij **F**, żeby pobrać pełną
  klatkę; nowy firmware ponawia takie wiersze sam.
- **Lustro nie ma 60 fps / lekko się przycina przy 300 BPM** — to limit
  USB MIDI SysEx opisany wyżej (ok. 20–30 fps przy typowych zmianach),
  a nie wina komputera. Upewnij się, że wgrany jest nowy firmware
  (32 wiersze / 1280 B na klatkę); na starym (8 wierszy) będzie wyraźnie
  wolniej. Samo okno mostu renderuje tylko przy zmianie, więc nie dokłada
  zacięć na słabszym PC.

## Testy

```
cd tools/screen_bridge
python -m unittest test_screen_bridge -v
```

Dekoder testowany na syntetycznych ramkach zgodnych z `firmware/src/midi.h`
(HELLO/STATUS/WHEELFX, CLOCK→BPM, RLE wierszy framebuffera, render).

## Dlaczego tutaj, a nie w docs/screen-bridge?

`docs/screen-bridge/screen_bridge.py` to renderer zrzutów PNG z kodu UI
(dokumentacja), a to jest narzędzie hostowe do pracy ze sprzętem — jak
`tools/mpk4_inputs.py` czy `tools/mpk4_clock.py` — więc mieszka w `tools/`.
