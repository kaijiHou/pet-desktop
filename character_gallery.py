"""Character Gallery — dialog for selecting and managing character packs."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap, QImage
from PyQt5.QtWidgets import QLabel, QListWidget, QListWidgetItem, QFileDialog, QVBoxLayout, QHBoxLayout
from ui.modern import ModernDialog, ModernConfirmDialog, PrimaryButton, SecondaryButton, DangerButton, InlineBanner, Card, SectionTitle, CharacterPreviewWidget

from character_v4.registry import CharacterRegistry, CharacterEntry

LOGGER = logging.getLogger("pet.character.gallery")


class CharacterGalleryDialog(ModernDialog):
    """Modal dialog for character selection and management."""
    image_imported = pyqtSignal(str)

    def __init__(self, registry: CharacterRegistry, current_id: str, parent=None):
        super().__init__("角色管理", "统一管理动态角色包与单图角色", parent, min_width=560, min_height=520, resizable=True)
        self.registry = registry
        self.current_id = current_id
        self.selected_id = current_id
        self._entries: list[CharacterEntry] = []
        self._build_ui()
        self._load_entries()
        self._select_current()

    def _build_ui(self):
        layout = self.body
        p = ui_skin.palette()
        content = QHBoxLayout(); content.setSpacing(16)
        self.list_card = Card()
        library = QVBoxLayout(self.list_card)
        library.setContentsMargins(16, 16, 16, 16); library.setSpacing(12)
        library_heading = QHBoxLayout()
        library_heading.addWidget(SectionTitle("角色库")); library_heading.addStretch()
        self.count_label = QLabel(); self.count_label.setObjectName("muted")
        library_heading.addWidget(self.count_label); library.addLayout(library_heading)
        self.list_widget = QListWidget()
        self.list_widget.setSpacing(3)
        self.list_widget.setWordWrap(True)
        self.list_widget.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list_widget.setStyleSheet(f"""
            QListWidget {{ background: transparent; border: none; padding: 2px; outline: none; }}
            QListWidget::item {{ padding: 10px 14px; border: 1px solid transparent; border-radius: 10px; color: {p['text']}; }}
            QListWidget::item:hover {{ background: {p['tint_light']}; border-color: {p['border']}; }}
            QListWidget::item:selected {{ background: {p['menu_highlight']}; border-color: {p['accent']}; color: {p['text']}; }}
            QScrollBar:vertical {{ background: transparent; width: 6px; margin: 0; }}
            QScrollBar::handle:vertical {{ background: {p['border']}; border-radius: 3px; min-height: 28px; }}
            QScrollBar::handle:vertical:hover {{ background: {p['accent']}; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
        """)
        self.list_widget.currentItemChanged.connect(self._on_selection_changed)
        library.addWidget(self.list_widget, 1)
        content.addWidget(self.list_card, 2)

        # Preview
        preview_group = Card(); self.preview_card = preview_group
        preview_layout = QVBoxLayout(preview_group); preview_layout.setContentsMargins(16, 13, 16, 13)
        preview_layout.setSpacing(12)
        preview_layout.addWidget(SectionTitle("预览"))
        self.preview_label = CharacterPreviewWidget(self.registry, "", self)
        self.preview_label.setMinimumSize(240, 230); self.preview_label.setMaximumHeight(300)
        preview_layout.addWidget(self.preview_label, 1)
        self.preview_name = QLabel(); self.preview_name.setAlignment(Qt.AlignCenter)
        self.preview_name.setWordWrap(True); self.preview_name.setTextFormat(Qt.PlainText)
        self.preview_name.setStyleSheet("font-size:18px; font-weight:700;")
        preview_layout.addWidget(self.preview_name)
        self.preview_source = QLabel(); self.preview_source.setObjectName("muted")
        self.preview_source.setAlignment(Qt.AlignCenter); preview_layout.addWidget(self.preview_source)
        self.info_label = QLabel("")
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setWordWrap(True); self.info_label.setTextFormat(Qt.PlainText)
        self.info_label.setObjectName("muted")
        self.info_label.setContentsMargins(12, 0, 12, 4)
        self.info_label.setMinimumHeight(64)
        preview_layout.addWidget(self.info_label)
        preview_group.setLayout(preview_layout)
        content.addWidget(preview_group, 3)
        layout.addLayout(content, 1)

        # Buttons
        self.btn_use = PrimaryButton("使用角色")
        self.btn_use.clicked.connect(self._on_use)
        self.btn_import_dynamic = SecondaryButton("导入动态角色包")
        self.btn_import_dynamic.clicked.connect(self._on_import_dynamic)
        self.btn_add_guide = SecondaryButton("📖 怎么新增形象…")
        self.btn_add_guide.clicked.connect(self._open_add_guide)
        self.btn_import_image = SecondaryButton("导入单图")
        self.btn_import_image.clicked.connect(self._on_import_image)
        self.btn_delete = DangerButton("删除")
        self.btn_delete.clicked.connect(self._on_delete)
        self.footer.insertWidget(0, self.btn_add_guide)
        self.footer.insertWidget(1, self.btn_import_dynamic)
        self.footer.insertWidget(1, self.btn_import_image)
        self.footer.insertWidget(2, self.btn_delete)

        self.notice = InlineBanner(); self.notice.hide(); layout.addWidget(self.notice)
        btn_cancel = SecondaryButton("取消"); btn_cancel.clicked.connect(self.reject); self.add_footer(btn_cancel)
        self.add_footer(self.btn_use)

    def _notify(self, text, level="info"):
        self.notice.label.setText(text); self.notice.set_level(level); self.notice.show()

    def _load_entries(self):
        self._entries = self.registry.all()
        self.count_label.setText(f"{len(self._entries)} 个角色")
        self.list_widget.clear()
        for entry in self._entries:
            source_label = {"builtin": "内置", "installed": "已安装", "codex": "Codex 可导入"}.get(entry.source, entry.source)
            if entry.id == self.current_id:
                source_label += " · 正在使用"
            item = QListWidgetItem(f"{entry.display_name}\n{source_label}")
            item.setSizeHint(QSize(0, 68))
            item.setToolTip(entry.description)
            item.setData(Qt.UserRole, entry.id)
            self.list_widget.addItem(item)

    def _select_current(self):
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.UserRole) == self.current_id:
                self.list_widget.setCurrentItem(item)
                return

    def _on_selection_changed(self, current, _previous):
        if current is None:
            return
        char_id = current.data(Qt.UserRole)
        self.selected_id = char_id
        # Update preview
        entry = self.registry.resolve(char_id)
        if entry:
            self.info_label.setText(f"{entry.display_name}\n{entry.description}")
            self._load_preview(entry)

    def _load_preview(self, entry: CharacterEntry):
        if not entry.pack_root:
            return
        try:
            self.preview_label.set_character_id(entry.id)
        except Exception:
            self.info_label.setText("无法加载预览")

    def _on_use(self):
        """Select the current character and close."""
        entry = self.registry.resolve(self.selected_id)
        if entry and entry.source == "codex":
            installed = self.registry.install(entry.pack_root)
            if installed:
                self._load_entries(); self.current_id = self.selected_id = installed.id; self._select_current()
                self._notify("已导入到本机角色库，请再次点击使用", "success")
            else:
                self._notify("角色包无效或导入失败", "warning")
            return
        self.accept()

    def _on_import_dynamic(self):
        """Import a dynamic pack from folder or zip."""
        path, _ = QFileDialog.getOpenFileName(
            self, "选择角色包", "",
            "角色包 (pet.json);;ZIP (*.zip);;所有文件 (*)"
        )
        if not path:
            return
        source = Path(path)
        if source.name == "pet.json":
            source = source.parent
        entry = self.registry.install(source)
        if entry:
            self._load_entries()
            # Select the new entry
            for i in range(self.list_widget.count()):
                item = self.list_widget.item(i)
                if item.data(Qt.UserRole) == entry.id:
                    self.list_widget.setCurrentItem(item)
                    break
            self._notify(f"已导入：{entry.display_name}", "success")
        else:
            self._notify("角色包无效或导入失败", "warning")

    def _on_import_image(self):
        """Import a single image as a character."""
        from paths import DATA_DIR
        path, _ = QFileDialog.getOpenFileName(
            self, "选择角色图片", "",
            "图片 (*.png *.webp *.jpg *.jpeg)"
        )
        if not path:
            return
        try:
            from character_import import SingleCharacterImportService
            importer = SingleCharacterImportService(DATA_DIR)
            stored = importer.import_image(Path(path))
            relative = importer.relative_path(stored)
            self.image_imported.emit(relative)
            self._notify(f"已导入图片：{stored.name}", "success")
        except ValueError as exc:
            self._notify(str(exc), "warning")

    def _on_delete(self):
        """Delete the selected user-installed character."""
        item = self.list_widget.currentItem()
        if not item:
            return
        char_id = item.data(Qt.UserRole)
        entry = self.registry.resolve(char_id)
        if entry and entry.is_builtin:
            self._notify("内置角色不能删除", "warning")
            return
        if entry and entry.source != "installed":
            self._notify("该角色需先导入到本机角色库", "warning")
            return
        if char_id == self.current_id:
            self._notify("当前正在使用的角色不能删除，请先切换角色", "warning")
            return
        confirm = ModernConfirmDialog("删除角色", f"删除角色“{entry.display_name if entry else char_id}”？角色文件将从本应用中移除，此操作不可撤销。", self)
        confirm.confirm_button.setText("删除"); confirm.confirm_button.setObjectName("danger"); confirm.confirm_button.style().unpolish(confirm.confirm_button); confirm.confirm_button.style().polish(confirm.confirm_button)
        if confirm.exec_() != confirm.Accepted:
            return
        self.registry.remove(char_id)
        self._load_entries()
        self._select_current()
        self._notify(f"已删除：{entry.display_name if entry else char_id}", "success")

    def done(self, result):
        self.preview_label.close()
        super().done(result)

    def closeEvent(self, event):
        if hasattr(self, "preview_label"):
            self.preview_label.close()
        super().closeEvent(event)


    def _open_add_guide(self):
        from ui.add_guide_dialog import GuideDialog
        GuideDialog(self).exec_()
