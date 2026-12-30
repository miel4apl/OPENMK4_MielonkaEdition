#!/usr/bin/env python3
"""Testy dekodera mostu na syntetycznych ramkach zgodnych z firmware/src/midi.h.
Uruchom: python3 -m unittest test_screen_bridge -v   (w tym katalogu)"""
import random
import unittest

import screen_bridge as sb


def hello_frame(version=0x4007, serial="ABC123"):
    vals = [version, 0x12345, 256, 1, 0] + [ord(c) for c in serial.ljust(16, "\x00")[:16]]
    return sb.sysex_frame(0x01, sb.encode_fields(vals, sb.DBG_WIDTHS[0x01][1]))


def status_frame(track=3, fx=2, amount=99, uptime=42, fps=60):
    vals = [uptime, fps, 1000, 1, 2, 3, 800, 200, 300, 0, track, fx, amount, 0]
    return sb.sysex_frame(0x02, sb.encode_fields(vals, sb.DBG_WIDTHS[0x02][1]))


class TestDebugFrames(unittest.TestCase):
    def test_hello(self):
        st = sb.DeviceState()
        st.feed_bytes(hello_frame(), now=0.0)
        self.assertTrue(st.connected)
        self.assertEqual(st.fw_version, "40.07")
        self.assertEqual(st.serial, "ABC123")

    def test_status(self):
        st = sb.DeviceState()
        st.feed_bytes(status_frame(), now=0.0)
        self.assertEqual((st.track, st.wheel_fx, st.wheel_amount), (3, 2, 99))
        self.assertEqual(st.fx_name(), "RISE")
        self.assertEqual((st.uptime_s, st.fps, st.dropped), (42, 60, 6))

    def test_wheelfx(self):
        st = sb.DeviceState()
        st.feed_bytes(sb.sysex_frame(0x1B, sb.encode_fields([5, 8], [1, 1])), now=0.0)
        self.assertEqual((st.track, st.fx_name()), (5, "STUTTER"))

    def test_foreign_sysex_ignored(self):
        st = sb.DeviceState()
        st.feed_bytes(bytes([0xF0, 0x47, 0x00, 0x5D, 0xF7]), now=0.0)
        self.assertFalse(st.connected)

    def test_fields_roundtrip(self):
        widths = sb.DBG_WIDTHS[0x02][1]
        vals = [123456, 60, 999, 0, 0, 0, 12345, 1, 2, 3, 7, 8, 127, 42]
        self.assertEqual(sb.decode_fields(sb.encode_fields(vals, widths), widths), vals)


