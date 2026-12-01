"""Task Scheduler autostart: XML contract and toggle semantics (no real registration).

Real-machine behavior (probe, non-elevated): schtasks /Create /XML succeeded and
the task survived 60s where the HKCU Run key was deleted within seconds. Those
are recorded in docs/CHANGES.md; here we pin the pure logic so regressions in
the XML shape or status parsing are caught without touching the system.
"""

import sys
from pathlib import Path

import pytest

import autostart

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows task XML")


def test_task_xml_contract():
    xml = autostart._task_xml()
    # Logon trigger scoped to the current user, delayed, non-admin
    assert "<LogonTrigger>" in xml and "PT5S" in xml
    assert "InteractiveToken" in xml and "LeastPrivilege" in xml
    assert "S-1-5" in xml  # real SID of the process owner
    # survives manager-app interference: battery-friendly, no time limit
    assert "<DisallowStartIfOnBatteries>false" in xml
    assert "PT0S" in xml and "IgnoreNew" in xml
    exe, args = autostart._command_parts()
    assert exe.lower().endswith("pythonw.exe") and "main.py" in args


def test_command_parts_match_old_run_key_shape():
    exe, args = autostart._command_parts()
    assert ".venv" in exe and "Scripts" in exe
    assert args.startswith('"') and args.endswith('"')


def test_disabled_status_detection():
    assert autostart._task_disabled("状态: 禁用") is True
    assert autostart._task_disabled("Status: Disabled") is True
    assert autostart._task_disabled("状态: 就绪") is False
    assert autostart._task_disabled("Status: Ready") is False


def test_is_enabled_short_circuits_off_windows(monkeypatch):
    monkeypatch.setattr(autostart.sys, "platform", "linux")
    assert autostart.is_enabled() is False
    assert autostart.set_enabled(True) is False


def test_set_enabled_true_registers_via_schtasks(tmp_path, monkeypatch):
    import paths
    monkeypatch.setattr(paths, "PROJECT_ROOT", Path(tmp_path))
    monkeypatch.setattr(autostart, "_current_user_sid", lambda: "S-1-5-21-test")
    calls = {}

    def fake_run(*args, **kwargs):
        calls["args"] = list(args)
        class _P:
            returncode, stdout, stderr = 0, b"", b""
        return _P()

    monkeypatch.setattr(autostart, "_schtasks", fake_run)
    assert autostart.set_enabled(True) is True
    # the real _schtasks prepends the absolute exe path; the fake sees only flags
    assert "/Create" in calls["args"] and autostart.TASK_NAME in calls["args"]
    xml_file = Path(calls["args"][calls["args"].index("/XML") + 1])
    assert xml_file.exists()
    assert "LogonTrigger" in xml_file.read_text(encoding="utf-16")


def test_set_enabled_false_tolerates_missing_task(monkeypatch):
    def fake_run(*args, **kwargs):
        class _P:
            returncode, stdout = 1, b""
            stderr = b"ERROR: The system cannot find the file specified."
        return _P()

    monkeypatch.setattr(autostart, "_schtasks", fake_run)
    assert autostart.set_enabled(False) is True  # nothing to delete = target state


def test_set_enabled_false_reports_real_failure(monkeypatch):
    def fake_run(*args, **kwargs):
        class _P:
            returncode, stdout, stderr = 1, b"", "拒绝访问".encode("mbcs")
        return _P()

    monkeypatch.setattr(autostart, "_schtasks", fake_run)
    assert autostart.set_enabled(False) is False


def test_reconcile_re_registers_when_task_vanished(monkeypatch):
    cfg = {"autostart_enabled": True}

    class _Cfg:
        def get(self, key, default=None): return cfg.get(key, default)

    monkeypatch.setattr(autostart, "is_enabled", lambda: False)
    done = {}
    monkeypatch.setattr(autostart, "set_enabled", lambda on: done.setdefault("on", on) or True)
    autostart.reconcile_with_config(_Cfg())
    assert done["on"] is True


def test_reconcile_removes_leftover_when_config_off(monkeypatch):
    cfg = {"autostart_enabled": False}

    class _Cfg:
        def get(self, key, default=None): return cfg.get(key, default)

    monkeypatch.setattr(autostart, "is_enabled", lambda: True)
    done = {}
    monkeypatch.setattr(autostart, "set_enabled", lambda on: done.setdefault("on", on) or True)
    autostart.reconcile_with_config(_Cfg())
    assert done["on"] is False


def test_reconcile_noop_when_aligned(monkeypatch):
    class _Cfg:
        def get(self, key, default=None): return False

    monkeypatch.setattr(autostart, "is_enabled", lambda: False)
    monkeypatch.setattr(autostart, "set_enabled",
                        lambda on: pytest.fail("reconcile must stay idle when aligned"))
    autostart.reconcile_with_config(_Cfg())
