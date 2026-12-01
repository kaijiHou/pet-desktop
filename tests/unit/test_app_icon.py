"""App icon preference chain: Nailong pack art → stock app.ico → None."""

import sys
from pathlib import Path

import pytest

import paths


def test_app_icon_prefers_nailong_then_falls_back(tmp_path, monkeypatch):
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "app.ico").write_bytes(b"x")
    monkeypatch.setattr(paths, "ASSETS_DIR", assets)
    assert paths.app_icon_file().name == "app.ico"
    (assets / "nailong.ico").write_bytes(b"x")
    assert paths.app_icon_file().name == "nailong.ico"


def test_app_icon_none_when_no_asset(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "ASSETS_DIR", tmp_path / "missing")
    assert paths.app_icon_file() is None


@pytest.mark.skipif(sys.platform != "win32", reason="real project layout")
def test_real_project_has_icon_asset():
    # 本仓库当前状态：nailong.ico 或 app.ico 至少存在一个
    assert paths.app_icon_file() is not None
