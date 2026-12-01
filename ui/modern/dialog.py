from PyQt5.QtCore import Qt, QPoint, QEvent, QRect, QRectF, QVariantAnimation
from PyQt5.QtGui import QColor, QConicalGradient, QPainter, QPainterPath, QPen, QBrush, QRegion
from PyQt5.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget, QApplication
from .tokens import base_qss


def detect_resize_edge(pos, rect, margin):
    """Pure hit-test: which resize edges (if any) does *pos* touch?

    Module-level so tests can exercise all 8 directions without constructing
    a dialog. Returns Qt.Edges() (possibly empty).
    """
    edges = Qt.Edges()
    if margin <= 0 or rect.width() <= 0 or rect.height() <= 0:
        return edges
    if pos.x() <= rect.left() + margin: edges |= Qt.LeftEdge
    if pos.x() >= rect.right() - margin: edges |= Qt.RightEdge
    if pos.y() <= rect.top() + margin: edges |= Qt.TopEdge
    if pos.y() >= rect.bottom() - margin: edges |= Qt.BottomEdge
    return edges


class FlowBorder(QWidget):
    """Animated flowing-gradient ring hugging the dialog card edge.

    Child-widget paint ONLY — KI-26 red line: a translucent *top-level*
    window must never carry a Python paintEvent (IME-reentry crash, traced
    on BubbleWindow); child paint inside the dialog follows the cards.py
    SettingsSwitch precedent. Parented AT CREATION (popup-storm rule),
    mouse-transparent, and masked to the ring band so every animation frame
    repaints the thin band instead of the whole dialog.
    """

    def __init__(self, card):
        super().__init__(card)  # parented at creation, never a floating widget
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)  # keep the center see-through
        self.setStyleSheet("background: transparent; border: none;")
        self._phase = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(360.0)
        self._anim.setDuration(8000)
        self._anim.setLoopCount(-1)
        self._anim.valueChanged.connect(self._set_phase)

    def _set_phase(self, value):
        self._phase = float(value)
        self.update()

    def refit(self):
        card = self.parentWidget()
        if not card:
            return
        self.setGeometry(card.rect())
        self._build_mask()

    def _build_mask(self):
        w, h = max(1, self.width()), max(1, self.height())
        # PyQt5's QRegion has no QPainterPath overload, so the band mask is a
        # rectangular ring. The 20px hole inset keeps the rounded corners
        # inside the masked region — corner paint (~25px from the edge) never
        # falls outside, so no stale corners while the ring flows.
        hole = 20
        self.setMask(QRegion(0, 0, w, h).subtracted(
            QRegion(hole, hole, max(1, w - 2 * hole), max(1, h - 2 * hole))))

    def _gradient(self):
        import ui_skin
        p = ui_skin.palette()
        # Raw skin colors, NOT palette(): resolve_palette contrast-fits the
        # semantic keys toward text-safe near-blacks, which would render the
        # flow ring as gray segments. The calendar cells use the same raw set.
        _, raw = ui_skin.all_skins()[ui_skin.active_id()]
        keys = ("accent", "info", "danger", "warn")
        fallbacks = ("#7C6CF2", "#58B6FF", "#FF6B6B", "#FFC24D")
        colors = []
        for key, fallback in zip(keys, fallbacks):
            color = QColor(raw.get(key) or fallback)
            if not p.get("dark"):
                # keep every segment luminous on light skins — unsaturated
                # dark stops read as a dirty shadow sweeping the card
                color = QColor(ui_skin._tint(color.name(), "#FFFFFF", 0.70))
            colors.append(color)
        grad = QConicalGradient(QRectF(self.rect()).center(), self._phase)
        grad.setStops([(i / len(colors), c) for i, c in enumerate(colors)]
                      + [(1.0, colors[0])])
        return grad

    def showEvent(self, event):
        self.refit()
        self._anim.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self._anim.stop()
        super().hideEvent(event)

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 24 or h < 24:
            return
        grad = self._gradient()
        path = QPainterPath()
        path.addRoundedRect(QRectF(1.0, 1.0, float(w) - 2.0, float(h) - 2.0), 18.0, 18.0)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setOpacity(0.28)
        painter.strokePath(path, QPen(QBrush(grad), 7.0))   # soft glow halo
        painter.setOpacity(1.0)
        painter.strokePath(path, QPen(QBrush(grad), 2.5))   # crisp ring


