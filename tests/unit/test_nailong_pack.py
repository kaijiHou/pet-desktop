"""Nailong character pack (local user data — skipped on fresh clones).

data/characters/nailong 安装自 petdex 社区目录（slug nai-long，奶龙 © 第七印象），
包体不入 git；有包装了才跑。
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "data" / "characters" / "nailong"

pytestmark = pytest.mark.skipif(not PACK.exists(), reason="nailong pack is local user data")


def test_pack_manifest_validates():
    from character_v4.manifest import CodexPetManifest
    m = CodexPetManifest.load(PACK)
    assert m.display_name == "可爱奶龙"
    res = m.validate(PACK)
    assert res.ok, res.errors


def test_registry_lists_installed_pack():
    from character_v4.registry import CharacterRegistry
    reg = CharacterRegistry(ROOT / "assets", ROOT / "data")
    entries = {e.id: e for e in reg.installed()}
    assert "nailong" in entries
    assert entries["nailong"].display_name == "可爱奶龙"
    assert entries["nailong"].pack_root.name == "nailong"


def test_idle_frames_non_empty():
    from PIL import Image
    from character_v4.manifest import CODEX_CELL_H, CODEX_CELL_W
    sheet_path = PACK / "spritesheet.png"
    if not sheet_path.exists():
        sheet_path = PACK / "spritesheet.webp"
    sheet = Image.open(sheet_path).convert("RGBA")
    for col in range(6):  # idle row: 6 frames
        cell = sheet.crop((col * CODEX_CELL_W, 0, (col + 1) * CODEX_CELL_W, CODEX_CELL_H))
        assert cell.getchannel("A").getextrema()[1] > 0


CLASSIC = ROOT / "data" / "characters" / "classic-nailong"


@pytest.mark.skipif(not CLASSIC.exists(), reason="classic pack is local user data")
def test_classic_pack_validates():
    from character_v4.manifest import CodexPetManifest
    m = CodexPetManifest.load(CLASSIC)
    assert m.display_name == "经典奶龙"
    assert m.validate(CLASSIC).ok


@pytest.mark.skipif(not CLASSIC.exists(), reason="classic pack is local user data")
def test_classic_registry_entry():
    from character_v4.registry import CharacterRegistry
    reg = CharacterRegistry(ROOT / "assets", ROOT / "data")
    entries = {e.id: e for e in reg.installed()}
    assert "classic-nailong" in entries
    assert entries["classic-nailong"].display_name == "经典奶龙"
