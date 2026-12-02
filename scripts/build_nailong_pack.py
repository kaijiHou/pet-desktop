"""Build the Nailong character packs from the user's clean white-canvas poses.

Two packs (art stays local, Nailong © 第七印象; only this script enters git):
  cute     -> data/characters/nailong          (可爱奶龙, 82-pose batch, 01_classic_stand_front dropped by request)
  classic  -> data/characters/classic-nailong  (经典奶龙, 24 verified poses; run/jump synthesized
                                                from a single pose, failed row uses sulky poses —
                                                no crying pose exists in that batch)

Matting: scipy vectorized — white border flood, hole fill (protects enclosed
eye whites), dominant component, 2px fringe repaint from core, feather.
Requires numpy/scipy (pulled in with the rembg/onnxruntime toolchain).
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from character_v4.manifest import CODEX_CELL_H, CODEX_CELL_W, CODEX_V1_ROWS

MAX_W, MAX_H = 178, 198
BASE_Y = 205


# ── shared pipeline ───────────────────────────────────────────────────────

def matte(rgb: np.ndarray) -> Image.Image:
    """White-canvas -> RGBA stamp: border flood, hole fill, largest body,
    2px fringe repaint from core, feathered edge."""
    mx = rgb.max(axis=2).astype(float)
    mn = rgb.min(axis=2).astype(float)
    sat = (mx - mn) / np.maximum(mx, 1)
    val = mx / 255.0
    # white bg OR soft grey ground shadow (low-sat, mid-value) -> removable
    bg = (rgb >= 235).all(axis=2) | ((sat < 0.12) & (val > 0.55) & (val <= 0.93))
    lbl, _ = ndimage.label(bg)
    border = set(lbl[0, :]) | set(lbl[-1, :]) | set(lbl[:, 0]) | set(lbl[:, -1])
    bg_mask = np.isin(lbl, list(border - {0}))
    alpha = ndimage.binary_fill_holes(~bg_mask)
    lblc, nc = ndimage.label(alpha)
    if nc > 1:
        sizes = ndimage.sum(alpha, lblc, range(1, nc + 1))
        alpha = lblc == (int(sizes.argmax()) + 1)
    core = ndimage.binary_erosion(alpha, iterations=2)
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    ring = alpha & ~core
    rows, cols = np.nonzero(ring)
    rgb[rows, cols] = rgb[iy[rows, cols], ix[rows, cols]]
    soft = ndimage.gaussian_filter(alpha.astype(float), 0.7)
    a = np.clip(soft * 255, 0, 255).astype(np.uint8)
    a[~alpha] = 0
    return Image.fromarray(np.dstack([rgb, a]), "RGBA")


def fit_scale(stamp: Image.Image) -> float:
    bbox = stamp.getbbox()
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    return min(MAX_W / w, MAX_H / h)


def place(cut: Image.Image, dy: int = 0) -> Image.Image:
    canvas = Image.new("RGBA", (CODEX_CELL_W, CODEX_CELL_H), (0, 0, 0, 0))
    w, h = cut.size
    canvas.alpha_composite(cut, ((CODEX_CELL_W - w) // 2, BASE_Y - h + dy))
    return canvas


def normalize(stamp: Image.Image, scale: float, dy: int = 0) -> Image.Image:
    """One COMMON scale per pack (no per-frame size equalisation — that
    shimmering made the user dizzy); feet on BASE_Y, bbox centred."""
    bbox = stamp.getbbox()
    cut = stamp.crop(bbox)
    w, h = cut.size
    cut = cut.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    return place(cut, dy)


def bob(frame: Image.Image, dy: int) -> Image.Image:
    if not dy:
        return frame
    out = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    out.alpha_composite(frame, (0, dy))
    return out


def transform(cell: Image.Image, angle: float = 0.0, dy: int = 0,
              sy: float = 1.0) -> Image.Image:
    """Rotate/squash a placed cell about its feet, re-placed bottom-centre."""
    big = Image.new("RGBA", (cell.width * 2, cell.height * 2), (0, 0, 0, 0))
    big.alpha_composite(cell, (cell.width // 2, cell.height // 2))
    if sy != 1.0:
        big = big.resize((big.width, max(1, int(big.height * sy))), Image.LANCZOS)
    if angle:
        big = big.rotate(angle, resample=Image.BICUBIC, expand=True,
                         center=(big.width / 2, big.height * 0.72))
    cut = big.crop(big.getbbox())
    return place(cut, dy)


def synth_run(base: Image.Image, n: int = 8) -> list:
    out = []
    for i in range(n):
        t = i / n
        out.append(transform(base, angle=6.0 * math.sin(2 * math.pi * t),
                             dy=int(-abs(math.sin(math.pi * t)) * 10)))
    return out


def synth_jump(base: Image.Image) -> list:
    return [transform(base, sy=s) for s in (0.94, 0.97)] + \
           [transform(base, dy=-30, sy=0.92)] + \
           [transform(base, dy=-14)] + \
           [transform(base, sy=0.93)]


# ── pack definitions ─────────────────────────────────────────────────────

PACKS = {
    "nailong": {
        "poses": ROOT / ".tmp" / "nailong-82-poses",
        "out": ROOT / "data" / "characters" / "nailong",
        "id": "nailong",
        "name": "可爱奶龙",
        "desc": "可爱奶龙 — 82张干净白底姿势图合成九行动画（真跑步循环/哭脸/坐睡）；"
                "按用户要求不再使用 01_classic_stand_front，idle 基准改为 02",
        "idle_base": "02_stand_front",
        "mapping": {
            "running_r": [f"{i}_run_{k:02d}" for i, k in zip(range(49, 57), range(1, 9))],
            "waving": ["09_wave_smile", "70_wave_01", "71_wave_02", "72_wave_03"],
            "jumping": ["13_jump_open", "14_jump_side", "59_jump_01", "60_jump_02", "61_jump_03"],
            "failed": ["34_crying", "33_laugh_tears", "35_sad", "20_surprise",
                       "22_shock", "36_angry_crossed", "39_angry_shout", "31_cover_eyes"],
            "waiting": ["44_sit_neutral", "45_sit_laugh", "46_sit_heart",
                        "41_yawn", "42_doze", "43_sleep"],
            "running": ["57_dance_01", "58_dance_02", "68_lean_01",
                        "69_lean_02", "62_point", "12_cheer"],
            "review": ["16_thumbs_up", "65_bow_01", "66_bow_02",
                       "67_bow_03", "63_self_hug_01", "80_classic_thinking"],
        },
    },
    "classic-nailong": {
        "poses": ROOT / ".tmp" / "classic-nailong-24",
        "out": ROOT / "data" / "characters" / "classic-nailong",
        "id": "classic-nailong",
        "run_source_direction": "left",
        "name": "经典奶龙",
        "desc": "经典奶龙 — 24张验证姿势 + 用户补的6帧真跑步/2帧跳跃/真哭脸/真生气；"
                "跑步8帧循环、跳跃5帧、沮丧用真哭+生气+闷气组；见 docs/CHANGES.md",
        "idle_base": "01_stand_front",
        "mapping": {
            "running_r": ["25_run_a", "26_run_b", "27_run_c", "28_run_d",
                          "29_run_e", "30_run_f", "25_run_a", "26_run_b"],
            "waving": ["09_wave", "16_wave_other_side", "07_arm_extended", "21_open_arms"],
            "jumping": ["31_jump_a", "32_jump_b", "24_jump_happy",
                        "31_jump_a", "32_jump_b"],
            "failed": ["33_cry", "34_angry", "04_arms_crossed", "17_arms_crossed_tilt",
                       "14_hands_on_hips", "12_belly_hold_left", "15_belly_hold_right",
                       "08_hands_clasped"],
            "waiting": ["23_sit_front", "22_yawn", "06_thinking",
                        "08_hands_clasped", "12_belly_hold_left", "20_cup_cheeks"],
            "review": ["19_thumbs_up", "18_hand_heart", "06_thinking",
                       "08_hands_clasped", "11_wink", "20_cup_cheeks"],
        },
    },
}


def build(slug: str, cfg: dict) -> None:
    poses_dir = cfg["poses"]
    matte_cache = {}

    def load(stem):
        if stem not in matte_cache:
            rgb = np.array(Image.open(poses_dir / f"{stem}.png").convert("RGB"))
            matte_cache[stem] = matte(rgb)
        return matte_cache[stem]

    stems = set(cfg.get("synth", {}).values())
    for frames in cfg["mapping"].values():
        stems.update(frames)
    stems.add(cfg["idle_base"])
    scale = min(fit_scale(load(s)) for s in stems)

    def pose(stem, dy=0):
        return normalize(load(stem), scale, dy)

    base = pose(cfg["idle_base"])
    rows = {"idle": [bob(base, dy) for dy in (0, -2, -4, -4, -2, 0)]}

    if "synth" in cfg:
        run_r = synth_run(pose(cfg["synth"]["running_r"]), 8)
        rows["running_r"] = run_r
        rows["jumping"] = synth_jump(pose(cfg["synth"]["jumping"]))
    for name, frames in cfg["mapping"].items():
        need = CODEX_V1_ROWS[name][1]
        assert len(frames) == need, f"{slug}/{name}: {len(frames)} != {need}"
        rows[name] = [pose(s) for s in frames]
    # Derive these AFTER mapped poses are loaded; running_r already exists.
    run_r = rows["running_r"]
    if cfg.get("run_source_direction", "right") == "left":
        run_r = [frame.transpose(Image.FLIP_LEFT_RIGHT) for frame in run_r]
        rows["running_r"] = run_r
    rows.setdefault("running_l", [f.transpose(Image.FLIP_LEFT_RIGHT) for f in run_r])
    rows.setdefault("running", run_r[:CODEX_V1_ROWS["running"][1]])
    assert set(rows) == set(CODEX_V1_ROWS), f"{slug}: missing animation rows"

    sheet = Image.new("RGBA", (CODEX_CELL_W * 8, CODEX_CELL_H * 9), (0, 0, 0, 0))
    for name, frames in rows.items():
        dest_row, count = CODEX_V1_ROWS[name]
        assert len(frames) == count, f"{slug}/{name}: {len(frames)} != {count}"
        for f, cell in enumerate(frames):
            sheet.alpha_composite(cell, (f * CODEX_CELL_W, dest_row * CODEX_CELL_H))

    out = cfg["out"]
    out.mkdir(parents=True, exist_ok=True)
    sheet.save(out / "spritesheet.png")
    (out / "pet.json").write_text(
        '{\n'
        f'  "id": "{cfg["id"]}",\n'
        f'  "displayName": "{cfg["name"]}",\n'
        f'  "description": "{cfg["desc"]}",\n'
        '  "spritesheetPath": "spritesheet.png",\n'
        '  "spriteVersionNumber": 1\n'
        '}\n',
        encoding="utf-8",
    )
    print(f"[{slug}] -> {out} ({len(matte_cache)} poses, scale={scale:.3f})")


def main():
    for slug, cfg in PACKS.items():
        build(slug, cfg)


if __name__ == "__main__":
    main()
