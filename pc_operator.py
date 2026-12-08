"""Interactive, user-confirmed Windows desktop operator for MEXI AI Studio."""
from __future__ import annotations

import os
import json
import threading
import urllib.request
import subprocess
import tempfile
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from urllib.parse import urlparse

import desktop_control as pc


def open_control_panel(parent, status, project=None, model=None):
    win = tk.Toplevel(parent)
    win.title("MEXI AI — Полное управление ПК")
    win.geometry("760x760")
    win.minsize(650, 620)
    win.transient(parent)

    ttk.Label(win, text="MEXI AI — Desktop Operator",
              font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=14, pady=(12, 2))
    ttk.Label(win, text="Экран • мышь • клавиатура • приложения • команды • файлы").pack(
        anchor="w", padx=14, pady=(0, 10))

    def action(title, fn):
        if not messagebox.askyesno("Подтверждение действия", title + "\n\nВыполнить это действие на компьютере?", parent=win):
            return
        try:
            result = fn()
            status.config(text="Выполнено: " + title)
            if result:
                messagebox.showinfo("MEXI AI", str(result), parent=win)
        except Exception as exc:
            messagebox.showerror("MEXI AI — ошибка", str(exc), parent=win)

    planner = ttk.LabelFrame(win, text="AI Operator — задача обычным языком", padding=8)
    planner.pack(fill="x", padx=12, pady=5)
    ttk.Label(planner, text="MEXI AI составит план действий. Модель не выполняет команды напрямую: разрешён только список безопасных действий.").pack(anchor="w")
    task = tk.StringVar()
    ttk.Entry(planner, textvariable=task).pack(fill="x", pady=4)
    plan_button = ttk.Button(planner, text="Составить план")
    plan_button.pack(anchor="e")

    def execute_plan(actions):
        if not messagebox.askyesno("Подтверждение плана", "MEXI AI предлагает выполнить действия:\n\n" + "\\n".join(f"{i+1}. {a}" for i, a in enumerate(actions)) + "\\n\\nВыполнить план?", parent=win):
            return
        for item in actions:
            kind = item["type"]
            if kind == "open_app": pc.launch_app(item["app"])
            elif kind == "open_url": pc.open_url(item["url"])
            elif kind == "type_text": pc.type_text(item["text"])
            elif kind == "hotkey": pc.press_hotkey(*item["keys"])
            elif kind == "click": pc.mouse_click(item["x"], item["y"], item.get("button", "left"))
            elif kind == "move": pc.mouse_move(item["x"], item["y"])
            elif kind == "scroll": pc.scroll(item["amount"])
        status.config(text=f"AI Operator: выполнено действий — {len(actions)}")

    def build_plan():
        prompt = task.get().strip()
        if not prompt:
            messagebox.showinfo("AI Operator", "Опиши, что нужно сделать.", parent=win)
            return
        chosen = model() if callable(model) else model
        if not chosen:
            messagebox.showerror("AI Operator", "Сначала выбери локальную модель Ollama в главном окне.", parent=win)
            return
        plan_button.config(state="disabled")
        status.config(text="AI Operator: составление плана…")
        def worker():
            try:
                schema = {"actions": [{"type": "open_app|open_url|type_text|hotkey|click|move|scroll"}]}
                system = ("You are MEXI AI desktop task planner. Return ONLY JSON object with actions array. "
                          "Allowed actions: open_app with app one of notepad, calculator, task_manager, file_explorer; "
                          "open_url with full http/https url; type_text with text; hotkey with keys array using only ctrl,alt,shift,win,tab,enter,esc,space,backspace,delete,home,end,up,down,left,right,c,v,x,s,a,z,y,f,w,n,t; "
                          "click with integer x,y and optional button left/right/middle; move with integer x,y; scroll with integer amount -20..20. "
                          "Never produce shell, PowerShell, CMD, file deletion, privilege escalation, passwords, credential handling, or hidden actions. "
                          "Do not invent coordinates; use click/move only when user supplied coordinates. Max 8 actions. If task needs unsupported action return empty actions.")
                body = json.dumps({"model": chosen, "stream": False, "think": False,
                                   "messages": [{"role":"system","content":system},{"role":"user","content":prompt}],
                                   "format":"json","options":{"num_ctx":4096,"num_predict":1200}}, ensure_ascii=False).encode("utf-8")
                req = urllib.request.Request("http://127.0.0.1:11434/api/chat", body, {"Content-Type":"application/json"})
                with urllib.request.urlopen(req, timeout=180) as response:
                    payload = json.load(response)
                raw = payload.get("message", {}).get("content", "")
                data = json.loads(raw)
                actions = data.get("actions")
                if not isinstance(actions, list) or not 1 <= len(actions) <= 8:
                    raise ValueError("Модель не предложила допустимый план (1–8 действий).")
                allowed_apps = {"notepad", "calculator", "task_manager", "file_explorer"}
                allowed_keys = {"ctrl","alt","shift","win","tab","enter","esc","space","backspace","delete","home","end","up","down","left","right","c","v","x","s","a","z","y","f","w","n","t"}
                for a in actions:
                    if not isinstance(a, dict): raise ValueError("Некорректное действие в плане.")
                    k = a.get("type")
                    if k == "open_app" and a.get("app") not in allowed_apps: raise ValueError("Приложение не входит в список разрешённых.")
                    elif k == "open_url":
                        from urllib.parse import urlparse
                        u = urlparse(a.get("url", ""))
                        if u.scheme not in {"http","https"} or not u.hostname or u.username or u.password: raise ValueError("Модель предложила недопустимый URL.")
                    elif k == "type_text" and isinstance(a.get("text"), str) and 0 < len(a["text"]) <= 2000: pass
                    elif k == "hotkey" and isinstance(a.get("keys"), list) and 1 <= len(a["keys"]) <= 4 and all(x in allowed_keys for x in a["keys"]): pass
                    elif k in {"click","move"} and type(a.get("x")) is int and type(a.get("y")) is int and 0 <= a["x"] < 10000 and 0 <= a["y"] < 10000: pass
                    elif k == "scroll" and type(a.get("amount")) is int and -20 <= a["amount"] <= 20 and a["amount"] != 0: pass
                    else: raise ValueError("Модель предложила неизвестное или некорректное действие: " + str(k))
                labels = []
                for a in actions:
                    k=a["type"]
                    labels.append({"open_app":"Открыть "+a["app"],"open_url":"Открыть "+a["url"],"type_text":"Ввести текст: "+a["text"][:80],"hotkey":"Клавиши: "+"+".join(a["keys"]),"click":f"Клик ({a['x']}, {a['y']})","move":f"Переместить мышь ({a['x']}, {a['y']})","scroll":f"Прокрутка {a['amount']}"}[k])
                win.after(0, lambda: (plan_button.config(state="normal"), execute_plan(actions)))
            except Exception as exc:
                win.after(0, lambda e=str(exc): (plan_button.config(state="normal"), status.config(text="AI Operator: ошибка"), messagebox.showerror("AI Operator", e, parent=win)))
        threading.Thread(target=worker, daemon=True).start()
    plan_button.config(command=build_plan)

    apps = ttk.LabelFrame(win, text="Приложения и Windows", padding=8)
    apps.pack(fill="x", padx=12, pady=5)
    for label, fn in [
        ("Проводник", lambda: pc.launch_app("file_explorer")),
        ("Папка проекта", lambda: pc.launch_app("file_explorer", project) if project else (_ for _ in ()).throw(ValueError("Сначала открой проект"))),
        ("Блокнот", lambda: pc.launch_app("notepad")),
        ("Калькулятор", lambda: pc.launch_app("calculator")),
        ("Диспетчер задач", lambda: pc.launch_app("task_manager")),
        ("Настройки", lambda: pc.open_settings()),
    ]:
        ttk.Button(apps, text=label, command=lambda t=label, f=fn: action("Открыть " + t, f)).pack(side="left", padx=3, pady=3)

    screen = ttk.LabelFrame(win, text="Экран компьютера", padding=8)
    screen.pack(fill="both", expand=True, padx=12, pady=5)
    preview = ttk.Label(screen, text="Нажми «Снимок экрана», чтобы посмотреть текущий экран")
    preview.pack(fill="both", expand=True)

    def capture():
        try:
            import pyautogui
            from PIL import ImageTk
        except ImportError as exc:
            raise RuntimeError("Для снимков экрана установи зависимости: python -m pip install pyautogui pillow") from exc
        image = pyautogui.screenshot()
        image.thumbnail((720, 340))
        photo = ImageTk.PhotoImage(image)
        preview.configure(image=photo, text="")
        preview.image = photo
        return f"Снимок экрана получен: {image.width} × {image.height}"

    ttk.Button(screen, text="Снимок экрана", command=lambda: action("Сделать снимок экрана", capture)).pack(anchor="e", pady=4)

    mouse = ttk.LabelFrame(win, text="Мышь", padding=8)
    mouse.pack(fill="x", padx=12, pady=5)
    x = tk.StringVar(value="500")
    y = tk.StringVar(value="400")
    ttk.Label(mouse, text="X").pack(side="left")
    ttk.Entry(mouse, textvariable=x, width=7).pack(side="left", padx=3)
    ttk.Label(mouse, text="Y").pack(side="left")
    ttk.Entry(mouse, textvariable=y, width=7).pack(side="left", padx=3)

    def click():
        return pc.mouse_click(int(x.get()), int(y.get()))
    ttk.Button(mouse, text="Левый клик", command=lambda: action(f"Клик мышью в точке ({x.get()}, {y.get()})", click)).pack(side="left", padx=4)
    ttk.Button(mouse, text="Переместить", command=lambda: action(f"Переместить мышь в ({x.get()}, {y.get()})", lambda: pc.mouse_move(int(x.get()), int(y.get())))).pack(side="left", padx=4)
    ttk.Button(mouse, text="Правый клик", command=lambda: action(f"Правый клик в точке ({x.get()}, {y.get()})", lambda: pc.mouse_click(int(x.get()), int(y.get()), "right"))).pack(side="left", padx=4)
    ttk.Button(mouse, text="Прокрутка вниз", command=lambda: action("Прокрутить страницу вниз", lambda: pc.scroll(-5))).pack(side="left", padx=4)

    keyboard = ttk.LabelFrame(win, text="Клавиатура", padding=8)
    keyboard.pack(fill="x", padx=12, pady=5)
    text_input = tk.StringVar()
    ttk.Entry(keyboard, textvariable=text_input).pack(side="left", fill="x", expand=True, padx=(0, 5))
    ttk.Button(keyboard, text="Ввести текст", command=lambda: action("Ввести текст в активное окно", lambda: pc.type_text(text_input.get()))).pack(side="left")
    hotkeys = ttk.Frame(keyboard)
    hotkeys.pack(fill="x", pady=(6, 0))
    for label, keys in [("Alt+Tab", ("alt", "tab")), ("Ctrl+C", ("ctrl", "c")), ("Ctrl+V", ("ctrl", "v")), ("Ctrl+S", ("ctrl", "s")), ("Enter", ("enter",)), ("Esc", ("esc",))]:
        ttk.Button(hotkeys, text=label, command=lambda l=label, k=keys: action("Нажать " + l, lambda: pc.press_hotkey(*k))).pack(side="left", padx=2)

    commands = ttk.LabelFrame(win, text="Команда Windows (PowerShell)", padding=8)
    commands.pack(fill="x", padx=12, pady=5)
    ttk.Label(commands, text="Команда выполняется от текущего пользователя, без повышения прав. Проверь текст перед запуском.").pack(anchor="w")
    command = tk.Text(commands, height=3, wrap="word")
    command.pack(fill="x", pady=4)

    def run_command():
        value = command.get("1.0", "end").strip()
        if not value:
            raise ValueError("Введите команду.")
        if len(value) > 4000:
            raise ValueError("Команда слишком длинная (максимум 4000 символов).")
        if not messagebox.askyesno("Проверка команды", "Будет выполнена эта команда без прав администратора:\n\n" + value + "\n\nПродолжить?", parent=win):
            return
        try:
            result = subprocess.run(
                ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", value],
                cwd=str(project) if project and Path(project).is_dir() else None,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            output = (result.stdout or "") + (result.stderr or "")
            if len(output) > 12000:
                output = output[:12000] + "\n...[вывод обрезан]"
            messagebox.showinfo("Результат команды", f"Exit code: {result.returncode}\n\n{output or '(нет вывода)'}", parent=win)
            status.config(text=f"PowerShell завершён: exit {result.returncode}")
        except subprocess.TimeoutExpired:
            raise RuntimeError("Команда превысила лимит 120 секунд.")
    ttk.Button(commands, text="Проверить и выполнить команду", command=run_command).pack(anchor="e")

    ttk.Label(win, text="Действия не выполняются в фоне. Снимки, клики, ввод и команды требуют отдельного подтверждения.",
              foreground="#888888").pack(anchor="w", padx=14, pady=7)
    return win
