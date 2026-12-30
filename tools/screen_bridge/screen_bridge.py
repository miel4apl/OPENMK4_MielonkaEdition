#!/usr/bin/env python3
"""OPEN MPK4 screen bridge: lustrzany ekran Akai MPK mini IV na komputerze.

Dwa tryby:
  1. Pasywny (dziala z obecnym firmware, bez reflashe): nasluchuje strumienia
     diagnostycznego SysEx (F0 7D 4F ..., firmware/src/midi.h) oraz zwyklych
     komunikatow MIDI (CLOCK, transport, nuty, CC) i rekonstruuje stan
     urzadzenia: tempo z zegara, takt/beat, aktywny track, efekt mod wheel
     i jego wartosc, aktywnosc nut per kanal, fps/uptime/drop z STATUS.
     Renderuje ekran 160x80 w stylu firmware (te same motywy i font 3x5).
     UWAGA: obecny firmware NIE wysyla framebuffera, wiec to rekonstrukcja
     stanu, nie piksel w piksel kopia LCD.
  2. Framebuffer (wymaga opcjonalnego patcha firmware z tego repo):
     po wyslaniu komendy F0 7D 4F 42 01 F7 firmware strumieniuje zmienione
     wiersze ekranu jako ramki DBG_SCREEN (0x20, RLE); most pokazuje wtedy
     dokladne piksele LCD. Bez patcha komenda jest ignorowana przez firmware
     i most zostaje w trybie pasywnym.

Uzycie:
  python screen_bridge.py                  # auto-wykrycie portu MPK
  python screen_bridge.py --list-ports
  python screen_bridge.py --port "OPEN MPK4"
  python screen_bridge.py --demo           # bez sprzetu: symulowane ramki
  python screen_bridge.py --demo --demo-fb # demo z symulowanym framebufferem
  python screen_bridge.py --no-fb          # nie wysylaj komendy framebuffera

Klawisze w oknie: T = motyw, G = siatka LCD, L = widok LIVE FB/stan,
F = prosba o pelna klatke, +/- = skala x4/x5/x6, Q/Esc = koniec.
Okno pokazuje LCD w ciemnej obudowie jak MPK, z paskiem statusu pod ekranem
(plakietka LIVE FB nie zaslania juz pikseli LCD). Render tylko przy zmianie
(dirty-flag), maks. ~30 fps; poll MIDI co 8 ms.
Zaleznosci: mido + python-rtmidi (tylko do prawdziwego portu; demo dziala
na samym stdlib). Okno: tkinter (stdlib). Instrukcja: README.md obok.
"""
import argparse
import queue
import statistics
import struct
import sys
import time
from collections import deque

LCD_W, LCD_H = 160, 80

# --------------------------------------------------------------- protokoly
# Strumien diagnostyczny: F0 7D 4F <typ> <wartosci w grupach 7-bit, MSB first> F7
# (firmware/src/midi.h). Szerokosci pol w grupach 7-bit:
DBG_WIDTHS = {
    0x01: ("HELLO", [3, 5, 2, 1, 5] + [1] * 16),
    0x02: ("STATUS", [3, 2, 3, 3, 3, 3, 3, 3, 3, 3, 1, 1, 1, 3]),
    0x10: ("MATRIX", [1, 2, 2]),
    0x11: ("KEY", [1, 1, 1, 1, 2, 1]),
    0x12: ("BUTTON", [1, 1]),
    0x13: ("KNOB", [1, 2, 3, 1]),
    0x14: ("ENC", [2, 3, 1]),
    0x15: ("PAD", [1, 1, 1, 2]),
    0x16: ("WHEEL", [1, 2, 2]),
    0x17: ("PEDAL", [1]),
    0x18: ("ADC", [1, 1, 2]),
    0x19: ("LEDTEST", [1, 1, 1, 1, 1]),
    0x1A: ("STORAGE", [1, 2, 1, 1, 1, 1, 1]),
    0x1B: ("WHEELFX", [1, 1]),
}
DBG_SCREEN = 0x20          # patch firmware: wiersz framebuffera (RLE, nizej)
DBG_CMD_SCREEN = 0x42      # komenda hosta: 0=stop, 1=start+pelna klatka, 2=pelna klatka
WFX_NAMES = ["GLIDE", "BLOOM", "RISE", "SHIMMER", "SWELL",
             "SPREAD", "STRUM", "DENSITY", "STUTTER"]


def decode_fields(payload, widths):
    """Wartosci z payloadu 7-bit; krotszy payload (starszy firmware) daje pola, ktore ma."""
    out, i = [], 0
    for w in widths:
        if i + w > len(payload):
            break
        v = 0
        for b in payload[i:i + w]:
            v = (v << 7) | (b & 0x7F)
        out.append(v)
        i += w
    return out


def encode_fields(values, widths):
    """Odwrotnosc decode_fields (do testow i trybu demo)."""
    out = []
    for v, w in zip(values, widths):
        for g in range(w - 1, -1, -1):
            out.append((v >> (7 * g)) & 0x7F)
    return out


def sysex_frame(msg_type, payload):
    return bytes([0xF0, 0x7D, 0x4F, msg_type] + list(payload) + [0xF7])


# --- framebuffer RLE (patch firmware, diag.c: diag_screen) ------------------
# Payload DBG_SCREEN: [wiersz 0..79] + strumien RLE z bajtow 7-bit:
#   tag 0x00..0x3F: literal, dlugosc tag+1 pikseli, kazdy piksel 3 bajty
#                   (px>>14)&3, (px>>7)&0x7F, px&0x7F   (RGB565)
#   tag 0x40..0x7F: powtorzenie, dlugosc (tag-0x40)+2, jeden piksel (3 bajty)
# Wiersz musi dac dokladnie LCD_W pikseli, inaczej ramka jest odrzucana.