class ModernDialog(QDialog):
    """Frameless rounded dialog with one shared title bar and footer."""
    def __init__(self, title="", subtitle="", parent=None, *, min_width=520, min_height=0,
                 resizable=False, flow_border=False):
        super().__init__(parent)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumWidth(min_width)
        if min_height: self.setMinimumHeight(min_height)
        self.resizable = bool(resizable)
        self._resize_margin = 7
        self._resize_edges = Qt.Edges()
        self._resize_origin = None
        self._resize_geometry = None
        self._normal_geometry = None
        self.setMouseTracking(True)
        self.setStyleSheet(base_qss())
        outer = QVBoxLayout(self); outer.setContentsMargins(6, 6, 6, 6)
        self.card = QFrame(); self.card.setObjectName("modernCard")
        outer.addWidget(self.card)
        # Flowing border is a child of the card, created after it exists and
        # parented at construction (never a floating widget). Later siblings
        # stack above it; the ring only covers the card's edge band anyway.
        self.flow_border = None
        if flow_border:
            self.flow_border = FlowBorder(self.card)
        root = QVBoxLayout(self.card); root.setContentsMargins(20, 16, 20, 16); root.setSpacing(12)
        self.title_bar = QFrame(); title_layout = QHBoxLayout(self.title_bar); title_layout.setContentsMargins(0, 0, 0, 0)
        title_col = QVBoxLayout(); title_col.setSpacing(2)
        self.title_label = QLabel(title); self.title_label.setObjectName("title"); title_col.addWidget(self.title_label)
        # Parent FIRST, then setVisible — a parentless widget made visible
        # flashes as a white top-level window on Windows (popup-storm bug).
        self.subtitle_label = QLabel(subtitle, self); self.subtitle_label.setObjectName("subtitle"); title_col.addWidget(self.subtitle_label)
        self.subtitle_label.setVisible(bool(subtitle))
        title_layout.addLayout(title_col); title_layout.addStretch()
        title_layout.setSpacing(4)
        self.max_button = QPushButton("□", self); self.max_button.setObjectName("titleButton"); self.max_button.setFixedSize(32, 32)
        self.max_button.setToolTip("最大化")
        title_layout.addWidget(self.max_button)
        self.max_button.setVisible(self.resizable)
        self.max_button.clicked.connect(self._toggle_maximize)
        title_layout.addWidget(self.max_button)
        self.close_button = QPushButton("×"); self.close_button.setObjectName("titleButton"); self.close_button.setProperty("role", "close"); self.close_button.setFixedSize(32, 32); self.close_button.clicked.connect(self.reject); title_layout.addWidget(self.close_button)
        root.addWidget(self.title_bar)
        self.body = QVBoxLayout(); self.body.setSpacing(10); root.addLayout(self.body, 1)
        self.footer = QHBoxLayout(); self.footer.addStretch(); root.addLayout(self.footer)
        self._drag_pos = None
        # 点击空白处自动关闭：页面失活（焦点去了桌面/其他应用）即 reject。
        # 堆叠安全——子弹窗打开时父页面同样失活，但 activeWindow 是子弹窗，
        # 不关；子弹窗关闭后父页面重新激活。offscreen/测试环境可能永不激活，
        # 只有真正激活过一次才允许失活关闭。
        self._activation_seen = False
        self.close_on_blur = True
        self.title_bar.mousePressEvent = self._title_press
        self.title_bar.mouseMoveEvent = self._title_move
        self.title_bar.mouseDoubleClickEvent = self._title_double_click
        self.card.installEventFilter(self)
        self.title_bar.installEventFilter(self)

    def add_body(self, widget): self.body.addWidget(widget)
    def add_footer(self, widget): self.footer.addWidget(widget)

    def changeEvent(self, event):
        """Auto-close when the user clicks blank space (focus → desktop).

        Fires only after the dialog was truly active once, and only when NO
        Qt window took the focus (QApplication.activeWindow() is None) — so
        stacked child dialogs keep their parent open, and clicks on the pet
        or our own panels don't slam the page shut.
        """
        if (event.type() == QEvent.ActivationChange and self.close_on_blur
                and self.isVisible()):
            if self.isActiveWindow():
                self._activation_seen = True
            elif self._activation_seen and QApplication.activeWindow() is None:
                self.reject()
        super().changeEvent(event)

    def _title_press(self, event):
        if event.button() == Qt.LeftButton:
            if self.isMaximized():
                self._toggle_maximize()
                self._drag_pos = QPoint(self.width() // 2, 18)
            else:
                self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def _title_move(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton: self.move(event.globalPos() - self._drag_pos)

    def _title_double_click(self, event):
        if event.button() == Qt.LeftButton and self.resizable:
            self._toggle_maximize()

    def set_resizable(self, value):
        self.resizable = bool(value)
        self.max_button.setVisible(self.resizable)

    def _toggle_maximize(self):
        if not self.resizable:
            return
        if self.isMaximized():
            self.showNormal()
            if self._normal_geometry:
                self.setGeometry(self._normal_geometry)
            self.max_button.setText("□")
            self.max_button.setToolTip("最大化")
        else:
            self._normal_geometry = self.geometry()
            self.showMaximized()
            self.max_button.setText("❐")
            self.max_button.setToolTip("还原")

    def _hit_test(self, pos):
        if not self.resizable:
            return Qt.Edges()
        return detect_resize_edge(pos, self.rect(), self._resize_margin)

    @staticmethod
    def _cursor_for(edges):
        left, right = bool(edges & Qt.LeftEdge), bool(edges & Qt.RightEdge)
        top, bottom = bool(edges & Qt.TopEdge), bool(edges & Qt.BottomEdge)
        if (left and top) or (right and bottom): return Qt.SizeFDiagCursor
        if (right and top) or (left and bottom): return Qt.SizeBDiagCursor
        if left or right: return Qt.SizeHorCursor
        if top or bottom: return Qt.SizeVerCursor
        return Qt.ArrowCursor

    def _resize_from_global(self, global_pos):
        if not self._resize_geometry or not self._resize_edges:
            return
        delta = global_pos - self._resize_origin
        g = QRect(self._resize_geometry)
        if self._resize_edges & Qt.LeftEdge: g.setLeft(g.left() + delta.x())
        if self._resize_edges & Qt.RightEdge: g.setRight(g.right() + delta.x())
        if self._resize_edges & Qt.TopEdge: g.setTop(g.top() + delta.y())
        if self._resize_edges & Qt.BottomEdge: g.setBottom(g.bottom() + delta.y())
        min_w, min_h = self.minimumWidth(), self.minimumHeight()
        if g.width() < min_w:
            if self._resize_edges & Qt.LeftEdge: g.setLeft(g.right() - min_w + 1)
            else: g.setRight(g.left() + min_w - 1)
        if g.height() < min_h:
            if self._resize_edges & Qt.TopEdge: g.setTop(g.bottom() - min_h + 1)
            else: g.setBottom(g.top() + min_h - 1)
        screen = QApplication.screenAt(global_pos) or self.screen()
        if screen:
            avail = screen.availableGeometry()
            g.setWidth(min(g.width(), avail.width()))
            g.setHeight(min(g.height(), avail.height()))
        self.setGeometry(g)

    def eventFilter(self, obj, event):
        if obj is self.card and event.type() == QEvent.Resize and self.flow_border is not None:
            self.flow_border.refit()
        if self.resizable and obj in (self.card, self.title_bar):
            if event.type() == QEvent.MouseMove:
                pos = obj.mapTo(self, event.pos())
                if self._resize_edges:
                    self._resize_from_global(event.globalPos())
                    return True
                self.setCursor(self._cursor_for(self._hit_test(pos)))
            elif event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                edges = self._hit_test(obj.mapTo(self, event.pos()))
                if edges:
                    self._resize_edges = edges
                    self._resize_origin = event.globalPos()
                    self._resize_geometry = self.geometry()
                    return True
            elif event.type() == QEvent.MouseButtonRelease and self._resize_edges:
                self._resize_edges = Qt.Edges(); self._resize_origin = None; self._resize_geometry = None
                return True
        return super().eventFilter(obj, event)


class ModernConfirmDialog(ModernDialog):
    def __init__(self, title, message, parent=None):
        super().__init__(title, parent=parent, min_width=380)
        label = QLabel(message); label.setWordWrap(True); self.add_body(label)
        self.cancel_button = QPushButton("取消"); self.cancel_button.clicked.connect(self.reject)
        self.confirm_button = QPushButton("确定"); self.confirm_button.setObjectName("primary"); self.confirm_button.clicked.connect(self.accept)
        self.add_footer(self.cancel_button); self.add_footer(self.confirm_button)


class ModernTextInputDialog(ModernDialog):
    def __init__(self, title, prompt="", value="", parent=None):
        from PyQt5.QtWidgets import QLineEdit
        super().__init__(title, parent=parent, min_width=380)
        self.input = QLineEdit(value); self.input.setPlaceholderText(prompt); self.add_body(self.input)
        cancel = QPushButton("取消"); cancel.clicked.connect(self.reject); confirm = QPushButton("确定"); confirm.setObjectName("primary"); confirm.clicked.connect(self.accept); self.add_footer(cancel); self.add_footer(confirm)


class ModernTimeDialog(ModernTextInputDialog):
    pass
