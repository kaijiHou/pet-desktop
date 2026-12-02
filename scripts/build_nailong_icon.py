"""Build assets/nailong.ico from the installed 奶龙 character pack.

One-off dev-side generator (like build_hand_in_hand_duo.cjs): reads the idle
frame of the locally installed pack (data/characters/nailong/, gitignored —
Nailong artwork belongs to 第七印象 and must not be committed), crops a head
square, and writes a multi-size .ico. Art never enters git; only this script
does.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image

from character_v4.manifest import CODEX_CELL_H, CODEX_CELL_W

PACK = ROOT / "data" / "characters" / "nailong"
OUT = ROOT / "assets" / "nailong.ico"


def main():
    sheet_path = PACK / "spritesheet.png"
    if not sheet_path.exists():
        sheet_path = PACK / "spritesheet.webp"
    sheet = Image.open(sheet_path).convert("RGBA")
    cell = sheet.crop((0, 0, CODEX_CELL_W, CODEX_CELL_H))  # idle frame 0
    x0, y0, x1, y1 = cell.getbbox()
    w, h = x1 - x0, y1 - y0
    head_h = int(h * 0.62)  # head + hands bust reads best at tray sizes
    side = max(w, head_h)
    cx = (x0 + x1) // 2
    face = cell.crop((cx - side // 2, y0, cx - side // 2 + side, y0 + side))
    face = face.resize((256, 256), Image.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    face.save(OUT, sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                          (64, 64), (128, 128), (256, 256)])
    print("written", OUT)


if __name__ == "__main__":
    main()
