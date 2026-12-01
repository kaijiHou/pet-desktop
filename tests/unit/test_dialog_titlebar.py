"""ModernDialog title-bar refresh: circular hover buttons, red close, spacing."""

import pytest


@pytest.fixture()
def confirm_dialog(qapp):
    from ui.modern.dialog import ModernConfirmDialog
    d = ModernConfirmDialog("设置", "角色、行为、提醒和数据")
    yield d
    d.close()


def test_close_button_carries_close_role(confirm_dialog):
    # QSS 用 [role="close"] 命中红底白字 hover；普通 titleButton 只有中性 hover
    assert confirm_dialog.close_button.property("role") == "close"
    assert confirm_dialog.max_button.property("role") is None


def test_title_buttons_are_circular_32px(confirm_dialog):
    assert confirm_dialog.close_button.width() == 32
    assert confirm_dialog.close_button.height() == 32
    assert confirm_dialog.max_button.width() == 32


def test_title_alignment_untouched(theme_env, qapp, test_temp_root):
    """标题列结构未动：工作日历标题仍与月份标签对齐（老契约回归）。"""
    from datetime import datetime
    from wage.service import WageService
    from wage.ui_calendar import WorkCalendarDialog
    service = WageService(test_temp_root / "wage", now_provider=lambda: datetime(2026, 10, 16, 15))
    dialog = WorkCalendarDialog(service)
    try:
        dialog.resize(980, max(720, dialog.sizeHint().height()))
        dialog.layout().activate()
        qapp.processEvents()
        title_x = dialog.title_label.mapTo(dialog, dialog.title_label.rect().topLeft()).x()
        month_x = dialog.month_label.mapTo(dialog, dialog.month_label.rect().topLeft()).x()
        assert title_x == month_x
    finally:
        dialog.close()
