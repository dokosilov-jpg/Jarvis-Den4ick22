# theme.py — J.A.R.V.I.S. modern dark interface
import tkinter as tk
import math
import time

# Premium dark navy palette with restrained cyan accents.
BG_DARK    = "#070B14"
BG_PANEL   = "#111B2D"
BG_CARD    = "#17263D"
BORDER     = "#2B405F"
ACCENT     = "#69E7FF"
ACCENT_DIM = "#397CBA"
TEXT_MAIN  = "#EAF4FF"
TEXT_DIM   = "#91A4BE"
RED        = "#FF647C"
GREEN      = "#5BE0A0"
YELLOW     = "#FFC66D"

FONT_MAIN  = ("Segoe UI", 10)
FONT_TITLE = ("Segoe UI", 25, "bold")
FONT_MONO  = ("Cascadia Mono", 9)
FONT_MONO_S= ("Cascadia Mono", 8)


class ReactorCanvas(tk.Canvas):
    """Пульсирующий реактор — центральный визуальный элемент."""
    def __init__(self, master, size=200, **kw):
        super().__init__(master, width=size, height=size, bg=BG_PANEL,
                         highlightthickness=0, bd=0, **kw)
        self.size = size
        self.center = size // 2
        self.mode = "idle"
        self.pulse = 0.0
        self.rotation = 0.0
        self._draw_static()
        self._animate()

    def set_mode(self, mode):
        self.mode = mode
        self._draw_static()

    def _color_for_mode(self):
        return {
            "idle": ACCENT_DIM, "listening": ACCENT,
            "thinking": YELLOW, "sleeping": RED, "error": RED,
        }.get(self.mode, ACCENT_DIM)

    def _draw_static(self):
        self.delete("static")
        c = self.center
        r = self.size // 2 - 5
        color = self._color_for_mode()
        self.create_oval(c-r, c-r, c+r, c+r,
                         outline="#20334A", width=2, tags="static")
        self.create_oval(c-r+10, c-r+10, c+r-10, c+r-10,
                         outline=color, width=2, tags="static")
        self.create_oval(c-r+25, c-r+25, c+r-25, c+r-25,
                         fill="#0C1728", outline="#2B4962",
                         width=1, tags="static")
        # Тонкие метки по окружности создают вид приборной панели.
        for angle in range(0, 360, 30):
            a = math.radians(angle)
            r1, r2 = r-7, r-13
            self.create_line(c+r1*math.cos(a), c+r1*math.sin(a),
                             c+r2*math.cos(a), c+r2*math.sin(a),
                             fill="#42617E", width=2, tags="static")
        core = 24
        self.create_oval(c-core-5, c-core-5, c+core+5, c+core+5,
                         outline=color, width=1, tags="static")
        self.create_oval(c-core, c-core, c+core, c+core,
                         fill=color, outline="", tags="static")
        self.create_oval(c-core+8, c-core+8, c+core-8, c+core-8,
                         fill="#D8FBFF", outline="", tags="static")
        label = {
            "idle": "STANDBY", "listening": "LISTENING",
            "thinking": "PROCESSING", "sleeping": "SLEEP",
            "error": "FAULT",
        }.get(self.mode, "")
        self.create_text(c, self.size-13, text=label,
                         fill=color, font=("Cascadia Mono", 8, "bold"),
                         tags="static")

    def _animate(self):
        self.pulse += 0.12
        self.rotation += 3
        c = self.center
        base = self.size // 2 - 34
        color = self._color_for_mode()
        self.delete("anim")
        for i in range(3):
            rr = base + i*5 + int(math.sin(self.pulse)*4)
            self.create_oval(c-rr, c-rr, c+rr, c+rr,
                             outline=color if i == 0 else "#1A5260",
                             width=1, tags="anim")
        if self.mode in ("listening", "thinking"):
            orbit = self.size // 2 - 20
            for k in range(3):
                a = math.radians(self.rotation + k*120)
                x, y = c + orbit*math.cos(a), c + orbit*math.sin(a)
                self.create_oval(x-3, y-3, x+3, y+3,
                                 fill=color, outline="", tags="anim")
        self.after(45, self._animate)


def _rounded_rect(canvas, x1, y1, x2, y2, radius=12, **kwargs):
    points = [
        x1+radius, y1, x2-radius, y1, x2, y1, x2, y1+radius,
        x2, y2-radius, x2, y2, x2-radius, y2, x1+radius, y2,
        x1, y2, x1, y2-radius, x1, y1+radius, x1, y1
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=20, **kwargs)


