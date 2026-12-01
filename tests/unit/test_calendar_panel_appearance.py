"""Calendar-only layout and status color regression checks."""

from datetime import date, datetime

import pytest
from PyQt5.QtGui import QPalette

import ui_skin
from wage.model import ADJUSTED_WORKDAY, REST, WORKDAY, WorkDayRecord
from wage.service import WageService
from wage.ui_calendar import (CalendarDayCell, WorkCalendarDialog, NOTE_DOT_COLOR,
                              OVERTIME_DOT_COLOR, RECORDED_DOT_COLOR)


@pytest.mark.parametrize("skin_id", ui_skin.PRESETS)
def test_work_and_rest_keep_distinct_rendered_colors(theme_env, qapp, monkeypatch, skin_id):
    monkeypatch.setattr(theme_env, "_active_id", skin_id)
    cells = [CalendarDayCell(date(2026, 10, day), {"status": status, "display_label": label})
             for day, status, label in ((17, ADJUSTED_WORKDAY, "小周上班"), (24, REST, "大周休息"))]
    try:
        for selected, hovered in ((False, False), (False, True), (True, False)):
            fills = []
            for cell in cells:
                cell.resize(100, 80)
                cell._hovered = hovered
                cell.set_selected(selected)
                cell.ensurePolished()
                image = cell.grab().toImage()
                fill = image.pixelColor(80, 10)
                fills.append(fill)
                foreground = cell.status_label.palette().color(QPalette.WindowText)
                assert ui_skin._contrast(foreground.name(), fill.name()) >= 4.5
            # Pixel distance catches the old near-identical grey fills, including
            # selection/hover paths that used to erase the status wash entirely.
            distance = sum(abs(a - b) for a, b in zip(fills[0].getRgb()[:3], fills[1].getRgb()[:3]))
            assert distance >= 50, (skin_id, selected, hovered, [c.name() for c in fills])
    finally:
        for cell in cells:
            cell.close()


def test_calendar_title_aligns_with_month_and_preserves_cycle(theme_env, qapp, monkeypatch, test_temp_root):
    import theme

    monkeypatch.setattr(theme_env, "_active_id", "snowy_starlight")
    theme_env.initialize()
    theme.apply(qapp)
    service = WageService(test_temp_root / "wage", now_provider=lambda: datetime(2026, 10, 16, 15))
    dialog = WorkCalendarDialog(service)
    try:
        dialog.resize(980, max(720, dialog.sizeHint().height()))
        dialog.ensurePolished()
        dialog.layout().activate()
        qapp.processEvents()
        title_x = dialog.title_label.mapTo(dialog, dialog.title_label.rect().topLeft()).x()
        month_x = dialog.month_label.mapTo(dialog, dialog.month_label.rect().topLeft()).x()
        assert title_x == month_x
        assert title_x > dialog.title_bar.x()
        for day, expected in ((17, ADJUSTED_WORKDAY), (24, REST), (31, ADJUSTED_WORKDAY)):
            cell = next(c for c in dialog.calendar.cells if c.day == date(2026, 10, day))
            assert cell.detail["status"] == expected
        assert "20 天" in dialog.stat_cards["workdays"].value.text()
    finally:
        dialog.close()


@pytest.mark.parametrize("skin_id", ["mint", "snowy_starlight"])
@pytest.mark.parametrize("overtime", [None, 0, 90])
def test_punch_and_overtime_dots_coexist(theme_env, qapp, monkeypatch, skin_id, overtime):
    monkeypatch.setattr(theme_env, "_active_id", skin_id)
    day = date(2026, 10, 21)
    record = (None if overtime is None else
              WorkDayRecord(day, WORKDAY, datetime(2026, 10, 21, 19), overtime))
    cell = CalendarDayCell(day, {"status": WORKDAY, "display_label": "工作日"}, record)
    try:
        for selected, hovered in ((False, False), (False, True), (True, False)):
            cell._hovered = hovered
            cell.set_selected(selected)
            cell.resize(72, 64)
            cell.ensurePolished()
            cell.layout().activate()
            assert cell.dot.isHidden() == (record is None)
            assert cell.overtime_dot.isHidden() == (not overtime)
            assert cell.dot.palette().color(QPalette.WindowText).name() == RECORDED_DOT_COLOR.lower()
            if overtime:
                assert cell.dot.geometry().right() < cell.overtime_dot.geometry().left()
                assert cell.contentsRect().contains(cell.overtime_dot.geometry())
                assert cell.overtime_dot.palette().color(QPalette.WindowText).name() == OVERTIME_DOT_COLOR.lower()
                assert cell.dot.palette().color(QPalette.WindowText) != cell.overtime_dot.palette().color(QPalette.WindowText)
    finally:
        cell.close()


