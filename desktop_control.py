"""Safe, allow-listed desktop actions for MEXI AI Studio.

No arbitrary shell execution, no elevation, no background surveillance.
Every action is initiated explicitly by the user from the control panel.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import urllib.parse
import webbrowser
from pathlib import Path

ALLOWED_APPS = {
    "notepad": ("notepad.exe", "notepad"),
    "calculator": ("calc.exe", "gnome-calculator", "kcalc"),
    "task_manager": ("taskmgr.exe", "gnome-system-monitor"),
    "file_explorer": ("explorer.exe", "thunar", "nautilus"),
}


def open_url(url: str) -> None:
    parsed = urllib.parse.urlparse((url or "").strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Разрешены только полные HTTP/HTTPS адреса.")
    if parsed.username or parsed.password:
        raise ValueError("URL с логином/паролем запрещён.")
    if not webbrowser.open(parsed.geturl(), new=2):
        raise RuntimeError("Не удалось передать адрес браузеру по умолчанию.")


def launch_app(app: str, project: Path | None = None) -> None:
    if app not in ALLOWED_APPS:
        raise ValueError("Это приложение не входит в список разрешённых.")
    if app == "file_explorer" and project is not None:
        target = str(Path(project).resolve())
        if not Path(target).is_dir():
            raise ValueError("Папка проекта больше не существует.")
        if os.name == "nt":
            os.startfile(target)  # type: ignore[attr-defined]
        else:
            opener = shutil.which("xdg-open") or shutil.which("open")
            if not opener:
                raise RuntimeError("Не найден системный файловый менеджер.")
            subprocess.Popen([opener, target], shell=False)
        return

    executable = next((shutil.which(x) for x in ALLOWED_APPS[app] if shutil.which(x)), None)
    if not executable:
        # Windows inbox apps are resolved by Windows when launched by name.
        if os.name == "nt" and app in {"notepad", "calculator", "task_manager", "file_explorer"}:
            executable = ALLOWED_APPS[app][0]
        else:
            raise RuntimeError("Не удалось найти приложение в PATH.")
    subprocess.Popen([executable], shell=False, close_fds=(os.name != "nt"))


def open_settings(page: str = "") -> None:
    if os.name != "nt":
        raise RuntimeError("Быстрые ссылки Windows Settings доступны только в Windows.")
    allowed = {"": "ms-settings:", "display": "ms-settings:display",
               "sound": "ms-settings:sound", "network": "ms-settings:network"}
    if page not in allowed:
        raise ValueError("Раздел настроек не разрешён.")
    os.startfile(allowed[page])  # type: ignore[attr-defined]


def system_info() -> str:
    lines = [
        "MEXI AI — сведения о системе",
        f"ОС: {platform.platform()}",
        f"Архитектура: {platform.machine()}",
        f"Процессоры (логические): {os.cpu_count() or 'неизвестно'}",
        f"Python: {platform.python_version()}",
    ]
    if os.name == "nt":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                total = status.ullTotalPhys / (1024 ** 3)
                free = status.ullAvailPhys / (1024 ** 3)
                lines.append(f"ОЗУ: {total:.1f} ГБ всего, {free:.1f} ГБ свободно")
        except Exception:
            lines.append("ОЗУ: не удалось получить сведения")
    return "\n".join(lines)
