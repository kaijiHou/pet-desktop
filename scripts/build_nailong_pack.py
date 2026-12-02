"""Build the 奶龙 pack from the user's clean official avatar (single pose).

The user's 72-sticker sheet is AI-generated WITH a noise texture baked into
its background — classical matting leaves ragged halos, rembg mistakes the
noise for the subject. The clean path is procedural synthesis: one clean
transparent pose (assets/ui_themes/nailong/avatar.png, from the user's theme
package) animated with affine transforms per Codex V1 row.

Art stays local (Nailong © 第七印象); only this script enters git.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image

from character_v4.manifest import CODEX_CELL_H, CODEX_CELL_W, CODEX_V1_ROWS

AVATAR = ROOT / "assets" / "ui_themes" / "nailong" / "avatar.png"
PACK = ROOT / "data" / "characters" / "nailong"

MAX_W, MAX_H = 172, 192
BASE_Y = 204  # feet line inside the 192x208 cell


def base_pose():
    """Trimmed clean avatar scaled to fit the cell, bottom-center."""
    im = Image.open(AVATAR).convert("RGBA")
    bbox = im.getbbox()
    cut = im.crop(bbox)
    w, h = cut.size
    scale = min(MAX_W / w, MAX_H / h)
    cut = cut.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    w, h = cut.size
    canvas = Image.new("RGBA", (CODEX_CELL_W, CODEX_CELL_H), (0, 0, 0, 0))
    canvas.alpha_composite(cut, ((CODEX_CELL_W - w) // 2, BASE_Y - h))
    return canvas


def place(pose):
    """Rotate/resize a pose about its feet, then bottom-center into the cell."""
    bbox = pose.getbbox()
    cut = pose.crop(bbox)
    w, h = cut.size
    w = min(w, CODEX_CELL_W)
    h = min(h, BASE_Y)
    canvas = Image.new("RGBA", (CODEX_CELL_W, CODEX_CELL_H), (0, 0, 0, 0))
    canvas.alpha_composite(cut, ((CODEX_CELL_W - w) // 2, BASE_Y - h))
    return canvas


def turn(base, angle, dy=0, sy=1.0):
    """Rotate about the feet, squash vertically, sink/raise."""
    if angle:
        base = base.rotate(angle, resample=Image.BICUBIC, expand=True,
                           center=(CODEX_CELL_W / 2, BASE_Y))
    if sy != 1.0:
        w, h = base.size
        nh = max(1, int(h * sy))
        base = base.resize((w, nh), Image.LANCZOS)
    if dy:
        shifted = Image.new("RGBA", base.size, (0, 0, 0, 0))
        shifted.alpha_composite(base, (0, dy))
        base = shifted
    return place(base)


def mirror(frames):
    return [f.transpose(Image.FLIP_LEFT_RIGHT) for f in frames]


def main():
    base = base_pose()

    # (row name -> frame list); dy: +down, sy: vertical squash
    rows = {}
    rows["idle"] = [turn(base, a, dy, sy)
                    for a, dy, sy in ((0, 0, 1), (0, -2, .99), (0, -4, .985),
                                      (0, -4, .985), (0, -2, .99), (0, 0, 1))]
    run = [turn(base, a, dy)
           for a, dy in ((-5, 0), (0, -8), (5, -14), (0, -8),
                         (-5, 0), (0, -8), (5, -14), (0, -8))]
    rows["running_r"] = run
    rows["running_l"] = mirror(run)
    rows["waving"] = [turn(base, a) for a in (-6, 0, 6, 0)]
    rows["jumping"] = [turn(base, 0, dy, sy) for dy, sy in
                       ((0, .94), (0, .97), (-46, 1.0), (-18, .99), (0, .93))]
    rows["failed"] = [turn(base, a, dy) for a, dy in
                      ((0, 0), (2, 1), (4, 2), (5, 3), (5, 3), (4, 2), (2, 1), (0, 0))]
    rows["waiting"] = [turn(base, a, dy) for a, dy in
                       ((0, 0), (1, -1), (2, -2), (2, -2), (1, -1), (0, 0))]
    rows["running"] = run[:6]
    rows["review"] = [turn(base, a) for a in (-2, 0, 2, 0, -2, 0)]

    sheet = Image.new("RGBA", (CODEX_CELL_W * 8, CODEX_CELL_H * 9), (0, 0, 0, 0))
    for name, frames in rows.items():
        dest_row, count = CODEX_V1_ROWS[name]
        assert len(frames) == count, f"{name}: {len(frames)} != {count}"
        for f, cell in enumerate(frames):
            sheet.alpha_composite(cell, (f * CODEX_CELL_W, dest_row * CODEX_CELL_H))

    PACK.mkdir(parents=True, exist_ok=True)
    sheet.save(PACK / "spritesheet.png")
    (PACK / "pet.json").write_text(
        '{\n'
        '  "id": "nailong",\n'
        '  "displayName": "奶龙",\n'
        '  "description": "官方3D奶龙 — 以用户提供的干净立绘程序化合成呼吸/奔跑/跳跃/挥手/沮丧/等待动画'
        '（72格贴纸表因AI噪点底无法干净抠图而弃用，见 docs/CHANGES.md）",\n'
        '  "spritesheetPath": "spritesheet.png",\n'
        '  "spriteVersionNumber": 1\n'
        '}\n',
        encoding="utf-8",
    )
    print("sheet + pet.json written to", PACK)


if __name__ == "__main__":
    main()
