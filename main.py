# main.py
import os
import sys
import json
import time
import queue
import threading
import datetime
import subprocess
import traceback
import faulthandler
import zipfile
import shutil
import base64

import tkinter as tk
from tkinter import messagebox, simpledialog

import speech_recognition as sr
import pyautogui
import psutil
import win32gui
import win32process
import win32con
import ctypes
from ctypes import wintypes

from theme import (
    BG_DARK, BG_PANEL, BG_CARD, BORDER, ACCENT, ACCENT_DIM,
    TEXT_MAIN, TEXT_DIM, RED, GREEN, YELLOW,
    FONT_MAIN, FONT_TITLE, FONT_MONO,
    ReactorCanvas, ModernButton, Card, ConsoleLog,
    ClockWidget, StatusBar, CommandList, MicSelector,
)
from dialog import AddPhraseDialog


# ============================================================
#  Пути
# ============================================================
def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
APPS_FILE = os.path.join(BASE_DIR, "apps.json")

SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
AUDIO_ARCHIVE = os.path.join(BASE_DIR, "jarvis_audio.zip")
AUDIO_FILES = {
    "greeting": "greeting.mp3",
    "greeting_alt": "greeting_alt.mp3",
    "executing": "executing.mp3",
    "not_understood": "not_understood.mp3",
    "enjoy": "enjoy.mp3",
    "stopping": "stopping.mp3",
    "good_work": "good_work.mp3",
    "wake_response": "wake_response.mp3",
}


WAKE_RESPONSE_AUDIO_B64 = (
    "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"
    "iPRQzOD3ZGRSWtQ2jQSpubGPLC31YV07Z2XbxrhuJPhWoYwqiClIzIZg/orBAS77WqLp5M3zxlhtalElGlvZGRheFAaCnWILEzOX"
    "XBjVtLG2xNMy6gNri2PstcVsjvYzi8cWdmg3BwwBE/V+1x5Ka94O4dswYtd7mvqFvMnrD1bs8nd4MytIHJD/+5LEEYBW9gj8p5mV"
    "wrTBn0CDJvgaUEqMrCktnW+Ombj5VV7gxZjM6i4LP1NGUkIMvPp6dl24kgFVcvppnl3s6DmMaCEHIgTqXDQxxRSTMeZi3nauqKvL"
    "/gvFyGfw8nXQbra1txlbb1l1aGfRvcUUizbqrL1jSfDlx2GBLCtSufQqMNUxMuTMa2JhMjNbYuUlPyuVcYhWiCPa4dcOV5dXuorE"
    "2H3my7ZfeABE4ofRVsLdMVr1MwLOb06Mu3NcLU1aNFJPOEtr1zcnnXmo4kxZqOwsvPMUd0iRuMS5IsgjyxtAy3VLHJNZuOyYa+ik"
    "1AqpYFQ1iWNWlL86eiaBAZBJ2LMJDiJz+cSUkRNI4eFNtTNMTnCN4rCWovL9WCarTCNAaES9hVErah05axZhOJLkqPmHTpNAXKHY"
    "JwIVWUjbk5hUlPH2ETbKJafFKUxSVJiEo/RSzhVqAIAACw3kYnI062ti2xbY/4trn02H06audsW10xMxdRPc80+U8nHHoLRp2d42"
    "W3Kd87PGycy5KtVS37PFPlHGmDwkkXG9nypbZfKm//uSxCWD1OoG3qWZO4gAADSAAAAENRJGlmWpI2FkTYXNP3qna4vEjS0EjSlo"
    "kgM9STxuVLts1aiQksw8xNRIiKMHApSY0kCijA6FZdxMQlijeRSXPCoQlzwqTciOsIknkpEueRJuZWmytN0r2NPQrWJqTEFNRTMu"
    "MTAwqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq"
    "qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq"
    "qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq"
    "qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqg=="
)


def ensure_audio_files():
    """Готовит локальные MP3 рядом с main.py, включая ответ на ключевое слово."""
    os.makedirs(AUDIO_DIR, exist_ok=True)
    # Этот короткий ответ встроен в MAIN.py, поэтому отдельный MP3-файл не нужен.
    wake_response_path = os.path.join(AUDIO_DIR, AUDIO_FILES["wake_response"])
    if not os.path.isfile(wake_response_path):
        try:
            with open(wake_response_path, "wb") as audio_file:
                audio_file.write(base64.b64decode(WAKE_RESPONSE_AUDIO_B64))
        except Exception as exc:
            print(f"[wake response audio] {exc}")
    if not os.path.isfile(AUDIO_ARCHIVE):
        return
    try:
        with zipfile.ZipFile(AUDIO_ARCHIVE, "r") as archive:
            for member in archive.infolist():
                normalized = member.filename.replace("\\\\", "/")
                # Разрешаем извлекать только ожидаемые MP3 из audio/.
                basename = os.path.basename(normalized)
                if normalized.startswith("audio/") and basename in AUDIO_FILES.values():
                    target = os.path.join(AUDIO_DIR, basename)
                    if not os.path.exists(target):
                        with archive.open(member) as source, open(target, "wb") as dest:
                            shutil.copyfileobj(source, dest)
    except Exception as exc:
        print(f"[audio extraction] {exc}")


def available_audio_files():
    ensure_audio_files()
    return [name for name in AUDIO_FILES.values()
            if os.path.isfile(os.path.join(AUDIO_DIR, name))]


