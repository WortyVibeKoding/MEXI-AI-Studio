"""Desktop actions used by the MEXI AI operator.

Mouse/keyboard automation is optional and always invoked from an explicit UI action.
No keylogging, persistence, stealth capture, privilege escalation or remote access.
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


def _automation():
    try:
        import pyautogui
    except ImportError as exc:
        raise RuntimeError("Установи управление мышью и клавиатурой: python -m pip install pyautogui pillow pyperclip") from exc
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.08
    return pyautogui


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
            os.startfile(target)
        else:
            opener = shutil.which("xdg-open") or shutil.which("open")
            if not opener:
                raise RuntimeError("Не найден системный файловый менеджер.")
            subprocess.Popen([opener, target], shell=False)
        return
    executable = next((shutil.which(x) for x in ALLOWED_APPS[app] if shutil.which(x)), None)
    if not executable:
        if os.name == "nt":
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
    os.startfile(allowed[page])


def mouse_move(x: int, y: int, duration: float = 0.2) -> None:
    pyautogui = _automation()
    width, height = pyautogui.size()
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError(f"Координаты вне экрана {width}x{height}.")
    if not 0 <= duration <= 3:
        raise ValueError("Длительность перемещения должна быть от 0 до 3 секунд.")
    pyautogui.moveTo(x, y, duration=duration)


def mouse_click(x: int, y: int, button: str = "left") -> None:
    if button not in {"left", "right", "middle"}:
        raise ValueError("Недопустимая кнопка мыши.")
    pyautogui = _automation()
    width, height = pyautogui.size()
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError(f"Координаты вне экрана {width}x{height}.")
    pyautogui.click(x=x, y=y, button=button)


def scroll(amount: int) -> None:
    if not -20 <= amount <= 20 or amount == 0:
        raise ValueError("Прокрутка должна быть от -20 до 20.")
    _automation().scroll(amount)


def type_text(value: str) -> None:
    if not value or len(value) > 5000:
        raise ValueError("Текст должен содержать от 1 до 5000 символов.")
    pyautogui = _automation()
    try:
        import pyperclip
        pyperclip.copy(value)
        pyautogui.hotkey("ctrl", "v")
    except ImportError:
        if not value.isascii():
            raise RuntimeError("Для ввода кириллицы установи pyperclip: python -m pip install pyperclip")
        pyautogui.write(value, interval=0.01)


def press_hotkey(*keys: str) -> None:
    allowed = {"ctrl", "alt", "shift", "win", "tab", "enter", "esc", "space",
               "backspace", "delete", "home", "end", "up", "down", "left", "right",
               "c", "v", "x", "s", "a", "z", "y", "f", "w", "n", "t"}
    if not keys or len(keys) > 4 or any(k not in allowed for k in keys):
        raise ValueError("Комбинация содержит недопустимые клавиши.")
    _automation().hotkey(*keys)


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
