# Changelog

Releases are named by the public version; the firmware version is what the bootloader screen and
`mpk4_flash.py` show (OPEN MPK4 firmware is 40.xx, Akai's own is 01.xx).

## MPK4 Mielonka — wersja ostateczna (2026-12-30, firmware 40.07)

- Menu: two new tabs next to GLOBAL - **PADS** (PAD COLOR, PAD MODE and the custom pad rows)
  and **KNOBS** (KNOB MODE and the custom knob rows); five tabs in all:
  TRACKS / ARP / GLOBAL / PADS / KNOBS, walked with - / +

- Custom pads: PAD MODE = CUSTOM, banks A/B (BANK button), each pad NOTE or CC with its own
  number, MIDI channel (or TRACK), hit/fixed velocity or CC ON/OFF values, momentary/toggle
  and LED colour; edited in the PADS menu tab, stored on the device (settings blob minor 6)
- Custom knobs K1-K8 in the PLUGIN/DAW layer: own CC number, channel, MIN/MAX range,
  ABS/REL/STEP mode per knob (or GLOBAL) and direction invert; edited in the KNOBS menu tab
- Piano roll: SHIFT + UNDO clears the track (UNDO restores), held key + encoder lengthens the
  note block by steps, cursor row on - / +
- KEY VELOCITY, PAD COLOR, KNOB MODE ABS/REL/STEP, piano-roll auto-zoom, LCD zoom x2/x4,
  screen bridge (Python + HTML); JUNO-DS61 and Koala profiles removed for now
- Browser flashing: `tools/flash.html` (WebHID, Chrome/Edge, local dry run with the same
  image gates as `mpk4_flash.py`, write only after explicit confirmation)
- Final package OPENMK4_Mielonka.zip ships with README, MANUAL, docs/, INSTRUKCJA.md and LICENSE

## v1.0.0 (firmware 40.07)

First public release.

- 8-track looper with patterns and song; per-track MIDI channel and output (USB, DIN, both), mute, solo, polymeter
- Harmony: scales, 53 chord styles, chord pads coloured by function; changes heard at once on held notes
- Nine mod-wheel effects, one per track, picked with SHIFT + wheel: GLIDE, BLOOM, RISE, SHIMMER, SWELL, SPREAD,
  STRUM, DENSITY, STUTTER
- Step edit, arpeggiator, per-track MIDI effects, internal or followed clock with clock out
- Seven screen themes and the boot animation
- Note output rule: no stuck notes, whatever the effects do
- Tools: app packages with no Akai bytes, `fetch_stock.py`, flasher with dry run and `flash stock`

Firmware history before the public release: 40.01 bring-up, 40.02 first playable, 40.03 fixes, 40.04 boot
animation, 40.05 live re-voice, wheel UX, timer clock, 40.06 nine-effect wheel picker, per-track effects, latch on
keys, 40.07 note output rule, per-track sound, GLIDE curve.
