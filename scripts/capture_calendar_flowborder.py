"""One-off visual capture: calendar flow border + note dot (sandboxed).

Renders WorkCalendarDialog offscreen in two skins with the animation phase
frozen, plus a noted day so the red dot shows. All wage data lives under
.tmp/capture-flowborder/; the real config is never written (skin switched by
setting _active_id directly, like the test fixture does).
"""

import os
import sys
from datetime import datetime
from pathlib import Path

# real windows platform: fonts available; grab() renders without showing
ROOT = Path(r"D:\pet-desktop")
sys.path.insert(0, str(ROOT))

OUT = ROOT / "docs" / "screenshots" / "calendar-flowborder-2026-12-01"
OUT.mkdir(parents=True, exist_ok=True)

from PyQt5.QtWidgets import QApplication
app = QApplication([])

import ui_skin
import theme

from wage.service import WageService
from wage.model import WORKDAY, WorkDayRecord
from wage.ui_calendar import WorkCalendarDialog

SANDBOX = ROOT / ".tmp" / "capture-flowborder"

for skin_id in ("mint", "moonlit_coast"):
    ui_skin._active_id = skin_id
    ui_skin.initialize()
    theme.apply(app)
    service = WageService(SANDBOX / skin_id / "wage",
                          now_provider=lambda: datetime(2026, 12, 1, 12))
    noted = WorkDayRecord(datetime(2026, 12, 1).date(), WORKDAY)
    noted.note = "给新会话的交接备注"
    service.records[noted.date.isoformat()] = noted
    service._save_records()

    dialog = WorkCalendarDialog(service)
    dialog.resize(980, 720)
    # no show(): grab() renders offscreen; avoids flashing a real window
    dialog.flow_border.refit()
    dialog.flow_border._set_phase(40.0)
    app.processEvents()
    dialog.flow_border.update()
    app.processEvents()
    shot = OUT / f"flowborder-{skin_id}.png"
    dialog.grab().save(str(shot))
    dialog.close()
    print("saved", shot)
