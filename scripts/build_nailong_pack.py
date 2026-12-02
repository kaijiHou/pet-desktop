"""Build the 奶龙 pack from the user's 71 clean white-canvas poses.

User delivered 71 individually-prompted 1536x1536 RGB renders (clean pure
white backgrounds — see docs/CHANGES.md 2026-12-02 for why the earlier
noise-textured sheet failed). Matting: scipy vectorized — white border
flood-fill, hole fill (protects enclosed eye whites), dominant component,
1px fringe repaint from core, feather.

Requires numpy/scipy (pulled in with the rembg/onnxruntime toolchain).
Art stays local (Nailong © 第七印象); only this script enters git.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from character_v4.manifest import CODEX_CELL_H, CODEX_CELL_W, CODEX_V1_ROWS

POSES = ROOT / ".tmp" / "nailong-82-poses"
PACK = ROOT / "data" / "characters" / "nailong"
MAX_W, MAX_H = 178, 198
BASE_Y = 205

# Codex row -> source pose stems (real pose variety per row; counts must
# match CODEX_V1_ROWS exactly)
MAPPING = {
    "idle":      ["01_classic_stand_front", "03_stand_smile", "02_stand_front",
                  "04_stand_eyes_closed", "06_stand_open_smile", "07_stand_tilt"],
    "running_r": [f"{i}_run_{k:02d}" for i, k in zip(range(49, 57), range(1, 9))],
    "running_l": None,  # mirror of running_r
    "waving":    ["09_wave_smile", "70_wave_01", "71_wave_02", "72_wave_03"],
    "jumping":   ["13_jump_open", "14_jump_side", "59_jump_01", "60_jump_02", "61_jump_03"],
    "failed":    ["34_crying", "33_laugh_tears", "35_sad", "20_surprise",
                  "22_shock", "36_angry_crossed", "39_angry_shout", "31_cover_eyes"],
    "waiting":   ["44_sit_neutral", "45_sit_laugh", "46_sit_heart",
                  "41_yawn", "42_doze", "43_sleep"],
    "running":   ["57_dance_01", "58_dance_02", "68_lean_01",
                  "69_lean_02", "62_point", "12_cheer"],
    "review":    ["16_thumbs_up", "65_bow_01", "66_bow_02",
                  "67_bow_03", "63_self_hug_01", "80_classic_thinking"],
}


def matte(rgb: np.ndarray) -> Image.Image:
    """White-canvas -> RGBA stamp: border flood, hole fill, largest body,
    1px fringe repaint from core, feathered edge."""
    h, w = rgb.shape[:2]
    bg = (rgb >= 235).all(axis=2)
    lbl, _ = ndimage.label(bg)
    border = set(lbl[0, :]) | set(lbl[-1, :]) | set(lbl[:, 0]) | set(lbl[:, -1])
    bg_mask = np.isin(lbl, list(border - {0}))
    alpha = ndimage.binary_fill_holes(~bg_mask)
    # dominant component only
    lblc, nc = ndimage.label(alpha)
    if nc > 1:
        sizes = ndimage.sum(alpha, lblc, range(1, nc + 1))
        alpha = lblc == (int(sizes.argmax()) + 1)
    core = ndimage.binary_erosion(alpha, iterations=1)
    # repaint the 1px fringe ring with nearest core color (kills white rim)
    dist, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    ring = alpha & ~core
    rows, cols = np.nonzero(ring)
    rgb[rows, cols] = rgb[iy[rows, cols], ix[rows, cols]]
    # feathered alpha
    soft = ndimage.gaussian_filter(alpha.astype(float), 0.7)
    a = np.clip(soft * 255, 0, 255).astype(np.uint8)
    a[~alpha] = 0
    out = np.dstack([rgb, a])
    return Image.fromarray(out, "RGBA")


def normalize(stamp: Image.Image) -> Image.Image:
    bbox = stamp.getbbox()
    cut = stamp.crop(bbox)
    w, h = cut.size
    scale = min(MAX_W / w, MAX_H / h)
    cut = cut.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    w, h = cut.size
    canvas = Image.new("RGBA", (CODEX_CELL_W, CODEX_CELL_H), (0, 0, 0, 0))
    canvas.alpha_composite(cut, ((CODEX_CELL_W - w) // 2, BASE_Y - h))
    return canvas


def load_pose(stem: str) -> Image.Image:
    return matte(np.array(Image.open(POSES / f"{stem}.png").convert("RGB")))


def main():
    cache = {}

    def pose(stem):
        if stem not in cache:
            cache[stem] = normalize(load_pose(stem))
        return cache[stem]

    run_r = [pose(s) for s in MAPPING["running_r"]]
    rows = {}
    for name in ("idle", "waving", "jumping", "failed", "waiting", "running", "review"):
        frames = MAPPING[name]
        assert len(frames) == CODEX_V1_ROWS[name][1], f"{name}: {len(frames)}"
        rows[name] = [pose(s) for s in frames]
    rows["running_r"] = run_r
    rows["running_l"] = [f.transpose(Image.FLIP_LEFT_RIGHT) for f in run_r]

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
        '  "description": "官方3D奶龙 — 用户提供71张干净白底单姿势图抠图合成九行动画'
        '（真姿势序列：跑步8帧循环/跳跃/哭脸/坐睡等待），见 docs/CHANGES.md",\n'
        '  "spritesheetPath": "spritesheet.png",\n'
        '  "spriteVersionNumber": 1\n'
        '}\n',
        encoding="utf-8",
    )
    print(f"sheet + pet.json written to {PACK} ({len(cache)} poses matted)")


if __name__ == "__main__":
    main()