def _px_bytes(px):
    return [(px >> 14) & 0x03, (px >> 7) & 0x7F, px & 0x7F]


def encode_screen_row(row, pixels):
    """Wiersz RGB565 (lista LCD_W wartosci) -> payload DBG_SCREEN. Uzywane w demo/testach;
    firmware koduje tak samo w diag.c."""
    out = [row & 0x7F]
    i = 0
    while i < LCD_W:
        run = 1
        while i + run < LCD_W and pixels[i + run] == pixels[i] and run < 65:
            run += 1
        if run >= 2:
            out.append(0x40 + run - 2)
            out += _px_bytes(pixels[i])
            i += run
        else:
            start = i
            i += 1
            while i < LCD_W and i - start < 64:
                r = 1
                while i + r < LCD_W and pixels[i + r] == pixels[i] and r < 2:
                    r += 1
                if r >= 2:
                    break
                i += 1
            out.append(i - start - 1)
            for px in pixels[start:i]:
                out += _px_bytes(px)
    return out


def decode_screen_row(payload):
    """Payload DBG_SCREEN -> (wiersz, [RGB565 x LCD_W]) albo None przy bledzie."""
    if not payload or payload[0] >= LCD_H:
        return None
    row, data, pixels, i = payload[0], payload[1:], [], 0
    while i < len(data):
        tag = data[i]
        i += 1
        if tag < 0x40:
            n = tag + 1
            if i + 3 * n > len(data):
                return None
            for _ in range(n):
                pixels.append((data[i] << 14) | (data[i + 1] << 7) | data[i + 2])
                i += 3
        else:
            n = (tag - 0x40) + 2
            if i + 3 > len(data):
                return None
            px = (data[i] << 14) | (data[i + 1] << 7) | data[i + 2]
            i += 3
            pixels += [px] * n
        if len(pixels) > LCD_W:
            return None
    if len(pixels) != LCD_W:
        return None
    return row, pixels


def rgb565_to_rgb(px):
    r = (px >> 11) & 31
    g = (px >> 5) & 63
    b = px & 31
    return (r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)


