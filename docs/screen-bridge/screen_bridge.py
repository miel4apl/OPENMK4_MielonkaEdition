#!/usr/bin/env python3
"""Screen bridge (opcjonalny, tylko host): renderuje ekrany firmware'u do PNG.

Kompiluje istniejący harness UI (firmware/test/ui/harness.c) razem z kodem
gfx/ui firmware'u kompilatorem hosta i kopiuje wybrane zrzuty do docs/img/.
Nie zmienia zachowania firmware'u na urządzeniu i nie dotyka tools/.

Użycie:  python3 docs/screen-bridge/screen_bridge.py
Wymaga: cc (gcc/clang) w PATH.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
FW = ROOT / "firmware"
IMG = ROOT / "docs" / "img"

# nazwa zrzutu z harnessu -> plik w docs/img/
SHOTS = {
    "home_ember.png": "pl-ekran-home.png",
    "tracks_ember.png": "pl-ekran-tracks.png",
    "step_ember.png": "pl-ekran-step.png",
    "menu_ember.png": "pl-ekran-menu.png",
    "anim_knob_200.png": "pl-ekran-popup-pokretla.png",
    "sheet.png": "pl-ekrany-wszystkie-motywy.png",
}


def main() -> int:
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        print("screen_bridge: brak kompilatora hosta (cc/gcc/clang) w PATH", file=sys.stderr)
        return 1
    ui_srcs = sorted(str(p) for p in (FW / "src" / "ui").glob("*.c"))
    with tempfile.TemporaryDirectory(prefix="mpk4-screen-bridge-") as tmp:
        tmp = pathlib.Path(tmp)
        exe = tmp / "ui_host"
        out = tmp / "out"
        out.mkdir()
        cmd = [cc, "-std=gnu11", "-O2", "-Wall", "-Wextra",
               "-I", str(FW / "src"), "-I", str(FW / "core"),
               "-o", str(exe),
               str(FW / "test" / "ui" / "harness.c"),
               str(FW / "src" / "gfx.c"), *ui_srcs,
               str(FW / "core" / "wheelfx.c"), "-lm"]
        subprocess.run(cmd, check=True)
        subprocess.run([str(exe), str(out)], check=True)
        IMG.mkdir(parents=True, exist_ok=True)
        for src, dst in SHOTS.items():
            p = out / src
            if not p.exists():
                print(f"screen_bridge: brak zrzutu {src}", file=sys.stderr)
                return 1
            try:  # harness pisze PNG bez kompresji; przekompresuj, jeśli jest Pillow
                from PIL import Image
                Image.open(p).save(IMG / dst, optimize=True)
            except ImportError:
                shutil.copyfile(p, IMG / dst)
            print(f"docs/img/{dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
