# dialog.py
import tkinter as tk
from tkinter import messagebox, filedialog

from theme import (
    BG_DARK, BG_PANEL, BG_CARD, BORDER, ACCENT, ACCENT_DIM,
    TEXT_MAIN, TEXT_DIM, FONT_MAIN, FONT_MONO,
)


class AddPhraseDialog(tk.Toplevel):
    TYPE_LABELS = [
        ("Приложение", "app",   "Пример: D:\\Games\\Dota 2\\game\\bin\\win64\\dota2.exe"),
        ("Клавиша",    "media", "Клавиши: right, left, space, up, down, playpause"),
        ("Сайт",       "url",   "Пример: https://youtube.com"),
        ("Реплика",    "speak", "Пример: Доброе утро, сэр."),
    ]

    def __init__(self, parent, on_save, initial=None):
        super().__init__(parent)
        self.on_save = on_save
        self.initial = initial or {}

        self.title("Добавить фразу — J.A.R.V.I.S.")
        self.configure(bg=BG_PANEL)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self._center(parent, 580, 500)
        self._build()

    def _center(self, parent, w, h):
        parent.update_idletasks()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        if y < 0:
            y = 20
        self.geometry(f"{w}x{h}+{x}+{y}")

    def _build(self):
        header = tk.Frame(self, bg=BG_DARK, height=54)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(header, text="ДОБАВИТЬ ФРАЗУ",
                 font=("Segoe UI", 14, "bold"),
                 fg=ACCENT, bg=BG_DARK).pack(side="left", padx=16, pady=14)

        close_btn = tk.Label(header, text="✕", font=("Segoe UI", 14),
                             fg=TEXT_DIM, bg=BG_DARK, cursor="hand2")
        close_btn.pack(side="right", padx=16)
        close_btn.bind("<Button-1>", lambda e: self.destroy())

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        body = tk.Frame(self, bg=BG_PANEL)
        body.pack(fill="both", expand=True, padx=18, pady=14)

        self._label(body, "Фраза (что сказать):")
        self.phrase_var = tk.StringVar(value=self.initial.get("phrase", ""))
        self._entry(body, self.phrase_var)

        self._label(body, "Тип действия:")
        self.type_var = tk.StringVar(value=self.initial.get("type", "app"))

        types_row = tk.Frame(body, bg=BG_PANEL)
        types_row.pack(fill="x", pady=(0, 6))
        for label, val, _ in self.TYPE_LABELS:
            tk.Radiobutton(
                types_row, text=label, value=val,
                variable=self.type_var, command=self._update_hint,
                bg=BG_PANEL, fg=TEXT_MAIN, selectcolor=BG_CARD,
                activebackground=BG_PANEL, activeforeground=ACCENT,
                font=FONT_MAIN, highlightthickness=0, bd=0,
            ).pack(side="left", padx=(0, 10))

        self._label(body, "Значение (путь / клавиша / URL / текст):")
        self.value_var = tk.StringVar()
        self._entry(body, self.value_var)

        self.hint = tk.Label(body, text="", font=("Consolas", 9),
                             fg=TEXT_DIM, bg=BG_PANEL, anchor="w", justify="left")
        self.hint.pack(fill="x", pady=(2, 4))

        self.file_btn = tk.Button(
            body, text="📁  Выбрать файл", font=FONT_MAIN,
            bg=BG_CARD, fg=TEXT_MAIN, relief="flat",
            activebackground=ACCENT, activeforeground="black",
            cursor="hand2", command=self._browse_file,
        )

        self._label(body, "Что ответить голосом:")
        self.reply_var = tk.StringVar(value=self.initial.get("reply", ""))
        self._entry(body, self.reply_var)

        footer = tk.Frame(self, bg=BG_DARK, height=58)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)

        tk.Button(footer, text="Отмена", font=FONT_MAIN,
                  bg=BG_CARD, fg=TEXT_MAIN, relief="flat", width=12,
                  activebackground=BORDER, cursor="hand2",
                  command=self.destroy).pack(side="right", padx=(0, 16), pady=12)

        tk.Button(footer, text="💾  СОХРАНИТЬ", font=("Segoe UI", 10, "bold"),
                  bg=ACCENT, fg="black", relief="flat", width=16,
                  activebackground=ACCENT_DIM, cursor="hand2",
                  command=self._save).pack(side="right", padx=(0, 8), pady=12)

        self._update_hint()
        if self.initial:
            self._fill_from_initial()

    def _label(self, parent, text):
        tk.Label(parent, text=text, font=FONT_MAIN,
                 fg=TEXT_MAIN, bg=BG_PANEL).pack(anchor="w", pady=(6, 2))

    def _entry(self, parent, var):
        e = tk.Entry(parent, textvariable=var, font=FONT_MONO,
                     bg=BG_CARD, fg=TEXT_MAIN, insertbackground=ACCENT,
                     relief="flat", bd=6)
        e.pack(fill="x", ipady=2)
        return e

    def _update_hint(self):
        atype = self.type_var.get()
        for _, val, hint in self.TYPE_LABELS:
            if val == atype:
                self.hint.configure(text=hint)
                break
        if atype == "app":
            self.file_btn.pack(anchor="w", pady=(0, 8), before=self.hint)
        else:
            self.file_btn.pack_forget()

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title="Выберите .exe",
            parent=self,
            filetypes=[("Программы", "*.exe"), ("Все файлы", "*.*")],
        )
        if path:
            self.value_var.set(path)

    def _fill_from_initial(self):
        atype = self.type_var.get()
        if atype == "app":
            self.value_var.set(self.initial.get("path", ""))
        elif atype == "media":
            self.value_var.set(self.initial.get("key", ""))
        elif atype == "url":
            self.value_var.set(self.initial.get("url", ""))
        elif atype == "speak":
            self.value_var.set(self.initial.get("reply", ""))

    def _save(self):
        phrase = self.phrase_var.get().strip().lower()
        value = self.value_var.get().strip()
        reply = self.reply_var.get().strip() or "Выполняю."
        atype = self.type_var.get()

        if not phrase:
            messagebox.showwarning("Ошибка", "Введите фразу.", parent=self)
            return
        if not value:
            messagebox.showwarning("Ошибка", "Введите значение.", parent=self)
            return

        cfg = {"type": atype, "reply": reply}
        if atype == "app":
            cfg["path"] = value
        elif atype == "media":
            cfg["key"] = value
        elif atype == "url":
            cfg["url"] = value
        elif atype == "speak":
            cfg["reply"] = value

        self.on_save(phrase, cfg)
        self.destroy()