# OPEN MPK4

**Open firmware for the Akai MPK mini IV.** A MIDI looper, a harmony engine and a playable screen, in the keyboard
you already own. It makes no sound itself: it plays your synths, DAW, sampler or modular over USB or the DIN MIDI out.
Akai's bootloader stays untouched: back to stock any time.

[![Instagram @gius.marci](https://img.shields.io/badge/Instagram-%40gius.marci-E4405F?logo=instagram&logoColor=white)](https://instagram.com/gius.marci)
[![GitHub giusmarci](https://img.shields.io/badge/GitHub-giusmarci-181717?logo=github&logoColor=white)](https://github.com/giusmarci)
[![License MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Follow: Instagram [@gius.marci](https://instagram.com/gius.marci) · GitHub [giusmarci](https://github.com/giusmarci) · Reverbose [giusmarci](https://reverbose.com/u/giusmarci)

> **Not affiliated with or endorsed by Akai Professional or inMusic.** MPK and MPK mini are trademarks of inMusic
> Brands, Inc., used here only to name the hardware. This is unofficial firmware: **use it at your own risk.**

![Boot](site/media/boot.gif)

## What it does

| | |
|---|---|
| **Looper, 8 tracks** | Each track is an instrument: its own MIDI channel and output (USB, DIN or both). Record, overdub, undo every take. 8 patterns, switched on the loop, chained into a song. |
| **Harmony** | The keys play a scale, so nothing sounds wrong. The pads play its chords, or one of 53 styles, coloured by function. |
| **9 wheel effects** | Every track has its own mod-wheel effect: GLIDE, BLOOM, RISE, SHIMMER, SWELL, SPREAD, STRUM, DENSITY, STUTTER. SHIFT + wheel picks one. |
| **Step edit** | The pads are 8 steps; note, velocity, gate, probability, ratchet, accent. Polymeter up to 256 steps. |
| **Clock** | Internal or following USB clock, clock out on USB and DIN. With DIN synths it runs without a computer, powered from any USB power bank. |
| **Themes** | Seven screen themes, one dot-matrix type family, eased motion. |
| **Arp and effects** | Arpeggiator, octaver, shadow harmony, drift, echo, strum, trance gate, ratchet, per track. |

| Home | Track switch | Glide |
|---|---|---|
| ![Home](site/media/home.gif) | ![Track switch](site/media/track-switch.gif) | ![Glide](site/media/glide.gif) |
| **Wheel picker** | **Bloom** | **Stutter** |
| ![Wheel picker](site/media/wheel-picker.gif) | ![Bloom](site/media/bloom.gif) | ![Stutter](site/media/stutter.gif) |
| **Step edit** | **Themes** | |
| ![Step edit](site/media/step.gif) | ![Themes](site/media/themes.gif) | |

## MPK4 Mielonka — wersja ostateczna (Patryk's FULL, bez profili)

This is the final **MPK4 Mielonka** version. It combines, in one firmware: a more readable
display with the "display as an instrument" vision, the screen bridge (a live mirror of the LCD
on your computer), a polyphonic piano roll with **automatic zoom to the recorded notes**, LCD
zoom x2/x4, and hardware options: **KEY VELOCITY** in the GLOBAL menu (SOFT/NORMAL/HARD/FIXED,
with VEL FIXED 1-127), **PAD COLOR** in the PADS menu tab (RGB pad LEDs: THEME/RED/ORANGE/YELLOW/
GREEN/CYAN/BLUE/PURPLE/PINK/WHITE) and **KNOB MODE** for K1-K8 in the KNOBS tab (ABS / REL / STEP,
where STEP changes a parameter by exactly 1 per tick, with no acceleration). **Custom pads**: PAD MODE = CUSTOM gives two
banks (A/B, BANK button), each pad its own NOTE or CC - number, MIDI channel (or the active
track's), velocity as hit or fixed / CC ON and OFF values, momentary or toggle, its own LED
colour. **Custom knobs**: in the PLUGIN/DAW layer each of K1-K8 has its own CC number, channel,
MIN/MAX range, ABS/REL/STEP mode (or GLOBAL) and direction invert. The menu has five tabs along the bottom: **TRACKS · ARP · GLOBAL · PADS · KNOBS** (- / + walk
them); custom pads are edited in the PADS tab and custom knobs in the KNOBS tab, all stored on
the device. In the piano roll: **− / + move the cursor row**
(pitch, SHIFT + − / + page the pads), **holding a key and turning the encoder lengthens/shortens
the note block by whole steps**, and **SHIFT + UNDO clears the whole track** (UNDO brings it back). The Roland JUNO-DS61 and Koala Sampler profiles are
deliberately removed in this version - their time will come; the TRACKS menu does not show them.
Full description in Polish: [docs/PL-ZMIANY.md](docs/PL-ZMIANY.md) and
[docs/PL-WYSWIETLACZ.md](docs/PL-WYSWIETLACZ.md). Flashing from the browser is also included: open `tools/flash.html` in Chrome/Edge (WebHID, dry run and explicit confirmation before any write; see INSTRUKCJA.md in the package). Every package of this firmware ships with this
README, the [manual](docs/MANUAL.md) and the whole `docs/` folder, updated for these changes,
next to `INSTRUKCJA.md` and `LICENSE`.

## Safety

- **Akai's bootloader is never written.** Every image carries it byte for byte from your own stock image, checked by
  sha256 before anything is sent. The flasher refuses any image that fails a gate.
- **Recovery is always there.** Unplug, hold **SHIFT + UNDO**, plug in: the screen shows "Upgrade" and the flasher
  works again.
- **Back to stock any time:** `python3 tools/mpk4_flash.py flash stock --write`.
- **Dry run first.** Without `--write` the flasher only checks the image and prints the plan.

## Install

You need Python 3.10+ and `python3 -m pip install mido python-rtmidi hidapi`.

```sh
git clone https://github.com/giusmarci/open-mpk4.git && cd open-mpk4
python3 tools/fetch_stock.py          # Akai's stock image, from Akai's own installer, verified (never shipped here)
```

Get `openmpk4_<version>_app_package.bin` from [Releases](https://github.com/giusmarci/open-mpk4/releases), or build it
(below). Then, with the keyboard on Akai's firmware:

```sh
python3 tools/mpk4_backup.py                                         # back up your programs
python3 tools/mpk4_flash.py flash openmpk4_<version>_app_package.bin # dry run: must say "image OK"
python3 tools/mpk4_flash.py flash openmpk4_<version>_app_package.bin --write
```

The flasher puts the keyboard into update mode by itself. On macOS, click **Allow** if it asks "Allow accessory to
connect?". The [manual](docs/MANUAL.md) covers playing it.

### Install with an AI assistant

Paste this into Claude or ChatGPT; it walks you through it safely, one step at a time
([docs/INSTALL_PROMPT.md](docs/INSTALL_PROMPT.md)).

```text
You are helping me install OPEN MPK4, an open-source firmware for my Akai MPK mini IV, from
https://github.com/giusmarci/open-mpk4. Guide me one step at a time. After each step, wait for me to paste what the
terminal printed before you go on. Be careful: this writes to my keyboard's flash memory.

Hard rules (never break them, even if I ask):
- Use only the commands written below, from the repository's tools/ folder. Never invent flags, never edit any
  address, file in tools/, or anything about the bootloader. Never skip or work around a safety check.
- If any command prints REFUSED, FAILED, an error, or anything you did not expect: stop, ask me to paste the whole
  message, and explain it. Do not guess a fix that changes files.
- Always do the dry run (without --write) first, and only flash when it printed "image OK".

Steps:
1. Ask which computer I use (macOS, Windows or Linux) and adapt every command to it (python3 vs py, paths).
2. Prerequisites: Python 3.10 or newer, then: python3 -m pip install mido python-rtmidi hidapi
   Only if I want to build from source instead of downloading a release: the Arm GNU toolchain (arm-none-eabi-gcc)
   and make.
3. Get the code: git clone https://github.com/giusmarci/open-mpk4.git and cd open-mpk4
   (or download the ZIP from GitHub and open a terminal in that folder).
4. Get Akai's stock firmware image (it is never shipped by this project; the tool downloads only the firmware piece
   from Akai's own public installer and verifies it): python3 tools/fetch_stock.py
   It must end with "stock image OK". Check any time with: python3 tools/fetch_stock.py --check
5. Get the firmware, one of:
   a. Download openmpk4_<version>_app_package.bin from https://github.com/giusmarci/open-mpk4/releases into the folder.
   b. Build it: cd firmware, then make, then cd .. (the result is firmware/build/openmpk4_app_package.bin).
6. Check everything offline: python3 tools/selftest.py   (it must end with "ALL PASSED")
7. With the MPK mini IV plugged in and still on Akai's firmware, back up my programs:
   python3 tools/mpk4_backup.py   (it saves them under backup/programs/)
8. DRY RUN (sends nothing to the keyboard): python3 tools/mpk4_flash.py flash <the package file>
   It must print "image OK" and a plan. If not, stop (rule above).
9. Flash: python3 tools/mpk4_flash.py flash <the package file> --write
   It puts the keyboard into update mode itself, then asks me to type yes. Tell me not to unplug it while it writes.
   On macOS a dialog "Allow accessory to connect?" may appear when the keyboard restarts into update mode: I must
   click Allow. It ends with "done"; then the keyboard restarts into OPEN MPK4.

Recovery (tell me this before step 9):
- If flashing stops halfway or the keyboard does not start: unplug it, hold SHIFT + UNDO, plug it back in. The
  screen shows "Upgrade" (Akai's bootloader, which OPEN MPK4 never changes). Then run step 9 again, or go back to
  Akai's firmware with: python3 tools/mpk4_flash.py flash stock --write
- Back to Akai's firmware any time: python3 tools/mpk4_flash.py flash stock (dry run), then the same with --write.
```

## Build from source

Needs the Arm GNU toolchain (`arm-none-eabi-gcc`) and make.

```sh
cd firmware && make           # build/openmpk4_app_package.bin; also build/openmpk4.bin once the stock image is fetched
make test                     # host tests of the music core and the app on a fake board
cd .. && python3 tools/selftest.py && python3 tools/test_fetch_stock.py
```

The app package holds only OPEN MPK4 code plus its version and storage range; the flasher assembles the full image
from it and your stock image, with every safety gate.

## Docs

- [Manual](docs/MANUAL.md): every control, screen and setting
- [Architecture](docs/ARCHITECTURE.md): flash layout, firmware and tools
- [Hardware map](docs/hardware/hardware-map.md) and [update protocol](docs/hardware/update-protocol.md): the
  reverse-engineered facts the firmware and the flasher rely on
- [Hardware test](docs/hardware/bringup-checklist.md): checking every input and output on a unit
- [Changelog](CHANGELOG.md)
- [Zmiany Patryka (PL)](docs/PL-ZMIANY.md): FULL bez profili, piano roll z auto-zoomem, zoom LCD, KEY VELOCITY / PAD COLOR / KNOB MODE
- [Wyświetlacz i screen bridge (PL)](docs/PL-WYSWIETLACZ.md)

## Credits

Made by [@gius.marci](https://instagram.com/gius.marci) · GitHub [giusmarci](https://github.com/giusmarci) ·
Reverbose [giusmarci](https://reverbose.com/u/giusmarci).
Built on [TinyUSB](https://github.com/hathach/tinyusb), the
[Artery AT32F402/405 firmware library](https://github.com/ArteryTek/AT32F402_405_Firmware_Library) and Arm CMSIS.
The music core started in OPENMPK3, the same idea for the MPK mini mk3.

## License

MIT ([LICENSE](LICENSE)). Third-party code keeps its own license ([NOTICE](NOTICE)): Artery's chip library is licensed by Artery for use with Artery microcontrollers, which is what this firmware runs on.

Not affiliated with or endorsed by Akai Professional or inMusic Brands, Inc. MPK is their trademark, used only to name
the hardware. Use at your own risk.
