"""
Desktop Pet Window — V2.2: unified theme, single-image character, Chinese UI.
"""
import math, random, sys, time, os
import logging
from datetime import datetime, timedelta
from pathlib import Path
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect, QSize, pyqtSignal, QThread, QUrl
from PyQt5.QtGui import (QPainter, QPixmap, QImage, QFont, QColor, QPen, QBrush,
    QPainterPath, QFontMetrics, QCursor, QIcon, QTransform, QRegion)
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (QApplication, QWidget, QMenu, QAction, QSystemTrayIcon,
    QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QSlider, QScrollArea, QFrame)
from config import Config
from character import CharacterController, STEP_MS
from pet_sprite import ANIMATIONS, ASSETS_DIR, PetSpriteLoader, SPRITE_W, SPRITE_H
from pocket_service import PocketService
from destinations import DestinationService
from explorer import ExplorerService
from pocket_ui import PocketDialog
from file_watch import FileWatchService
from events import AnimationController, AppEvent, EventDispatcher
from reminder_service import ReminderService
from reminder_ui import AddReminderDialog, ReminderListDialog
from wage.service import WageService
from wage.model import WORKDAY, ADJUSTED_WORKDAY, REST, LEAVE
from bubble_window import BubbleWindow
import sounds, theme
from ui.modern import ModernDialog, PrimaryButton, SecondaryButton, Card, SectionTitle, ToggleRow, CharacterPreviewWidget, RoundedMenu


LOGGER = logging.getLogger("pet.window")
drop_log = logging.getLogger("pet.dnd")


def clamp_pet_position(position, size, available_areas):
    """Keep the window within real desktop regions, including negative monitors."""
    areas = [area for area in available_areas if not area.isEmpty()]
    if not areas:
        return QPoint(position)
    desktop = QRegion()
    for area in areas:
        desktop = desktop.united(QRegion(area))
    if QRegion(QRect(position, size)).subtracted(desktop).isEmpty():
        return QPoint(position)
    candidates = [QPoint(
        max(area.left(), min(position.x(), area.left() + max(0, area.width() - size.width()))),
        max(area.top(), min(position.y(), area.top() + max(0, area.height() - size.height()))))
        for area in areas]
    return min(candidates, key=lambda p: (p.x() - position.x()) ** 2 + (p.y() - position.y()) ** 2)


