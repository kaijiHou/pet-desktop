"""Boot autostart via Task Scheduler + single-instance guard.

Windows-only helpers; no-ops elsewhere so tests on any platform import fine.

History: autostart used to write the HKCU Run key ("pythonw main.py"), but on
this machine the value was silently deleted within seconds of writing — the
Run key carries a ``LenovoDisabled`` subkey, pointing at Lenovo PC Manager /
its startup manager. A per-user LogonTrigger scheduled task survives where
the Run key died (probed non-elevated on the real machine: registered via
``schtasks /Create /XML`` and still alive at +60s, while the Run key vanished
in seconds). Tasks are registered with InteractiveToken + LeastPrivilege, so
no elevation and no UAC prompt is involved; schtasks runs with
CREATE_NO_WINDOW so toggling from the settings UI never flashes a console.
"""

import logging
import subprocess
import sys
from pathlib import Path

LOGGER = logging.getLogger("pet.autostart")

TASK_NAME = "DesktopPet"
_SCHTASKS = r"C:\Windows\System32\schtasks.exe"  # absolute: never trust PATH
_CREATE_NO_WINDOW = 0x08000000
_SID_CACHE = None

# Mirrors the probe XML verified on the real machine: logon trigger for the
# current user only, 5s delay to dodge the logon disk storm, battery-friendly
# (laptop), never killed by an execution-time limit, exactly one instance.
_TASK_XML = """<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>pet-desktop 桌面助手开机自启（登录后 5 秒拉起；可在设置中关闭）</Description>
  </RegistrationInfo>
  <Triggers>
    <LogonTrigger>
      <Enabled>true</Enabled>
      <UserId>{sid}</UserId>
      <Delay>PT5S</Delay>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>{sid}</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings>
      <StopOnIdleEnd>false</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{exe}</Command>
      <Arguments>{args}</Arguments>
      <WorkingDirectory>{workdir}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"""


def _command_parts() -> tuple[str, str]:
    """(executable, arguments) — same command shape the Run key used."""
    if getattr(sys, "frozen", False):
        return sys.executable, ""
    from paths import PROJECT_ROOT
    pythonw = PROJECT_ROOT / ".venv" / "Scripts" / "pythonw.exe"
    main_py = PROJECT_ROOT / "main.py"
    return str(pythonw), f'"{main_py}"'


def _current_user_sid() -> str:
    """SID of the process owner — the unambiguous UserId for the task XML."""
    global _SID_CACHE
    if _SID_CACHE:
        return _SID_CACHE
    import ctypes
    from ctypes import wintypes

    class _SidAndAttributes(ctypes.Structure):
        _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]

    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    # Explicit prototypes: the current-process pseudo-handle (-1) is truncated
    # when passed through ctypes' default int conversion on x64.
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                          ctypes.POINTER(wintypes.HANDLE)]
    advapi32.GetTokenInformation.argtypes = [wintypes.HANDLE, ctypes.c_int,
                                             ctypes.c_void_p, wintypes.DWORD,
                                             ctypes.POINTER(wintypes.DWORD)]
    advapi32.ConvertSidToStringSidW.argtypes = [ctypes.c_void_p,
                                                ctypes.POINTER(wintypes.LPCWSTR)]
    token = wintypes.HANDLE()
    # TOKEN_QUERY
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), 0x0008,
                                     ctypes.byref(token)):
        raise OSError(ctypes.get_last_error(), "OpenProcessToken failed")
    try:
        size = wintypes.DWORD(0)
        # TOKEN_USER = 1; first call just measures the buffer
        advapi32.GetTokenInformation(token, 1, None, 0, ctypes.byref(size))
        buf = ctypes.create_string_buffer(size.value)
        if not advapi32.GetTokenInformation(token, 1, buf, size.value,
                                            ctypes.byref(size)):
            raise OSError(ctypes.get_last_error(), "GetTokenInformation failed")
        info = ctypes.cast(buf, ctypes.POINTER(_SidAndAttributes)).contents
        string = ctypes.c_wchar_p()
        if not advapi32.ConvertSidToStringSidW(info.Sid, ctypes.byref(string)):
            raise OSError(ctypes.get_last_error(),
                          "ConvertSidToStringSidW failed")
        _SID_CACHE = string.value
        return _SID_CACHE
    finally:
        kernel32.CloseHandle(token)


