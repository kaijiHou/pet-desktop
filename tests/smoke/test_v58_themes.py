"""Theme system contracts: presets, dark-aware derivation, theme picker,
and themed renders of QuickPanel / WorkCalendarDialog.

2026-10-15 rollback: the V5.8 16-theme batch was removed by user decision —
the classic five presets keep their original names/colors, rose_moon (V5.10,
illustration assets) is the only added theme.

Data discipline: every test redirects ALL five user data surfaces (config,
reminders, pocket, destinations, wage) into the per-test temp root before
any widget/service is constructed.
"""

import json
from datetime import date, datetime

import pytest


CLASSIC = ("sakura", "cream", "mint", "sky", "taro")
CLASSIC_NAMES = {"sakura": "樱花粉", "cream": "奶油黄", "mint": "薄荷绿",
                 "sky": "天空蓝", "taro": "香芋紫"}
ASSET_THEMES = {"rose_moon": ("玫瑰月夜", True), "mint_pearl": ("薄荷珍珠", False),
                "cyber_night": ("暗夜赛博", True), "spring_study": ("春日花语", False),
                "aurora_cyber": ("极光冰晶", True), "sea_salt_pearl": ("海盐珍珠梦境", False),
                "autumn_lantern": ("枫叶暖灯书房", True), "snowy_starlight": ("雪夜星灯小屋", True),
                "sakura_lantern": ("樱花灯影书阁", True), "moonlit_coast": ("月夜海城", True),
                "nailong": ("奶龙·晴日露营", False)}


def test_presets_state(theme_env):
    """Classic five (original names/colors) + the two asset themes."""
    skins = theme_env.PRESETS
    assert sorted(skins) == sorted((*CLASSIC, *ASSET_THEMES))
    for sid, expected_name in CLASSIC_NAMES.items():
        assert skins[sid][0] == expected_name
        assert not skins[sid][1].get("dark", False)
    for sid, (expected_name, dark) in ASSET_THEMES.items():
        assert skins[sid][0] == expected_name
        assert skins[sid][1].get("dark", False) is dark


def test_all_presets_have_core_keys_and_deco(theme_env):
    for sid, (name, colors) in theme_env.PRESETS.items():
        for key in theme_env.SKIN_KEYS:
            assert key in colors, f"{sid} missing {key}"
        assert colors.get("deco"), f"{sid} missing theme emoji"


def test_every_preset_switches_persists_and_bridges(theme_env):
    import theme
    import config as config_mod
    for sid, (name, colors) in theme_env.PRESETS.items():
        assert theme_env.set_skin(sid)
        p = theme_env.palette()
        assert theme.ACCENT == p["accent"] == colors["accent"]
        stored = json.loads(config_mod.CONFIG_FILE.read_text(encoding="utf-8"))
        assert stored["ui_skin"] == sid


@pytest.mark.parametrize("kind", ("preset", "custom"))
def test_theme_survives_old_window_saves_and_startup(theme_env, qapp, kind):
    from config import Config
    pet_config = Config()
    chosen = "rose_moon"
    if kind == "custom":
        chosen = theme_env.save_custom_skin("重启保留", theme_env.build_custom_colors("#6256A8", "#F3F0FA"))
    assert theme_env.set_skin(chosen)
    pet_config.set("pet_x", 360)
    pet_config.set("animation_speed", 0.3)
    theme_env._active_id = None
    theme_env.initialize()
    assert theme_env.active_id() == chosen
    assert Config().get("ui_skin") == chosen
    assert Config().get("pet_x") == 360


def test_quick_panel_renders_under_every_theme(theme_env, qapp, monkeypatch):
    import theme
    from quick_panel import QuickPanel

    class Empty:
        configured = False

        def list_items(self):
            return []

        def list_reminders(self):
            return []

        def list_favorites(self):
            return []

    class Pet:
        wage = pocket = reminder = destination_service = Empty()

    for sid in theme_env.PRESETS:
        monkeypatch.setattr(theme_env, "_active_id", sid)
        theme_env.initialize()
        theme.apply(qapp)
        panel = QuickPanel(Pet())
        try:
            qss = panel._card.styleSheet()
            p = theme_env.palette()
            assert p["action_bg"] in qss, f"{sid}: panel must follow action colour"
            assert p["hero_top"] in qss, f"{sid}: panel must paint the hero gradient"
            if theme_env.theme_asset("avatar", sid) is not None:
                assert not panel._mark.pixmap().isNull(), f"{sid}: avatar art missing"
            else:
                assert panel._mark.text() == p["deco"]
        finally:
            panel.close()


def test_calendar_dialog_renders_under_every_theme(theme_env, qapp, monkeypatch):
    import theme
    from wage.service import WageService
    from wage.ui_calendar import WorkCalendarDialog

    wage_dir = theme_env.SKINS_FILE.parent / "wage"
    wage_dir.mkdir(exist_ok=True)
    service = WageService(wage_dir, now_provider=lambda: datetime(2026, 10, 14, 15, 0))
    for sid in theme_env.PRESETS:
        monkeypatch.setattr(theme_env, "_active_id", sid)
        theme_env.initialize()
        theme.apply(qapp)
        dialog = WorkCalendarDialog(service, None)
        try:
            assert len(dialog.calendar.cells) == 42
            assert dialog.record_out_button.objectName() == "primary"
            assert "小周上班" in dialog.legend_label.text()
            assert "20 天" in dialog.stat_cards["workdays"].value.text()
            today_cell = next(c for c in dialog.calendar.cells if c.is_today)
            assert theme_env.palette()["accent"] in today_cell.styleSheet()
        finally:
            dialog.close()