class SettingsDialog(ModernDialog):
    """V2.2 settings with working-copy semantics + live size preview.

    Cancel restores the size the pet had before the dialog opened.
    """

    def __init__(self, config, parent=None):
        super().__init__("设置", "角色、行为、提醒和数据", parent, min_width=470, resizable=True)
        self.config = config
        self._work = dict(config.data)
        self._original_scale = float(config.get("pet_scale", 3))
        self.resize(580, 760)
        self.title_bar.layout().setContentsMargins(10, 0, 0, 0)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.NoFrame)
        scroll.setObjectName("settingsScroll")
        scroll.viewport().setObjectName("settingsViewport")
        content = QWidget(); content.setObjectName("settingsContent")
        layout = QVBoxLayout(content); layout.setContentsMargins(0, 0, 6, 0); layout.setSpacing(12)
        scroll.setWidget(content); self.add_body(scroll)
        self.setStyleSheet(self.styleSheet() + """
            QScrollArea#settingsScroll, QWidget#settingsViewport, QWidget#settingsContent {
                background: transparent; border: none;
            }
            QComboBox::drop-down { background: transparent; border: none; width: 24px; }
        """)

        # ── 角色 ──
        box = Card(); form = QVBoxLayout(box); form.setContentsMargins(16, 13, 16, 13)
        form.addWidget(SectionTitle("角色"))
        row_img = QHBoxLayout()
        from character_v4.registry import CharacterRegistry
        from paths import ASSETS_DIR, DATA_DIR
        self._character_registry = CharacterRegistry(ASSETS_DIR, DATA_DIR)
        self.preview_widget = __import__("ui.modern", fromlist=["CharacterPreviewWidget"]).CharacterPreviewWidget(
            self._character_registry, self._work.get("selected_character_id", "default_dynamic_ghost"), self)
        self.preview_widget.setFixedSize(88, 88)
        self.image_label = self.preview_widget  # backwards-compatible attribute
        row_img.addWidget(self.preview_widget)
        role_info = QVBoxLayout()
        self.character_name_label = QLabel(); self.character_name_label.setStyleSheet("font-size:15px;font-weight:700;")
        self.character_source_label = QLabel(); self.character_source_label.setObjectName("muted")
        role_info.addWidget(self.character_name_label); role_info.addWidget(self.character_source_label); role_info.addStretch()
        row_img.addLayout(role_info)
        col_btn = QVBoxLayout()
        self.gallery_button = PrimaryButton("管理角色")
        self.import_button = SecondaryButton("导入单图")
        self.reset_button = QPushButton("恢复默认")
        self.reset_button.setObjectName("linkButton")
        col_btn.addWidget(self.gallery_button); col_btn.addWidget(self.import_button)
        col_btn.addWidget(self.reset_button)
        col_btn.addStretch(); row_img.addLayout(col_btn); row_img.addStretch()
        form.addLayout(row_img)
        row_scale = QHBoxLayout(); row_scale.addWidget(QLabel("大小"))
        # slider 50%..200% (100% = default scale 3.0)
        self.scale_slider = QSlider(Qt.Horizontal)
        self.scale_slider.setRange(50, 200)
        self.scale_slider.setValue(int(self._original_scale / 3.0 * 100))
        self.scale_slider.setTickPosition(QSlider.TicksBelow)
        self.scale_slider.valueChanged.connect(self._on_scale_changed)
        row_scale.addWidget(self.scale_slider, 1)
        self.scale_pct_label = QLabel(f"{self.scale_slider.value()}%")
        self.scale_pct_label.setFixedWidth(48)
        row_scale.addWidget(self.scale_pct_label)
        form.addLayout(row_scale)
        name_row = ToggleRow("显示角色名称", self._work.get("show_pet_name", False))
        self.name_check = name_row.toggle
        form.addWidget(name_row); layout.addWidget(box)
        self.notice_label = QLabel(""); self.notice_label.setObjectName("muted"); self.notice_label.setWordWrap(True); self.notice_label.hide(); layout.addWidget(self.notice_label)

        # ── 行为 ──
        box2 = Card(); bl = QVBoxLayout(box2); bl.setContentsMargins(16, 13, 16, 13); bl.addWidget(SectionTitle("行为"))
        self._behavior_rows = [
            ToggleRow("始终置顶", self._work.get("always_on_top", True)),
            ToggleRow("滚轮调整角色大小", self._work.get("wheel_zoom_enabled", True)),
            ToggleRow("文件操作动画", self._work.get("file_event_animations_enabled", True)),
            ToggleRow("口袋数量角标", self._work.get("pocket_badge_enabled", True)),
            ToggleRow("开机自启", bool(self._work.get("autostart_enabled", False))),
        ]
        self.top_check, self.wheel_check, self.anim_check, self.badge_check, self.autostart_check = [row.toggle for row in self._behavior_rows]
        for row in self._behavior_rows: bl.addWidget(row)
        speed_row = QHBoxLayout(); speed_label = QLabel("动画速度"); speed_row.addWidget(speed_label); speed_row.addStretch()
        from ui.modern import ModernComboBox
        self.speed_combo = ModernComboBox()
        for label, factor in (("很慢", 0.3), ("慢", 0.6), ("正常", 1.0), ("快", 1.5), ("很快", 2.0)):
            self.speed_combo.addItem(label, factor)
        try:
            saved_speed = float(self._work.get("animation_speed", 1.0) or 1.0)
        except (TypeError, ValueError):
            saved_speed = 1.0
        # pick the option closest to the stored factor
        factors = [self.speed_combo.itemData(i) for i in range(self.speed_combo.count())]
        self.speed_combo.setCurrentIndex(min(range(len(factors)), key=lambda i: abs(factors[i] - saved_speed)))
        speed_row.addWidget(self.speed_combo)
        bl.addLayout(speed_row)
        layout.addWidget(box2)

        # ── 提醒 ──
        box3 = Card(); rl = QVBoxLayout(box3); rl.setContentsMargins(16, 13, 16, 13); rl.addWidget(SectionTitle("提醒"))
        sound_row = ToggleRow("提醒声音", self._work.get("reminder_sound_enabled", True)); bubble_row = ToggleRow("桌宠气泡", self._work.get("reminder_bubble_enabled", True))
        self.sound_check, self.bubble_check = sound_row.toggle, bubble_row.toggle
        rl.addWidget(sound_row); rl.addWidget(bubble_row)
        self.bubble_style_button = SecondaryButton("气泡样式…")
        self.bubble_style_button.clicked.connect(self._edit_bubble_style)
        rl.addWidget(self.bubble_style_button); layout.addWidget(box3)

        # ── 数据 ──
        box4 = Card(); dl = QVBoxLayout(box4); dl.setContentsMargins(16, 13, 16, 13); dl.addWidget(SectionTitle("数据")); buttons = QHBoxLayout()
        self.open_data_button = SecondaryButton("打开数据目录")
        self.open_data_button.clicked.connect(self._open_data_dir)
        self.open_log_button = SecondaryButton("打开日志目录")
        self.open_log_button.clicked.connect(self._open_log_dir)
        self.wage_button = SecondaryButton("工资与工作时间")
        self.wage_button.clicked.connect(lambda: self.parent()._open_wage_settings() if self.parent() else None)
        buttons.addWidget(self.open_data_button); buttons.addWidget(self.open_log_button); buttons.addWidget(self.wage_button); buttons.addStretch(); dl.addLayout(buttons)
        version_label = QLabel(f"版本 {__import__('app_version').display_id()}")
        version_label.setObjectName("muted")
        dl.addWidget(version_label)
        layout.addWidget(box4)

        cancel = SecondaryButton("取消"); save = PrimaryButton("保存")
        cancel.clicked.connect(self._reject); save.clicked.connect(self._save)
        self.add_footer(cancel); self.add_footer(save)
        self.import_button.clicked.connect(self._import_image)
        self.reset_button.clicked.connect(self._reset_image)
        self.gallery_button.clicked.connect(self._open_gallery)
        self._refresh_preview()

    def _slider_to_scale(self, pct):
        return max(1.5, min(6.0, pct / 100.0 * 3.0))

    def _on_scale_changed(self, value):
        self.scale_pct_label.setText(f"{value}%")
        scale = self._slider_to_scale(value)
        self._work["pet_scale"] = scale
        if self.parent() and hasattr(self.parent(), "_update_scale_preview"):
            self.parent()._update_scale_preview(scale)

    def _refresh_preview(self):
        from paths import DATA_DIR
        from character_import import SingleCharacterImportService
        name = self._work.get("character_image", ""); img = None
        if name:
            path = SingleCharacterImportService(DATA_DIR).resolve(name)
            if path and path.exists():
                try:
                    from PIL import Image as PILImage
                    img = PILImage.open(path).convert("RGBA")
                except OSError:
                    img = None
        if img is not None:
            data = img.tobytes("raw", "RGBA")
            qimg = QImage(data, img.width, img.height, QImage.Format_RGBA8888)
            self.preview_widget.set_static_image(qimg)
            self.character_name_label.setText("单图角色")
            self.character_source_label.setText("本地图片")
        else:
            char_id = self._work.get("selected_character_id", "default_dynamic_ghost") or "default_dynamic_ghost"
            self.preview_widget.set_character_id(char_id)
            entry = self._character_registry.resolve(char_id)
            self.character_name_label.setText(entry.display_name if entry else char_id)
            self.character_source_label.setText("动态角色 · " + ("内置" if entry and entry.is_builtin else "已安装" if entry else "资源加载失败"))

    def _import_image(self):
        from paths import DATA_DIR
        from PyQt5.QtWidgets import QFileDialog
        from PIL import Image
        path, _ = QFileDialog.getOpenFileName(self, "选择角色图片", "", "图片 (*.png *.webp *.jpg *.jpeg)")
        if not path:
            return
        try:
            from character_import import SingleCharacterImportService
            importer = SingleCharacterImportService(DATA_DIR)
            stored = importer.import_image(Path(path)); name = stored.name
        except ValueError as exc:
            self.notice_label.setText(str(exc)); self.notice_label.show()
            return
        self._work["character_image"] = importer.relative_path(stored)
        self._work["character_mode"] = "single"
        self._work["selected_character_id"] = ""
        self._refresh_preview()
        try:
            img = Image.open(stored).convert("RGBA")
        except OSError:
            img = None
        if self.parent() and hasattr(self.parent(), "_reload_character_preview"):
            self.parent()._reload_character_preview(preview_pil_image=img)

    def _reset_image(self):
        self._work["character_mode"] = "dynamic_pack"
        self._work["selected_character_id"] = "default_dynamic_ghost"
        self._work["character_image"] = ""
        self._refresh_preview()
        if self.parent() and hasattr(self.parent(), "preview_dynamic_character"):
            self.parent().preview_dynamic_character("default_dynamic_ghost")

    def _open_data_dir(self):
        from paths import DATA_DIR
        from PyQt5.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(DATA_DIR)))

    def _open_log_dir(self):
        from paths import LOG_DIR
        from PyQt5.QtGui import QDesktopServices
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(LOG_DIR)))

    def _reject(self):
        # restore the pet's size and character as they were before the dialog
        if self.parent() and hasattr(self.parent(), "_update_scale_preview"):
            self.parent()._update_scale_preview(self._original_scale)
        # Restore original character
        if self.parent() and hasattr(self.parent(), "restore_character_preview"):
            self.parent().restore_character_preview()
        self.reject()

    def _open_gallery(self):
        from character_gallery import CharacterGalleryDialog
        from character_v4.registry import CharacterRegistry
        from paths import ASSETS_DIR, DATA_DIR
        registry = CharacterRegistry(ASSETS_DIR, DATA_DIR)
        current_id = self._work.get("selected_character_id", "")
        dlg = CharacterGalleryDialog(registry, current_id, self)
        if hasattr(dlg, "image_imported"):
            dlg.image_imported.connect(self._on_gallery_image)
        if dlg.exec_() == QDialog.Accepted:
            self._work["selected_character_id"] = dlg.selected_id
            self._work["character_mode"] = "dynamic_pack"
            self._work["character_image"] = ""
            # Persist immediately: the pet already live-previews the new
            # character, so a later settings-open must not show the old name
            # (snapshot _work alone is discarded when settings is cancelled).
            self.config.set("selected_character_id", dlg.selected_id)
            self.config.set("character_mode", "dynamic_pack")
            self.config.set("character_image", "")
            self._refresh_preview()
            if self.parent() and hasattr(self.parent(), "preview_dynamic_character"):
                self.parent().preview_dynamic_character(dlg.selected_id)

    def _on_gallery_image(self, relative_path):
        self._work["character_image"] = relative_path
        self._work["character_mode"] = "single"
        self._work["selected_character_id"] = ""
        self._refresh_preview()

    def _save(self):
        c = self.config
        c.set("pet_scale", self._slider_to_scale(self.scale_slider.value()))
        c.set("show_pet_name", self.name_check.isChecked())
        c.set("always_on_top", self.top_check.isChecked())
        c.set("wheel_zoom_enabled", self.wheel_check.isChecked())
        c.set("file_event_animations_enabled", self.anim_check.isChecked())
        c.set("pocket_badge_enabled", self.badge_check.isChecked())
        import autostart as _autostart
        c.set("autostart_enabled", self.autostart_check.isChecked())
        _autostart.set_enabled(self.autostart_check.isChecked())
        c.set("animation_speed", float(self.speed_combo.currentData()))
        c.set("reminder_sound_enabled", self.sound_check.isChecked())
        c.set("reminder_bubble_enabled", self.bubble_check.isChecked())
        c.set("bubble_appearance", self._work.get("bubble_appearance"))
        # Save character config
        mode = self._work.get("character_mode", "single")
        c.set("character_mode", mode)
        if mode == "dynamic_pack":
            c.set("selected_character_id", self._work.get("selected_character_id", ""))
            c.set("character_image", "")
        else:
            if "character_image" in self._work:
                from character_import import SingleCharacterImportService
                from paths import DATA_DIR
                c.set("character_image", SingleCharacterImportService(DATA_DIR).relative_path(self._work["character_image"]))
        # Apply character config to pet window
        if self.parent() and hasattr(self.parent(), "_apply_character_config"):
            self.parent()._apply_character_config()
        self.accept()

    def _edit_bubble_style(self):
        from bubble_style_dialog import BubbleStyleDialog
        dialog = BubbleStyleDialog(self._work.get("bubble_appearance"), self)
        if dialog.exec_() == QDialog.Accepted:
            self._work["bubble_appearance"] = dialog.value()

    def closeEvent(self, event):
        if hasattr(self, "preview_widget"):
            self.preview_widget.close()
        super().closeEvent(event)