# ============================================================
#  JSON
# ============================================================
def load_apps():
    try:
        with open(APPS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[apps.json] {e}")
        return {}

def save_apps(apps: dict) -> bool:
    try:
        with open(APPS_FILE, "w", encoding="utf-8") as f:
            json.dump(apps, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"[save_apps] {e}")
        return False

def ensure_apps_file():
    if not os.path.exists(APPS_FILE):
        default = {
            "пора играть": {"type": "app", "path": "", "reply": "Запускаю, сэр."},
            "вперёд": {"type": "media", "key": "right", "reply": "Перематываю вперёд."},
            "назад": {"type": "media", "key": "left", "reply": "Перематываю назад."},
            "стоп": {"type": "media", "key": "space", "reply": "Пауза."},
            "запуск": {"type": "media", "key": "space", "reply": "Продолжаю."},
        }
        try:
            with open(APPS_FILE, "w", encoding="utf-8") as f:
                json.dump(default, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[ensure_apps_file] {e}")

def load_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_settings(s: dict):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[save_settings] {e}")

ensure_apps_file()
ensure_audio_files()
APPS = load_apps()
SETTINGS = load_settings()


# ============================================================
#  Локальное аудио — без нейросетевого синтеза и интернета
# ============================================================
audio_queue = queue.Queue()
audio_ready = threading.Event()
audio_error = None
recognizer = sr.Recognizer()

# Настройки распознавания речи.
# Чуть более чувствительный порог помогает не пропускать тихие начала слов,
# а увеличенная пауза после речи не отрезает окончания фраз.
recognizer.dynamic_energy_threshold = True
# Порог адаптируется плавнее, чтобы не отбрасывать тихие слоги.
recognizer.dynamic_energy_adjustment_damping = 0.15
recognizer.dynamic_energy_ratio = 1.05
recognizer.energy_threshold = 120
# Даём время закончить фразу и сохраняем больше аудио вокруг речи.
recognizer.pause_threshold = 1.6
recognizer.non_speaking_duration = 0.8
recognizer.phrase_threshold = 0.2
# timeout относится только к ожиданию начала речи, а не к длине команды.
LISTEN_TIMEOUT = 2.0
PHRASE_TIME_LIMIT = 90
AMBIENT_CALIBRATION_SECONDS = 1.2


def speech_worker():
    """Проигрывает заранее подготовленные MP3 из папки audio/."""
    global audio_error
    try:
        import pygame

        pygame.mixer.init()
        audio_ready.set()

        while True:
            item = audio_queue.get()
            if item is None:
                audio_queue.task_done()
                break

            audio_name, done_event = item
            try:
                filename = AUDIO_FILES.get(audio_name, audio_name)
                # Не допускаем произвольные пути из apps.json.
                filename = os.path.basename(str(filename))
                audio_path = os.path.join(AUDIO_DIR, filename)
                if not os.path.isfile(audio_path):
                    raise FileNotFoundError(f"Аудиофайл не найден: {audio_path}")

                pygame.mixer.music.stop()
                pygame.mixer.music.load(audio_path)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    time.sleep(0.05)
                pygame.mixer.music.unload()
                audio_error = None
            except Exception as exc:
                audio_error = str(exc)
                ui_queue.put(("Ошибка", f"Не удалось воспроизвести аудио: {exc}"))
            finally:
                if done_event is not None:
                    done_event.set()
                audio_queue.task_done()

        try:
            pygame.mixer.quit()
        except Exception:
            pass

    except Exception as exc:
        audio_error = str(exc)
        audio_ready.set()
        ui_queue.put(("Ошибка", f"Не удалось запустить аудиоплеер. Установи pygame: {exc}"))
        while True:
            item = audio_queue.get()
            if item is None:
                audio_queue.task_done()
                break
            _, done_event = item
            if done_event is not None:
                done_event.set()
            audio_queue.task_done()


# ============================================================
#  Микрофоны
# ============================================================
# Важно для Windows: не создаём несколько экземпляров PyAudio параллельно.
# Список устройств и их индексы кешируются; поиск индекса не запускает
# новый PyAudio/PortAudio и потому не конфликтует с активным аудиопотоком.
MIC_DEVICE_MAP = {}
MIC_ENUM_LOCK = threading.Lock()


def list_microphones():
    """Обновляет кеш входных устройств. Вызывать только когда микрофон не открыт."""
    global MIC_DEVICE_MAP
    devices = {}
    try:
        import pyaudio
        pa = pyaudio.PyAudio()
        try:
            for i in range(pa.get_device_count()):
                try:
                    info = pa.get_device_info_by_index(i)
                    if int(info.get("maxInputChannels", 0)) > 0:
                        name = str(info.get("name", f"Микрофон {i}"))
                        # Сохраняем первый индекс для каждого имени.
                        devices.setdefault(name, i)
                except Exception:
                    continue
        finally:
            pa.terminate()
    except Exception as e:
        print(f"[mic enumeration] {e}")
        # Резервный вариант SpeechRecognition. Он тоже использует PortAudio,
        # поэтому вызывается только в этом же единственном месте.
        try:
            names = sr.Microphone.list_microphone_names() or []
            devices = {str(name): i for i, name in enumerate(names) if name}
        except Exception as inner:
            print(f"[mic] {inner}")
            devices = {}

    MIC_DEVICE_MAP = devices
    return list(devices.keys())


def find_mic_index_by_name(target_name):
    """Ищет индекс только в кеше; к PortAudio не обращается."""
    if not target_name:
        return None
    return MIC_DEVICE_MAP.get(target_name)


# ============================================================
#  Нормализация
# ============================================================
def normalize(s: str) -> str:
    s = s.lower().strip()
    s = s.replace("ё", "е")
    for ch in ".,!?;:—-–\"'«»()":
        s = s.replace(ch, "")
    s = " ".join(s.split())
    return s


# ============================================================
#  Запуск от админа
# ============================================================
# ShellExecuteW из shell32.dll
_shell32 = ctypes.WinDLL("shell32", use_last_error=True)
_ShellExecuteW = _shell32.ShellExecuteW
_ShellExecuteW.restype = ctypes.c_void_p
_ShellExecuteW.argtypes = [
    wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR,
    wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_int,
]

def run_as_admin(path: str, args: str = "") -> bool:
    """
    Запускает программу от имени администратора через UAC.
    Возвращает True, если UAC-окно было показано (пользователь мог нажать Да/Нет).
    """
    SW_SHOWNORMAL = 1
    try:
        result = _ShellExecuteW(
            None,
            "runas",          # глагол — «запустить от админа»
            path,
            args if args else None,
            os.path.dirname(path) if path else None,
            SW_SHOWNORMAL,
        )
        # ShellExecuteW возвращает > 32 при успехе
        code = int(result) if result else 0
        return code > 32
    except Exception as e:
        print(f"[run_as_admin] {e}")
        return False

def run_normal(path: str, args: str = "") -> bool:
    """Обычный запуск без UAC."""
    try:
        if args:
            subprocess.Popen([path] + args.split())
        else:
            subprocess.Popen([path])
        return True
    except Exception as e:
        print(f"[run_normal] {e}")
        return False


# ============================================================
#  Контекст окна
# ============================================================
BROWSER_PROCESSES = {"chrome.exe", "msedge.exe", "firefox.exe",
                     "opera.exe", "brave.exe", "yandex.exe", "vivaldi.exe"}
DESKTOP_TITLES = {"program manager", "рабочий стол", "desktop"}
GAME_PROCESSES = {"dota2.exe", "cs2.exe", "valorant.exe", "gta5.exe"}

current_context = "desktop"

def get_active_process_name():
    try:
        hwnd = win32gui.GetForegroundWindow()
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        return psutil.Process(pid).name().lower()
    except Exception:
        return ""

def get_active_title():
    try:
        return win32gui.GetWindowText(win32gui.GetForegroundWindow()).lower()
    except Exception:
        return ""

def is_fullscreen():
    try:
        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return False
        rect = win32gui.GetWindowRect(hwnd)
        w, h = rect[2] - rect[0], rect[3] - rect[1]
        sw, sh = win32gui.GetSystemMetrics(0), win32gui.GetSystemMetrics(1)
        full = (abs(w - sw) <= 8 and abs(h - sh) <= 8)
        style = win32gui.GetWindowLong(hwnd, -16)
        has_caption = bool(style & 0x00C00000)
        return full and not has_caption
    except Exception:
        return False

def get_context():
    proc = get_active_process_name()
    title = get_active_title()
    if proc in ("explorer.exe",) and any(t in title for t in DESKTOP_TITLES):
        return "desktop"
    if not proc:
        return "desktop"
    if proc in BROWSER_PROCESSES:
        return "browser"
    if proc in GAME_PROCESSES or is_fullscreen():
        return "game"
    return "other"

def context_watcher():
    global current_context
    while True:
        try:
            ctx = get_context()
            if ctx != current_context:
                current_context = ctx
                ui_queue.put(("__context__", ctx))
        except Exception as e:
            ui_queue.put(("Ошибка", f"context: {e}"))
        time.sleep(1)


# ============================================================
#  Управление окнами Windows
# ============================================================
def minimize_all_windows(except_hwnd=None):
    """Сворачивает все видимые обычные окна, кроме окна самого Jarvis."""
    minimized = 0

    def callback(hwnd, _):
        nonlocal minimized
        try:
            if hwnd == except_hwnd or not win32gui.IsWindowVisible(hwnd):
                return
            if win32gui.GetWindow(hwnd, win32con.GW_OWNER):
                return
            if win32gui.GetClassName(hwnd) == "Shell_TrayWnd":
                return
            win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
            minimized += 1
        except Exception:
            pass

    win32gui.EnumWindows(callback, None)
    return minimized


def close_all_windows(except_hwnd=None):
    """Посылает WM_CLOSE всем видимым обычным окнам, кроме окна Jarvis."""
    closed_requests = 0

    def callback(hwnd, _):
        nonlocal closed_requests
        try:
            if hwnd == except_hwnd or not win32gui.IsWindowVisible(hwnd):
                return
            if win32gui.GetWindow(hwnd, win32con.GW_OWNER):
                return
            if win32gui.GetClassName(hwnd) == "Shell_TrayWnd":
                return
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            closed_requests += 1
        except Exception:
            pass

    win32gui.EnumWindows(callback, None)
    return closed_requests


def close_steam():
    """Закрывает Steam через штатный сигнал WM_CLOSE, затем завершает зависшие процессы."""
    steam_processes = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            if (proc.info.get("name") or "").lower() == "steam.exe":
                steam_processes.append(psutil.Process(proc.info["pid"]))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not steam_processes:
        return False, "Steam не запущен."

    steam_pids = {proc.pid for proc in steam_processes}
    steam_windows = []

    def callback(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if pid in steam_pids:
                steam_windows.append(hwnd)
        except Exception:
            pass

    win32gui.EnumWindows(callback, None)
    for hwnd in steam_windows:
        try:
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
        except Exception:
            pass

    _, alive = psutil.wait_procs(steam_processes, timeout=3)
    for proc in alive:
        try:
            proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    if alive:
        psutil.wait_procs(alive, timeout=2)
    return True, "Steam закрыт."


def hide_console_window():
    """Скрывает консольное окно Windows, если приложение запущено через python.exe."""
    if os.name != "nt":
        return
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        hwnd = kernel32.GetConsoleWindow()
        if hwnd:
            user32.ShowWindow(hwnd, 0)  # SW_HIDE
    except Exception:
        pass


# ============================================================
#  Очередь UI
# ============================================================
ui_queue = queue.Queue()


# ============================================================
#  Приложение
# ============================================================
class JarvisApp:
    def __init__(self, root):
        self.root = root
        self.root.title("J.A.R.V.I.S.")
        self.root.configure(bg=BG_DARK)

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        target_w = 1120
        target_h = 820
        x = max(0, (screen_w - target_w) // 2)
        y = max(0, (screen_h - target_h) // 2)
        self.root.geometry(f"{target_w}x{target_h}+{x}+{y}")
        self.root.minsize(980, 720)

        self.listening = False
        self.stop_flag = False
        self.paused = False          # «остановись» — пауза, не выход
        self.current_context = "desktop"
        self.selected_mic_name = None
        self.mic_retry_seconds = 3
        self._mic_notice = None
        self.mic_test_active = False
        # После отдельного обращения «Джарвис» принимаем следующую фразу
        # как команду в течение 8 секунд.
        self.wake_armed_until = 0.0

        # админ-запуск по умолчанию — из настроек
        self.run_as_admin_var = tk.BooleanVar(
            value=SETTINGS.get("run_as_admin", False)
        )

        self._build_ui()
        self.root.after(100, self._process_queue)

        # авто-старт прослушивания через 1 секунду после открытия
        self.root.after(700, self.play_greeting)
        self.root.after(1000, self.start_listening)

    # ---------- UI ----------
    def _build_ui(self):
        # Dashboard: fixed left control rail + spacious workspace.
        self.root.configure(bg=BG_DARK)
        shell = tk.Frame(self.root, bg=BG_DARK)
        shell.pack(fill="both", expand=True, padx=18, pady=16)

        rail = tk.Frame(shell, bg="#0B1422", width=292,
                        highlightthickness=1, highlightbackground=BORDER)
        rail.pack(side="left", fill="y", padx=(0, 14))
        rail.pack_propagate(False)
        tk.Label(rail, text="J.A.R.V.I.S.", font=("Segoe UI", 25, "bold"),
                 fg=ACCENT, bg="#0B1422").pack(anchor="w", padx=20, pady=(20, 0))
        tk.Label(rail, text="PERSONAL AI  /  VOICE CONTROL", font=("Cascadia Mono", 8),
                 fg=TEXT_DIM, bg="#0B1422").pack(anchor="w", padx=21, pady=(2, 14))

        reactor_card = Card(rail, title="NEURAL CORE")
        reactor_card.pack(fill="x", padx=12, pady=(0, 12))
        self.reactor = ReactorCanvas(reactor_card.body, size=214)
        self.reactor.configure(bg=BG_PANEL)
        self.reactor.pack(pady=(3, 4))
        self.state_label = tk.Label(reactor_card.body, text="ОЖИДАНИЕ",
            font=("Segoe UI", 10, "bold"), fg=ACCENT, bg=BG_PANEL)
        self.state_label.pack(pady=(0, 8))

        mic_card = Card(rail, title="АУДИОСИСТЕМА")
        mic_card.pack(fill="x", padx=12, pady=(0, 12))
        self.mic_selector = MicSelector(mic_card.body,
            on_refresh=self.refresh_mics, on_test=self.test_mic)
        self.mic_selector.pack(fill="x")
        tk.Label(mic_card.body, text="Автопоиск устройства включён",
            font=("Segoe UI", 8), fg=GREEN, bg=BG_PANEL).pack(anchor="w", pady=(7, 0))

        sys_card = Card(rail, title="СИСТЕМА")
        sys_card.pack(fill="x", padx=12, pady=(0, 12))
        self.info_label = tk.Label(sys_card.body,
            text="Режим: ожидание\nМикрофон: поиск\nКоманд: 0",
            font=("Segoe UI", 9), fg=TEXT_MAIN, bg=BG_PANEL,
            justify="left", anchor="w")
        self.info_label.pack(fill="x", anchor="w")
        self.run_as_admin_var = tk.BooleanVar(value=SETTINGS.get("run_as_admin", False))
        self.admin_check = tk.Checkbutton(sys_card.body, text="Запуск от админа",
            variable=self.run_as_admin_var, command=self._toggle_admin,
            bg=BG_PANEL, fg=TEXT_DIM, selectcolor=BG_CARD,
            activebackground=BG_PANEL, activeforeground=ACCENT,
            font=("Segoe UI", 8), highlightthickness=0, bd=0)
        self.admin_check.pack(anchor="w", pady=(7, 0))

        workspace = tk.Frame(shell, bg=BG_DARK)
        workspace.pack(side="left", fill="both", expand=True)
        header = tk.Frame(workspace, bg=BG_DARK)
        header.pack(fill="x", pady=(1, 16))
        heading = tk.Frame(header, bg=BG_DARK)
        heading.pack(side="left")
        tk.Label(heading, text="Центр управления", font=("Segoe UI", 22, "bold"),
                 fg=TEXT_MAIN, bg=BG_DARK).pack(anchor="w")
        tk.Label(heading, text="Голосовые команды и состояние ассистента",
                 font=("Segoe UI", 9), fg=TEXT_DIM, bg=BG_DARK).pack(anchor="w", pady=(2, 0))
        self.clock = ClockWidget(header)
        self.clock.configure(bg=BG_DARK)
        self.clock.pack(side="right", anchor="center", padx=12)

        actions = tk.Frame(workspace, bg=BG_DARK)
        actions.pack(fill="x", pady=(0, 13))
        self.btn_listen = ModernButton(actions, "Ⅱ   ПАУЗА", command=self.toggle_listen,
            bg="#163044", hover=ACCENT, height=46)
        self.btn_listen.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ModernButton(actions, "＋   ДОБАВИТЬ КОМАНДУ", command=self.open_add_dialog,
            bg=BG_CARD, hover=ACCENT, height=46).pack(side="left", fill="x", expand=True, padx=6)
        ModernButton(actions, "↻   ОБНОВИТЬ", command=self.reload_data,
            bg=BG_CARD, hover=ACCENT, height=46).pack(side="left", fill="x", expand=True, padx=(6, 0))

        log_card = Card(workspace, title="ЖУРНАЛ ВЗАИМОДЕЙСТВИЯ")
        log_card.pack(fill="both", expand=True, pady=(0, 13))
        self.log = ConsoleLog(log_card.body)
        self.log.pack(fill="both", expand=True)

        commands_card = Card(workspace, title="БЫСТРЫЕ КОМАНДЫ  /  НАСТРОЕННЫЕ ФРАЗЫ")
        commands_card.pack(fill="x")
        self.command_list = CommandList(commands_card.body,
            on_delete=self.delete_command, on_edit=self.edit_command, height=160)
        self.command_list.pack(fill="x")
        self.command_list.render(APPS)

        self.status = StatusBar(self.root)
        self.status.pack(fill="x", side="bottom")
        self._set_reactor("idle", "ПОИСК МИКРОФОНА")
        self._update_info()
        self.log.log("Система", "J.A.R.V.I.S. запущен. Автоматический поиск микрофона активен.")
        saved_mic = SETTINGS.get("microphone")
        if saved_mic:
            self.mic_selector.var.set(saved_mic)
        self.root.after(200, self.refresh_mics)

    def _update_info(self):
        if self.paused:
            mode = "пауза"
        elif self.listening:
            mode = "слушаю"
        else:
            mode = "ожидание"
        mic = "активен / поиск" if self.listening else "ожидание"
        admin = "вкл." if self.run_as_admin_var.get() else "выкл."
        self.info_label.configure(
            text=(f"Режим: {mode}\nМикрофон: {mic}\n"
                  f"Админ-запуск: {admin}\nКоманд: {len(APPS)}")
        )

    def _toggle_admin(self):
        SETTINGS["run_as_admin"] = self.run_as_admin_var.get()
        save_settings(SETTINGS)
        self._update_info()
        self.log.log("Система",
                     f"Запуск от админа: {'вкл' if self.run_as_admin_var.get() else 'выкл'}")

    def _set_reactor(self, mode, label):
        self.reactor.set_mode(mode)
        self.state_label.configure(text=label)

    # ---------- Микрофон ----------
    def refresh_mics(self):
        # Не трогаем PortAudio, пока слушатель или тест держит аудиоустройство.
        if self.listening or self.mic_test_active:
            self.log.log("Система", "Обновление списка микрофонов отложено: аудиоустройство занято.")
            return
        names = list_microphones()
        self.mic_selector.set_devices(names)
        saved_mic = SETTINGS.get("microphone")
        if saved_mic and saved_mic in names:
            self.mic_selector.var.set(saved_mic)
        self.log.log("Система", f"Доступных входов: {len(names)}")
        if names:
            short = "; ".join(names[:5]) + ("…" if len(names) > 5 else "")
            self.log.log("Система", f"Доступные: {short}")
            self.status.set("МИКРОФОН НАЙДЕН", GREEN)
        else:
            self.status.set("ПОИСК МИКРОФОНА", YELLOW)

    def test_mic(self, device_name):
        if self.listening or self.mic_test_active:
            self.log.log("Система", "Для проверки микрофона сначала поставьте прослушивание на паузу.")
            return
        idx = find_mic_index_by_name(device_name)
        if idx is None:
            self.log.log("Ошибка", f"Микрофон не найден: {device_name}")
            return

        self.mic_test_active = True

        def run():
            try:
                mic = sr.Microphone(device_index=idx)
                with mic as source:
                    ui_queue.put(("Система", f"Тест микрофона: {device_name}"))
                    recognizer.adjust_for_ambient_noise(source, duration=AMBIENT_CALIBRATION_SECONDS)
                    recognizer.energy_threshold = max(
                        70, min(int(recognizer.energy_threshold * 0.80), 180)
                    )
                    ui_queue.put(("Система", f"Говорите до {PHRASE_TIME_LIMIT} секунд..."))
                    audio = recognizer.listen(source, timeout=LISTEN_TIMEOUT, phrase_time_limit=PHRASE_TIME_LIMIT)
                try:
                    text = recognizer.recognize_google(audio, language="ru-RU")
                    ui_queue.put(("Система", f"Услышано: «{text}»"))
                    self.speak("Микрофон работает.", audio="good_work")
                except sr.UnknownValueError:
                    ui_queue.put(("Система", "Речь не распознана (тишина или шум)."))
                except sr.RequestError:
                    ui_queue.put(("Ошибка", "Нет доступа к Google."))
            except Exception as e:
                ui_queue.put(("Ошибка", f"Тест: {e}"))
            finally:
                self.mic_test_active = False

        threading.Thread(target=run, daemon=True).start()

    # ---------- Очередь ----------
    def _process_queue(self):
        while not ui_queue.empty():
            who, text = ui_queue.get()
            if who == "__context__":
                self.apply_context(text)
                continue
            if who == "__mic_status__":
                self.status.set(text, GREEN if "АКТИВЕН" in text else YELLOW)
                self.state_label.configure(text=text)
                self._update_info()
                continue
            if who == "__listen_state__":
                if text == "paused":
                    self.btn_listen.set_text("▶  ПРОДОЛЖИТЬ")
                    self._set_reactor("idle", "ПАУЗА")
                else:
                    self.btn_listen.set_text("Ⅱ  ПАУЗА")
                    self._set_reactor("idle", "ПОИСК МИКРОФОНА")
                self._update_info()
                continue
            self.log.log(who, text)
            if who in self.log.COLORS:
                color = self.log.COLORS[who]
                self.status.set(who, color)
        self.root.after(100, self._process_queue)

    # ---------- Контекст ----------
    def apply_context(self, ctx):
        self.current_context = ctx
        self.status.set_context(ctx)
        if ctx == "game":
            self._set_reactor("sleeping", "ИГРА · СПЛЮ")
            self.log.log("Система", "Игра/фуллскрин — микрофон на паузе.")
        else:
            self._set_reactor("listening" if self.listening else "idle",
                              "СЛУШАЮ" if self.listening else "ОЖИДАНИЕ")
            self.auto_resume()

    def auto_resume(self):
        # всегда слушаем, если пользователь не сказал «остановись»
        if not self.listening and not self.paused:
            self.start_listening()

    # ---------- Локальное аудио ----------
    def play_greeting(self):
        """Выбирает приветствие по локальному системному времени Windows."""
        now = datetime.datetime.now().time()
        # Дневное приветствие: с 04:00 включительно до 17:00.
        # Вечернее: с 17:00 до 04:00 следующего дня.
        if datetime.time(4, 0) <= now < datetime.time(17, 0):
            audio_name = "greeting"
            greeting_text = "Добрый день, сэр."
        else:
            audio_name = "greeting_alt"
            greeting_text = "Добрый вечер, сэр."

        self.speak(greeting_text, audio=audio_name)

    def speak(self, text="", wait=False, audio=None):
        """Показывает текст в журнале и при необходимости проигрывает MP3."""
        if text:
            ui_queue.put(("Джарвис", str(text)))
        if not audio:
            return True

        done_event = threading.Event() if wait else None
        audio_queue.put((str(audio), done_event))
        if wait:
            if not audio_ready.wait(timeout=8):
                ui_queue.put(("Ошибка", "Аудиоплеер не успел запуститься."))
                return False
            if not done_event.wait(timeout=60):
                ui_queue.put(("Ошибка", "Воспроизведение не завершилось за отведённое время."))
                return False
        return True

    def choose_audio_for_command(self, cfg):
        """Даёт выбрать готовую MP3-фразу для пользовательской команды."""
        choices = available_audio_files()
        if not choices:
            return cfg
        current = cfg.get("audio", "")
        prompt = (
            "Укажите имя аудиофайла для этой команды или оставьте поле пустым.\n\n"
            + "\\n".join(choices)
        )
        selected = simpledialog.askstring(
            "Аудиоответ Jarvis", prompt,
            initialvalue=current if current in choices else "",
            parent=self.root
        )
        if selected is None:
            return cfg
        selected = os.path.basename(selected.strip())
        if selected in choices:
            cfg["audio"] = selected
        elif selected == "":
            cfg.pop("audio", None)
        else:
            messagebox.showwarning(
                "Неизвестный аудиофайл",
                "Выберите точное имя одного из файлов из списка.",
                parent=self.root
            )
        return cfg

    # ---------- Слушание ----------
    def toggle_listen(self):
        if self.listening:
            self.paused = True
            self.stop_flag = True
            self.log.log("Система", "Пауза по кнопке.")
        else:
            self.paused = False
            self.start_listening()

    def start_listening(self):
        if self.listening:
            return
        if self.mic_test_active:
            self.log.log("Система", "Дождитесь завершения проверки микрофона.")
            return
        self.selected_mic_name = self.mic_selector.get_selected()
        SETTINGS["microphone"] = self.selected_mic_name
        save_settings(SETTINGS)

        self.listening = True
        self.stop_flag = False
        self.paused = False
        self.btn_listen.set_text("⏹  ПАУЗА")
        self._set_reactor("listening", "СЛУШАЮ")
        self._update_info()
        threading.Thread(target=self.listen_loop, daemon=True).start()

    def listen_loop(self):
        """Не завершается из-за отсутствия/отключения микрофона: периодически переподключается."""
        last_notice = None
        while not self.stop_flag:
            # Микрофон остаётся активным и в игровом контексте.
            # Команды всё равно проходят через обязательное ключевое слово «Джарвис».

            # Обновляем список только из потока прослушивания и только перед
            # открытием устройства. Пока поток открыт, повторных PyAudio-вызовов нет.
            names = list_microphones()
            requested = self.selected_mic_name
            if requested and requested in names:
                device_name = requested
            elif names:
                device_name = names[0]
                if requested != device_name:
                    ui_queue.put(("Система", f"Выбран резервный микрофон: {device_name}"))
            else:
                device_name = None

            idx = find_mic_index_by_name(device_name) if device_name else None
            if idx is None:
                notice = "Микрофон не найден. Jarvis продолжает работу и повторит поиск через 3 секунды."
                if last_notice != notice:
                    ui_queue.put(("Ошибка", notice))
                    last_notice = notice
                ui_queue.put(("__mic_status__", "ПОИСК МИКРОФОНА"))
                time.sleep(self.mic_retry_seconds)
                continue

            try:
                ui_queue.put(("Система", f"Подключаю микрофон: {device_name}"))
                mic = sr.Microphone(device_index=idx)
                with mic as source:
                    recognizer.adjust_for_ambient_noise(source, duration=AMBIENT_CALIBRATION_SECONDS)
                    # Снижаем откалиброванный порог, чтобы тихие согласные
                    # в начале и конце слов не отбрасывались как фоновый шум.
                    recognizer.energy_threshold = max(
                        70, min(int(recognizer.energy_threshold * 0.80), 180)
                    )
                    ui_queue.put(("Система", f"Микрофон активен: {device_name}"))
                    ui_queue.put(("__mic_status__", "МИКРОФОН АКТИВЕН"))
                    last_notice = None
                    while not self.stop_flag:
                        try:
                            audio = recognizer.listen(source, timeout=LISTEN_TIMEOUT, phrase_time_limit=PHRASE_TIME_LIMIT)
                        except sr.WaitTimeoutError:
                            continue
                        except Exception as e:
                            ui_queue.put(("Ошибка", f"Потеряно соединение с микрофоном: {e}"))
                            break
                        try:
                            query = recognizer.recognize_google(audio, language="ru-RU")
                        except sr.UnknownValueError:
                            continue
                        except sr.RequestError:
                            ui_queue.put(("Ошибка", "Нет доступа к Google Speech Recognition"))
                            time.sleep(2)
                            continue
                        ui_queue.put(("Вы", query))
                        self.handle_command(query)
            except Exception as e:
                notice = f"Не удалось открыть микрофон ({e}). Повтор через 3 секунды."
                if last_notice != notice:
                    ui_queue.put(("Ошибка", notice))
                    last_notice = notice
                ui_queue.put(("__mic_status__", "ПОИСК МИКРОФОНА"))
                time.sleep(self.mic_retry_seconds)
                continue

        self.listening = False
        if self.paused:
            ui_queue.put(("__listen_state__", "paused"))
        else:
            ui_queue.put(("__listen_state__", "idle"))

    # ---------- Команды ----------
    def handle_command(self, query: str):
        q = normalize(query)

        # Голосовая пауза: микрофон продолжает работать, но любые команды
        # игнорируются до специальной фразы «Джарвис запуск».
        stop_phrases = (
            "остановись", "остановиться", "останови прослушку",
            "замолчи", "хватит слушать"
        )
        if any(phrase in q for phrase in stop_phrases):
            if not self.paused:
                self.paused = True
                self.wake_armed_until = 0.0
                self.log.log("Система", "Голосовая пауза. Ожидаю команду «Джарвис запуск».")
                self.speak(
                    "Останавливаю прослушивание команд. Для возобновления скажите: Джарвис, запуск.",
                    audio="stopping"
                )
            return

        wake_word = "джарвис"

        if self.paused:
            # В паузе распознаём только ключевое слово и команду запуска.
            if q.startswith(wake_word):
                remainder = q[len(wake_word):].strip()
                if remainder in ("запуск", "запусти", "начинай", "возобнови работу"):
                    self.paused = False
                    self.wake_armed_until = 0.0
                    self.log.log("Система", "Голосовая пауза снята.")
                    self.speak("Возобновляю работу. Слушаю ваши команды.", audio="good_work")
                    return
                if not remainder:
                    self.wake_armed_until = time.monotonic() + 8.0
                    self.log.log("Система", "Ключевое слово распознано. Ожидаю «запуск» (8 секунд).")
                    self.speak("Ожидаю команду запуска.", wait=True, audio="wake_response")
                    return
            elif time.monotonic() <= getattr(self, "wake_armed_until", 0.0):
                self.wake_armed_until = 0.0
                if q in ("запуск", "запусти", "начинай", "возобнови работу"):
                    self.paused = False
                    self.log.log("Система", "Голосовая пауза снята.")
                    self.speak("Возобновляю работу. Слушаю ваши команды.", audio="good_work")
            return

        # В обычном режиме команды принимаются только после «Джарвис»:
        # вместе с командой или отдельным обращением за которым следует команда.
        if q.startswith(wake_word):
            q = q[len(wake_word):].strip()
            if not q:
                self.wake_armed_until = time.monotonic() + 8.0
                self.log.log("Система", "Ключевое слово распознано. Ожидаю команду (8 секунд).")
                self.speak("Слушаю вас, сэр.", wait=True, audio="wake_response")
                return
            self.wake_armed_until = 0.0
        elif time.monotonic() <= getattr(self, "wake_armed_until", 0.0):
            self.wake_armed_until = 0.0
        else:
            return

        # ---- системные команды управления окнами и Steam ----
        if any(phrase in q for phrase in (
            "свернуть все окна", "сверни все окна", "свернуть окна",
            "сверни окна", "показать рабочий стол"
        )):
            self.speak("Выполняю.", wait=True, audio="executing")
            count = minimize_all_windows(self.root.winfo_id())
            self.log.log("Система", f"Свёрнуто окон: {count}")
            return

        if any(phrase in q for phrase in (
            "закрыть все окна", "закрой все окна", "закрыть окна", "закрой окна"
        )):
            self.speak("Выполняю.", wait=True, audio="executing")
            count = close_all_windows(self.root.winfo_id())
            self.log.log("Система", f"Отправлена команда закрытия окон: {count}")
            return

        if any(phrase in q for phrase in (
            "закрыть стим", "закрой стим", "закрыть steam", "закрой steam"
        )):
            self.speak("Выполняю.", wait=True, audio="executing")
            found, result = close_steam()
            self.log.log("Система" if found else "Ошибка", result)
            if not found:
                self.speak("Steam не запущен.")
            return

        # Голосовое выключение отключено: фоновый шум не должен закрывать приложение.

    # ---- локальный анализ URL: не открывает ссылку и не отправляет её в сеть ----
        if any(phrase in q for phrase in ("проверь ссылку", "проверить ссылку", "анализ ссылки", "проверь url")):
            def _ask_url():
                from link_analyzer import analyze_url, format_report
                value = simpledialog.askstring(
                    "Локальная проверка ссылки",
                    "Вставьте URL. Ссылка не будет открыта или отправлена в интернет:",
                    parent=self.root
                )
                if value is None:
                    return
                report = format_report(analyze_url(value))
                for line in report.splitlines():
                    self.log.log("Анализ URL", line)
                messagebox.showinfo("Результат анализа URL", report, parent=self.root)
                self.speak("Анализ ссылки завершён. Результат записан в журнал.")
            self.root.after(0, _ask_url)
            return

    # ---- read-only аудит настроек безопасности Windows ----
        if any(phrase in q for phrase in (
            "аудит настроек защиты", "проверь настройки защиты",
            "проверь безопасность windows", "проверка настроек windows",
            "проведи аудит безопасности", "аудит безопасности",
            "проверь аудит безопасности"
        )):
            def _run_audit():
                try:
                    from security_audit import run_security_audit, format_report
                    self.log.log("Безопасность", "Начинаю локальный аудит настроек Windows (только чтение).")
                    report = format_report(run_security_audit())
                    for line in report.splitlines():
                        self.log.log("Аудит", line)
                    self.speak("Аудит завершён. Результаты записаны в журнал.")
                except Exception as exc:
                    self.log.log("Ошибка", f"Не удалось выполнить аудит безопасности: {exc}")
                    self.speak("Не удалось завершить аудит безопасности.")
            threading.Thread(target=_run_audit, daemon=True, name="Jarvis-Security-Audit").start()
            self.speak("Запускаю проверку настроек защиты Windows.")
            return

    # ---- инструменты информационной безопасности Windows ----
        security_tools = {
            "антивирус": ("Безопасность Windows", ["cmd", "/c", "start", "", "windowsdefender:"]),
            "защитник": ("Безопасность Windows", ["cmd", "/c", "start", "", "windowsdefender:"]),
            "диспетчер задач": ("Диспетчер задач", ["taskmgr.exe"]),
            "журнал событий": ("Просмотр событий Windows", ["mmc.exe", "eventvwr.msc"]),
            "брандмауэр": ("Брандмауэр Защитника Windows", ["mmc.exe", "wf.msc"]),
            "firewall": ("Брандмауэр Защитника Windows", ["mmc.exe", "wf.msc"]),
        }
        for phrase, (label, command) in security_tools.items():
            if phrase in q:
                try:
                    subprocess.Popen(command, shell=False,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    self.log.log("Безопасность", f"Открыт инструмент: {label}")
                    self.speak(f"Открываю: {label}.")
                except Exception as e:
                    self.log.log("Ошибка", f"Не удалось открыть {label}: {e}")
                    self.speak(f"Не удалось открыть {label}.")
                return

        # Сценарий не сканирует систему автоматически: он открывает штатные
        # инструменты Windows для последовательной ручной проверки владельцем.
        if any(phrase in q for phrase in (
            "проверка безопасности", "проведи проверку безопасности",
            "начни проверку безопасности", "начни проверку безопасности windows",
            "режим безопасности"
        )):
            tools = [
                ("Безопасность Windows", ["cmd", "/c", "start", "", "windowsdefender:"]),
                ("Диспетчер задач", ["taskmgr.exe"]),
                ("Просмотр событий", ["mmc.exe", "eventvwr.msc"]),
                ("Брандмауэр Windows", ["mmc.exe", "wf.msc"]),
            ]
            opened = []
            for label, command in tools:
                try:
                    subprocess.Popen(command, shell=False,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    opened.append(label)
                except Exception as e:
                    self.log.log("Ошибка", f"{label}: {e}")
            self.log.log("Безопасность",
                         "Запущен сценарий ручной проверки. Открыты: " + ", ".join(opened))
            self.speak("Открыла инструменты проверки безопасности. Проверьте каждый из них.")
            return

        # ---- фокус на браузер ----
        if "фокус" in q and ("браузер" in q or "chrome" in q):
            import pygetwindow as gw
            wins = gw.getWindowsWithTitle("Chrome")
            if wins:
                wins[0].activate()
                self.speak("Переключил на браузер.")
            else:
                self.speak("Браузер не найден.")
            return

        # ---- триггеры из apps.json ----
        best_match = None
        best_len = 0
        for trigger, cfg in APPS.items():
            nt = normalize(trigger)
            if nt and nt in q and len(nt) > best_len:
                best_match = cfg
                best_len = len(nt)
        if best_match:
            self.execute_action(best_match)
            return

        # ---- встроенные ----
        if "время" in q or "который час" in q:
            self.speak(f"Сейчас {datetime.datetime.now().strftime('%H:%M')}")
        elif "дата" in q or "какое число" in q or "какая дата" in q:
            self.speak(f"Сегодня {datetime.datetime.now().strftime('%d %B %Y')}")
        elif "ютуб" in q or "youtube" in q:
            self.speak("Выполняю.", wait=True, audio="executing")
            subprocess.Popen(
                ["cmd", "/c", "start", "", "https://youtube.com"],
                shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
        else:
            self.speak("Извините, сэр, команда не распознана.", audio="not_understood")

    def _play_game_greeting_when_ready(self, executable_name):
        """После запуска игры ждёт её появления на экране и говорит «Хорошей игры»."""
        executable_name = os.path.basename(executable_name).lower()
        deadline = time.time() + 120  # игры иногда запускаются не мгновенно

        while time.time() < deadline:
            try:
                active_process = get_active_process_name()
                # Известные игровые процессы считаем игрой сразу.
                # Для остальных игр используем признак полноэкранного окна,
                # но только когда активен именно запущенный EXE.
                is_known_game = active_process in GAME_PROCESSES
                launched_app_is_foreground = active_process == executable_name
                if is_known_game or (launched_app_is_foreground and is_fullscreen()):
                    self.speak("Хорошей игры, сэр.", audio="enjoy")
                    return
            except Exception:
                pass
            time.sleep(1)

        ui_queue.put(("Система",
                      f"Не удалось подтвердить запуск игры {executable_name}; аудио «Хорошей игры» не воспроизведено."))

    def execute_action(self, cfg):
        """Перед каждым действием проигрывает локальную фразу «Выполняю»."""
        atype = cfg.get("type", "app")
        reply = cfg.get("reply", "Выполняю.")

        # Единая озвучка перед любым типом пользовательской команды.
        self.speak("Выполняю.", wait=True, audio="executing")

        if atype == "app":
            path = os.path.expandvars(os.path.expanduser(cfg.get("path", "").strip()))
            args = cfg.get("args", "")
            executable_name = os.path.basename(path).lower()

            if not path:
                self.speak("Путь к программе не указан, сэр.")
                return

            if not os.path.isfile(path):
                self.log.log("Ошибка", f"Файл не найден: {path}")
                self.speak(f"Не могу открыть программу. Файл не найден.")
                return

            use_admin = self.run_as_admin_var.get()
            self.log.log("Система", f"Запуск: {path} (admin={use_admin})")

            if use_admin:
                ok = run_as_admin(path, args)
                if ok:
                    self.log.log("Система", "UAC-запрос отправлен.")
                    threading.Thread(
                        target=self._play_game_greeting_when_ready,
                        args=(executable_name,),
                        daemon=True,
                        name="Jarvis-GameGreeting"
                    ).start()
                else:
                    self.log.log("Ошибка", "Не удалось отправить запрос UAC.")
                    self.speak("Не удалось запустить программу от имени администратора.")
            else:
                try:
                    command = [path]
                    if args:
                        import shlex
                        command.extend(shlex.split(args, posix=False))
                    subprocess.Popen(command, cwd=os.path.dirname(path) or None)
                    self.log.log("Система", "Программа запущена.")
                    threading.Thread(
                        target=self._play_game_greeting_when_ready,
                        args=(executable_name,),
                        daemon=True,
                        name="Jarvis-GameGreeting"
                    ).start()
                except Exception as e:
                    self.log.log("Ошибка", f"Не удалось запустить программу: {e}")
                    self.speak("Не удалось запустить программу, сэр.")

        elif atype == "media":
            key = cfg.get("key", "space")
            try:
                pyautogui.press(key)
                self.speak(reply, audio=cfg.get("audio"))
            except Exception as e:
                self.log.log("Ошибка", f"media: {e}")
                self.speak("Не удалось нажать клавишу.")

        elif atype == "url":
            url = cfg.get("url", "").strip()
            if not url:
                self.speak("URL не указан.")
                return
            try:
                subprocess.Popen(
                    ["cmd", "/c", "start", "", url],
                    shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
                )
                self.speak(reply, audio=cfg.get("audio"))
            except Exception as e:
                self.log.log("Ошибка", f"url: {e}")
                self.speak("Не удалось открыть сайт.")

        elif atype == "speak":
            self.speak(reply, audio=cfg.get("audio"))

        else:
            self.log.log("Ошибка", f"Неизвестный тип действия: {atype}")
            self.speak("Я не знаю, как выполнить эту команду.")

    # ---------- Управление командами ----------
    def open_add_dialog(self):
        def handle_save(phrase, cfg):
            if phrase in APPS:
                if not messagebox.askyesno(
                    "Дубль",
                    f"Фраза «{phrase}» уже существует. Заменить?",
                    parent=self.root,
                ):
                    return
            APPS[phrase] = cfg
            if save_apps(APPS):
                self.log.log("Система", f"Команда добавлена: «{phrase}»")
                self.command_list.render(APPS)
                self._update_info()
            else:
                messagebox.showerror("Ошибка", "Не удалось сохранить apps.json",
                                     parent=self.root)

        AddPhraseDialog(self.root, on_save=handle_save)

    def edit_command(self, phrase):
        if phrase not in APPS:
            return
        initial = dict(APPS[phrase])
        initial["phrase"] = phrase

        def handle_save(new_phrase, new_cfg):
            if new_phrase != phrase and phrase in APPS:
                del APPS[phrase]
            APPS[new_phrase] = new_cfg
            if save_apps(APPS):
                self.log.log("Система", f"Команда обновлена: «{new_phrase}»")
                self.command_list.render(APPS)
                self._update_info()
            else:
                messagebox.showerror("Ошибка", "Не удалось сохранить apps.json",
                                     parent=self.root)

        AddPhraseDialog(self.root, on_save=handle_save, initial=initial)

    def delete_command(self, phrase):
        if phrase not in APPS:
            return
        if not messagebox.askyesno("Удалить",
                                   f"Удалить команду «{phrase}»?",
                                   parent=self.root):
            return
        del APPS[phrase]
        if save_apps(APPS):
            self.log.log("Система", f"Команда удалена: «{phrase}»")
            self.command_list.render(APPS)
            self._update_info()
        else:
            messagebox.showerror("Ошибка", "Не удалось сохранить apps.json",
                                 parent=self.root)

    def reload_data(self):
        global APPS
        APPS = load_apps()
        self.command_list.render(APPS)
        self._update_info()
        self.log.log("Система", f"apps.json перезагружен ({len(APPS)} правил)")


# ============================================================
#  Запуск
# ============================================================

def write_crash_report(title, details):
    try:
        with open(os.path.join(BASE_DIR, "jarvis_crash.log"),
                  "a", encoding="utf-8") as log_file:
            log_file.write(
                f"\n--- {datetime.datetime.now().isoformat()} | {title} ---\n"
                + str(details) + "\n"
            )
    except Exception:
        pass


def main():
    hide_console_window()
    root = None
    fatal_file = None
    try:
        try:
            fatal_file = open(os.path.join(BASE_DIR, "jarvis_fatal.log"),
                              "a", encoding="utf-8")
            faulthandler.enable(fatal_file)
        except Exception:
            fatal_file = None

        threading.Thread(target=speech_worker, daemon=True,
                         name="Jarvis-Audio").start()
        root = tk.Tk()
        app = JarvisApp(root)

        def report_tk_exception(exc_type, exc_value, exc_traceback):
            details = "".join(traceback.format_exception(
                exc_type, exc_value, exc_traceback
            ))
            write_crash_report("TK CALLBACK", details)
            print(details, file=sys.stderr)

        root.report_callback_exception = report_tk_exception
        threading.Thread(target=context_watcher, daemon=True,
                         name="Jarvis-context").start()
        root.mainloop()
        write_crash_report("NORMAL EXIT",
                           "Tk mainloop завершился без необработанного исключения.")
    except BaseException:
        details = traceback.format_exc()
        write_crash_report("STARTUP/RUNTIME CRASH", details)
        try:
            temp = tk.Tk()
            temp.withdraw()
            messagebox.showerror("J.A.R.V.I.S. — ошибка запуска",
                                 details[-3500:], parent=temp)
            temp.destroy()
        except Exception:
            pass
        raise
    finally:
        if fatal_file:
            try:
                fatal_file.flush()
                fatal_file.close()
            except Exception:
                pass


if __name__ == "__main__":
    main()