class TestMidiState(unittest.TestCase):
    def test_clock_bpm_and_beat(self):
        st = sb.DeviceState()
        st.feed_bytes(bytes([0xFA]), now=0.0)
        t = 0.0
        for _ in range(96):                      # 1 takt przy 120 BPM
            st.feed_bytes(bytes([0xF8]), now=t)
            t += 60.0 / 120.0 / 24.0
        self.assertAlmostEqual(st.bpm, 120.0, delta=1.0)
        self.assertEqual(st.bar, 2)
        self.assertTrue(st.playing)
        st.feed_bytes(bytes([0xFC]), now=t)
        self.assertFalse(st.playing)

    def test_clock_bpm_stable_with_jitter(self):
        # 120 BPM, znaczniki czasu z jitterem +-2 ms (USB na starym PC):
        # wyswietlane tempo ma trzymac sie w +-0,5 BPM, nie skakac co impuls.
        rng = random.Random(42)
        st = sb.DeviceState()
        st.feed_bytes(bytes([0xFA]), now=0.0)
        period = 60.0 / 120.0 / 24.0
        for i in range(400):
            st.feed_bytes(bytes([0xF8]), now=i * period + rng.uniform(-0.002, 0.002))
            if i >= 120:                       # po wypelnieniu okna 4 cwiercnut
                self.assertAlmostEqual(st.bpm, 120.0, delta=0.5)

    def test_clock_bpm_stable_with_poll_batching(self):
        # Regresja bledu "tempo wariuje": znaczniki czasu kwantowane do poll
        # co 33 ms (paczki) dawaly w starym algorytmie 117,3-121,2 przy 120 BPM.
        st = sb.DeviceState()
        st.feed_bytes(bytes([0xFA]), now=0.0)
        period = 60.0 / 120.0 / 24.0
        for i in range(400):
            t_poll = int(i * period / 0.033) * 0.033 + 0.033
            st.feed_bytes(bytes([0xF8]), now=t_poll)
            if i >= 120:
                self.assertAlmostEqual(st.bpm, 120.0, delta=0.5)

    def test_clock_bpm_outlier_rejected(self):
        # Jeden impuls opozniony o 40 ms (zwis USB) nie moze ruszyc odczytu.
        st = sb.DeviceState()
        st.feed_bytes(bytes([0xFA]), now=0.0)
        period = 60.0 / 120.0 / 24.0
        for i in range(300):
            t = i * period + (0.040 if i == 200 else 0.0)
            st.feed_bytes(bytes([0xF8]), now=t)
            if i >= 120:
                self.assertAlmostEqual(st.bpm, 120.0, delta=0.5)

    def test_clock_bpm_follows_tempo_change(self):
        # Po zmianie 120 -> 90 BPM odczyt ma dojsc do nowego tempa, gdy okno
        # wypelni sie impulsami o nowym okresie (bez trwalego przesuniecia).
        st = sb.DeviceState()
        st.feed_bytes(bytes([0xFA]), now=0.0)
        t = 0.0
        for bpm in (120.0, 90.0):
            for _ in range(200):
                st.feed_bytes(bytes([0xF8]), now=t)
                t += 60.0 / bpm / 24.0
        self.assertAlmostEqual(st.bpm, 90.0, delta=0.5)

    def test_notes_and_cc(self):
        st = sb.DeviceState()
        st.feed_bytes(bytes([0x92, 60, 100]), now=1.0)
        self.assertIn((2, 60), st.notes_on)
        st.feed_bytes(bytes([0x82, 60, 0]), now=1.1)
        self.assertNotIn((2, 60), st.notes_on)
        st.feed_bytes(bytes([0xB0, 1, 77]), now=1.2)   # mod wheel
        self.assertEqual(st.wheel_amount, 77)


class TestScreenRows(unittest.TestCase):
    def test_rle_roundtrip_patterns(self):
        rng = random.Random(7)
        cases = [
            [0x0000] * sb.LCD_W,                                  # jednolity
            [0xFFFF if x % 2 else 0x0000 for x in range(sb.LCD_W)],  # szachownica
            [rng.randrange(0x10000) for _ in range(sb.LCD_W)],    # losowy (literal)
            [0x1234] * 100 + [0x5678] * 60,                       # dwa bloki
            [x * 257 & 0xFFFF for x in range(sb.LCD_W)],          # gradient
        ]
        for pixels in cases:
            payload = sb.encode_screen_row(17, pixels)
            self.assertTrue(all(b < 0x80 for b in payload))      # 7-bit only
            row, decoded = sb.decode_screen_row(payload)
            self.assertEqual(row, 17)
            self.assertEqual(decoded, pixels)

    def test_bad_rows_rejected(self):
        self.assertIsNone(sb.decode_screen_row([80, 0x40, 0, 0, 0]))   # wiersz poza zakresem
        self.assertIsNone(sb.decode_screen_row([0, 0x7F, 0, 0, 0]))    # za malo pikseli
        self.assertIsNone(sb.decode_screen_row([0, 0x3F, 1, 2]))       # uciety literal

    def test_fb_into_state(self):
        st = sb.DeviceState()
        for row in range(sb.LCD_H):
            pixels = [row] * sb.LCD_W
            st.feed_bytes(sb.sysex_frame(sb.DBG_SCREEN, sb.encode_screen_row(row, pixels)), now=5.0)
        self.assertEqual(st.fb_rows, sb.LCD_H)
        self.assertEqual(st.fb[40 * sb.LCD_W], 40)