def test_overtime_marker_refreshes_after_clock_edit(theme_env, qapp, test_temp_root):
    day = date(2026, 10, 21)
    service = WageService(test_temp_root / "wage", now_provider=lambda: datetime(2026, 10, 21, 20))
    service.update_settings(work_end="17:30")
    service.record_clock_out(datetime(2026, 10, 21, 19))
    dialog = WorkCalendarDialog(service)
    try:
        assert f'color:{OVERTIME_DOT_COLOR}' in dialog.legend_label.text()
        assert "加班" in dialog.legend_label.text()
        cell = next(c for c in dialog.calendar.cells if c.day == day)
        assert not cell.dot.isHidden() and not cell.overtime_dot.isHidden()
        service.edit_clock_out(day, datetime(2026, 10, 21, 17, 30))
        dialog._refresh()
        cell = next(c for c in dialog.calendar.cells if c.day == day)
        assert not cell.dot.isHidden() and cell.overtime_dot.isHidden()
    finally:
        dialog.close()


def test_note_dot_marks_days_with_a_note(theme_env, qapp, monkeypatch):
    monkeypatch.setattr(theme_env, "_active_id", "mint")
    day = date(2026, 10, 21)
    noted = WorkDayRecord(day, WORKDAY)
    noted.note = "项目上线"
    plain = WorkDayRecord(day, WORKDAY)
    cases = ((noted, False), (plain, True), (None, True))
    cells = []
    try:
        for record, hidden in cases:
            cell = CalendarDayCell(day, {"status": WORKDAY, "display_label": "工作日"}, record)
            cells.append(cell)
            cell.resize(72, 64)
            cell.ensurePolished()
            cell.layout().activate()
            assert cell.note_dot.isHidden() == hidden
            if record is noted:
                assert cell.note_dot.palette().color(QPalette.WindowText).name() == NOTE_DOT_COLOR.lower()
                # both visible here (record exists), so layout positions them in order
                assert cell.dot.geometry().right() < cell.note_dot.geometry().left()
    finally:
        for cell in cells:
            cell.close()


def test_note_dot_and_legend_follow_saved_note(theme_env, qapp, test_temp_root):
    note_day = date(2026, 10, 21)
    service = WageService(test_temp_root / "wage", now_provider=lambda: datetime(2026, 10, 21, 20))
    dialog = WorkCalendarDialog(service)
    try:
        assert "备注" in dialog.legend_label.text()
        cell = next(c for c in dialog.calendar.cells if c.day == note_day)
        assert cell.note_dot.isHidden()
        record = service.record_for(note_day) or WorkDayRecord(note_day, service.status_for(note_day))
        record.note = "交接备忘"
        service.records[note_day.isoformat()] = record
        service._save_records()
        dialog._refresh()
        cell = next(c for c in dialog.calendar.cells if c.day == note_day)
        assert not cell.note_dot.isHidden()
    finally:
        dialog.close()


def test_work_calendar_dialog_has_flow_border(theme_env, qapp, test_temp_root):
    from PyQt5.QtCore import Qt
    service = WageService(test_temp_root / "wage", now_provider=lambda: datetime(2026, 10, 16, 15))
    dialog = WorkCalendarDialog(service)
    try:
        border = dialog.flow_border
        assert border is not None and border.parentWidget() is dialog.card
        assert border.testAttribute(Qt.WA_TransparentForMouseEvents)
        dialog.resize(980, 720)
        border.refit()  # same code path showEvent uses
        qapp.processEvents()
        assert not border.mask().isEmpty()
        assert border.geometry().size() == dialog.card.geometry().size()
        # animation configured to loop while the dialog is visible
        assert border._anim.loopCount() == -1 and border._anim.duration() == 8000
        border._set_phase(137.5)
        assert border._phase == 137.5
    finally:
        dialog.close()


def test_flow_border_is_opt_in(theme_env, qapp, test_temp_root):
    from ui.modern.dialog import FlowBorder, ModernConfirmDialog
    dialog = ModernConfirmDialog("确认", "正文?")
    try:
        assert dialog.flow_border is None
        assert not dialog.card.findChildren(FlowBorder)  # flow stays opt-in
    finally:
        dialog.close()
