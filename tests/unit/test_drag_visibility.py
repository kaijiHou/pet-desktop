"""Drag geometry and missing-run-row regressions; no live services or user data."""
import pytest
from PIL import Image, ImageDraw
from PyQt5.QtCore import QPoint, QSize, QRect, Qt, QEvent, QPointF
from PyQt5.QtGui import QMouseEvent
from PyQt5.QtWidgets import QWidget

from pet_window import PetWindow, clamp_pet_position


@pytest.mark.parametrize('point,areas,expected', [
    ((-500, 100), [(0, 0, 1920, 1040)], (0, 100)),
    ((1900, 1000), [(0, 0, 1920, 1040)], (1720, 840)),
    ((-1200, 100), [(-1920, 0, 1920, 1040), (0, 0, 1920, 1040)], (-1200, 100)),
    ((100, -900), [(0, -1080, 1920, 1080), (0, 0, 1920, 1040)], (100, -900)),
    ((-100, 100), [(-1920, 0, 1920, 1040), (0, 0, 1920, 1040)], (-100, 100)),
    ((700, 100), [(0, 0, 800, 800), (1000, 0, 800, 800)], (600, 100)),
    ((100, 100), [(0, 0, 100, 100)], (0, 0)),
    ((-10, -10), [], (-10, -10)),
])
def test_clamp_real_monitor_regions(point, areas, expected):
    assert clamp_pet_position(QPoint(*point), QSize(200, 200),
                              [QRect(*r) for r in areas]) == QPoint(*expected)


def test_drag_release_and_restart_use_same_bounds(qapp, monkeypatch):
    import pet_window
    class Screen:
        def availableGeometry(self): return QRect(-1000, 0, 1000, 800)
    monkeypatch.setattr(pet_window.QApplication, 'screens', lambda: [Screen()])
    monkeypatch.setattr(pet_window.QApplication, 'primaryScreen', lambda: Screen())
    class Config:
        def __init__(self): self.data = {}
        def get(self, key, default): return self.data.get(key, default)
        def set(self, key, value): self.data[key] = value
    class Window(QWidget):
        mouseMoveEvent = PetWindow.mouseMoveEvent
        mouseReleaseEvent = PetWindow.mouseReleaseEvent
        _clamp_position = PetWindow._clamp_position
        _load_position = PetWindow._load_position
    window = Window()
    window.resize(200, 200)
    window.config = Config()
    window.dynamic_renderer = None
    window._pressing = window._dragging = window._moved = True
    window._press_pos = QPoint(-500, 100)
    window._drag_pos = QPoint(100, 100)
    event = QMouseEvent(QEvent.MouseMove, QPointF(100, 100), QPointF(-3000, 100),
                        Qt.NoButton, Qt.LeftButton, Qt.NoModifier)
    window.mouseMoveEvent(event)
    assert window.pos() == QPoint(-1000, 0)
    window.move(-4000, 100)  # release must repair even a position changed externally
    event = QMouseEvent(QEvent.MouseButtonRelease, QPointF(100, 100),
                        Qt.LeftButton, Qt.NoButton, Qt.NoModifier)
    window.mouseReleaseEvent(event)
    assert window.config.data == {'pet_x': -1000, 'pet_y': 100}
    window.move(0, 0)
    window._load_position()
    assert window.pos() == QPoint(-1000, 100)  # valid negative monitor survives restart


@pytest.mark.parametrize('pack_id,left_is_empty', [('synthetic',True), ('synthetic',False),
                                                ('classic-nailong',True), ('classic-nailong',False)])
def test_empty_run_rows_repaired_in_memory(qapp, tmp_path, pack_id, left_is_empty):
    from character_v4.manifest import CodexPetManifest
    from character_v4.atlas import SpritesheetAtlas
    sheet = Image.new('RGBA', (1536, 1872))
    draw = ImageDraw.Draw(sheet)
    for col in range(8):
        draw.rectangle((col * 192 + 20, 220, col * 192 + 60, 300), fill='orange')
        if not left_is_empty:
            draw.rectangle((col * 192 + 10, 430, col * 192 + 40, 500), fill='blue')
    file = tmp_path / 'sheet.png'
    sheet.save(file)
    original = file.read_bytes()
    manifest = CodexPetManifest(id=pack_id, display_name='Synthetic', spritesheet_path='sheet.png')
    atlas = SpritesheetAtlas(manifest, tmp_path)
    assert atlas.load()
    right = atlas.get_frame('running_r', 0).toImage()
    assert right.pixelColor(150 if pack_id == 'classic-nailong' and left_is_empty else 20, 12).name() == '#ffa500'
    for index in range(8):
        left = atlas.get_frame('running_l', index).toImage()
        if left_is_empty:
            assert left == atlas.get_frame('running_r', index).toImage().mirrored(True, False)
        else:
            assert left.pixelColor(10, 14).name() == '#0000ff'
    assert atlas.frame_count('running') == 6
    assert atlas.get_frame('running', 0).toImage() == atlas.get_frame('running_r', 0).toImage()
    assert file.read_bytes() == original


def test_direction_reverses_before_crossing_original_press_position(qapp):
    class Renderer:
        is_loaded = True
        def __init__(self): self.calls = []
        def play_semantic(self, action): self.calls.append(action)
    class Window(QWidget):
        mousePressEvent = PetWindow.mousePressEvent
        mouseMoveEvent = PetWindow.mouseMoveEvent
        def _clamp_position(self, position): return position
    window = Window()
    window.dynamic_renderer = Renderer()
    window._last_drag_direction = None
    window._dragging = False
    window.mousePressEvent(QMouseEvent(QEvent.MouseButtonPress, QPointF(10, 10), QPointF(100, 100),
                                       Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))
    for x in (200, 400, 360, 355):
        window.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, QPointF(10, 10), QPointF(x, 100),
                                          Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
    assert window.dynamic_renderer.calls == ['drag_right', 'drag_left']


def test_builder_generates_every_required_row(tmp_path):
    from scripts.build_nailong_pack import build
    from character_v4.manifest import CODEX_V1_ROWS
    poses = tmp_path / 'poses'; poses.mkdir()
    pose = Image.new('RGB', (40, 40), 'white')
    ImageDraw.Draw(pose).rectangle((10, 5, 30, 35), fill='orange')
    ImageDraw.Draw(pose).rectangle((10, 10, 14, 20), fill='green')
    pose.save(poses / 'synthetic.png')
    mapping = {name: ['synthetic'] * count for name, (_, count) in CODEX_V1_ROWS.items()
               if name not in ('idle', 'running_l', 'running')}
    out = tmp_path / 'output'
    cfg = {'poses':poses, 'out':out, 'id':'synthetic', 'name':'Synthetic',
           'desc':'Synthetic test only', 'idle_base':'synthetic', 'mapping':mapping}
    build('synthetic', cfg)
    with Image.open(out / 'spritesheet.png') as sheet:
        for row, count in CODEX_V1_ROWS.values():
            for col in range(count):
                assert sheet.crop((col*192, row*208, (col+1)*192, (row+1)*208)).getchannel('A').getbbox()
        original_right = sheet.crop((0, 208, 192, 416))
    cfg.update(out=tmp_path / 'left-source-output', run_source_direction='left')
    build('synthetic', cfg)
    with Image.open(cfg['out'] / 'spritesheet.png') as sheet:
        assert sheet.crop((0, 208, 192, 416)).tobytes() == original_right.transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes()
        assert sheet.crop((0, 416, 192, 624)).tobytes() == original_right.tobytes()
