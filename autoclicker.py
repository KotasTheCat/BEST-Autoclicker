import ctypes
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

from pynput import keyboard
from pynput.keyboard import Controller as KeyController, Key
from pynput.mouse import Button, Controller as MouseController

# Константы Win32 для относительного движения мыши (камера в играх)
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040


class AutoClickerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Автокликер и макрос")
        self.root.geometry("455x635")
        self.root.resizable(False, False)

        self.mouse_ctrl = MouseController()
        self.key_ctrl = KeyController()

        self.running = False
        self.capturing_key = False
        self.selected_key_obj = "e"
        self.hotkey_toggle = Key.f6
        self.hotkey_capture = Key.f7

        # Переменные UI
        self.action_var = tk.StringVar(value="Клик мышью")
        self.mouse_btn_var = tk.StringVar(value="Левая (ЛКМ)")

        # Координаты клика
        self.use_click_coords_var = tk.BooleanVar(value=False)
        self.click_x_var = tk.StringVar(value="500")
        self.click_y_var = tk.StringVar(value="500")
        self.return_cursor_var = tk.BooleanVar(value=False)

        # Клавиша
        self.key_display_var = tk.StringVar(value="e")

        # Перемещение курсора A -> B
        self.move_x1_var = tk.StringVar(value="300")
        self.move_y1_var = tk.StringVar(value="300")
        self.move_x2_var = tk.StringVar(value="800")
        self.move_y2_var = tk.StringVar(value="500")
        self.move_duration_ms_var = tk.StringVar(value="300")
        self.move_steps_var = tk.StringVar(value="20")
        self.move_back_var = tk.BooleanVar(value=False)
        self.move_click_enabled_var = tk.BooleanVar(value=False)
        self.move_click_target_var = tk.StringVar(value="В точке B")
        self.move_click_btn_var = tk.StringVar(value="Левая (ЛКМ)")
        self.move_hold_btn_var = tk.StringVar(value="Без удержания")

        # Камера (относительное движение dx, dy)
        self.cam_dx_var = tk.StringVar(value="250")
        self.cam_dy_var = tk.StringVar(value="0")
        self.cam_duration_ms_var = tk.StringVar(value="250")
        self.cam_steps_var = tk.StringVar(value="25")
        self.cam_hold_btn_var = tk.StringVar(value="Без удержания")
        self.cam_return_var = tk.BooleanVar(value=False)
        self.cam_autoclick_var = tk.BooleanVar(value=False)
        self.cam_click_btn_var = tk.StringVar(value="Левая (ЛКМ)")
        self.cam_click_interval_ms_var = tk.StringVar(value="120")

        # Тайминги
        self.repeat_count_var = tk.StringVar(value="1")
        self.interval_var = tk.StringVar(value="100")
        self.post_pause_var = tk.StringVar(value="500")

        self.status_var = tk.StringVar(value="Остановлен (F6 — старт/стоп, F7 — захват точки)")

        self._build_ui()
        self._start_hotkey_listener()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        pad = {"padx": 12, "pady": 6}

        action_frame = ttk.LabelFrame(self.root, text="Действие")
        action_frame.pack(fill="x", **pad)

        ttk.Label(action_frame, text="Тип:").pack(side="left", padx=8, pady=8)
        action_combo = ttk.Combobox(
            action_frame,
            textvariable=self.action_var,
            values=[
                "Клик мышью",
                "Клавиша (1 кнопка)",
                "Движение курсора (A → B)",
                "Камера в игре (dx, dy)",
            ],
            state="readonly",
            width=32,
        )
        action_combo.pack(side="left", padx=6, pady=8)
        action_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_action_ui())

        self.dynamic_container = ttk.Frame(self.root)
        self.dynamic_container.pack(fill="x", padx=12, pady=2)

        # --- Блок 1: Клик мышью ---
        self.mouse_frame = ttk.LabelFrame(self.dynamic_container, text="Настройки клика")

        row_btn = ttk.Frame(self.mouse_frame)
        row_btn.pack(fill="x", padx=8, pady=6)
        ttk.Label(row_btn, text="Кнопка:").pack(side="left")
        ttk.Combobox(
            row_btn,
            textvariable=self.mouse_btn_var,
            values=["Левая (ЛКМ)", "Правая (ПКМ)", "Средняя (СКМ)"],
            state="readonly",
            width=18,
        ).pack(side="left", padx=8)

        ttk.Checkbutton(
            self.mouse_frame,
            text="Кликать в координаты вместо текущей позиции",
            variable=self.use_click_coords_var,
        ).pack(anchor="w", padx=8, pady=2)

        row_xy = ttk.Frame(self.mouse_frame)
        row_xy.pack(fill="x", padx=8, pady=4)
        ttk.Label(row_xy, text="X:").pack(side="left")
        ttk.Entry(row_xy, textvariable=self.click_x_var, width=7).pack(side="left", padx=(2, 10))
        ttk.Label(row_xy, text="Y:").pack(side="left")
        ttk.Entry(row_xy, textvariable=self.click_y_var, width=7).pack(side="left", padx=(2, 10))
        ttk.Button(
            row_xy, text="Взять (F7)", command=lambda: self._capture_coord_countdown("click")
        ).pack(side="left")

        ttk.Checkbutton(
            self.mouse_frame,
            text="Возвращать курсор обратно после клика",
            variable=self.return_cursor_var,
        ).pack(anchor="w", padx=8, pady=(2, 6))

        # --- Блок 2: Клавиша ---
        self.key_frame = ttk.LabelFrame(self.dynamic_container, text="Настройки клавиши")
        ttk.Label(self.key_frame, text="Клавиша:").pack(side="left", padx=8, pady=12)
        ttk.Label(
            self.key_frame,
            textvariable=self.key_display_var,
            font=("Segoe UI", 11, "bold"),
            width=14,
        ).pack(side="left", padx=4)
        self.capture_btn = ttk.Button(
            self.key_frame, text="Назначить", command=self._start_key_capture
        )
        self.capture_btn.pack(side="right", padx=10, pady=10)

        # --- Блок 3: Движение курсора A -> B ---
        self.move_frame = ttk.LabelFrame(self.dynamic_container, text="Движение курсора (A → B)")

        row_a = ttk.Frame(self.move_frame)
        row_a.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Label(row_a, text="Точка A  X1:").pack(side="left")
        ttk.Entry(row_a, textvariable=self.move_x1_var, width=7).pack(side="left", padx=(2, 8))
        ttk.Label(row_a, text="Y1:").pack(side="left")
        ttk.Entry(row_a, textvariable=self.move_y1_var, width=7).pack(side="left", padx=(2, 8))
        ttk.Button(
            row_a, text="Взять A", command=lambda: self._capture_coord_countdown("move_from")
        ).pack(side="left")

        row_b = ttk.Frame(self.move_frame)
        row_b.pack(fill="x", padx=8, pady=4)
        ttk.Label(row_b, text="Точка B  X2:").pack(side="left")
        ttk.Entry(row_b, textvariable=self.move_x2_var, width=7).pack(side="left", padx=(2, 8))
        ttk.Label(row_b, text="Y2:").pack(side="left")
        ttk.Entry(row_b, textvariable=self.move_y2_var, width=7).pack(side="left", padx=(2, 8))
        ttk.Button(
            row_b, text="Взять B", command=lambda: self._capture_coord_countdown("move_to")
        ).pack(side="left")

        row_spd = ttk.Frame(self.move_frame)
        row_spd.pack(fill="x", padx=8, pady=4)
        ttk.Label(row_spd, text="Время (мс):").pack(side="left")
        ttk.Entry(row_spd, textvariable=self.move_duration_ms_var, width=7).pack(side="left", padx=(4, 10))
        ttk.Label(row_spd, text="Шагов:").pack(side="left")
        ttk.Entry(row_spd, textvariable=self.move_steps_var, width=6).pack(side="left", padx=4)

        row_hold = ttk.Frame(self.move_frame)
        row_hold.pack(fill="x", padx=8, pady=2)
        ttk.Label(row_hold, text="Удерживать при движении:").pack(side="left")
        ttk.Combobox(
            row_hold,
            textvariable=self.move_hold_btn_var,
            values=["Без удержания", "Левая (ЛКМ)", "Правая (ПКМ)", "Средняя (СКМ)"],
            state="readonly",
            width=16,
        ).pack(side="left", padx=6)

        ttk.Checkbutton(
            self.move_frame,
            text="Возвращать курсор в точку A после движения",
            variable=self.move_back_var,
        ).pack(anchor="w", padx=8, pady=2)

        row_mclick = ttk.Frame(self.move_frame)
        row_mclick.pack(fill="x", padx=8, pady=(2, 8))
        ttk.Checkbutton(
            row_mclick, text="Кликать", variable=self.move_click_enabled_var
        ).pack(side="left")
        ttk.Combobox(
            row_mclick,
            textvariable=self.move_click_target_var,
            values=["В точке B", "В точке A", "В обеих точках"],
            state="readonly",
            width=14,
        ).pack(side="left", padx=6)
        ttk.Combobox(
            row_mclick,
            textvariable=self.move_click_btn_var,
            values=["Левая (ЛКМ)", "Правая (ПКМ)", "Средняя (СКМ)"],
            state="readonly",
            width=13,
        ).pack(side="left")

        # --- Блок 4: Камера в игре (dx, dy) ---
        self.cam_frame = ttk.LabelFrame(self.dynamic_container, text="Поворот камеры (Windows)")

        row_dxy = ttk.Frame(self.cam_frame)
        row_dxy.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Label(row_dxy, text="Смещение dX:").pack(side="left")
        ttk.Entry(row_dxy, textvariable=self.cam_dx_var, width=8).pack(side="left", padx=(4, 12))
        ttk.Label(row_dxy, text="dY:").pack(side="left")
        ttk.Entry(row_dxy, textvariable=self.cam_dy_var, width=8).pack(side="left", padx=4)

        row_cspd = ttk.Frame(self.cam_frame)
        row_cspd.pack(fill="x", padx=8, pady=4)
        ttk.Label(row_cspd, text="Время (мс):").pack(side="left")
        ttk.Entry(row_cspd, textvariable=self.cam_duration_ms_var, width=7).pack(side="left", padx=(4, 10))
        ttk.Label(row_cspd, text="Шагов:").pack(side="left")
        ttk.Entry(row_cspd, textvariable=self.cam_steps_var, width=6).pack(side="left", padx=4)

        row_chold = ttk.Frame(self.cam_frame)
        row_chold.pack(fill="x", padx=8, pady=4)
        ttk.Label(row_chold, text="Зажать кнопку:").pack(side="left")
        ttk.Combobox(
            row_chold,
            textvariable=self.cam_hold_btn_var,
            values=["Без удержания", "Левая (ЛКМ)", "Правая (ПКМ)", "Средняя (СКМ)"],
            state="readonly",
            width=16,
        ).pack(side="left", padx=6)

        row_cclick = ttk.Frame(self.cam_frame)
        row_cclick.pack(fill="x", padx=8, pady=4)
        ttk.Checkbutton(
            row_cclick, text="Автоклик", variable=self.cam_autoclick_var
        ).pack(side="left")
        ttk.Combobox(
            row_cclick,
            textvariable=self.cam_click_btn_var,
            values=["Левая (ЛКМ)", "Правая (ПКМ)", "Средняя (СКМ)"],
            state="readonly",
            width=14,
        ).pack(side="left", padx=6)
        ttk.Label(row_cclick, text="Интервал (мс):").pack(side="left")
        ttk.Entry(row_cclick, textvariable=self.cam_click_interval_ms_var, width=7).pack(side="left", padx=4)

        ttk.Checkbutton(
            self.cam_frame,
            text="Возвращать камеру обратно (-dX, -dY)",
            variable=self.cam_return_var,
        ).pack(anchor="w", padx=8, pady=(2, 8))

        # Тайминги и паузы
        timing_frame = ttk.LabelFrame(self.root, text="Интервалы и паузы")
        timing_frame.pack(fill="x", **pad)

        row_rep = ttk.Frame(timing_frame)
        row_rep.pack(fill="x", padx=8, pady=(6, 2))
        ttk.Label(row_rep, text="Повторов за цикл:").pack(side="left")
        ttk.Entry(row_rep, textvariable=self.repeat_count_var, width=7).pack(side="left", padx=6)

        row_int = ttk.Frame(timing_frame)
        row_int.pack(fill="x", padx=8, pady=2)
        ttk.Label(row_int, text="Интервал между повторами (мс):").pack(side="left")
        ttk.Entry(row_int, textvariable=self.interval_var, width=8).pack(side="left", padx=6)

        row_pause = ttk.Frame(timing_frame)
        row_pause.pack(fill="x", padx=8, pady=(2, 8))
        ttk.Label(row_pause, text="Пауза после цикла (мс):").pack(side="left")
        ttk.Entry(row_pause, textvariable=self.post_pause_var, width=8).pack(side="left", padx=6)

        self.toggle_btn = ttk.Button(self.root, text="Старт (F6)", command=self.toggle_running)
        self.toggle_btn.pack(fill="x", padx=12, pady=8, ipady=4)

        ttk.Label(
            self.root, textvariable=self.status_var, foreground="#555", wraplength=425
        ).pack(padx=12, pady=2)

        self._update_action_ui()

    def _update_action_ui(self):
        for frame in (self.mouse_frame, self.key_frame, self.move_frame, self.cam_frame):
            frame.pack_forget()

        action = self.action_var.get()
        if action == "Клик мышью":
            self.mouse_frame.pack(fill="x")
        elif action == "Клавиша (1 кнопка)":
            self.key_frame.pack(fill="x")
        elif action == "Движение курсора (A → B)":
            self.move_frame.pack(fill="x")
        else:
            self.cam_frame.pack(fill="x")

    def _format_key(self, key) -> str:
        if hasattr(key, "char") and key.char is not None:
            return key.char
        return str(key).replace("Key.", "")

    def _start_key_capture(self):
        if self.running:
            return
        self.capturing_key = True
        self.key_display_var.set("Нажмите...")
        self.capture_btn.config(state="disabled")

    def _apply_captured_coord(self, target: str, x: int, y: int):
        if target == "click":
            self.click_x_var.set(str(x))
            self.click_y_var.set(str(y))
            self.use_click_coords_var.set(True)
            self.status_var.set(f"Точка клика: {x}, {y}")
        elif target == "move_from":
            self.move_x1_var.set(str(x))
            self.move_y1_var.set(str(y))
            self.status_var.set(f"Точка A: {x}, {y}")
        elif target == "move_to":
            self.move_x2_var.set(str(x))
            self.move_y2_var.set(str(y))
            self.status_var.set(f"Точка B: {x}, {y}")

    def _capture_coord_countdown(self, target: str):
        def worker():
            for sec in (3, 2, 1):
                self.root.after(0, lambda s=sec: self.status_var.set(f"Наведите курсор... {s}"))
                time.sleep(1)
            x, y = self.mouse_ctrl.position
            self.root.after(0, lambda: self._apply_captured_coord(target, int(x), int(y)))

        threading.Thread(target=worker, daemon=True).start()

    def _start_hotkey_listener(self):
        def on_press(key):
            if self.capturing_key:
                if key != self.hotkey_toggle:
                    self.selected_key_obj = key.char if (hasattr(key, "char") and key.char) else key
                name = self._format_key(self.selected_key_obj)
                self.capturing_key = False
                self.root.after(0, lambda n=name: (
                    self.key_display_var.set(n),
                    self.capture_btn.config(state="normal"),
                ))
                return

            if key == self.hotkey_toggle:
                self.root.after(0, self.toggle_running)
            elif key == self.hotkey_capture and self.action_var.get() == "Клик мышью":
                x, y = self.mouse_ctrl.position
                self.root.after(0, lambda: self._apply_captured_coord("click", int(x), int(y)))

        self.listener = keyboard.Listener(on_press=on_press)
        self.listener.daemon = True
        self.listener.start()

    def _get_mouse_button(self, label: str | None = None) -> Button | None:
        choice = label if label is not None else self.mouse_btn_var.get()
        if choice == "Без удержания":
            return None
        if choice.startswith("Правая"):
            return Button.right
        if choice.startswith("Средняя"):
            return Button.middle
        return Button.left

    def _win32_mouse_event(self, flags: int, dx: int = 0, dy: int = 0):
        ctypes.windll.user32.mouse_event(flags, int(dx), int(dy), 0, 0)

    def _set_hold_button(self, btn: Button | None, press: bool):
        if btn is None:
            return
        if btn == Button.left:
            self._win32_mouse_event(MOUSEEVENTF_LEFTDOWN if press else MOUSEEVENTF_LEFTUP)
        elif btn == Button.right:
            self._win32_mouse_event(MOUSEEVENTF_RIGHTDOWN if press else MOUSEEVENTF_RIGHTUP)
        elif btn == Button.middle:
            self._win32_mouse_event(MOUSEEVENTF_MIDDLEDOWN if press else MOUSEEVENTF_MIDDLEUP)

    def _win32_click(self, btn: Button):
        if btn == Button.right:
            down, up = MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP
        elif btn == Button.middle:
            down, up = MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP
        else:
            down, up = MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP
        self._win32_mouse_event(down)
        time.sleep(0.02)
        self._win32_mouse_event(up)

    def _click_at_point(self, x: int, y: int, btn: Button):
        self.mouse_ctrl.position = (x, y)
        time.sleep(0.03)
        self.mouse_ctrl.press(btn)
        time.sleep(0.03)
        self.mouse_ctrl.release(btn)

    def _parse_int(self, val: str, name: str) -> int:
        try:
            return int(float(val.strip().replace(",", ".")))
        except ValueError:
            raise ValueError(f"Некорректное значение для «{name}».")

    def _sleep_interruptible(self, seconds: float):
        end_time = time.monotonic() + max(0.0, seconds)
        while self.running:
            remaining = end_time - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(remaining, 0.05))

    def toggle_running(self):
        if self.running:
            self.running = False
            self.toggle_btn.config(text="Старт (F6)")
            self.status_var.set("Остановлен (F6 — старт/стоп, F7 — захват точки)")
            return

        action = self.action_var.get()
        try:
            repeat_count = self._parse_int(self.repeat_count_var.get(), "Повторов за цикл")
            interval_ms = float(self.interval_var.get().replace(",", "."))
            post_pause_ms = float(self.post_pause_var.get().replace(",", "."))

            if repeat_count < 1:
                raise ValueError("Количество повторов за цикл должно быть >= 1.")
            if interval_ms < 1:
                raise ValueError("Интервал между повторами должен быть >= 1 мс.")
            if post_pause_ms < 0:
                raise ValueError("Пауза после цикла не может быть отрицательной.")

            config = {
                "action": action,
                "repeat_count": repeat_count,
                "interval": interval_ms / 1000.0,
                "post_pause": post_pause_ms / 1000.0,
            }

            if action == "Клик мышью":
                config["button"] = self._get_mouse_button()
                config["use_coords"] = self.use_click_coords_var.get()
                config["return_cursor"] = self.return_cursor_var.get()
                if config["use_coords"]:
                    config["x"] = self._parse_int(self.click_x_var.get(), "X")
                    config["y"] = self._parse_int(self.click_y_var.get(), "Y")
            elif action == "Клавиша (1 кнопка)":
                config["key"] = self.selected_key_obj
            elif action == "Движение курсора (A → B)":
                config["x1"] = self._parse_int(self.move_x1_var.get(), "X1")
                config["y1"] = self._parse_int(self.move_y1_var.get(), "Y1")
                config["x2"] = self._parse_int(self.move_x2_var.get(), "X2")
                config["y2"] = self._parse_int(self.move_y2_var.get(), "Y2")
                duration_ms = float(self.move_duration_ms_var.get().replace(",", "."))
                steps = self._parse_int(self.move_steps_var.get(), "Шагов")
                if duration_ms < 0 or steps < 1:
                    raise ValueError("Время >= 0 мс, шагов >= 1.")
                config["duration"] = duration_ms / 1000.0
                config["steps"] = steps
                config["hold_btn"] = self._get_mouse_button(self.move_hold_btn_var.get())
                config["move_back"] = self.move_back_var.get()
                config["move_click_enabled"] = self.move_click_enabled_var.get()
                config["move_click_target"] = self.move_click_target_var.get()
                config["move_click_btn"] = self._get_mouse_button(self.move_click_btn_var.get())
            else:
                config["dx"] = self._parse_int(self.cam_dx_var.get(), "dX")
                config["dy"] = self._parse_int(self.cam_dy_var.get(), "dY")
                duration_ms = float(self.cam_duration_ms_var.get().replace(",", "."))
                steps = self._parse_int(self.cam_steps_var.get(), "Шагов")
                cam_click_interval_ms = float(self.cam_click_interval_ms_var.get().replace(",", "."))
                if duration_ms < 0 or steps < 1:
                    raise ValueError("Время >= 0 мс, шагов >= 1.")
                if cam_click_interval_ms < 10:
                    raise ValueError("Интервал автоклика камеры должен быть >= 10 мс.")
                config["duration"] = duration_ms / 1000.0
                config["steps"] = steps
                config["hold_btn"] = self._get_mouse_button(self.cam_hold_btn_var.get())
                config["cam_return"] = self.cam_return_var.get()
                config["cam_autoclick"] = self.cam_autoclick_var.get()
                config["cam_click_btn"] = self._get_mouse_button(self.cam_click_btn_var.get())
                config["cam_click_interval"] = cam_click_interval_ms / 1000.0
        except ValueError as exc:
            messagebox.showerror("Ошибка ввода", str(exc))
            return

        self.running = True
        self.toggle_btn.config(text="Стоп (F6)")
        self.status_var.set(f"Работает: {action}... (F6 — стоп)")
        threading.Thread(target=self._run_loop, args=(config,), daemon=True).start()

    def _move_smooth(self, x1: int, y1: int, x2: int, y2: int, duration: float, steps: int):
        self.mouse_ctrl.position = (x1, y1)
        if duration <= 0 or steps == 1:
            self.mouse_ctrl.position = (x2, y2)
            return

        dt = duration / steps
        for i in range(1, steps + 1):
            if not self.running:
                return
            t = i / steps
            self.mouse_ctrl.position = (x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)
            time.sleep(dt)

    def _move_camera_relative(
        self,
        dx: int,
        dy: int,
        duration: float,
        steps: int,
        hold_btn: Button | None,
        autoclick: bool = False,
        click_btn: Button | None = None,
        click_interval: float = 0.12,
    ):
        self._set_hold_button(hold_btn, True)
        next_click = time.monotonic()
        try:
            if duration <= 0 or steps == 1:
                self._win32_mouse_event(MOUSEEVENTF_MOVE, dx, dy)
                if autoclick and click_btn is not None and self.running:
                    self._win32_click(click_btn)
                return

            dt = duration / steps
            prev_x = 0.0
            prev_y = 0.0
            for i in range(1, steps + 1):
                if not self.running:
                    return
                t = i / steps
                cur_x = dx * t
                cur_y = dy * t
                step_dx = int(round(cur_x - prev_x))
                step_dy = int(round(cur_y - prev_y))
                if step_dx or step_dy:
                    self._win32_mouse_event(MOUSEEVENTF_MOVE, step_dx, step_dy)
                prev_x, prev_y = cur_x, cur_y

                if autoclick and click_btn is not None and time.monotonic() >= next_click:
                    self._win32_click(click_btn)
                    next_click = time.monotonic() + click_interval

                time.sleep(dt)
        finally:
            self._set_hold_button(hold_btn, False)

    def _run_loop(self, cfg: dict):
        action = cfg["action"]
        repeat_count = cfg["repeat_count"]
        interval = cfg["interval"]
        post_pause = cfg["post_pause"]

        while self.running:
            for i in range(repeat_count):
                if not self.running:
                    break

                if action == "Клик мышью":
                    old_pos = self.mouse_ctrl.position if cfg["return_cursor"] else None
                    if cfg["use_coords"]:
                        self._click_at_point(cfg["x"], cfg["y"], cfg["button"])
                    else:
                        self.mouse_ctrl.click(cfg["button"])
                    if old_pos is not None:
                        self.mouse_ctrl.position = old_pos

                elif action == "Клавиша (1 кнопка)":
                    k = cfg["key"]
                    self.key_ctrl.press(k)
                    self.key_ctrl.release(k)

                elif action == "Движение курсора (A → B)":
                    hold_btn = cfg["hold_btn"]
                    do_click = cfg["move_click_enabled"]
                    target = cfg["move_click_target"]
                    c_btn = cfg["move_click_btn"]

                    self._set_hold_button(hold_btn, True)
                    try:
                        self._move_smooth(
                            cfg["x1"], cfg["y1"], cfg["x2"], cfg["y2"], cfg["duration"], cfg["steps"]
                        )
                    finally:
                        self._set_hold_button(hold_btn, False)

                    if do_click and self.running and target in ("В точке B", "В обеих точках"):
                        self._click_at_point(cfg["x2"], cfg["y2"], c_btn)

                    if cfg["move_back"] and self.running:
                        self._set_hold_button(hold_btn, True)
                        try:
                            self._move_smooth(
                                cfg["x2"], cfg["y2"], cfg["x1"], cfg["y1"], cfg["duration"], cfg["steps"]
                            )
                        finally:
                            self._set_hold_button(hold_btn, False)

                        if do_click and self.running and target in ("В точке A", "В обеих точках"):
                            self._click_at_point(cfg["x1"], cfg["y1"], c_btn)
                    elif do_click and self.running and target == "В точке A":
                        self._click_at_point(cfg["x1"], cfg["y1"], c_btn)

                else:
                    self._move_camera_relative(
                        cfg["dx"],
                        cfg["dy"],
                        cfg["duration"],
                        cfg["steps"],
                        cfg["hold_btn"],
                        autoclick=cfg["cam_autoclick"],
                        click_btn=cfg["cam_click_btn"],
                        click_interval=cfg["cam_click_interval"],
                    )
                    if cfg["cam_return"] and self.running:
                        self._move_camera_relative(
                            -cfg["dx"],
                            -cfg["dy"],
                            cfg["duration"],
                            cfg["steps"],
                            cfg["hold_btn"],
                            autoclick=cfg["cam_autoclick"],
                            click_btn=cfg["cam_click_btn"],
                            click_interval=cfg["cam_click_interval"],
                        )

                if i < repeat_count - 1:
                    self._sleep_interruptible(interval)

            if self.running and post_pause > 0:
                self._sleep_interruptible(post_pause)

    def _on_close(self):
        self.running = False
        if hasattr(self, "listener"):
            self.listener.stop()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = AutoClickerApp(root)
    root.mainloop()