# --------------------------------------------------------------- stan urzadzenia
class DeviceState:
    """Rekonstrukcja stanu z telemetrii + MIDI. Czysta logika, bez I/O (testowalna)."""

    def __init__(self):
        self.connected = False
        self.fw_version = None        # np. "40.07"
        self.serial = ""
        self.uptime_s = 0
        self.fps = 0
        self.dropped = 0              # suma dropow ze STATUS
        self.track = 0                # 0..7
        self.wheel_fx = 0
        self.wheel_amount = 0         # 0..127
        self.playing = False
        self.clock_count = 0          # impulsy CLOCK od START (24 na cwiercnute)
        self.bpm = None               # wygładzone tempo z impulsow CLOCK
        # Okno estymacji tempa: (indeks impulsu, czas) z ostatnich 4 cwiercnut.
        # WAZNE: czasy musza byc czasami nadejscia impulsow (callback rtmidi),
        # nie czasem oproznienia paczki w poll() -- kwantyzacja do klatki okna
        # (33 ms) dawala skaczace BPM +-2 przy stalym tempie.
        self._clock_pts = deque(maxlen=97)
        self.notes_on = {}            # (kanal, nuta) -> velocity
        self.channel_activity = [0.0] * 16   # czas ostatniej nuty per kanal
        self.cc = {}                  # (kanal, cc) -> wartosc
        self.pitch_bend = [0] * 16
        self.last_event = ""          # opis ostatniego zdarzenia (hw test / nuty)
        self.fb = None                # framebuffer RGB565 z patcha albo None
        self.fb_rows = 0              # ile wierszy odebrano
        self.fb_time = 0.0            # czas ostatniej ramki DBG_SCREEN
        # Zatrzask LIVE FB: firmware wysyla tylko ZMIENIONE wiersze, wiec przy
        # statycznym ekranie ramki przestaja plynac -- to nie znaczy, ze
        # strumien zgasl. Po pierwszej ramce zostajemy w LIVE FB, az uzytkownik
        # przelaczy widok (klawisz L) albo port sie rozlaczy.
        self.fb_live = False
        self.show_state = False       # True = uzytkownik wymusil widok stanu
        self.last_rx = 0.0
        # Licznik zmian widocznych na ekranie: okno renderuje tylko, gdy
        # revision sie zmienila (albo okresowo co 0,5 s dla paska statusu).
        # Same impulsy CLOCK revision nie ruszaja -- dopiero zmiana beatu
        # albo wyswietlanego BPM (0,1), wiec przy 300 BPM nie renderujemy
        # 120 razy na sekunde bez powodu.
        self.revision = 0
        self._bpm_shown = None

    def _touch(self):
        self.revision += 1

    # -- wejscie: surowe bajty MIDI (jeden komunikat) --
    def feed_bytes(self, data, now=None):
        now = time.monotonic() if now is None else now
        if not data:
            return
        self.last_rx = now
        b0 = data[0]
        if b0 == 0xF0:
            self._feed_sysex(bytes(data), now)
        elif b0 == 0xF8:                       # CLOCK
            prev_beat = self.beat
            self.clock_count += 1
            self._feed_clock(now)
            shown = round(self.bpm, 1) if self.bpm else None
            if self.beat != prev_beat or shown != self._bpm_shown:
                self._bpm_shown = shown
                self._touch()
        elif b0 == 0xFA:                       # START
            self.playing = True
            self.clock_count = 0
            self._clock_pts.clear()
            self.bpm = None
            self._bpm_shown = None
            self._touch()
        elif b0 == 0xFB:                       # CONTINUE
            self.playing = True
            self._touch()
        elif b0 == 0xFC:                       # STOP
            self.playing = False
            self._touch()
        elif b0 & 0xF0 in (0x80, 0x90) and len(data) >= 3:
            ch, note, vel = b0 & 0x0F, data[1], data[2]
            if (b0 & 0xF0) == 0x90 and vel > 0:
                if self.notes_on.get((ch, note)) != vel:
                    self._touch()
                self.notes_on[(ch, note)] = vel
                self.channel_activity[ch] = now
            elif self.notes_on.pop((ch, note), None) is not None:
                self._touch()
        elif b0 & 0xF0 == 0xB0 and len(data) >= 3:
            self.cc[(b0 & 0x0F, data[1])] = data[2]
            if data[1] == 1 and data[2] != self.wheel_amount:
                self.wheel_amount = data[2]    # mod wheel = wartosc efektu tracka
                self._touch()
        elif b0 & 0xF0 == 0xE0 and len(data) >= 3:
            self.pitch_bend[b0 & 0x0F] = (data[2] << 7 | data[1]) - 8192

    def _feed_clock(self, now):
        """Estymacja BPM z okna 96 impulsow (4 cwiercnuty).

        Interwaly odbiegajace o >25% od mediany (outliery: zgubiony/dodatkowy
        impuls, chwilowy zwis USB) sa odrzucane, a okres impulsu liczy regresja
        liniowa indeks->czas na pozostalych punktach -- dzieki temu jitter
        pojedynczych znacznikow czasu (i ewentualna kwantyzacja do paczek)
        nie przenosi sie na wyswietlane tempo. Wynik jest dodatkowo lekko
        wygladzany EMA, zeby odczyt nie migotal o 0,1 BPM."""
        pts = self._clock_pts
        if pts and now - pts[-1][1] > 1.0:     # przerwa w zegarze: nowy segment
            pts.clear()
            self.bpm = None
        pts.append((self.clock_count, now))
        if len(pts) < 25:                      # mniej niz cwiercnuta danych
            return
        intervals = [pts[i + 1][1] - pts[i][1] for i in range(len(pts) - 1)]
        med = statistics.median(intervals)
        if med > 0:
            keep = [pts[0]] + [pts[i + 1] for i, iv in enumerate(intervals)
                               if abs(iv - med) <= 0.25 * med]
        else:                                  # same duplikaty czasu: bez filtracji
            keep = list(pts)
        if len(keep) < 13:
            return
        n = len(keep)
        mx = sum(p[0] for p in keep) / n
        my = sum(p[1] for p in keep) / n
        den = sum((p[0] - mx) ** 2 for p in keep)
        if den <= 0:
            return
        slope = sum((p[0] - mx) * (p[1] - my) for p in keep) / den  # s / impuls
        if slope <= 0:
            return
        raw = 60.0 / (24.0 * slope)
        if not 20.0 <= raw <= 400.0:           # poza sensownym zakresem: ignoruj
            return
        self.bpm = raw if self.bpm is None else self.bpm + 0.25 * (raw - self.bpm)

    def _feed_sysex(self, data, now):
        if len(data) < 5 or data[1] != 0x7D or data[2] != 0x4F or data[-1] != 0xF7:
            return
        typ, payload = data[3], data[4:-1]
        if typ == DBG_SCREEN:
            decoded = decode_screen_row(payload)
            if decoded:
                row, pixels = decoded
                if self.fb is None:
                    self.fb = [0] * (LCD_W * LCD_H)
                self.fb[row * LCD_W:(row + 1) * LCD_W] = pixels
                self.fb_rows += 1
                self.fb_time = now
                self.fb_live = True   # zatrzask: brak ramek != koniec strumienia
                self._touch()
            return
        spec = DBG_WIDTHS.get(typ)
        if not spec:
            return
        name, widths = spec
        v = decode_fields(payload, widths)
        self.connected = True
        self._touch()
        if name == "HELLO" and len(v) >= 5:
            ver = v[0]
            self.fw_version = "%X.%02X" % (ver >> 8, ver & 0xFF)
            self.serial = "".join(chr(c) for c in v[5:] if 32 <= c < 127).strip("\x00 ")
        elif name == "STATUS" and len(v) >= 13:
            self.uptime_s, self.fps = v[0], v[1]
            self.dropped = v[3] + v[4] + v[5]
            self.track = min(v[10], 7)
            self.wheel_fx = v[11] % len(WFX_NAMES)
            self.wheel_amount = v[12]
        elif name == "WHEELFX" and len(v) >= 2:
            self.track = min(v[0], 7)
            self.wheel_fx = v[1] % len(WFX_NAMES)
        elif name in ("KEY", "PAD", "BUTTON", "KNOB", "ENC"):
            self.last_event = name + " " + " ".join(str(x) for x in v[:3])

    @property
    def beat(self):
        return (self.clock_count // 24) % 4

    @property
    def bar(self):
        return self.clock_count // 96 + 1

    def fx_name(self):
        return WFX_NAMES[self.wheel_fx % len(WFX_NAMES)]


# --------------------------------------------------------------- render 160x80
# Motywy: te same tokeny co firmware/src/gfx.c (bg, surf, line, dim, ink, accent, warn).
THEMES = [
    ("EMBER",    (0x101010, 0x181818, 0x3A383A, 0x9A9690, 0xE7E3DE, 0xFF3C10, 0xFFB24A)),
    ("OP NEON",  (0x000000, 0x0C1018, 0x28324A, 0x7C86A0, 0xEFEFF7, 0xDE516B, 0x8C65CE)),
    ("LCD OLIVE",(0xC6CB8C, 0xB9BE80, 0x9AA166, 0x5A663F, 0x292C21, 0x424929, 0x7B2C18)),
    ("AMBER",    (0x100800, 0x1C1004, 0x4A2C0C, 0xA86A10, 0xFFAE00, 0xFFD77B, 0xFF5921)),
    ("PAPER",    (0xE7E7DE, 0xDCDBD1, 0xB8B4A6, 0x5E5C56, 0x181818, 0x181818, 0xB52831)),
    ("DMG",      (0x9CBA10, 0x94B210, 0x7A9610, 0x1E4A1E, 0x103810, 0x103810, 0x103810)),
    ("PHOSPHOR", (0x001408, 0x00200C, 0x0E4A26, 0x1FA84F, 0x31FF63, 0xC6FFD6, 0xFFD342)),
]
# Font 3x5 z firmware/src/gfx.c (FONT3x5, ASCII 0x20..0x7E, bit row*3+col).
FONT3x5 = [0x0000,0x0000,0x0000,0x5F7D,0x0000,0x52A5,0x0000,0x0000,0x0000,0x0000,0x0000,0x05D0,0x0000,0x01C0,0x2000,0x12A4,0x7B6F,0x749A,0x72A3,0x38A3,0x49ED,0x38CF,0x7BCE,0x12A7,0x7BEF,0x39EF,0x0410,0x0000,0x4454,0x0000,0x1511,0x0000,0x0000,0x5BEA,0x3AEB,0x624E,0x3B6B,0x72CF,0x12CF,0x6B4E,0x5BED,0x7497,0x2B24,0x5AED,0x7249,0x5BFD,0x5B6B,0x2B6A,0x12EB,0x6F6A,0x5AEB,0x388E,0x2497,0x6B6D,0x256D,0x5FED,0x5AAD,0x24AD,0x72A7,0x0000,0x0000,0x0000,0x0000,0x0000,0x0000,0x5BEA,0x3AEB,0x624E,0x3B6B,0x72CF,0x12CF,0x6B4E,0x5BED,0x7497,0x2B24,0x5AED,0x7249,0x5BD8,0x5B6B,0x2B6A,0x12EB,0x6F6A,0x5AEB,0x388E,0x2497,0x6B6D,0x256D,0x5FED,0x5AAD,0x24AD,0x72A7,0x0000,0x0000,0x0000,0x0000]


def _rgb(c):
    return (c >> 16) & 255, (c >> 8) & 255, c & 255


_PX565_CACHE = {}


def _px565_bytes(px):
    # RGB565 -> 3 bajty RGB, z cache (motywy maja malo kolorow, blit FB
    # to wtedy jeden join zamiast 12800 konwersji).
    b = _PX565_CACHE.get(px)
    if b is None:
        b = _PX565_CACHE[px] = bytes(rgb565_to_rgb(px))
    return b


class Canvas:
    # Bufor RGB (domyslnie LCD 160x80, obudowa ma wlasny rozmiar) +
    # prymitywy w stylu gfx.c. to_ppm() dla tkinter i testow. rect() pisze
    # calymi wierszami przez slice assignment -- petla piksel po pikselu na
    # obudowie 840x475 kosztowalaby ~100 ms na starym PC i sama bylaby
    # przyczyna zaciec.

    def __init__(self, bg, w=LCD_W, h=LCD_H):
        self.w, self.h = w, h
        self.px = bytearray(_rgb(bg)) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(_rgb(c))

    def get(self, x, y):
        i = (y * self.w + x) * 3
        return tuple(self.px[i:i + 3])

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(_rgb(c)) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def frame(self, x, y, w, h, c):
        self.rect(x, y, w, 1, c)
        self.rect(x, y + h - 1, w, 1, c)
        self.rect(x, y, 1, h, c)
        self.rect(x + w - 1, y, 1, h, c)

    def text(self, s, x, y, c, scale=1):
        for ch in s:
            o = ord(ch) - 0x20
            glyph = FONT3x5[o] if 0 <= o < 95 else 0
            for row in range(5):
                for col in range(3):
                    if glyph >> (row * 3 + col) & 1:
                        self.rect(x + col * scale, y + row * scale, scale, scale, c)
            x += 4 * scale
        return x

    def text_w(self, s, scale=1):
        return len(s) * 4 * scale - scale if s else 0

    def to_ppm(self):
        return b"P6\n%d %d\n255\n" % (self.w, self.h) + bytes(self.px)


def render(state, theme_idx=0, now=None):
    """Ekran lustrzany: framebuffer LIVE FB po pierwszej ramce (zatrzask --
    statyczny ekran nie wysyla ramek i nie wraca do widoku stanu), inaczej
    rekonstrukcja stanu z telemetrii."""
    now = time.monotonic() if now is None else now
    name, (bg, surf, line, dim, ink, accent, warn) = THEMES[theme_idx % len(THEMES)]
    cv = Canvas(bg)
    if state.fb is not None and state.fb_live and not state.show_state:
        # Dokladne piksele LCD, nic na nich nie rysujemy: plakietka LIVE FB
        # mieszka w pasku statusu obudowy (render_case), nie na ekranie.
        cv.px[:] = b"".join(map(_px565_bytes, state.fb))
        return cv
    # pasek statusu
    cv.rect(0, 0, LCD_W, 9, surf)
    cv.text("OPEN MPK4", 3, 2, ink)
    right = ("FW " + state.fw_version) if state.fw_version else "CZEKAM..."
    cv.text(right, LCD_W - 3 - cv.text_w(right), 2, dim)
    cv.rect(0, 9, LCD_W, 1, line)
    # tempo + transport
    bpm = ("%.1f" % state.bpm) if state.bpm else "---.-"
    cv.text(bpm, 3, 13, ink, scale=4)
    cv.text("BPM", 3, 35, dim)
    cv.text("PLAY" if state.playing else "STOP", 34, 35, accent if state.playing else dim)
    for i in range(4):                       # kropki beatow
        c = accent if (state.playing and state.beat == i) else line
        cv.rect(66 + i * 8, 34, 5, 5, c)
    bar = "BAR %d" % state.bar
    cv.text(bar, 102, 35, dim)
    # aktywny track + efekt
    cv.text("TRACK %d" % (state.track + 1), 102, 13, ink, scale=2)
    cv.text(state.fx_name(), 102, 25, warn)
    cv.frame(102, 40, 55, 5, line)
    cv.rect(103, 41, int(53 * state.wheel_amount / 127), 3, accent)
    # siatka trackow 1..8: aktywnosc nut per kanal (kanal = track, domyslnie)
    for t in range(8):
        x = 3 + t * 19
        active = t == state.track
        cv.frame(x, 46, 16, 14, accent if active else line)
        recent = now - state.channel_activity[t] < 0.35
        sounding = any(ch == t for ch, _ in state.notes_on)
        if sounding or recent:
            cv.rect(x + 2, 48, 12, 6, accent if sounding else warn)
        label = str(t + 1)
        cv.text(label, x + 6, 54, ink if active else dim)
    # stopka: telemetria
    cv.rect(0, 64, LCD_W, 1, line)
    foot = "FPS %d  UP %ds  DROP %d" % (state.fps, state.uptime_s, state.dropped)
    cv.text(foot, 3, 67, dim)
    cv.text(name, LCD_W - 3 - cv.text_w(name), 67, dim)
    if state.last_event:
        cv.text(state.last_event[:38], 3, 73, warn)
    elif not state.connected:
        cv.text("BRAK TELEMETRII - SPRAWDZ PORT", 3, 73, warn)
    return cv



# --------------------------------------------------------------- obudowa okna
# LCD w ciemnej obudowie jak MPK: gradient, bezel, zaokraglone rogi i pasek
# statusu POD ekranem (kropka + LIVE FB/stan, motyw, tempo, FPS mostu,
# podpowiedz klawiszy). Plakietka nie zaslania juz pikseli LCD.
# Geometria w jednostkach piksela LCD, mnozona przez calkowita skale:
CASE_MARGIN = 3        # krawedz obudowy -> bezel
CASE_BEZEL = 1         # czarna ramka wokol LCD
CASE_STATUS = 8        # pasek statusu pod LCD
CASE_BOTTOM = 2
CASE_W_UNITS = LCD_W + 2 * (CASE_MARGIN + CASE_BEZEL)                    # 168
CASE_H_UNITS = CASE_MARGIN + CASE_BEZEL + LCD_H + CASE_BEZEL + CASE_STATUS + CASE_BOTTOM  # 95
CASE_OUTSIDE = 0x0B0B0D
CASE_TOP, CASE_BOT = 0x26262B, 0x16161A
CASE_BEZEL_C = 0x050506
CASE_EDGE = 0x3A3A42
CASE_TEXT, CASE_DIM = 0xD6D9DE, 0x8B9099
DOT_LIVE, DOT_PASSIVE, DOT_OFF = 0x31FF63, 0xFFB24A, 0x555A62
# Siatka LCD: ostatnia kolumna/wiersz kazdego bloku piksela przyciemnione
# do 82%. Domyslnie WLACZONA, bo delikatnie lamie ostre kwadraty x5 i
# wyglada jak prawdziwy LCD; klawisz G wylacza (czyste piksele 1:1).
GRID_LUT = bytes(int(i * 0.82) for i in range(256))


def normalize_scale(value):
    """Skala okna: tylko calkowita x4/x5/x6 (niecale zaokraglane, poza
    zakresem przycinane) -- niecalkowita rozmywalaby piksele LCD."""
    try:
        v = int(round(float(value)))
    except (TypeError, ValueError):
        v = 5
    return max(4, min(6, v))


def case_size(scale):
    scale = normalize_scale(scale)
    return CASE_W_UNITS * scale, CASE_H_UNITS * scale


def lcd_origin(scale):
    scale = normalize_scale(scale)
    return (CASE_MARGIN + CASE_BEZEL) * scale, (CASE_MARGIN + CASE_BEZEL) * scale


def _shade(c1, c2, t):
    r1, g1, b1 = _rgb(c1)
    r2, g2, b2 = _rgb(c2)
    return ((int(r1 + (r2 - r1) * t) << 16) | (int(g1 + (g2 - g1) * t) << 8)
            | int(b1 + (b2 - b1) * t))


_CASE_BG_CACHE = {}


def _case_background(scale):
    bg = _CASE_BG_CACHE.get(scale)
    if bg is not None:
        return bg
    import math
    w, h = case_size(scale)
    cv = Canvas(CASE_OUTSIDE, w, h)
    for y in range(h):                       # pionowy gradient obudowy
        cv.rect(0, y, w, 1, _shade(CASE_TOP, CASE_BOT, y / max(1, h - 1)))
    r = 2 * scale                            # zaokraglone rogi
    for cy, flip in ((0, False), (h - 1, True)):
        for dy in range(r):
            yy = cy - dy if flip else cy + dy
            dx = r - math.isqrt(max(0, r * r - (r - dy) ** 2))
            if dx:
                cv.rect(0, yy, dx, 1, CASE_OUTSIDE)
                cv.rect(w - dx, yy, dx, 1, CASE_OUTSIDE)
    cv.rect(r, 0, w - 2 * r, 1, CASE_EDGE)   # gorna krawedz lapie swiatlo
    bx, by = CASE_MARGIN * scale, CASE_MARGIN * scale
    bw = (LCD_W + 2 * CASE_BEZEL) * scale
    bh = (LCD_H + 2 * CASE_BEZEL) * scale
    cv.rect(bx, by, bw, bh, CASE_BEZEL_C)
    cv.frame(bx, by, bw, bh, 0x2E2E35)
    bg = _CASE_BG_CACHE[scale] = bytes(cv.px)
    return bg


def render_case(state, theme_idx=0, now=None, scale=5, grid=True, bridge_fps=None):
    """Cale okno: obudowa + wyskalowane LCD + pasek statusu. Zwraca Canvas
    o rozmiarze case_size(scale). LCD skalowane calkowicie (kazdy piksel =
    blok scale x scale, opcjonalnie z siatka), bez interpolacji."""
    import math
    scale = normalize_scale(scale)
    w, h = case_size(scale)
    ox, oy = lcd_origin(scale)
    cv = Canvas(CASE_OUTSIDE, w, h)
    cv.px[:] = _case_background(scale)       # gradient/rogi/bezel z cache
    lcd = render(state, theme_idx, now=now)
    for row in range(LCD_H):                 # blit LCD x scale (+ siatka)
        src = bytes(lcd.px[row * LCD_W * 3:(row + 1) * LCD_W * 3])
        chunks = [src[i:i + 3] for i in range(0, len(src), 3)]
        if grid:
            scaled = b"".join(c * (scale - 1) + c.translate(GRID_LUT) for c in chunks)
        else:
            scaled = b"".join(c * scale for c in chunks)
        y0 = oy + row * scale
        plain = scale - 1 if grid else scale
        for yy in range(y0, y0 + plain):
            i = (yy * w + ox) * 3
            cv.px[i:i + len(scaled)] = scaled
        if grid:
            dark = scaled.translate(GRID_LUT)
            i = ((y0 + scale - 1) * w + ox) * 3
            cv.px[i:i + len(dark)] = dark
    # pasek statusu pod LCD (w obudowie, nie na ekranie)
    sy = (CASE_MARGIN + CASE_BEZEL + LCD_H + CASE_BEZEL) * scale
    cv.rect(ox, sy + scale // 2, LCD_W * scale, 1, 0x2E2E35)
    fs = 3 if scale >= 6 else 2              # skala fontu paska
    line1 = sy + scale
    line2 = line1 + 6 * fs + 2
    live = state.fb is not None and state.fb_live and not state.show_state
    if live:
        mode, dot = "LIVE FB", DOT_LIVE
    elif state.fb_live:
        mode, dot = "WIDOK STANU", DOT_PASSIVE
    elif state.connected:
        mode, dot = "STAN (PASYWNY)", DOT_PASSIVE
    else:
        mode, dot = "CZEKAM NA MPK", DOT_OFF
    cx, cy, dr = ox + 2 * fs, line1 + (5 * fs) // 2, fs + 1
    for dy in range(-dr, dr + 1):
        dx = math.isqrt(dr * dr - dy * dy)
        cv.rect(cx - dx, cy + dy, 2 * dx + 1, 1, dot)
    cv.text(mode, ox + 5 * fs, line1, CASE_TEXT, scale=fs)
    theme_name = THEMES[theme_idx % len(THEMES)][0]
    bpm = ("%.1f" % state.bpm) if state.bpm else "---.-"
    info = "%s  %s BPM" % (theme_name, bpm)
    cv.text(info, ox + LCD_W * scale - cv.text_w(info, fs), line1, CASE_DIM, scale=fs)
    cv.text("T MOTYW  G SIATKA  L WIDOK  F KLATKA  +/- SKALA  Q KONIEC",
            ox, line2, CASE_DIM, scale=fs)
    right = ("RENDER %d FPS  x%d" % (round(bridge_fps), scale)
             if bridge_fps is not None else "x%d" % scale)
    cv.text(right, ox + LCD_W * scale - cv.text_w(right, fs), line2, CASE_DIM, scale=fs)
    return cv


# --------------------------------------------------------------- rytm okna
POLL_MS = 8                    # poll MIDI czesciej niz render
MIN_RENDER_S = 0.031           # sufit ~30 fps renderu (USB MIDI i tak nie da 60)
PERIODIC_RENDER_S = 0.5        # odswiezenie paska statusu / wygasanie aktywnosci


def render_due(revision, last_revision, now, last_render, force=False):
    """Czy renderowac w tym pollu: wymuszenie (klawisz) od razu, zmiana
    stanu z limitem ~30 fps, bez zmian tylko okresowo co 0,5 s."""
    if force:
        return True
    if revision != last_revision:
        return now - last_render >= MIN_RENDER_S
    return now - last_render >= PERIODIC_RENDER_S


# --------------------------------------------------------------- zrodla danych
class DemoSource:
    """Symulowane ramki zgodne z formatem firmware: HELLO/STATUS/WHEELFX,
    CLOCK 120 BPM, nuty na kanalach trackow; opcjonalnie wiersze framebuffera."""

    def __init__(self, with_fb=False):
        self.with_fb = with_fb
        self.t0 = time.monotonic()
        self.next_clock = self.t0
        self.next_status = self.t0
        self.tick = 0
        self.sent_hello = False
        self._fb_full_sent = False
        self._last_fb = 0.0

    def poll(self, state):
        now = time.monotonic()
        if not self.sent_hello:
            self.sent_hello = True
            serial = [ord(c) for c in "DEMO1234567890AB"]
            vals = [0x4007, 0x12345, 256, 1, 0] + serial
            state.feed_bytes(sysex_frame(0x01, encode_fields(vals, DBG_WIDTHS[0x01][1])), now)
            state.feed_bytes(bytes([0xFA]), now)
        while self.next_clock <= now:          # 120 BPM = 48 impulsow/s
            state.feed_bytes(bytes([0xF8]), self.next_clock)
            self.next_clock += 60.0 / 120.0 / 24.0
            self.tick += 1
            if self.tick % 24 == 0:            # co beat: nuta na kolejnym tracku
                beat = (self.tick // 24) % 16
                ch = beat % 8
                state.feed_bytes(bytes([0x90 | ch, 48 + (beat * 7) % 24, 100]), now)
                state.feed_bytes(bytes([0x80 | ((ch + 7) % 8), 48 + ((beat - 1) * 7) % 24, 0]), now)
        if now >= self.next_status:
            self.next_status = now + 1.0
            track = int(now - self.t0) // 4 % 8
            amount = int(64 + 63 * ((now - self.t0) % 4) / 4)
            vals = [int(now - self.t0), 60, 1000, 0, 0, 0, 800, 200, 300, 0,
                    track, track % len(WFX_NAMES), amount, 0]
            state.feed_bytes(sysex_frame(0x02, encode_fields(vals, DBG_WIDTHS[0x02][1])), now)
        if self.with_fb:
            # Animacja FB jak z prawdziwego firmware: pelna klatka na start,
            # potem ~30 razy/s tylko wiersze pasa, w ktorym cos sie rusza.
            if not self._fb_full_sent:
                self._fb_full_sent = True
                self._last_fb = now
                self._send_fb(state, now, full=True)
            elif now - self._last_fb >= 1.0 / 30.0:
                self._last_fb = now
                self._send_fb(state, now, full=False)

    def _send_fb(self, state, now, full=False):
        # Syntetyczny ekran: tlo, pasek, poruszajacy sie prostokat i linia
        # skanujaca (jak prawdziwy LCD; pas 24..72 zmienia sie co klatke).
        t = now - self.t0
        rows = range(LCD_H) if full else range(24, 73)
        rx = int(t * 60) % 140
        sx = int(t * 120) % LCD_W
        for row in rows:
            pixels = []
            for x in range(LCD_W):
                if row < 9:
                    px = 0x18E3
                elif 30 <= row < 50 and rx <= x < rx + 20:
                    px = 0xF9E2
                elif 56 <= row < 70 and x == sx:
                    px = 0xFFE0
                elif row % 10 == 0:
                    px = 0x39C7
                else:
                    px = 0x0841
                pixels.append(px)
            state.feed_bytes(sysex_frame(DBG_SCREEN, encode_screen_row(row, pixels)), now)

class MidiSource:
    """Prawdziwy port MIDI przez mido/python-rtmidi. Otwiera wejscie (nasluch)
    i wyjscie (tylko komenda framebuffera; bez niej most jest czysto pasywny).

    Komunikaty odbiera callback rtmidi: msg.time to delta-time sterownika
    (czas od poprzedniego komunikatu), wiec odtwarzamy prawdziwe czasy
    nadejscia impulsow CLOCK. Wczesniejsze iter_pending() w petli okna
    stemplowalo cala paczke czasem poll co ~33 ms i tempo skakalo o +-2 BPM
    przy stalym zegarze, zwlaszcza na wolnym PC."""

    def __init__(self, port_name=None, want_fb=True):
        import mido
        self.mido = mido
        ins = mido.get_input_names()
        if not ins:
            raise SystemExit("Brak portow MIDI IN. Podlacz MPK mini IV albo uzyj --demo.")
        name = self._pick(ins, port_name)
        self._queue = queue.SimpleQueue()
        self._rx_time = None                   # odtworzony czas ostatniego komunikatu
        self.inport = mido.open_input(name, callback=self._on_message)
        self.outport = None
        self._last_fb_req = 0.0
        if want_fb:
            outs = mido.get_output_names()
            out_name = self._pick(outs, port_name, required=False)
            if out_name:
                self.outport = mido.open_output(out_name)
                self.request_fb(1)
                self.request_fb(2)     # od razu pelna klatka na start
        print("Port MIDI:", name, "| framebuffer:", "prosba wyslana" if self.outport else "wylaczony")

    @staticmethod
    def _pick(names, wanted, required=True):
        if wanted:
            for n in names:
                if wanted.lower() in n.lower():
                    return n
            if required:
                raise SystemExit("Nie ma portu %r. Dostepne: %s" % (wanted, ", ".join(names)))
            return None
        for key in ("OPEN MPK4", "MPK"):
            for n in names:
                if key.lower() in n.lower():
                    return n
        return names[0] if names else None

    def request_fb(self, value):
        if self.outport:
            self._last_fb_req = time.monotonic()
            self.outport.send(self.mido.Message(
                "sysex", data=[0x7D, 0x4F, DBG_CMD_SCREEN, value]))

    def _on_message(self, msg):
        """Watek rtmidi: tylko kolejkowanie, stan zmienia watek okna w poll()."""
        now = time.monotonic()
        if self._rx_time is None or abs(self._rx_time + msg.time - now) > 1.0:
            self._rx_time = now                # start albo resync po przerwie
        else:
            self._rx_time += msg.time
        self._queue.put((msg.bytes(), self._rx_time))

    def poll(self, state):
        while True:
            try:
                data, rx_time = self._queue.get_nowait()
            except queue.Empty:
                break
            state.feed_bytes(data, now=rx_time)
        # Podtrzymanie strumienia FB: jesli od 5 s nie bylo zadnej ramki
        # DBG_SCREEN (statyczny ekran albo zgubiona komenda), ponow wlaczenie
        # i popros o pelna klatke. Widok i tak zostaje w LIVE FB (zatrzask).
        now = time.monotonic()
        if (self.outport and now - self._last_fb_req >= 5.0
                and (not state.fb_live or now - state.fb_time >= 5.0)):
            self.request_fb(1)
            self.request_fb(2)

    def close(self):
        self.request_fb(0)
        self.inport.close()
        if self.outport:
            self.outport.close()


# --------------------------------------------------------------- okno
def run_window(source, scale=5, grid=True):
    import tkinter as tk
    state = DeviceState()
    root = tk.Tk()
    root.title("OPEN MPK4 - screen bridge")
    root.configure(bg="#0b0b0d")
    label = tk.Label(root, bg="#0b0b0d", bd=0, highlightthickness=0)
    label.pack()
    view = {"theme": 0, "scale": normalize_scale(scale), "grid": grid, "force": True,
            "closed": False}
    photo = [None]
    photo_size = [None]
    last = {"revision": -1, "render_t": 0.0}
    render_times = deque()

    def key(event):
        k = event.keysym.lower()
        if k in ("q", "escape"):
            view["closed"] = True
            root.destroy()
            return
        elif k == "t":
            view["theme"] = (view["theme"] + 1) % len(THEMES)
        elif k == "g":
            view["grid"] = not view["grid"]
        elif k == "f" and hasattr(source, "request_fb"):
            source.request_fb(2)       # pelna klatka FB
            return
        elif k == "l":
            state.show_state = not state.show_state   # LIVE FB <-> widok stanu
        elif k in ("plus", "equal", "kp_add"):
            view["scale"] = normalize_scale(view["scale"] + 1)
        elif k in ("minus", "kp_subtract"):
            view["scale"] = normalize_scale(view["scale"] - 1)
        else:
            return
        view["force"] = True

    root.bind("<Key>", key)

    def frame():
        if view["closed"]:
            return
        source.poll(state)
        now = time.monotonic()
        if render_due(state.revision, last["revision"], now, last["render_t"], view["force"]):
            while render_times and now - render_times[0] > 1.0:
                render_times.popleft()
            data = render_case(state, view["theme"], now=now, scale=view["scale"],
                               grid=view["grid"], bridge_fps=len(render_times)).to_ppm()
            if photo[0] is None or photo_size[0] != case_size(view["scale"]):
                photo[0] = tk.PhotoImage(data=data)
                photo_size[0] = case_size(view["scale"])
                label.configure(image=photo[0])
            else:
                # Ten sam PhotoImage, tylko nowe dane: ~2x taniej niz tworzenie
                # od zera (zmierzone 2,3 ms vs 4,9 ms dla 840x475).
                photo[0].configure(data=data)
            render_times.append(now)
            last["revision"] = state.revision
            last["render_t"] = now
            view["force"] = False
        if not view["closed"]:
            root.after(POLL_MS, frame)

    frame()
    try:
        root.mainloop()
    finally:
        if hasattr(source, "close"):
            source.close()

def main(argv=None):
    ap = argparse.ArgumentParser(description="OPEN MPK4 screen bridge (lustrzany ekran MPK mini IV)")
    ap.add_argument("--port", help="fragment nazwy portu MIDI (domyslnie auto: OPEN MPK4 / MPK)")
    ap.add_argument("--list-ports", action="store_true", help="wypisz porty MIDI i zakoncz")
    ap.add_argument("--demo", action="store_true", help="tryb demo bez sprzetu")
    ap.add_argument("--demo-fb", action="store_true", help="demo z symulowanym framebufferem")
    ap.add_argument("--no-fb", action="store_true",
                    help="nie wysylaj komendy framebuffera (czysto pasywny nasluch)")
    ap.add_argument("--scale", type=float, default=5,
                    help="skala calkowita x4/x5/x6 (domyslnie 5; niecala zaokraglana, np. 4.6 -> x5)")
    ap.add_argument("--no-grid", action="store_true",
                    help="bez siatki LCD (domyslnie delikatna siatka wlaczona, klawisz G)")
    args = ap.parse_args(argv)
    if args.list_ports:
        import mido
        print("IN :", "\n     ".join(mido.get_input_names()) or "(brak)")
        print("OUT:", "\n     ".join(mido.get_output_names()) or "(brak)")
        return 0
    if args.demo or args.demo_fb:
        source = DemoSource(with_fb=args.demo_fb)
    else:
        source = MidiSource(args.port, want_fb=not args.no_fb)
    scale = normalize_scale(args.scale)
    if scale != args.scale:
        print("Skala %s -> x%d (tylko calkowite x4/x5/x6)" % (args.scale, scale))
    run_window(source, scale=scale, grid=not args.no_grid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
