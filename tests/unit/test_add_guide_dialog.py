"""The in-app add-character/theme guide dialog and its entry points."""

import pytest
from PyQt5.QtWidgets import QLabel, QPushButton


@pytest.fixture()
def guide(qapp):
    from ui.add_guide_dialog import GuideDialog
    d = GuideDialog()
    yield d
    d.close()


def test_guide_covers_both_sections(guide):
    texts = " ".join(w.text() for w in guide.findChildren(QLabel))
    assert "形象篇" in texts and "主题篇" in texts
    assert "需要什么图" in texts and "生成提示词" in texts and "放哪里" in texts


def test_guide_has_copyable_prompts(guide, qapp):
    from ui.add_guide_dialog import POSE_PROMPT
    copy_btns = [b for b in guide.findChildren(QPushButton) if "复制" in b.text()]
    assert copy_btns, "每个提示词卡应有复制按钮"
    copy_btns[0].click()
    assert qapp.clipboard().text() == POSE_PROMPT


def test_theme_picker_has_guide_entry(theme_env, qapp, monkeypatch):
    import theme
    from ui_theme_picker import ThemePickerDialog
    monkeypatch.setattr(theme_env, "_active_id", "nailong")
    theme_env.initialize()
    theme.apply(qapp)
    opened = {}
    import ui.add_guide_dialog as agd
    monkeypatch.setattr(agd.GuideDialog, "exec_", lambda self: opened.setdefault("ok", True))
    dlg = ThemePickerDialog()
    try:
        from PyQt5.QtWidgets import QPushButton
        guides = [b for b in dlg.findChildren(QPushButton) if "新增" in b.text()]
        assert guides, "主题中心应有「怎么新增主题/形象…」入口"
        guides[0].click()
        assert opened.get("ok"), "点击应打开指南页（exec_ 已被 mock）"
    finally:
        dlg.close()


def test_gallery_has_guide_entry(theme_env, qapp, monkeypatch):
    from pathlib import Path
    import theme
    monkeypatch.setattr(theme_env, "_active_id", "mint")
    theme_env.initialize()
    from character_gallery import CharacterGalleryDialog
    from character_v4.registry import CharacterRegistry
    root = Path(__file__).resolve().parents[2]
    reg = CharacterRegistry(root / "assets", root / "data")
    opened = {}
    import ui.add_guide_dialog as agd
    monkeypatch.setattr(agd.GuideDialog, "exec_", lambda self: opened.setdefault("ok", True))
    dlg = CharacterGalleryDialog(reg, reg.builtin().id)
    try:
        assert dlg.btn_add_guide.text().startswith("📖")
        dlg.btn_add_guide.click()
        assert opened.get("ok")
    finally:
        dlg.close()