def test_theme_picker_grid_and_switch(theme_env, qapp):
    from ui_theme_picker import ThemePickerDialog

    dialog = ThemePickerDialog()
    try:
        assert dialog.grid.count() == len(theme_env.PRESETS)
        card = dialog.grid.itemAt(0).widget()
        assert card is not None
        dialog._pick("rose_moon")
        assert theme_env.active_id() == "rose_moon"
        dialog._rebuild_grid()
        badges = [dialog.grid.itemAt(i).widget() for i in range(dialog.grid.count())]
        assert any(b.skin_id == "rose_moon" for b in badges if hasattr(b, "skin_id"))
    finally:
        dialog.close()


def test_popup_surfaces_stay_python_paintevent_free():
    """IME red line: translucent frameless surfaces must be QLabel/QSS only."""
    from PyQt5.QtWidgets import QWidget, QFrame, QDialog
    from quick_panel import QuickPanel
    from ui_theme_picker import ThemePickerDialog, ThemeCard
    from wage.ui_calendar import CalendarDayCell, ModernMonthCalendar

    for cls, base in ((QuickPanel, QWidget), (CalendarDayCell, QFrame),
                      (ModernMonthCalendar, QWidget), (ThemeCard, QFrame),
                      (ThemePickerDialog, QDialog)):
        assert "paintEvent" not in vars(cls), f"{cls.__name__} defines a custom paintEvent"


def test_calendar_status_colors_follow_skin(theme_env, monkeypatch):
    from wage.service import WageService

    wage_dir = theme_env.SKINS_FILE.parent / "wage2"
    wage_dir.mkdir(exist_ok=True)
    service = WageService(wage_dir, now_provider=lambda: datetime(2026, 10, 14, 15, 0))
    monkeypatch.setattr(theme_env, "_active_id", "sakura")
    rest_sakura = service.calendar.status_detail_for(date(2026, 10, 24))
    assert rest_sakura["status"] == "rest"
    cell_day = next(d for d in (date(2026, 10, 24),))
    from wage.ui_calendar import CalendarDayCell
    cell = CalendarDayCell(cell_day, rest_sakura, None, True, None)
    sakura_qss = cell.styleSheet()
    monkeypatch.setattr(theme_env, "_active_id", "rose_moon")
    cell._apply_style(False)
    assert cell.styleSheet() != sakura_qss, "cell must re-skin when the theme changes"


def test_bubble_surface_is_independent_of_skin(theme_env, qapp, monkeypatch):
    """User-selected chat bubbles keep their own palette across app themes."""
    from PyQt5.QtCore import Qt
    from bubble_window import BubbleWindow

    bubble = BubbleWindow()
    try:
        monkeypatch.setattr(theme_env, "_active_id", "rose_moon")
        bubble.set_text("检测到 123.txt")
        dark_theme_image = bubble.pixmap().toImage()

        monkeypatch.setattr(theme_env, "_active_id", "sakura")
        bubble.set_text("检测到 123.txt")
        assert bubble.pixmap().toImage() == dark_theme_image
    finally:
        bubble.hide()


def test_dialog_construction_spawns_no_toplevel_windows(theme_env, qapp, monkeypatch):
    """Popup-storm regression: every ModernDialog used to flash a parentless
    subtitle QLabel / max QPushButton as a white top-level window on Windows."""
    from PyQt5.QtCore import QObject, QEvent
    from wage.service import WageService
    from wage.ui_calendar import WorkCalendarDialog

    class ShowSpy(QObject):
        def __init__(self):
            super().__init__()
            self.hits = []

        def eventFilter(self, obj, event):
            if event.type() == QEvent.Show and obj.isWidgetType() and obj.isWindow():
                self.hits.append(type(obj).__name__)
            return False

    wage_dir = theme_env.SKINS_FILE.parent / "wage3"
    wage_dir.mkdir(exist_ok=True)
    service = WageService(wage_dir, now_provider=lambda: datetime(2026, 10, 27, 15, 0))
    spy = ShowSpy()
    app = qapp
    app.installEventFilter(spy)
    try:
        dialog = WorkCalendarDialog(service, None)
        assert spy.hits == [], f"construction flashed top-level windows: {spy.hits}"
        dialog.show()
        app.processEvents()
        dialog_shows = [h for h in spy.hits if h == "WorkCalendarDialog"]
        assert dialog_shows, "dialog itself must still appear"
    finally:
        dialog.close()
        app.removeEventFilter(spy)


def test_dialog_auto_close_on_blur(theme_env, qapp, monkeypatch):
    """点击空白处（焦点回到桌面、activeWindow=None）→ 页面自动关闭；
    堆叠子弹窗激活时父页面不误关；从未激活过也不误关。"""
    from PyQt5.QtCore import QEvent
    from PyQt5.QtWidgets import QApplication, QDialog
    from ui.modern.dialog import ModernDialog

    dlg = ModernDialog("测试页", "blur auto-close", None)
    dlg.close_on_blur = True
    dlg.show()
    blur_event = QEvent(QEvent.ActivationChange)
    try:
        # never activated → must NOT close on a stray ActivationChange
        dlg.changeEvent(blur_event)
        assert dlg.isVisible()

        # user clicked into the page once (activated)
        dlg._activation_seen = True

        # focus went to a stacked child dialog → parent must stay open
        monkeypatch.setattr(QApplication, "activeWindow", staticmethod(lambda: dlg))
        dlg.changeEvent(blur_event)
        assert dlg.isVisible()

        # focus went back to the desktop (no Qt window active) → auto close
        monkeypatch.setattr(QApplication, "activeWindow", staticmethod(lambda: None))
        dlg.changeEvent(blur_event)
        assert not dlg.isVisible() and dlg.result() == QDialog.Rejected
    finally:
        dlg.close()
