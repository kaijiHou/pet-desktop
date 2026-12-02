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

POSE_PROMPT = """【角色锁定】参考图中的3D奶龙：蛋黄亮黄色圆润身体，奶白色大圆肚皮，大而圆的深绿色眼睛带高光，粉色腮红，短手短脚，光滑黏土质感的3D渲染。保持脸型、眼睛比例、配色、体型与参考图完全一致，不增减任何部件（不要头凸起、不要角、不要道具）。
【画面】全身完整入画，单只角色，居中构图，角色占画面 70%~80%，四周留白，不贴边、不出画、不裁切。
【姿势】例句——侧面朝画面右侧奔跑，身体前倾15度，一条腿抬起离地，双臂前后摆动，张嘴开心笑。（每张只换这一句，参考姿势清单）
【风格】3D动画电影质感，皮克斯/C4D渲染，柔和的三点影棚布光，轻微体积光，材质细腻带高光；不要描边、不要平面化、不要像素化。
【背景】纯白色 #FFFFFF，绝对干净：无纹理、无噪点、无颗粒、无杂色、无阴影、无地面、无渐变、无道具、无文字。
【画质】高清细节，边缘干净锐利，sRGB。
【负面词】2D, 平面, 描边, 线稿, 多个角色, 多头多手, 角色贴边, 裁切, 阴影, 地面, 反光地板, 纹理, 噪点, 颗粒, 杂色, 渐变背景, 文字, 水印, 贴纸白边, 模糊, 低分辨率"""

POSE_LIST = """待机 idle ×6：正面站立微笑 / 嘴角轻抿 / 微微歪头 / 闭眼浅笑 / 抬眼期待——幅度都很小
跑步 running ×8：侧面朝右，8 帧循环：身体前倾、双腿交替抬高、双臂前后摆、幅度由小到大再由大到小
挥手 waving ×4：单手举高左右摆动 / 双手举高欢呼 / 双手张开
跳跃 jumping ×5：下蹲蓄力 → 蹬地上升 → 空中张臂 → 下落 → 落地缓冲
沮丧 failed ×8：垂头 / 捂眼 / 含泪 / 张嘴哭 / 叉腰生气 / 握拳 / 大喊
等待 waiting ×6：坐地发呆 / 坐地笑 / 打哈欠 / 打瞌睡 / 趴着睡
其它 review ×6：点赞 / 鞠躬 / 比心 / 托腮思考 / 抱头害羞"""

THEME_AVATAR_PROMPT = """参考图中的3D奶龙的大头特写，正脸居中占满画面，开心微笑露出一点牙齿，大绿眼高光清晰，两侧耳朵形状对称；柔和正面光 + 顶部轮廓光，奶油质感高光；透明背景（抠图用）或纯白背景；3D动画电影质感，无文字无水印，高清边缘干净。
负面词：2D, 描边, 多角色, 裁切, 阴影, 纹理噪点, 文字, 水印。"""

THEME_HERO_PROMPT = """参考图中的3D奶龙站在暖黄色的露营/窗台场景中：蓝天白云、绿色草地、远处山丘与风车、暖色串灯与帐篷一角，一只小猫在旁边睡觉，氛围温馨治愈。
构图：宽幅横构图（16:9），角色偏右侧全身入画，左侧留出约 45% 的柔和浅色留白（用于界面文字），留白区不要放任何物体。
光影：午后暖阳侧逆光、柔和体积光、浅景深。
风格：3D动画电影质感，皮克斯/C4D渲染，无文字无水印。
负面词：文字, 水印, 多角色抢镜, 角色裁切, 噪点, 低分辨率, 2D平面。"""

THEME_POCKET_PROMPT = """参考图中的3D奶龙趴在草地上，头顶停着一只小黄鸟，旁边有小花与草叶；宽幅横构图（约 3:1 超宽），角色占左侧 60%，右侧 40% 是浅色渐变留白用于文字；暖阳侧光、浅景深、3D动画电影质感，无文字无水印。"""

PET_JSON_TEMPLATE = """{
  "id": "my_pet",          // 角色英文 id，与文件夹同名
  "displayName": "显示名",
  "description": "一句话描述",
  "spritesheetPath": "spritesheet.png",
  "spriteVersionNumber": 1   // V1: 1536x1872 = 8列x9行，格 192x208
}"""

# (kind, text) — kind: section/step/body/prompt
CHARACTER_BLOCKS = [
    ("section", "① 需要什么图"),
    ("body",
     "纯白背景的单姿势图，每张 ≥1024px（纯白 #FFFFFF，无纹理噪点阴影，角色居中占 3/4）。\n"
     "刚需 8 类：站立×2、微笑、挥手×2、跳跃、哭/生气、坐或睡；\n"
     "丰富版再加：跑步循环 8 连（统一朝右侧）、大笑、思考、比心、鞠躬、点赞——\n"
     "姿势名写进文件名（如 01_stand_front.png），分配动画行时按名字认。"),
    ("step", "② 生成提示词主模板（每张只换【姿势】一句，垫同一张干净参考图锁角色）"),
    ("prompt", POSE_PROMPT),
    ("step", "③ 附：姿势清单（按行凑动画，命名建议 编号_姿势名.png）"),
    ("prompt", POSE_LIST),
    ("body",
     "垫图即「参考图/角色一致性」功能（MJ 用 --cref 图片 --cw 100）。每张出 2~4 个候选，\n"
     "放大自查：边缘干净、脸完整、没有 AI 手滑加的凸起/道具，不合格的丢弃。"),
    ("section", "④ 放哪里 / 怎么交"),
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
    ("step", "② 生成提示词（头像 / 场景 / 口袋横幅各一条，同样垫干净参考图）"),
    ("prompt", THEME_AVATAR_PROMPT),
    ("prompt", THEME_HERO_PROMPT),
    ("prompt", THEME_POCKET_PROMPT),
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
                elif kind in ("step", "body"):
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