class TestRender(unittest.TestCase):
    def test_render_passive_and_fb(self):
        st = sb.DeviceState()
        st.feed_bytes(hello_frame(), now=0.0)
        st.feed_bytes(status_frame(), now=0.0)
        ppm = sb.render(st, 0, now=0.1).to_ppm()
        self.assertTrue(ppm.startswith(b"P6\n160 80\n255\n"))
        self.assertEqual(len(ppm), len(b"P6\n160 80\n255\n") + 160 * 80 * 3)
        for row in range(sb.LCD_H):
            st.feed_bytes(sb.sysex_frame(sb.DBG_SCREEN,
                                         sb.encode_screen_row(row, [0xF800] * sb.LCD_W)), now=1.0)
        ppm_fb = sb.render(st, 0, now=1.1).to_ppm()   # swiezy FB wygrywa z rekonstrukcja
        self.assertNotEqual(ppm, ppm_fb)
        # Zatrzask LIVE FB: statyczny ekran nie wysyla ramek (firmware slaje
        # tylko zmienione wiersze) -- po minucie ciszy widok nadal LIVE FB,
        # nie wraca do widoku stanu.
        ppm_later = sb.render(st, 0, now=61.0).to_ppm()
        self.assertEqual(ppm_fb, ppm_later)
        # Uzytkownik moze wymusic widok stanu (klawisz L) i wrocic.
        st.show_state = True
        self.assertNotEqual(ppm_fb, sb.render(st, 0, now=61.0).to_ppm())
        st.show_state = False
        self.assertEqual(ppm_fb, sb.render(st, 0, now=61.0).to_ppm())

    def test_demo_source(self):
        st = sb.DeviceState()
        demo = sb.DemoSource(with_fb=True)
        demo.poll(st)
        self.assertTrue(st.connected)
        self.assertEqual(st.fw_version, "40.07")
        self.assertEqual(st.fb_rows, sb.LCD_H)


class TestCaseRender(unittest.TestCase):
    def _fb_state(self, px=0xF800):
        st = sb.DeviceState()
        for row in range(sb.LCD_H):
            st.feed_bytes(sb.sysex_frame(sb.DBG_SCREEN,
                                         sb.encode_screen_row(row, [px] * sb.LCD_W)), now=1.0)
        return st

    def test_case_size_per_scale(self):
        self.assertEqual(sb.case_size(4), (672, 380))
        self.assertEqual(sb.case_size(5), (840, 475))
        self.assertEqual(sb.case_size(6), (1008, 570))
        st = sb.DeviceState()
        for scale in (4, 5, 6):
            cv = sb.render_case(st, 0, now=0.0, scale=scale)
            self.assertEqual((cv.w, cv.h), sb.case_size(scale))
            self.assertTrue(cv.to_ppm().startswith(b"P6\n%d %d\n255\n" % sb.case_size(scale)))

    def test_normalize_scale(self):
        self.assertEqual(sb.normalize_scale(5), 5)
        self.assertEqual(sb.normalize_scale(4.6), 5)    # niecala zaokraglana
        self.assertEqual(sb.normalize_scale(4.4), 4)
        self.assertEqual(sb.normalize_scale(2), 4)      # przycinana do x4..x6
        self.assertEqual(sb.normalize_scale(9), 6)
        self.assertEqual(sb.normalize_scale("x"), 5)

    def test_badge_does_not_overwrite_lcd(self):
        st = self._fb_state(0xF800)                     # caly LCD czerwony
        lcd = sb.render(st, 0, now=1.0)
        self.assertEqual(set(lcd.px), set(bytes((255, 0, 0))))   # zadnej plakietki na LCD
        cv = sb.render_case(st, 0, now=1.0, scale=5, grid=False, bridge_fps=30)
        ox, oy = sb.lcd_origin(5)
        # caly obszar LCD w obudowie to wyskalowana czerwien, takze lewy gorny rog
        for y in (oy, oy + 40 * 5, oy + 79 * 5):
            for x in (ox, ox + 80 * 5, ox + 159 * 5):
                self.assertEqual(cv.get(x, y), (255, 0, 0))
        # plakietka: zielona kropka LIVE w pasku statusu POD LCD
        dot = tuple(sb._rgb(sb.DOT_LIVE))
        below = [cv.get(x, y) for y in range(oy + sb.LCD_H * 5, cv.h)
                 for x in range(ox, ox + 60)]
        self.assertIn(dot, below)

    def test_grid_on_off(self):
        st = self._fb_state(0xFFFF)                     # caly LCD bialy
        on = sb.render_case(st, 0, now=1.0, scale=5, grid=True)
        off = sb.render_case(st, 0, now=1.0, scale=5, grid=False)
        ox, oy = sb.lcd_origin(5)
        self.assertEqual(off.get(ox + 4, oy + 4), (255, 255, 255))
        self.assertEqual(on.get(ox, oy), (255, 255, 255))        # srodek bloku bez zmian
        grid_px = on.get(ox + 4, oy)                             # ostatnia kolumna bloku
        self.assertLess(grid_px[0], 255)                         # przyciemniona siatka
        self.assertNotEqual(on.px, off.px)