class PetWindow(QWidget):
    STATE_IDLE = "idle"
    STATE_TALKING = "talking"
    STATE_ALERT = "alert"
    STATE_SLEEP = "sleep"
    _SHEET_MAP = {"REMINDER": "Alert", "RECEIVE_FILE": "Save", "GIVE_FILE": "SendMail",
                  "DELETE_FILE": "EmptyTrash", "CREATE_FILE": "Show",
                  "RENAME_FILE": "Searching", "COPY_FILE": "Print", "MOVE_FILE": "SendMail",
                  "SUCCESS": "Save", "ERROR": "GetAttention"}

    def __init__(self, config):
        import logging
        _ilog = logging.getLogger("pet.window.init")
        _ilog.info("PetWindow.__init__ start")
        super().__init__()
        self.config = config
        _ilog.info("PetWindow.__init__ config set")
        self.reminder = ReminderService()
        self.wage = WageService()
        self.wage.on_progress = self._on_wage_progress
        self.pocket = PocketService()
        self.destination_service = DestinationService()
        self.explorer_service = ExplorerService()
        self.file_watch = FileWatchService()
        self.events = EventDispatcher(self)
        self.animation_controller = AnimationController(set(AnimationController.MAPPING.values()) - {None})
        self.events.event_received.connect(self._handle_app_event)
        self.file_watch.on_change = lambda c: self.events.dispatch(AppEvent("windows", c.action, c))
        # scale 自愈：设置滑条合法范围 1.5–6.0；角色切换流程若写进越界值
        # （比如 1.0，宠物会小到找不到）则回 3.0 并写回配置。
        _scale = float(config.get("pet_scale", 3) or 3)
        if _scale < 1.5 or _scale > 6.0:
            _scale = 3.0
            config.set("pet_scale", _scale)
        self.character = CharacterController(config, scale=_scale)
        self.sprite_loader = PetSpriteLoader(scale=_scale) \
            if config.get("character_mode", "single") == "sheet" else None
        self.dynamic_renderer = None
        from shell_watcher import ShellWatcher
        self._shell_watcher = ShellWatcher()
        self._shell_watcher.start(self._on_shell_event)
        import logging
        logging.getLogger("pet.window.init").info("shell_watcher started, now loading dynamic...")
        # Active Explorer Watcher (disabled pending stable integration)
        self._explorer_watcher = None

        import logging
        _ilog = logging.getLogger("pet.window.init")
        if self.config.get("character_mode") == "dynamic_pack":
            _ilog.info("calling _load_dynamic_renderer")
            self._load_dynamic_renderer()
            _ilog.info("_load_dynamic_renderer done, renderer=%s", self.dynamic_renderer)

        _ilog.info("about to set _state")
        self._state = self.STATE_IDLE
        self._animation = "RestPose"
        self._frame = 0
        self._drag_pos = QPoint()
        self._dragging = False
        self._pressing = False
        self._press_pos = QPoint()
        self._moved = False
        self._drag_hover = False
        self._last_drag_direction = None
        self._last_file_bubble = {}
        self._sem_steps = []
        self._sem_idx = -1
        self._sem_active = False
        self._sem_timer = QTimer(self)
        self._sem_timer.setSingleShot(True)
        self._sem_timer.timeout.connect(self._sem_tick)
        w, h = self._current_character_size()
        self._pet_w, self._pet_h = w, h
        self._quick_panel = None
        self._pocket_window = None
        self._today_wage = None
        self._setup_window()
        from window_topmost import TopmostController
        self._topmost_controller = TopmostController(self)
        self._setup_tray()
        self._setup_timers()
        self._setup_callbacks()
        self._setup_speech_bubble()
        self._pending_deleted = None        # editor atomic-save coalescing
        self._pending_deleted_timer = None
        self._wage_last_overtime = False
        if self.wage.configured:
            missing = self.wage.missing_clockout_yesterday()
            if missing:
                self.show_bubble("昨天没有记录下班时间", 5000)
                QTimer.singleShot(1200, lambda: self._prompt_missing_clockout(missing))
        self._load_position()
        QApplication.instance().applicationStateChanged.connect(self._application_state_changed)

    # -- unified character geometry --
    def _current_character_size(self):
        if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
            return self.dynamic_renderer.size()
        return self.character.base_size()

    def _current_character_visible_bbox(self):
        if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
            return self.dynamic_renderer.visible_bbox()
        bb = self.character.visible_alpha_bbox
        if bb:
            return bb
        return (0, 0, *self.character.base_size())

    def _set_character_scale(self, scale, persist=False):
        if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
            self.dynamic_renderer.set_scale(scale)
        self.character.set_scale(scale)
        if persist:
            self.config.set("pet_scale", scale)
        self._resize_to_character()

    def _resize_to_character(self):
        w, h = self._current_character_size()
        self._pet_w, self._pet_h = w, h
        self.setFixedSize(w + 40, h + 60)
        self._reposition_attached_panels(reposition_quick=True, reposition_pocket=True)
        self._position_bubble()
        self.update()

    def _load_dynamic_renderer(self):
        """Load dynamic pack renderer with a three-level fallback chain:

        requested pack → builtin default_dynamic_ghost → emergency single.
        A stale/removed id persists the effective builtin id so the warning
        fires exactly once, not on every restart (V5.0 §20).
        """
        try:
            from character_v4.renderer import DynamicPackRenderer
            from paths import ASSETS_DIR, DATA_DIR
            BUILTIN_ID = "default_dynamic_ghost"

            def _try_load(pack_id):
                if pack_id == BUILTIN_ID:
                    pack_dir = ASSETS_DIR / BUILTIN_ID
                else:
                    pack_dir = DATA_DIR / "characters" / pack_id
                if not pack_dir.exists():
                    return None
                renderer = DynamicPackRenderer(pack_dir, scale=self.config.get("pet_scale", 3), parent=self)
                return renderer if renderer.load() else None

            pack_id = self.config.get("selected_character_id", "") or BUILTIN_ID
            renderer = _try_load(pack_id)
            if renderer is None and pack_id != BUILTIN_ID:
                LOGGER.warning("custom character %r failed or missing; fallback %s",
                               pack_id, BUILTIN_ID)
                pack_id = BUILTIN_ID
                renderer = _try_load(pack_id)
                if renderer is not None and self.config.get("selected_character_id") != BUILTIN_ID:
                    # Persist the effective id so restarts don't re-warn.
                    self.config.set("selected_character_id", BUILTIN_ID)
            if renderer is None:
                LOGGER.warning("builtin fallback failed; emergency fallback to single mode")
                return
            if self.dynamic_renderer is not None:
                old = self.dynamic_renderer; old.stop()
                try: old.frame_changed.disconnect(self.update)
                except (TypeError, RuntimeError): pass
                old.setParent(None); old.deleteLater()
            self.dynamic_renderer = renderer
            renderer.set_speed(self._animation_speed())
            renderer.frame_changed.connect(self.update)
            LOGGER.info("Dynamic renderer loaded: %s", renderer.display_name)
            LOGGER.info("startup: selected_character_id=%s effective_mode=%s",
                        self.config.get("selected_character_id"), self.config.get("character_mode"))
        except Exception:
            LOGGER.exception("Dynamic renderer init failed, using single mode")

    def _setup_window(self):
        flags = Qt.FramelessWindowHint | Qt.Tool
        if self.config.get("always_on_top", True):
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        # Keep the otherwise transparent tool window targetable by Windows
        # accessibility/automation and recognizable in the task switcher.
        self.setWindowTitle("Desktop Pet")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_QuitOnClose, False)
        self.setAcceptDrops(True)
        self.setFixedSize(self._pet_w + 40, self._pet_h + 60)
        self.setMouseTracking(True)

    def _setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        from paths import app_icon_file
        icon_file = app_icon_file()
        self.tray_icon.setIcon(QIcon(str(icon_file)) if icon_file else QIcon(self._draw_tray_icon()))
        self.tray_icon.setToolTip(f"{self.config.pet_name} — 桌面助手")
        m = RoundedMenu()
        m.addAction("👀 显示/隐藏角色").triggered.connect(self._toggle_visibility)
        m.addAction("💰 今日收入").triggered.connect(self._open_today_wage)
        m.addAction("📅 工作日历").triggered.connect(self._open_calendar)
        self._add_favorite_context_menu(m)
        m.addSeparator()
        m.addAction("🎒 文件口袋").triggered.connect(self._open_pocket)
        m.addAction("⏰ 新建提醒").triggered.connect(self._open_add_reminder)
        m.addAction("🔔 我的提醒").triggered.connect(self._open_reminders)
        m.addSeparator()
        m.addAction("💬 气泡样式").triggered.connect(self._open_bubble_style)
        m.addAction("🍬 设置").triggered.connect(self._open_settings)
        m.addSeparator()
        m.addAction("🌙 退出").triggered.connect(self._quit_app)
        self.tray_icon.setContextMenu(m)
        self.tray_icon.show()
        self.tray_icon.activated.connect(self._tray_activated)

    @staticmethod
    def _draw_tray_icon():
        pix = QPixmap(32, 32)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(100, 100, 120), 1.5))
        p.setBrush(QBrush(QColor(200, 210, 230)))
        p.drawRoundedRect(5, 10, 22, 18, 3, 3)
        p.drawArc(10, 2, 12, 16, 0, -180 * 16)
        p.end()
        return pix

    def _toggle_visibility(self):
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()

    def _setup_timers(self):
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._animate)
        self._anim_timer.setSingleShot(True)
        self._idle_variety_timer = QTimer(self)
        self._idle_variety_timer.timeout.connect(self._play_idle_variety)
        self._idle_variety_timer.setSingleShot(True)
        if (self.config.get("character_mode", "single") == "sheet"
                and self.config.get("idle_animations_enabled", False)):
            self._schedule_next_frame()
            self._schedule_idle_variety()
        self._remind_timer = QTimer(self)
        self._remind_timer.setSingleShot(True)
        self._remind_timer.timeout.connect(self._check_due_reminders)
        # 安全网：每 30s 兜底查一次到期提醒——精确定时器曾静默失灵过
        # （2026-11-04 15:11 桂珍生日没弹），轮询让睡过头/重启错过的都补弹。
        self._remind_safety = QTimer(self)
        self._remind_safety.timeout.connect(self._check_due_reminders)
        self._remind_safety.start(30000)
        self._idle_timer = QTimer(self)
        self._idle_timer.timeout.connect(self._check_idle)
        self._idle_timer.start(60000)
        self._last_activity = time.time()
        self._wage_timer = QTimer(self)
        self._wage_timer.setSingleShot(True)
        self._wage_timer.timeout.connect(self._on_wage_wake)
        self._schedule_next_wage_wake()
        # Preload heavy dialog modules off the first click (their import
        # chains cost ~1s, which the user would otherwise feel as lag the
        # first time each right-click item is opened).
        QTimer.singleShot(4000, self._preload_heavy_modules)

    def _schedule_next_frame(self):
        dur = self.sprite_loader.get_duration(self._animation, self._frame)
        dur = int(dur / self._animation_speed())
        self._anim_timer.start(max(16, min(2000, dur)))

    def _setup_callbacks(self):
        self.reminder.on_reminder_due = self._on_reminder_due
        self.reminder.on_changed = self._schedule_next_reminder
        self._schedule_next_reminder()

    def _setup_speech_bubble(self):
        self._bubble_text = ""
        self._bubble_display = ""
        self._bubble_char = 0
        self._bubble_visible = False
        self._bubble_dismiss_ms = 6000
        self._bubble_timer = QTimer(self)
        self._bubble_timer.timeout.connect(self._bubble_type)
        self._bubble_dismiss = QTimer(self)
        self._bubble_dismiss.timeout.connect(self._bubble_hide)
        self._bubble_dismiss.setSingleShot(True)
        # Qt's offscreen backend cannot safely composite repeated top-level
        # translucent windows; production Windows uses the external window,
        # tests retain the same state machine without creating native chrome.
        self._use_external_bubble = QApplication.platformName() != "offscreen"
        self._bubble_window = BubbleWindow(self, appearance=self.config.get("bubble_appearance"))

    def _bubble_type(self):
        self._bubble_char = len(self._bubble_text)
        self._bubble_display = self._bubble_text
        self._bubble_timer.stop()
        self.update()

    def _bubble_hide(self):
        self._bubble_visible = False
        self._bubble_timer.stop()
        self._bubble_dismiss.stop()
        if self._use_external_bubble and self._bubble_window is not None:
            self._bubble_window.hide()
        self.update()

    def visible_pet_rect(self):
        """Return the current visible character bounds in this widget."""
        w, h = self._current_character_size()
        sf, dx, dy, rot = self._current_transform()
        cx = self.width() / 2 + dx
        cy = 20 + h / 2 + dy
        bbox = self._current_character_visible_bbox()
        if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
            left, top, bw, bh = bbox
            x1 = cx + (left / w - 0.5) * w * sf if w else cx - w * sf / 2
            x2 = cx + ((left + bw) / w - 0.5) * w * sf if w else cx + w * sf / 2
            y1 = cy + (top / h - 0.5) * h * sf if h else cy - h * sf / 2
            y2 = cy + ((top + bh) / h - 0.5) * h * sf if h else cy + h * sf / 2
            return QRect(round(x1), round(y1), max(1, round(x2 - x1)), max(1, round(y2 - y1)))
        if self.character.mode != "single" or not bbox:
            return QRect(round(cx - w * sf / 2), round(cy - h * sf / 2),
                         max(1, round(w * sf)), max(1, round(h * sf)))
        image = self.character.get_single_frame()
        iw, ih = image.size
        left, top, right, bottom = bbox
        x1 = cx + (left / iw - 0.5) * w * sf
        x2 = cx + (right / iw - 0.5) * w * sf
        y1 = cy + (top / ih - 0.5) * h * sf
        y2 = cy + (bottom / ih - 0.5) * h * sf
        # Rotations are small semantic tilts; use a conservative bounding box.
        if rot:
            pad = abs(math.sin(math.radians(rot))) * max(x2 - x1, y2 - y1) * 0.12
            x1 -= pad; x2 += pad; y1 -= pad; y2 += pad
        return QRect(round(x1), round(y1), max(1, round(x2 - x1)), max(1, round(y2 - y1)))

    def visible_pet_global_rect(self):
        local = self.visible_pet_rect()
        return QRect(self.mapToGlobal(local.topLeft()), local.size())

    def _position_bubble(self):
        if self._bubble_visible and self._bubble_display and self._bubble_window is not None:
            anchor = self.visible_pet_global_rect()
            screen = QApplication.screenAt(anchor.center()) or self.screen()
            placed = self._bubble_window.place_near(anchor, screen)
            if placed is None:
                # Pet has no on-screen anchor (dragged off / hidden) — a
                # detached bubble in the middle of some other screen is the
                # bug the user reported; hide instead.
                self._bubble_window.hide()

    def show_bubble(self, text, auto_dismiss_ms=6000):
        self._bubble_text = text
        self._bubble_display = text
        self._bubble_char = len(text)
        self._bubble_visible = True
        self._bubble_dismiss_ms = auto_dismiss_ms
        if auto_dismiss_ms > 0:
            self._bubble_dismiss.start(auto_dismiss_ms)
        if self._bubble_window is not None:
            self._bubble_window.set_text(text)
            self._position_bubble()
            if self._use_external_bubble:
                self._bubble_window.show()
                self._bubble_window.raise_()
        self.update()

    def show_bubble_now(self, text, auto_dismiss_ms=5000):
        self._bubble_text = text
        self._bubble_display = text
        self._bubble_char = len(text)
        self._bubble_visible = True
        self._bubble_dismiss_ms = auto_dismiss_ms
        self._bubble_dismiss.stop()
        if auto_dismiss_ms > 0:
            self._bubble_dismiss.start(auto_dismiss_ms)
        if self._bubble_window is not None:
            self._bubble_window.set_text(text)
            self._position_bubble()
            if self._use_external_bubble:
                self._bubble_window.show()
                self._bubble_window.raise_()
        self.update()

    def _draw_bubble(self, painter):
        # Kept as a compatibility hook for old tests/themes.  Bubbles now
        # live in BubbleWindow so they can flip at screen edges and escape the
        # transparent PetWindow rectangle.
        return
        margin = 5; max_bw = self.width() - margin * 2; padding = 10; tail_size = 8
        font = QFont("Microsoft YaHei UI", 8)
        painter.setFont(font)
        fm = QFontMetrics(font)
        text_rect = fm.boundingRect(QRect(0, 0, max_bw - padding * 2, 200),
                                    Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop,
                                    self._bubble_display)
        bw = min(max_bw, max(80, text_rect.width() + padding * 2 + 4))
        bh = min(140, text_rect.height() + padding * 2 + tail_size + 4)
        bx = (self.width() - bw) // 2; by = margin
        path = QPainterPath()
        path.addRoundedRect(bx, by, bw, bh - tail_size, 10, 10)
        tail_x = bx + bw // 2; tail_y = by + bh - tail_size
        path.moveTo(tail_x - tail_size, tail_y)
        path.lineTo(tail_x, tail_y + tail_size)
        path.lineTo(tail_x + tail_size, tail_y)
        path.closeSubpath()
        painter.fillPath(path, QColor(255, 255, 255, 235))
        painter.setPen(QPen(QColor(theme.BORDER), 1.2))
        painter.drawPath(path)
        painter.setPen(QColor(theme.TEXT))
        ta = QRect(bx + padding, by + padding, bw - padding * 2, bh - tail_size - padding * 2)
        painter.drawText(ta, Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop, self._bubble_display)

    def _load_position(self):
        screen = QApplication.primaryScreen().availableGeometry()
        x, y = self.config.get("pet_x", -1), self.config.get("pet_y", -1)
        position = QPoint(x, y)
        if (x, y) == (-1, -1):
            position = QPoint(screen.right() + 1 - self.width() - 20,
                              screen.bottom() + 1 - self.height() - 60)
        position = self._clamp_position(position)
        if (position.x(), position.y()) != (x, y):
            self.config.set("pet_x", position.x())
            self.config.set("pet_y", position.y())
        self.move(position)

    def _clamp_position(self, position):
        return clamp_pet_position(position, self.size(),
                                  [screen.availableGeometry() for screen in QApplication.screens()])

    def paintEvent(self, event):
        try:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.setRenderHint(QPainter.Antialiasing)
            w, h = self._current_character_size()
            sf, dx, dy, rot = self._current_transform()
            t = QTransform()
            t.translate(self.width() // 2 + dx, 20 + h // 2 + dy)
            t.rotate(rot)
            t.scale(sf, sf)
            if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
                cw, ch = self.dynamic_renderer.size()
                painter.setTransform(t)
                self.dynamic_renderer.paint(painter, -cw // 2, -ch // 2, cw, ch)
                w, h = cw, ch
            elif self.character.mode == "single":
                img = self.character.get_single_frame()
                qimage = self._pil_to_qimage(img)
                pixmap = QPixmap.fromImage(qimage)
                painter.setTransform(t)
                painter.drawPixmap(-w // 2, -h // 2, w, h, pixmap)
            else:
                img = self.sprite_loader.get_frame(self._animation, self._frame)
                qimage = self._pil_to_qimage(img)
                pixmap = QPixmap.fromImage(qimage)
                painter.setTransform(t)
                painter.drawPixmap(-w // 2, -h // 2, w, h, pixmap)
            painter.resetTransform()
            if self._drag_hover:
                painter.setPen(QPen(QColor(53, 116, 240, 120), 3))
                painter.setBrush(Qt.NoBrush)
                painter.drawEllipse(QPoint(self.width() // 2, 20 + h // 2),
                                    max(w, h) // 2 + 6, max(w, h) // 2 + 6)
            if self.config.get("show_pet_name", False):
                painter.setPen(QColor(theme.TEXT_MUTED))
                painter.setFont(QFont("Microsoft YaHei UI", 7))
                nm = self.config.pet_name
                fm = QFontMetrics(painter.font())
                painter.drawText((self.width() - fm.horizontalAdvance(nm)) // 2,
                                 self.height() - 8, nm)
            if self.config.get("pocket_badge_enabled", True):
                cnt = len(self.pocket.list_items())
                if cnt > 0:
                    self._draw_badge(painter, cnt)
            self._draw_bubble(painter)
            painter.end()
        except Exception as e:
            print(f"Paint error: {e}")
            import traceback
            traceback.print_exc()

    def _current_transform(self):
        if not self._sem_active:
            return 1.0, 0, 0, 0
        nm, pm = self._sem_steps[self._sem_idx]
        if nm == "bob":
            return 1.0, 0, -abs(pm) * 6, 0        # breathing: doubled
        if nm == "squash":
            return pm, 0, 8, 0                      # squash landing: doubled
        if nm == "bounce":
            return pm, 0, -16 * (pm - 1), 0         # bounce height: doubled
        if nm == "tilt":
            return 1.0, 0, 0, pm * 2                # tilt angle: doubled
        if nm == "shake":
            return 1.0, 16 if self._sem_idx % 2 else -16, 0, 0  # shake: doubled
        if nm == "pop":
            return pm, 0, 0, 0
        if nm == "slide":
            return 1.0, pm * 2, 0, 0                # slide distance: doubled
        return 1.0, 0, 0, 0

    def _draw_badge(self, painter, count):
        txt = str(count) if count <= 99 else "99+"
        sz = 18; x = self.width() - sz - 2; y = 4
        painter.setPen(Qt.NoPen); painter.setBrush(QBrush(QColor(53, 116, 240)))
        painter.drawEllipse(x, y, sz, sz)
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Microsoft YaHei UI", 7, QFont.Bold))
        fm = QFontMetrics(painter.font())
        painter.drawText(x + (sz - fm.horizontalAdvance(txt)) // 2, y + sz - 4, txt)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._pressing = True
            self._press_pos = event.globalPos()
            self._drag_direction_pos = event.globalPos()
            self._moved = False
            self._last_activity = time.time()
            event.accept()
        elif event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPos())
            event.accept()

    def mouseMoveEvent(self, event):
        if self._pressing and event.buttons() == Qt.LeftButton:
            if not self._moved and (event.globalPos() - self._press_pos).manhattanLength() > QApplication.startDragDistance():
                self._moved = True
                self._dragging = True
                self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            if self._dragging:
                self.move(self._clamp_position(event.globalPos() - self._drag_pos))
                self._last_activity = time.time()
                if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
                    anchor = getattr(self, "_drag_direction_pos", self._press_pos)
                    dx = event.globalPos().x() - anchor.x()
                    if abs(dx) > 10:
                        self._drag_direction_pos = event.globalPos()
                        direction = "right" if dx > 0 else "left"
                        if direction != self._last_drag_direction:
                            self._last_drag_direction = direction
                            self.dynamic_renderer.play_semantic("drag_" + direction)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._pressing = False
            if self._dragging:
                self._dragging = False
                self._last_drag_direction = None
                self.move(self._clamp_position(self.pos()))
                self.config.set("pet_x", self.x())
                self.config.set("pet_y", self.y())
                if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
                    self.dynamic_renderer.idle()
            elif not self._moved:
                self._on_single_click()
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
                self.dynamic_renderer.play_semantic("double_click")
            event.accept()

    def _on_single_click(self):
        if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
            self.dynamic_renderer.play_semantic("click")
        if self._state == self.STATE_SLEEP:
            self.set_state(self.STATE_IDLE)
        if self._quick_panel is None:
            from quick_panel import QuickPanel
            self._quick_panel = QuickPanel(self, destinations=self.destination_service)
        if self._quick_panel.isVisible():
            self._quick_panel.hide()
        else:
            self._quick_panel.refresh()
            self._quick_panel.showNear(self)

    def wheelEvent(self, event):
        # Plain wheel zooms when enabled; Ctrl+wheel ALWAYS zooms (reliable resizing).
        ctrl = event.modifiers() & Qt.ControlModifier
        delta = event.angleDelta().y()
        if not ctrl and not self.config.get("wheel_zoom_enabled", True):
            self._scale_debug("wheel_ignored", ctrl=bool(ctrl), angleDelta=delta,
                              reason="wheel_zoom_enabled=false")
            event.ignore()
            return
        # 0.2 per plain notch is clearly visible at every scale (5–20% jump);
        # Ctrl+wheel stays at 0.1 for fine adjustment.
        factor = 0.1 if ctrl else 0.2
        if delta > 0:
            self._change_scale(factor)
        else:
            self._change_scale(-factor)
        event.accept()

    def enterEvent(self, event):
        self._last_activity = time.time()
        if self._state == self.STATE_SLEEP:
            self.set_state(self.STATE_IDLE)
        if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
            self.dynamic_renderer.play_semantic("hover")

    def dragEnterEvent(self, event):
        paths = self._local_drop_paths(event)
        mime = event.mimeData()
        drop_log.info("dragEnter formats=%s hasUrls=%s urls=%s paths=%s "
                      "proposed=%s possible=%s accepted_before=%s",
                      mime.formats() if mime else [],
                      bool(mime and mime.hasUrls()),
                      mime.urls() if mime and mime.hasUrls() else [],
                      paths,
                      getattr(event, "proposedAction", lambda: None)(),
                      getattr(event, "possibleActions", lambda: None)(),
                      getattr(event, "isAccepted", lambda: None)())
        if paths:
            self._drag_hover = True
            # Force CopyAction (Pocket stores references; never Move from Explorer)
            event.setDropAction(Qt.CopyAction)
            event.accept()
            drop_log.info("dragEnter accepted action=%s accepted_after=%s",
                          getattr(event, "dropAction", lambda: None)(),
                          getattr(event, "isAccepted", lambda: None)())
            self.update()
        else:
            event.ignore()
            drop_log.info("dragEnter rejected accepted_after=%s",
                          getattr(event, "isAccepted", lambda: None)())

    def dragMoveEvent(self, event):
        # Keep accepting valid local files as CopyAction while dragging over.
        paths = self._local_drop_paths(event)
        if paths:
            event.setDropAction(Qt.CopyAction)
            event.accept()
            drop_log.debug("dragMove accepted paths=%s action=%s",
                           paths, getattr(event, "dropAction", lambda: None)())
        else:
            event.ignore()
            drop_log.debug("dragMove rejected")

    def dragLeaveEvent(self, event):
        self._drag_hover = False
        self.update()

    def dropEvent(self, event):
        self._drag_hover = False
        self.update()
        paths = self._local_drop_paths(event)
        if not paths:
            event.ignore()
            return
        added = 0
        duplicates = 0
        failures = 0
        for p in paths:
            before = len(self.pocket.list_items())
            try:
                item = self.pocket.add(p)
                if len(self.pocket.list_items()) == before:
                    duplicates += 1
                else:
                    added += 1
                    if p.is_dir():
                        self.file_watch.watch(p)
                drop_log.info("drop add path=%s result=%s duplicate=%s",
                              p, item.id, len(self.pocket.list_items()) == before)
            except (OSError, ValueError) as exc:
                failures += 1
                drop_log.warning("drop add failed path=%s error=%s", p, exc)
                continue
        if added:
            self.events.dispatch(AppEvent("pocket", "receive", {"count": added}))
            self.play_semantic("RECEIVE_FILE")
            d = f"（{duplicates}个已存在）" if duplicates else ""
            self.show_bubble(f"已放入口袋 · {added}{d}", 4500)
            QTimer.singleShot(3000, lambda: self.set_state(self.STATE_IDLE))
        elif duplicates:
            self.show_bubble("已在口袋中", 3000)
        else:
            self.show_bubble("无法添加这些项目", 3500)
        event.setDropAction(Qt.CopyAction)
        event.accept()
        drop_log.info("drop complete paths=%s added=%s duplicates=%s failures=%s "
                      "action=%s accepted=%s",
                      paths, added, duplicates, failures,
                      getattr(event, "dropAction", lambda: None)(),
                      getattr(event, "isAccepted", lambda: None)())

    @staticmethod
    def _local_drop_paths(event):
        mime = event.mimeData()
        if not mime or not mime.hasUrls():
            return []
        out = []
        for u in mime.urls():
            if u.isLocalFile():
                p = Path(u.toLocalFile())
                try:
                    if p.exists():
                        out.append(p)
                except OSError:
                    continue
        return out

    def play_semantic(self, semantic):
        if self.dynamic_renderer and self.dynamic_renderer.is_loaded:
            event_map = {
                "CREATE_FILE": "create_file", "DELETE_FILE": "delete_file",
                "RENAME_FILE": "rename_file", "RECEIVE_FILE": "receive_file",
                "GIVE_FILE": "give_file", "COPY_FILE": "copy_file", "MOVE_FILE": "move_file",
                "REMINDER": "reminder", "WAGE_PROGRESS": "wage_progress",
                "OVERTIME_START": "overtime", "CLOCK_OUT": "clock_out",
                "MEAL_ALLOWANCE": "meal_allowance",
                "ERROR": "error", "SUCCESS": "success",
            }
            event = event_map.get(str(semantic).upper())
            if event is None:
                LOGGER.warning("Ignoring unknown semantic: %s", semantic)
                return
            self.dynamic_renderer.play_semantic(event)
            return
        if self.character.mode == "sheet":
            self.play_animation(self._SHEET_MAP.get(semantic, "RestPose"))
            return
        steps = self.character.animation_steps(semantic)
        if not steps:
            return
        self._sem_steps = steps
        self._sem_idx = 0
        self._sem_active = True
        self._sem_timer.start(int(STEP_MS / self._animation_speed()))
        self.update()

    def _sem_tick(self):
        self._sem_idx += 1
        if self._sem_idx < len(self._sem_steps):
            self._sem_timer.start(int(STEP_MS / self._animation_speed()))
        else:
            self._finish_semantic()
        self.update()

    def _finish_semantic(self):
        self._sem_active = False
        self._sem_steps = []
        self._sem_idx = -1
        if self._state != self.STATE_SLEEP:
            self._state = self.STATE_IDLE
        self.update()

    def _animate(self):
        self._frame += 1
        self.update()
        if self._frame < self.sprite_loader.get_frame_count(self._animation):
            self._schedule_next_frame()
        else:
            self._animation = "RestPose"
            self._frame = 0
            if self._state != self.STATE_SLEEP:
                self._state = self.STATE_IDLE
            self.update()

    def play_animation(self, animation):
        self._animation = animation if animation in ANIMATIONS else "RestPose"
        self._frame = 0
        self.update()
        self._schedule_next_frame()

    def _schedule_idle_variety(self):
        self._idle_variety_timer.start(random.randint(15000, 30000))

    def _play_idle_variety(self):
        if self._state == self.STATE_IDLE and self._animation == "RestPose":
            self.play_animation(random.choice(["Idle1_1", "IdleSideToSide",
                                               "IdleFingerTap", "IdleEyeBrowRaise"]))
        self._schedule_idle_variety()

    def set_state(self, state):
        if state != self._state:
            self._state = state
        if self.character.mode == "sheet":
            self.play_animation({self.STATE_IDLE: "RestPose",
                                 self.STATE_TALKING: "Explain",
                                 self.STATE_ALERT: "Alert",
                                 self.STATE_SLEEP: "IdleSnooze"}.get(state, "RestPose"))
        else:
            self.update()

    def _check_idle(self):
        if self._state == self.STATE_SLEEP:
            return
        if time.time() - self._last_activity > 300:
            self.set_state(self.STATE_SLEEP)
            self.show_bubble_now("我先休息一下，需要时点我~", 4000)

    def _schedule_next_reminder(self):
        self._remind_timer.stop()
        da = self.reminder.next_due_at()
        if da is None:
            return
        self._remind_timer.start(min(max(0, int((da - datetime.now()).total_seconds() * 1000)), 2147000000))

    def _check_due_reminders(self):
        self.reminder.check_due()
        self._schedule_next_reminder()

    def _application_state_changed(self, state):
        if state == Qt.ApplicationActive:
            self._check_due_reminders()

    def _on_reminder_due(self, reminder):
        self.events.dispatch(AppEvent("reminder", "due", reminder))
        if self.config.get("reminder_sound_enabled", True):
            sounds.play_reminder()
        if self.config.get("reminder_bubble_enabled", True):
            self.play_semantic("REMINDER")
            self.show_bubble(f"提醒：{reminder.content}", 10000)
        # 隔一段时间重弹：+30 / +60 分钟再各提醒一次（用户要求；仅当提醒仍存在未完成）
        for delay_minutes in (30, 60):
            QTimer.singleShot(delay_minutes * 60 * 1000,
                              lambda rid=reminder.id, dm=delay_minutes: self._re_remind(rid, dm))
        QTimer.singleShot(3000, lambda: self.set_state(self.STATE_IDLE))

    def _re_remind(self, reminder_id, delay_minutes):
        reminder = next((r for r in self.reminder.list_reminders() if r.id == reminder_id), None)
        if reminder is None:
            return  # 已删除或单次提醒已完成，不再打扰
        if self.config.get("reminder_bubble_enabled", True):
            self.show_bubble(f"再提醒：{reminder.content}", 10000)

    def _preload_heavy_modules(self):
        """Import dialog modules once, off the interaction path."""
        try:
            import wage.ui_today        # noqa: F401
            import wage.ui_settings     # noqa: F401
            import wage.ui_calendar     # noqa: F401
            import character_gallery    # noqa: F401
            import favorite_folders_ui  # noqa: F401
            import ui_skin_dialog       # noqa: F401
        except Exception:
            logging.getLogger("pet.preload").exception("module preload failed")

    def _schedule_next_wage_wake(self):
        """Schedule exactly one wake at the next key wage moment.

        Replaces the old permanent 60s poll: the app now sleeps until one of
        work_start / lunch boundaries / 17:30 / 20:00 / the next income
        notification slot (or at most 1h, to pick up settings changes), then
        reschedules. TodayWageWindow keeps its own 1s refresh timer but only
        while it is visible.
        """
        svc = self.wage
        now = svc._now()
        candidates = []
        if svc.configured:
            day = now.date()
            for _ in range(2):
                for name in ("work_start", "lunch_start", "lunch_end",
                             "overtime_start", "meal_allowance_time"):
                    t = getattr(svc.settings, name)
                    moment = datetime.combine(day, t)
                    if moment > now:
                        candidates.append(moment)
                day = day.fromordinal(day.toordinal() + 1)
            interval = svc.settings.income_interval_minutes
            if interval:
                slot_secs = interval * 60
                next_slot = (int(now.timestamp()) // slot_secs + 1) * slot_secs
                candidates.append(datetime.fromtimestamp(next_slot))
        if not candidates:
            # Unconfigured or nothing scheduled: check again in an hour.
            candidates.append(now + timedelta(hours=1))
        next_moment = min(candidates)
        delay_ms = max(1000, int((next_moment - now).total_seconds() * 1000))
        self._wage_timer.start(min(delay_ms, 3600 * 1000))

    def _on_wage_wake(self):
        try:
            self._check_wage_progress()
        finally:
            self._schedule_next_wage_wake()

    def _check_wage_progress(self):
        snapshot = self.wage.current_breakdown()
        overtime = snapshot.overtime_minutes > 0
        if overtime and not self._wage_last_overtime:
            self.play_semantic("OVERTIME_START")
            self.show_bubble("开始加班", 3500)
        self._wage_last_overtime = overtime
        self.wage.maybe_emit_progress()

    def _prompt_missing_clockout(self, day):
        """Three-action prompt for yesterday's missing clock-out (non-modal)."""
        from wage.ui_missing import MissingClockoutDialog
        dlg = MissingClockoutDialog(self.wage, day, self)
        dlg.accepted.connect(self._on_clockout_record_changed)
        dlg.show()
        dlg.raise_()

    def _on_clockout_record_changed(self):
        if self._quick_panel is not None:
            self._quick_panel.refresh()
        if getattr(self, "_today_wage", None) is not None:
            self._today_wage.refresh()

    def _show_money_popup(self, text):
        """Big ¥ chip above the pet's head (IME-safe QLabel, no paintEvent)."""
        from money_popup import MoneyPopup
        if getattr(self, "_money_popup", None) is None:
            self._money_popup = MoneyPopup()
        self._money_popup.pop(text, self.visible_pet_global_rect(), self.screen())

    def _on_wage_progress(self, snapshot):
        self.play_semantic("WAGE_PROGRESS")
        if self.wage.settings.privacy_mode:
            self.show_bubble(f"今日进度 {snapshot.progress}%", 5000)
            self._show_money_popup(f"进度 {snapshot.progress}%")
        else:
            self.show_bubble(f"今天已赚 ¥{snapshot.total_earned:.2f}\n进度 {snapshot.progress}%", 5000)
            self._show_money_popup(f"¥{snapshot.total_earned:.2f}")

    def _clock_out(self, actual_clock_out=None):
        """Save today's actual clock-out; exposed for the assistant panel."""
        if actual_clock_out is None:
            actual_clock_out = self.wage._now()
        record = self.wage.record_clock_out(actual_clock_out)
        self.play_semantic("CLOCK_OUT")
        if record.meal_allowance:
            self.play_semantic("MEAL_ALLOWANCE")
        if self.wage.settings.privacy_mode:
            self.show_bubble(f"{record.actual_clock_out:%H:%M} 下班已记录", 4500)
        else:
            self.show_bubble(f"{record.actual_clock_out:%H:%M} 下班\n加班 {record.overtime_minutes // 60}h{record.overtime_minutes % 60:02d}m", 4500)
        if self._today_wage is not None:
            self._today_wage.refresh()

    def _handle_app_event(self, event):
        if not self.config.get("file_event_animations_enabled", True):
            return
        anim = self.animation_controller.resolve(event)
        self._state = self.STATE_ALERT if event.category == "reminder" else self.STATE_TALKING
        if anim:
            self.play_semantic(anim)

    def _on_shell_event(self, event):
        import logging
        _log = logging.getLogger("pet.shell_callback")
        _log.info("_on_shell_event RECEIVED action=%s path=%s", event.action, event.path)
        if not self.config.get("file_event_animations_enabled", True):
            return
        # Ignore our own sandbox churn (pytest temp dirs, probes): every test
        # run otherwise paints bubbles and animations on the user's desktop.
        from paths import TEMP_DIR
        if event.path and str(event.path).startswith(str(TEMP_DIR)):
            _log.info("shell event suppressed (project sandbox): %s", event.path)
            return
        # V3.2: removed is_explorer_foreground() gate — it was too strict
        # and blocked legitimate Explorer delete/create events.
        action_map = {"created": "CREATE_FILE", "deleted": "DELETE_FILE",
                      "renamed": "RENAME_FILE", "dir_created": "CREATE_FILE",
                      "dir_removed": "DELETE_FILE", "dir_renamed": "RENAME_FILE"}
        bubble_map = {"created": "检测到新建文件", "deleted": "检测到删除文件",
                      "dir_created": "检测到新建文件夹", "dir_removed": "检测到删除文件夹",
                      "renamed": "检测到文件重命名", "dir_renamed": "检测到文件夹重命名"}
        semantic = action_map.get(event.action)
        if not semantic:
            return
        path_str = str(event.path) if getattr(event, "path", None) else None
        # Editors save atomically: create(tmp) + delete(original) + rename(tmp
        # → original). The raw "deleted" of the original is NOT a user delete
        # — hold it briefly; a matching rename/create cancels it into a save.
        if event.action == "deleted" and path_str:
            if self._pending_deleted is not None and self._pending_deleted[1] == path_str:
                return                                    # 同一文件的重复删除事件
            if self._pending_deleted_timer is not None:
                self._pending_deleted_timer.stop()
                self._flush_pending_deleted()             # 前一个悬空删除落地
            self._pending_deleted = (semantic, path_str, event)
            self._pending_deleted_timer = QTimer.singleShot(350, self._flush_pending_deleted)
            return
        if event.action in ("created", "renamed", "dir_created", "dir_renamed") and path_str:
            if self._cancel_pending_deleted(path_str):
                self._emit_file_feedback("renamed", path_str, event, saved=True)
                return
        self._emit_file_feedback(event.action, path_str, event, saved=False)

    def _cancel_pending_deleted(self, path_str):
        if self._pending_deleted is not None and self._pending_deleted[1] == path_str:
            if self._pending_deleted_timer is not None:
                self._pending_deleted_timer.stop()
            self._pending_deleted = None
            self._pending_deleted_timer = None
            return True
        return False

    def _flush_pending_deleted(self):
        stashed, self._pending_deleted, self._pending_deleted_timer = self._pending_deleted, None, None
        if stashed is not None:
            self._emit_file_feedback(stashed[0], stashed[1], stashed[2], saved=False)

    _FILE_BUBBLE_NOISE_SUFFIXES = (".db-wal", ".db-shm", ".db-journal", ".sqlite-journal",
                                   ".tmp", ".crdownload", ".part", ".log.tmp")

    def _emit_file_feedback(self, action, path_str, event, saved=False):
        low = (path_str or "").lower()
        if low.endswith(self._FILE_BUBBLE_NOISE_SUFFIXES):
            # SQLite -wal/-shm、下载临时文件等高频噪音：静默忽略，不弹泡不刷日志
            return
        now = time.monotonic()
        key = (action, path_str)
        if now - self._last_file_bubble.get(key, 0.0) < 10.0:
            return  # 同路径同动作 10 秒内只弹一次（看板数据库等连续写入防刷屏）
        self._last_file_bubble[key] = now
        action_map = {"created": "CREATE_FILE", "deleted": "DELETE_FILE",
                      "renamed": "RENAME_FILE", "dir_created": "CREATE_FILE",
                      "dir_removed": "DELETE_FILE", "dir_renamed": "RENAME_FILE"}
        bubble_map = {"created": "检测到新建文件", "deleted": "检测到删除文件",
                      "dir_created": "检测到新建文件夹", "dir_removed": "检测到删除文件夹",
                      "renamed": "检测到文件重命名", "dir_renamed": "检测到文件夹重命名"}
        semantic = action_map.get(action, "RENAME_FILE")  # 未知动作给安全语义，避免 None 刷警告
        if saved:
            title, semantic = "检测到文件保存", "RENAME_FILE"
        else:
            title = bubble_map.get(action, "检测到文件操作")
        self._state = self.STATE_TALKING
        self.play_semantic(semantic)
        self.show_bubble(f"{title}\n{path_str}" if path_str else title, 3500)
        QTimer.singleShot(4000, lambda: self.set_state(self.STATE_IDLE))

    def _open_add_reminder(self):
        d = AddReminderDialog(self)
        if d.exec_():
            c, dt = d.values()
            self.reminder.add_reminder(c, dt, **d.recurrence_values())
            self._schedule_next_reminder()
            self.show_bubble("提醒已保存", 4000)

    def _open_reminders(self):
        ReminderListDialog(self.reminder, self).exec_()
        self._schedule_next_reminder()

    def _open_pocket(self):
        from pocket_window import PocketWindow
        if self._pocket_window is None:
            self._pocket_window = PocketWindow(
                self.pocket, destinations=self.destination_service, event_dispatcher=self.events,
                explorer_service=self.explorer_service, favorite_manager=self._manage_favorite_folders,
            )
        self._pocket_window.refresh()
        self._pocket_window.show_near(self.visible_pet_global_rect())
        if self._quick_panel is not None:
            self._quick_panel.hide()

    def _manage_favorite_folders(self, focus_id=None, action=None, *, focus_message=None,
                                 initial_path=None, initial_name=None):
        from favorite_folders_ui import FavoriteFoldersDialog
        dialog = FavoriteFoldersDialog(
            self.destination_service, self, focus_id=focus_id, focus_action=action,
            focus_message=focus_message,
        )
        dialog.favorites_changed.connect(self._refresh_destination_surfaces)
        if initial_path:
            dialog._add_path(initial_path, initial_name)
        result = dialog.exec_()
        self._refresh_destination_surfaces()
        return result

    def _add_favorite_context_menu(self, menu):
        submenu = menu.addMenu("常用文件夹")
        favorites = self.destination_service.list_favorites()
        if not favorites:
            empty = submenu.addAction("🌸 暂无常用文件夹")
            empty.setEnabled(False)
        else:
            for favorite in favorites[:8]:
                exists = favorite.exists
                label = favorite.name if exists else f"{favorite.name}（路径失效）"
                action = submenu.addAction(label)
                action.setEnabled(exists)
                if exists:
                    action.triggered.connect(
                        lambda _=False, path=favorite.path:
                            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
                    )
            if len(favorites) > 8:
                submenu.addAction(f"查看全部（{len(favorites)}）", self._manage_favorite_folders)
        submenu.addSeparator()
        submenu.addAction("✨ 管理常用文件夹", self._manage_favorite_folders)
        return submenu

    def _refresh_destination_surfaces(self):
        if self._quick_panel is not None:
            self._quick_panel.refresh()
        if self._pocket_window is not None:
            self._pocket_window.refresh_destinations()

    def _tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show()
            self.raise_()
            self.show_bubble("Hi! 👋", 2500)
        elif reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._toggle_visibility()

    def _show_context_menu(self, pos):
        m = RoundedMenu(self)
        wa = m.addAction("💰 今日收入")
        ca = m.addAction("📅 工作日历")
        self._add_favorite_context_menu(m)
        m.addSeparator()
        pa = m.addAction("🎒 文件口袋")
        aa = m.addAction("⏰ 新建提醒")
        ra = m.addAction("🔔 我的提醒")
        m.addSeparator()
        self._add_skin_menu(m)
        ba = m.addAction("💬 气泡样式")
        m.addSeparator()
        sa = m.addAction("🍬 设置")
        m.addSeparator()
        qa = m.addAction("🌙 退出")
        act = m.exec_(pos)
        if act == wa:
            self._open_today_wage()
        elif act == ca:
            self._open_calendar()
        elif act == aa:
            self._open_add_reminder()
        elif act == ra:
            self._open_reminders()
        elif act == pa:
            self._open_pocket()
        elif act == sa:
            self._open_settings()
        elif act == ba:
            self._open_bubble_style()
        elif act == qa:
            self._quit_app()

    def _add_skin_menu(self, m):
        """🎨 主题 — theme center + presets + user skins (checkable)."""
        import ui_skin
        skin_menu = m.addMenu("🎨 主题")
        skin_menu.addAction("🎨 主题中心…").triggered.connect(self._open_theme_picker)
        skin_menu.addSeparator()
        active = ui_skin.active_id()
        for skin_id, (name, _colors) in ui_skin.all_skins().items():
            act = skin_menu.addAction(name)
            act.setCheckable(True)
            act.setChecked(skin_id == active)
            act.triggered.connect(lambda _checked=False, sid=skin_id: self._switch_skin(sid))
        skin_menu.addSeparator()
        skin_menu.addAction("➕ 自定义皮肤…").triggered.connect(self._add_custom_skin)

    def _open_theme_picker(self):
        from ui_theme_picker import ThemePickerDialog
        dlg = ThemePickerDialog(self)
        dlg.exec_()

    def _switch_skin(self, skin_id):
        import ui_skin
        if ui_skin.set_skin(skin_id):
            # Transient popups cache their stylesheet at build time — close
            # them so the next open reconstructs with the new palette.
            for popup in (self._quick_panel, self._pocket_window, self._today_wage):
                if popup is not None and popup.isVisible():
                    popup.hide()

    def _add_custom_skin(self):
        from ui_skin_dialog import SkinEditorDialog
        dlg = SkinEditorDialog(self)
        if dlg.exec_() and dlg.saved_id:
            self._switch_skin(dlg.saved_id)
            self.show_bubble("新皮肤已换上 ✨", 3000)

    def _open_settings(self):
        d = SettingsDialog(self.config, self)
        if d.exec_():
            self._update_from_settings()

    def _open_bubble_style(self):
        from bubble_style_dialog import BubbleStyleDialog
        dialog = BubbleStyleDialog(self.config.get("bubble_appearance"), self)
        if dialog.exec_() == QDialog.Accepted:
            self.config.set("bubble_appearance", dialog.value())
            self._bubble_window.set_appearance(dialog.value())
            self._position_bubble()

    def _open_wage_settings(self):
        from wage.ui_settings import WageSettingsDialog
        d = WageSettingsDialog(self.wage, self)
        if d.exec_():
            self._schedule_next_wage_wake()
            if self._quick_panel is not None:
                self._quick_panel.refresh()
            if getattr(self, "_today_wage", None) is not None:
                self._today_wage.refresh()

    def _open_today_wage(self):
        from wage.ui_today import TodayWageWindow
        if not hasattr(self, "_today_wage") or self._today_wage is None:
            self._today_wage = TodayWageWindow(self.wage, self)
        self._today_wage.refresh()
        self._today_wage.show_near(self.visible_pet_global_rect(), self.screen())
        if self._quick_panel is not None:
            self._quick_panel.hide()

    def _open_calendar(self):
        from wage.ui_calendar import WorkCalendarDialog
        dialog = WorkCalendarDialog(self.wage, self)
        dialog.exec_()
        if self._quick_panel is not None:
            self._quick_panel.refresh()

    def _reload_character_preview(self, preview_pil_image=None):
        """Live character change during settings dialog.
        If preview_pil_image is given, use it temporarily (no Config write).
        Otherwise reload from Config.
        """
        try:
            if preview_pil_image is not None:
                self.character.preview_image(preview_pil_image)
            else:
                self.character.reload()
            self._resize_to_character()
            self.update()
        except Exception:
            pass

    def _apply_character_config(self):
        """Apply character config from Config to renderer."""
        import logging
        _log = logging.getLogger("pet.window.character")
        mode = self.config.get("character_mode", "single")
        _log.info("_apply_character_config mode=%s", mode)
        if mode == "dynamic_pack":
            self._load_dynamic_renderer()
        else:
            # Switch away from dynamic
            if self.dynamic_renderer:
                old = self.dynamic_renderer; old.stop()
                try: old.frame_changed.disconnect(self.update)
                except (TypeError, RuntimeError): pass
                old.setParent(None); old.deleteLater()
                self.dynamic_renderer = None
            self.character.reload()
        self._set_character_scale(float(self.config.get("pet_scale", 3)))

    def preview_dynamic_character(self, char_id):
        """Temporarily preview a dynamic character without writing Config."""
        import logging
        from character_v4.renderer import DynamicPackRenderer
        from character_v4.registry import CharacterRegistry
        from paths import ASSETS_DIR, DATA_DIR
        _log = logging.getLogger("pet.window.preview")
        registry = CharacterRegistry(ASSETS_DIR, DATA_DIR)
        entry = registry.resolve(char_id)
        if not entry or not entry.pack_root:
            _log.warning("Cannot resolve character: %s", char_id)
            return
        old_renderer = self.dynamic_renderer
        old_mode = self.config.get("character_mode")
        old_id = self.config.get("selected_character_id")
        try:
            renderer = DynamicPackRenderer(entry.pack_root, scale=self.config.get("pet_scale", 3), parent=self)
            if renderer.load():
                if old_renderer:
                    old_renderer.stop()
                    try: old_renderer.frame_changed.disconnect(self.update)
                    except (TypeError, RuntimeError): pass
                    old_renderer.setParent(None); old_renderer.deleteLater()
                self.dynamic_renderer = renderer
                renderer.frame_changed.connect(self.update)
                self._resize_to_character()
                _log.info("Preview character loaded: %s", entry.display_name)
            else:
                _log.warning("Failed to load character: %s", char_id)
        except Exception:
            _log.exception("Preview character failed")
            self.dynamic_renderer = old_renderer

    def restore_character_preview(self):
        """Restore the original character from Config."""
        self._apply_character_config()

    def _update_from_settings(self):
        self.tray_icon.setToolTip(f"{self.config.pet_name} — 桌面助手")
        was_visible = self.isVisible()
        old_pos = self.pos()
        flags = Qt.FramelessWindowHint | Qt.Tool
        if self.config.get("always_on_top", True):
            flags |= Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        # setWindowFlags() hides a native top-level widget. Preserve the
        # user's current visibility and position when applying settings.
        self.move(old_pos)
        if was_visible:
            self.show()
            self.raise_()
        self.character.set_scale(float(self.config.get("pet_scale", 3)))
        self.character.reload()
        self._resize_to_character()
        self._apply_animation_speed()

        self._bubble_window.set_appearance(self.config.get("bubble_appearance"))
        self._position_bubble()

    def _update_scale_preview(self, scale):
        self._scale_debug("settings_preview", old=float(self.config.get("pet_scale", 3)), new=float(scale))
        self._set_character_scale(float(scale))

    def _animation_speed(self) -> float:
        """Animation playback multiplier from config (0.25~4.0)."""
        try:
            return max(0.25, min(4.0, float(self.config.get("animation_speed", 1.0) or 1.0)))
        except (TypeError, ValueError):
            return 1.0

    def _apply_animation_speed(self):
        """Push the configured speed to whichever renderer is active."""
        factor = self._animation_speed()
        if self.dynamic_renderer is not None:
            self.dynamic_renderer.set_speed(factor)

    def _scale_debug(self, source, **fields):
        """Optional scaling diagnostics (PET_SCALE_DEBUG=1). Never logs wages."""
        import os
        if os.environ.get("PET_SCALE_DEBUG") != "1":
            return
        w, h = self.character.base_size()
        vpr = self.visible_pet_rect()
        logging.getLogger("pet.scale.debug").info(
            "source=%s cfg_scale=%s char_scale=%s base_size=%dx%d win=%dx%d visible_rect=%dx%d %s",
            source, self.config.get("pet_scale"), self.character.scale,
            w, h, self.width(), self.height(), vpr.width(), vpr.height(),
            " ".join(f"{k}={v}" for k, v in fields.items()))

    def _change_scale(self, delta):
        current = float(self.config.get("pet_scale", 3))
        ns = max(1.0, min(6.0, round(current + delta, 2)))
        self._set_character_scale(ns, persist=True)
        self._scale_debug("wheel_change", delta=delta, old=current, new=ns)

    def _pil_to_qimage(self, pi):
        if pi.mode != "RGBA":
            pi = pi.convert("RGBA")
        data = pi.tobytes("raw", "RGBA")
        return QImage(data, pi.width, pi.height, QImage.Format_RGBA8888)

    # ── Bug4: attached panels follow the pet ───────────────────────────────
    def moveEvent(self, event):
        super().moveEvent(event)
        self._reposition_attached_panels()
        self._position_bubble()

    def _reposition_attached_panels(self, reposition_quick=None, reposition_pocket=None):
        if reposition_quick is None:
            reposition_quick = (self._quick_panel is not None
                                and self._quick_panel.isVisible())
        if reposition_pocket is None:
            reposition_pocket = (self._pocket_window is not None
                                  and self._pocket_window.isVisible())
        reposition_today = (getattr(self, '_today_wage', None) is not None
                            and self._today_wage.isVisible())
        # Never dereference a panel that doesn't exist yet.
        reposition_quick = reposition_quick and self._quick_panel is not None
        reposition_pocket = reposition_pocket and self._pocket_window is not None
        if not reposition_quick and not reposition_pocket and not reposition_today:
            return
        # Anchor panels to the VISIBLE character pixels, not the transparent
        # PetWindow rectangle, so the 8px gap is measured from the sprite edge.
        geo = self.visible_pet_global_rect()
        if reposition_quick:
            self._quick_panel.move_near(geo, live=True)
        if reposition_pocket:
            self._pocket_window.move_near(geo, live=True)
        if reposition_today:
            self._today_wage.move_near(self.visible_pet_global_rect(), screen=self.screen(), live=True)

    def _quit_app(self):
        self._topmost_controller.stop()
        if self._shell_watcher:
            self._shell_watcher.stop()
        if self._quick_panel is not None:
            self._quick_panel.close()
        if self._pocket_window is not None:
            self._pocket_window.close()
        if getattr(self, "_today_wage", None) is not None:
            self._today_wage.close()
        self.file_watch.stop_all()
        self._bubble_hide()
        if self._bubble_window is not None:
            self._bubble_window.close()
        self.tray_icon.hide()
        QApplication.quit()


def main():
    import logging
    _mlog = logging.getLogger("pet.main")
    app = QApplication(sys.argv)
    app.setApplicationName("Desktop Pet")
    app.setQuitOnLastWindowClosed(False)
    app.setFont(theme.font())
    from paths import app_icon_file
    _icon_file = app_icon_file()
    if _icon_file:
        app.setWindowIcon(QIcon(str(_icon_file)))  # Alt-Tab / taskbar group icon
    import ui_skin
    ui_skin.initialize()          # persist-active skin → theme/tokens globals
    app.setStyleSheet(theme.app_qss())
    config = Config()
    _mlog.info("config loaded, mode=%s", config.get("character_mode"))
    window = PetWindow(config)
    _mlog.info("PetWindow created")
    window.show()
    _mlog.info("PetWindow shown")
    # 诊断：顶层窗口追踪 + 可选自动打开日历（弹窗风暴排查，PET_AUTO_OPEN_CALENDAR=1 触发）
    try:
        import toplevel_trace
        toplevel_trace.install(app)
        if os.environ.get("PET_AUTO_OPEN_CALENDAR") == "1":
            def _diag_open_calendar():
                _mlog.info("diag: auto-opening calendar for storm trace")
                window._open_calendar()
            QTimer.singleShot(6000, _diag_open_calendar)
    except Exception:
        _mlog.exception("diag: toplevel trace install failed")
    if config.get("show_welcome", True):
        QTimer.singleShot(1200, lambda: (
            window.show_bubble("欢迎使用桌面助手\n① 拖文件到角色：临时寄存\n② 单击角色：打开文件口袋\n③ 右键角色：提醒和设置", 10000),
            window.set_state(PetWindow.STATE_TALKING),
            QTimer.singleShot(2000, lambda: window.set_state(PetWindow.STATE_IDLE)),
        ))
        config.set("show_welcome", False)
    return app.exec_()