class ModernButton(tk.Frame):
    def __init__(self, master, text, command=None,
                 bg=BG_CARD, hover=ACCENT, fg=TEXT_MAIN,
                 height=40, **kw):
        parent_bg = master.cget("bg") if "bg" in master.keys() else BG_DARK
        super().__init__(master, bg=parent_bg, **kw)
        self.bg, self.hover, self.fg = bg, hover, fg
        self.command = command
        self._enabled = True
        self.canvas = tk.Canvas(self, height=height, bg=parent_bg,
                                highlightthickness=0, bd=0, cursor="hand2")
        self.canvas.pack(fill="both", expand=True)
        self._height = height
        self.canvas.create_text(0, height//2, text=text, fill=fg,
                                font=("Segoe UI", 9, "bold"), tags="text")
        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<Enter>", self._on_enter)
        self.canvas.bind("<Leave>", self._on_leave)
        self.canvas.bind("<Button-1>", self._on_click)

    def _draw(self, fill):
        w = max(2, self.canvas.winfo_width())
        h = self.canvas.winfo_height() or self._height
        self.canvas.delete("bg")
        _rounded_rect(self.canvas, 1, 1, w-1, h-1, 10,
                      fill=fill, outline=BORDER, width=1, tags="bg")
        self.canvas.tag_lower("bg")
        self.canvas.coords("text", w//2, h//2)

    def _on_resize(self, _):
        self._draw(self.bg)

    def _on_enter(self, _):
        if self._enabled:
            self._draw(self.hover)
            self.canvas.itemconfig("text", fill=BG_DARK)

    def _on_leave(self, _):
        if self._enabled:
            self._draw(self.bg)
            self.canvas.itemconfig("text", fill=self.fg)

    def _on_click(self, _):
        if self._enabled and self.command:
            self.command()

    def set_text(self, text):
        self.canvas.itemconfig("text", text=text)

    def set_enabled(self, enabled):
        self._enabled = enabled
        self._draw(self.bg if enabled else "#1B2638")
        self.canvas.itemconfig("text", fill=self.fg if enabled else TEXT_DIM)


class Card(tk.Frame):
    def __init__(self, master, title=None, **kw):
        super().__init__(master, bg=BG_PANEL,
                         highlightbackground="#304967",
                         highlightthickness=1, bd=0, **kw)
        if title:
            hdr = tk.Frame(self, bg=BG_PANEL)
            hdr.pack(fill="x", padx=13, pady=(9, 4))
            tk.Label(hdr, text=title.upper(),
                     font=("Segoe UI", 8, "bold"),
                     fg=ACCENT, bg=BG_PANEL).pack(side="left")
            tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=13)
        self.body = tk.Frame(self, bg=BG_PANEL)
        self.body.pack(fill="both", expand=True, padx=12, pady=9)


class ConsoleLog(tk.Frame):
    COLORS = {"Вы": ACCENT, "Джарвис": GREEN, "Система": YELLOW, "Ошибка": RED}

    def __init__(self, master, **kw):
        super().__init__(master, bg=BG_PANEL, **kw)
        self.text = tk.Text(
            self, bg="#0B1422", fg=TEXT_MAIN, font=FONT_MONO,
            wrap="word", relief="flat", bd=0, padx=12, pady=10,
            insertbackground=ACCENT, selectbackground="#244B61",
            highlightthickness=1, highlightbackground="#1D3047",
            spacing1=3, spacing3=4
        )
        scroll = tk.Scrollbar(self, command=self.text.yview,
                              bg=BG_PANEL, troughcolor=BG_PANEL,
                              activebackground=ACCENT, relief="flat")
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.tag_configure("ts", foreground="#627991")
        for name, color in self.COLORS.items():
            self.text.tag_configure(name, foreground=color)
        self.text.configure(state="disabled")

    def log(self, who, msg):
        ts = time.strftime("%H:%M:%S")
        self.text.configure(state="normal")
        self.text.insert("end", f"{ts}  ", ("ts",))
        self.text.insert("end", f"{who}  ", (who,))
        self.text.insert("end", f"{msg}\n")
        self.text.see("end")
        self.text.configure(state="disabled")


class ClockWidget(tk.Label):
    def __init__(self, master, **kw):
        super().__init__(master, font=("Segoe UI", 19, "bold"),
                         fg=TEXT_MAIN, bg=BG_PANEL, **kw)
        self._tick()

    def _tick(self):
        self.configure(text=time.strftime("%H:%M"))
        self.after(1000, self._tick)


class StatusBar(tk.Frame):
    def __init__(self, master, **kw):
        super().__init__(master, bg="#0E1929", height=30, **kw)
        self.pack_propagate(False)
        self.indicator = tk.Canvas(self, width=12, height=12,
                                   bg="#0E1929", highlightthickness=0)
        self.dot = self.indicator.create_oval(2, 2, 10, 10,
                                              fill=GREEN, outline="")
        self.indicator.pack(side="left", padx=(14, 7))
        self.label = tk.Label(self, text="Система готова",
                              font=("Segoe UI", 8), fg=TEXT_DIM,
                              bg="#0E1929")
        self.label.pack(side="left")
        self.ctx = tk.Label(self, text="DESKTOP",
                            font=("Cascadia Mono", 8),
                            fg=ACCENT, bg="#0E1929")
        self.ctx.pack(side="right", padx=14)

    def set(self, text, color=GREEN):
        self.label.configure(text=text)
        self.indicator.itemconfig(self.dot, fill=color)

    def set_context(self, ctx):
        self.ctx.configure(text=ctx.upper())