def _task_xml() -> str:
    from xml.sax.saxutils import escape
    from paths import PROJECT_ROOT
    exe, args = _command_parts()
    sid = _current_user_sid()
    return _TASK_XML.format(sid=escape(sid), exe=escape(exe),
                            args=escape(args), workdir=escape(str(PROJECT_ROOT)))


def _schtasks(*args) -> subprocess.CompletedProcess:
    return subprocess.run([_SCHTASKS, *args], capture_output=True,
                          creationflags=_CREATE_NO_WINDOW, timeout=30)


def _decoded(raw: bytes) -> str:
    # schtasks talks the ANSI codepage on localized Windows (cp936 here)
    return (raw or b"").decode("mbcs", "replace")


def _task_disabled(text: str) -> bool:
    lowered = text.lower()
    return "禁用" in text or "disabled" in lowered


def is_enabled() -> bool:
    if sys.platform != "win32":
        return False
    try:
        proc = _schtasks("/Query", "/TN", TASK_NAME, "/FO", "LIST")
    except (OSError, subprocess.SubprocessError):
        LOGGER.exception("autostart query failed")
        return False
    if proc.returncode != 0:
        return False
    # A manager app can leave the task registered but disabled — that still
    # means the pet will not come up, so report (and reconcile) it as off.
    return not _task_disabled(_decoded(proc.stdout) + _decoded(proc.stderr))


def set_enabled(on: bool) -> bool:
    if sys.platform != "win32":
        return False
    try:
        return _register_task() if on else _delete_task()
    except Exception:
        LOGGER.exception("autostart toggle failed (task scheduler)")
        return False


def _register_task() -> bool:
    from paths import PROJECT_ROOT
    tmp_dir = Path(PROJECT_ROOT) / ".tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    xml_path = tmp_dir / "autostart-task.xml"
    xml_path.write_text(_task_xml(), encoding="utf-16")  # BOM included
    proc = _schtasks("/Create", "/TN", TASK_NAME, "/XML", str(xml_path), "/F")
    if proc.returncode != 0:
        LOGGER.error("autostart register failed rc=%s stderr=%s",
                     proc.returncode, _decoded(proc.stderr).strip())
        return False
    LOGGER.info("autostart enabled (scheduled task %s)", TASK_NAME)
    return True


def _delete_task() -> bool:
    proc = _schtasks("/Delete", "/TN", TASK_NAME, "/F")
    if proc.returncode == 0:
        LOGGER.info("autostart disabled (scheduled task %s removed)", TASK_NAME)
        return True
    stderr = _decoded(proc.stderr)
    if "ERROR: The system cannot find" in stderr or "不存在" in stderr:
        return True  # nothing to remove — target state already reached
    LOGGER.error("autostart delete failed rc=%s stderr=%s",
                 proc.returncode, stderr.strip())
    return False


def reconcile_with_config(config_obj) -> None:
    """Converge the scheduled task with config.autostart_enabled.

    Self-heal in the same spirit as the pet visibility guard: any manager app
    that deletes or disables the task gets undone on the next launch when the
    user asked for autostart; a leftover task is removed when they did not.
    """
    try:
        want = bool(config_obj.get("autostart_enabled", False))
        have = is_enabled()
        if want and not have:
            LOGGER.info("autostart reconcile: task missing/disabled, re-registering (ok=%s)",
                        set_enabled(True))
        elif have and not want:
            LOGGER.info("autostart reconcile: leftover task removed (ok=%s)",
                        set_enabled(False))
    except Exception:
        LOGGER.exception("autostart reconcile failed")


def acquire_single_instance_mutex() -> bool:
    """Create the process-wide mutex; False when another instance holds it.

    Two instances both write data/*.json — the last writer silently wipes
    the other's additions (user-reported favorites loss).
    """
    if sys.platform != "win32":
        return True
    import ctypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW(None, False, "DesktopPet.SingleInstance")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS
