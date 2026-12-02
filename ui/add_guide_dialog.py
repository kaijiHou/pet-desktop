"""In-app guide dialog: what images a new character pack / ui_theme needs,
the generation prompts for those images, and where the files go.

Born from the user's request (2026-12-02): "现在我作为用户我都不知道怎么新加
主题和人物形象" — everything below is the distilled, copy-paste-ready version
of the Nailong pipeline we actually ran (see docs/CHANGES.md 2026-12-01/02).
"""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel,
                             QScrollArea, QVBoxLayout, QWidget)

from ui.modern.dialog import ModernDialog
from ui.modern.buttons import SecondaryButton

POSE_PROMPT = (
    "参考图中的3D小黄龙角色，保持外观、配色、比例与参考图完全一致。\n"
    "【姿势：例——侧面朝画面右侧奔跑，身体前倾，一腿抬起，双臂前后摆动，表情兴奋】\n"
    "全身完整可见，居中构图，角色占画面约四分之三，不贴边不出画。\n"
    "纯白色背景（#FFFFFF），无纹理、无噪点、无杂色、无阴影、无地面、无渐变，\n"
    "3D渲染动画电影质感。\n"
    "负面词：2D，描边，线稿，多个角色，裁切，阴影，地面，纹理，颗粒，文字，水印，贴纸白边"
)

THEME_AVATAR_PROMPT = (
    "参考图中的3D小黄龙角色的大头特写，正脸居中，占满画面，开心表情，\n"
    "透明背景或纯白色背景，3D渲染动画电影质感，无文字无水印。"
)

THEME_HERO_PROMPT = (
    "参考图中的3D小黄龙角色站在暖黄色调的窗台/露营地场景中，窗外阳光和云朵，\n"
    "氛围温馨治愈；宽幅横构图，角色偏右侧，左侧留出大面积柔和留白用于放置文字；\n"
    "3D渲染动画电影质感，无文字无水印。"
)

PET_JSON_TEMPLATE = (
    '{\n'
    '  "id": "my_pet",          // 角色英文 id，与文件夹同名\n'
    '  "displayName": "显示名",\n'
    '  "description": "一句话描述",\n'
    '  "spritesheetPath": "spritesheet.png",\n'
    '  "spriteVersionNumber": 1   // V1: 1536x1872 = 8列x9行，格 192x208\n'
    '}'
)

# (kind, text) — kind: section/step/body/prompt
CHARACTER_BLOCKS = [
    ("section", "① 需要什么图"),
    ("body",
     "纯白背景的单姿势图，每张 ≥1024px（纯白 #FFFFFF，无纹理噪点阴影，角色居中占 3/4）。\n"
     "刚需 8 类：站立×2、微笑、挥手×2、跳跃、哭/生气、坐或睡；\n"
     "丰富版再加：跑步循环 8 连（统一朝右侧）、大笑、思考、比心、鞠躬、点赞——\n"
     "姿势名写进文件名（如 01_stand_front.png），分配动画行时按名字认。"),
    ("step", "② 生成提示词（每张只换【姿势】一句，垫同一张干净参考图锁角色）"),
    ("prompt", POSE_PROMPT),
    ("body",
     "垫图即「参考图/角色一致性」功能（MJ 用 --cref 图片 --cw 100）。每张出 2~4 个候选，\n"
     "放大自查：边缘干净、脸完整、没有 AI 手滑加的凸起/道具，不合格的丢弃。"),
    ("section", "③ 放哪里 / 怎么交"),
    ("body",
     "路径 A（推荐）：图全部丢进 D:\\pet-desktop\\.tmp\\ 下任意目录，在 ZCode 说一声"
     "「装新形象包」——抠图、合成 192×208 八列网格、写 pet.json、装包、换图标全自动。\n"
     "路径 B（自己动手）：data\\characters\\<角色英文id>\\ 放两个文件：\n"
     "  · spritesheet.png —— 八列网格，格 192×208，V1 共 9 行 1536×1872\n"
     "  · pet.json —— 模板：\n"
     + PET_JSON_TEMPLATE.replace("\n", "\n  ") +
     "\n路径 C：图库页点「导入动态角色包」选打包好的 zip。"),
]

THEME_BLOCKS = [
    ("section", "① 需要什么图（四件套，尺寸必须对）"),
    ("body",
     "avatar.png       1254×1254  透明底头像特写（正脸居中占满画面）\n"
     "hero_scene.png   1672×941   场景横幅：角色偏右侧，左侧留大面积柔和留白放文字\n"
     "pocket_banner.png 2172×724  口袋横幅：右侧淡色文字安全区\n"
     "icon_sheet.png   2172×724   图标风格参考（可选，界面图标走文字回退）"),
    ("step", "② 生成提示词（头像 + 场景各一条，同样垫干净参考图）"),
    ("prompt", THEME_AVATAR_PROMPT),
    ("prompt", THEME_HERO_PROMPT),
    ("section", "③ 放哪里 / 怎么调色"),
    ("body",
     "assets\\ui_themes\\<主题英文id>\\ 放四件 PNG（文件名固定如上）。\n"
     "配色两种方式：主题中心点「➕ 自定义皮肤…」调（保存在 data/ui_skins.json），\n"
     "或把整套 zip（带 manifest+sha256 最稳）交给 ZCode——校验、装机、注册、截图验收一条龙。"),
]


class GuideDialog(ModernDialog):
    """Scrollable how-to page for adding character packs / themes."""

    def __init__(self, parent=None):
        super().__init__("新增形象 / 主题指南", "三样东西：需要什么图 · 怎么生成 · 放哪里",
                         parent, min_width=700, min_height=560, resizable=True)
        self.resize(820, 700)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(2, 0, 10, 4)
        layout.setSpacing(8)
        for blocks, heading in ((CHARACTER_BLOCKS, "形象篇：新增一个角色"),
                                (THEME_BLOCKS, "主题篇：新增一套主题")):
            layout.addWidget(self._section_label(heading))
            for kind, text in blocks:
                if kind == "section":
                    layout.addWidget(self._step_label(text))
                elif kind == "step":
                    layout.addWidget(self._body_label(text))
                elif kind == "body":
                    layout.addWidget(self._body_label(text))
                elif kind == "prompt":
                    layout.addWidget(self._prompt_card(text))
        layout.addStretch()
        scroll.setWidget(content)
        self.add_body(scroll)
        note = QLabel("提示：贴纸表/大表格让 AI 画时自带噪点纹理，单图单姿势最稳；"
                      "生成后放大自查边缘和脸再交。")
        note.setObjectName("muted")
        note.setWordWrap(True)
        self.add_body(note)

    def _section_label(self, text):
        lbl = QLabel(text)
        p = __import__("ui_skin").palette()
        lbl.setStyleSheet(f"color:{p['accent']};font-size:17px;font-weight:800;")
        return lbl

    def _step_label(self, text):
        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setStyleSheet("font-weight:700;")
        return lbl

    def _body_label(self, text):
        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        return lbl

    def _prompt_card(self, text):
        card = QFrame()
        card.setObjectName("guidePromptCard")
        from ui_skin import palette
        p = palette()
        card.setStyleSheet(
            f"QFrame#guidePromptCard {{ background: {p['menu_bg']}; "
            f"border: 1px solid {p['border']}; border-radius: 10px; }}")
        v = QVBoxLayout(card)
        v.setContentsMargins(10, 8, 10, 8)
        v.setSpacing(6)
        lbl = QLabel(text)
        lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lbl.setFont(QFont("Consolas", 9))
        lbl.setStyleSheet("color: %s;" % p["text"])
        v.addWidget(lbl)
        row = QHBoxLayout()
        row.addStretch()
        btn = SecondaryButton("复制提示词")
        btn.clicked.connect(lambda: QApplication.clipboard().setText(text))
        row.addWidget(btn)
        v.addLayout(row)
        return card