class CommandList(tk.Frame):
    def __init__(self, master, on_delete=None, on_edit=None, **kw):
        super().__init__(master, bg=BG_PANEL, **kw)
        self.on_delete = on_delete
        self.on_edit = on_edit

        self.canvas = tk.Canvas(self, bg=BG_PANEL, highlightthickness=0, bd=0)
        self.scroll = tk.Scrollbar(self, command=self.canvas.yview,
                                   bg=BG_PANEL, troughcolor=BG_PANEL,
                                   activebackground=ACCENT, relief="flat")
        self.inner = tk.Frame(self.canvas, bg=BG_PANEL)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(
            scrollregion=self.canvas.bbox("all")))
        self.window = self.canvas.create_window((0, 0), window=self.inner,
                                                 anchor="nw")
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(
            self.window, width=e.width))
        self.scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

    def render(self, apps: dict):
        for w in self.inner.winfo_children():
            w.destroy()
        if not apps:
            tk.Label(self.inner, text="Команд пока нет",
                     font=FONT_MONO, fg=TEXT_DIM,
                     bg=BG_PANEL).pack(anchor="w", pady=5)
            return
        for phrase, cfg in apps.items():
            row = tk.Frame(self.inner, bg=BG_CARD, pady=5, padx=9,
                           highlightthickness=1, highlightbackground="#1D3047",
                           cursor="hand2")
            row.pack(fill="x", pady=3)
            info = cfg.get("type", "app")
            detail = cfg.get("path") or cfg.get("key") or cfg.get("url") or ""
            short = detail if len(detail) < 52 else "…" + detail[-50:]
            lbl = tk.Label(
                row, text=f"  {phrase}   ·   {info.upper()}   {short}",
                font=FONT_MONO, fg=TEXT_MAIN, bg=BG_CARD,
                anchor="w", justify="left"
            )
            lbl.pack(side="left", fill="x", expand=True)
            del_btn = tk.Label(row, text="×", font=("Segoe UI", 15, "bold"),
                               fg=RED, bg=BG_CARD, cursor="hand2")
            del_btn.pack(side="right", padx=(5, 0))
            if self.on_edit:
                row.bind("<Button-1>", lambda e, p=phrase: self.on_edit(p))
                lbl.bind("<Button-1>", lambda e, p=phrase: self.on_edit(p))
            if self.on_delete:
                del_btn.bind("<Button-1>", lambda e, p=phrase: self.on_delete(p))


class MicSelector(tk.Frame):
    def __init__(self, master, on_refresh=None, on_test=None, **kw):
        super().__init__(master, bg=BG_PANEL, **kw)
        self.on_refresh = on_refresh
        self.on_test = on_test

        tk.Label(self, text="Устройство",
                 font=("Segoe UI", 8, "bold"), fg=TEXT_DIM,
                 bg=BG_PANEL).pack(anchor="w", pady=(0, 4))
        self.var = tk.StringVar()
        self.combo = tk.OptionMenu(self, self.var, "— загрузка —")
        self.combo.configure(
            bg=BG_CARD, fg=TEXT_MAIN, font=("Segoe UI", 9),
            activebackground=ACCENT, activeforeground=BG_DARK,
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground=BORDER, anchor="w",
            padx=8, pady=4
        )
        self.combo["menu"].configure(
            bg=BG_CARD, fg=TEXT_MAIN, font=("Segoe UI", 9),
            activebackground=ACCENT, activeforeground=BG_DARK,
            relief="flat"
        )
        self.combo.pack(fill="x", pady=(0, 6))

        row = tk.Frame(self, bg=BG_PANEL)
        row.pack(fill="x")
        tk.Button(
            row, text="↻ Обновить", font=("Segoe UI", 8, "bold"),
            bg=BG_CARD, fg=TEXT_MAIN, relief="flat", bd=0,
            activebackground=ACCENT, activeforeground=BG_DARK,
            cursor="hand2", command=self._refresh, padx=8, pady=4
        ).pack(side="left", padx=(0, 5))
        tk.Button(
            row, text="◉ Проверить", font=("Segoe UI", 8, "bold"),
            bg=BG_CARD, fg=TEXT_MAIN, relief="flat", bd=0,
            activebackground=ACCENT, activeforeground=BG_DARK,
            cursor="hand2", command=self._test, padx=8, pady=4
        ).pack(side="left")

    def set_devices(self, names):
        menu = self.combo["menu"]
        menu.delete(0, "end")
        if not names:
            names = ["— нет устройств —"]
        for name in names:
            menu.add_command(label=name, command=lambda v=name: self.var.set(v))
        if not self.var.get() or self.var.get() not in names:
            self.var.set(names[0])

    def get_selected(self):
        return self.var.get()

    def _refresh(self):
        if self.on_refresh:
            self.on_refresh()

    def _test(self):
        if self.on_test:
            self.on_test(self.get_selected())