class TestDirtyRender(unittest.TestCase):
    def test_revision_only_on_visible_change(self):
        st = sb.DeviceState()
        r0 = st.revision
        st.feed_bytes(bytes([0xB0, 1, 0]), now=0.0)     # CC1 ta sama wartosc: bez zmiany
        self.assertEqual(st.revision, r0)
        st.feed_bytes(bytes([0xB0, 1, 77]), now=0.1)    # mod wheel ruszyl
        self.assertGreater(st.revision, r0)
        r1 = st.revision
        st.feed_bytes(bytes([0xE0, 0, 64]), now=0.2)    # pitch bend nie jest rysowany
        self.assertEqual(st.revision, r1)
        st.feed_bytes(status_frame(), now=0.3)
        self.assertGreater(st.revision, r1)
        r2 = st.revision
        st.feed_bytes(sb.sysex_frame(sb.DBG_SCREEN,
                                     sb.encode_screen_row(0, [0x1234] * sb.LCD_W)), now=0.4)
        self.assertGreater(st.revision, r2)

    def test_clock_pulses_do_not_dirty_every_time(self):
        st = sb.DeviceState()
        st.feed_bytes(bytes([0xFA]), now=0.0)
        period = 60.0 / 300.0 / 24.0                    # 300 BPM = 120 impulsow/s
        for i in range(240):
            st.feed_bytes(bytes([0xF8]), now=i * period)
        r = st.revision
        for i in range(240, 263):                       # 23 impulsy bez zmiany beatu
            st.feed_bytes(bytes([0xF8]), now=i * period)
        self.assertLessEqual(st.revision - r, 1)        # co najwyzej korekta BPM o 0,1

    def test_render_due(self):
        # zmiana stanu: render, ale z sufitem ~30 fps
        self.assertTrue(sb.render_due(2, 1, now=10.0, last_render=9.9))
        self.assertFalse(sb.render_due(2, 1, now=10.0, last_render=9.99))
        # bez zmian: tylko okresowo co 0,5 s (pasek statusu)
        self.assertFalse(sb.render_due(1, 1, now=10.0, last_render=9.9))
        self.assertTrue(sb.render_due(1, 1, now=10.0, last_render=9.4))
        # klawisz uzytkownika: od razu
        self.assertTrue(sb.render_due(1, 1, now=10.0, last_render=9.99, force=True))

    def test_demo_fb_animates(self):
        st = sb.DeviceState()
        demo = sb.DemoSource(with_fb=True)
        demo.poll(st)
        self.assertEqual(st.fb_rows, sb.LCD_H)          # pelna klatka na start
        first = list(st.fb)
        demo._last_fb = 0.0                             # wymus nastepna klatke animacji
        demo.t0 -= 0.5                                  # prostokat przesunal sie
        demo.poll(st)
        self.assertGreater(st.fb_rows, sb.LCD_H)        # doszly wiersze pasa
        self.assertNotEqual(first, st.fb)



if __name__ == "__main__":
    unittest.main()
