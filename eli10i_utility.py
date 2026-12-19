import asyncio, ctypes, json, os, queue, sys, threading, time, tkinter as tk, winreg
import tkinter.font as tkfont
from pathlib import Path
from bleak import BleakClient, BleakScanner
from bleak.backends.device import BLEDevice
from PIL import Image, ImageDraw, ImageTk
import pystray

SAVED = Path.home() / ".eli10i_address"
LANG_FILE = Path.home() / ".eli10i_lang"
STATE_FILE = Path.home() / ".eli10i_state.json"
RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "Eli10iFitUtility"

SERVICE = "53527aa4-29f7-ae11-4e74-997334782568"
WRITE = "ee684b1a-1e9b-ed3e-ee55-f894667e92ac"
NOTIFY = "654b749c-e37f-ae1f-ebab-40ca133e3690"

STRINGS = {
    "ru": {
        "title": "Eli 10i Fit Utility",
        "connecting": "Подключение...",
        "scanning": "Поиск наушников...",
        "not_found": "Не найдены. Закройте приложение на телефоне",
        "connected": "Подключено",
        "err_prefix": "Ошибка: ",
        "left": "Левый",
        "case": "Кейс",
        "right": "Правый",
        "open": "Открыть",
        "on": "вкл",
        "off": "выкл",
        "quit": "Закрыть",
        "autostart": "Автозапуск с Windows",
        "autostart_sub": "Запускать при входе в систему",
        "low_latency": "Низкая задержка",
        "low_latency_sub": "Для игр и видео",
        "battery_check": "Проверка заряда",
        "int60": "1 мин",
        "int300": "5 мин",
        "int900": "15 мин",
        "int0": "По запросу",
        "int_sub60": "Автоматически, раз в минуту",
        "int_sub300": "Автоматически, раз в 5 минут",
        "int_sub900": "Автоматически, раз в 15 минут",
        "int_sub0": "Только при открытии окна или меню",
        "keep_awake": "Не давать засыпать",
        "keep_awake_sub": "Тишина в наушники: без щелчков",
        "volume_sound": "Звук громкости",
        "volume_sound_sub": "Щелчок на каждый шаг",
        "vol0": "Тихо",
        "vol1": "Средне",
        "vol2": "Громко",
        "audio_fix": "Автоисправление звука",
        "audio_fix_sub": "Переподключит звук, если он завис",
        "fix_now": "Исправить звук",
        "fixing": "Переподключаю звук...",
        "fixed": "Звук переподключён",
        "fix_failed": "Не удалось восстановить звук",
        "find": "Найти наушник",
        "find_sub": "Сначала выньте из ушей: звук громкий",
        "stop": "Стоп",
    },
    "en": {
        "title": "Eli 10i Fit Utility",
        "connecting": "Connecting...",
        "scanning": "Searching for earbuds...",
        "not_found": "Not found. Close companion app on phone",
        "connected": "Connected",
        "err_prefix": "Error: ",
        "left": "Left",
        "case": "Case",
        "right": "Right",
        "open": "Open",
        "on": "on",
        "off": "off",
        "quit": "Quit",
        "autostart": "Start with Windows",
        "autostart_sub": "Launch on system sign-in",
        "low_latency": "Low latency",
        "low_latency_sub": "For gaming and video",
        "battery_check": "Battery check",
        "int60": "1 min",
        "int300": "5 min",
        "int900": "15 min",
        "int0": "On demand",
        "int_sub60": "Automatically, every minute",
        "int_sub300": "Automatically, every 5 minutes",
        "int_sub900": "Automatically, every 15 minutes",
        "int_sub0": "Only when the window or menu opens",
        "keep_awake": "Keep awake",
        "keep_awake_sub": "Silent audio: no sleep clicks",
        "volume_sound": "Volume sound",
        "volume_sound_sub": "A click on every step",
        "vol0": "Quiet",
        "vol1": "Medium",
        "vol2": "Loud",
        "audio_fix": "Auto-fix audio",
        "audio_fix_sub": "Reconnects audio if it gets stuck",
        "fix_now": "Fix audio",
        "fixing": "Reconnecting audio...",
        "fixed": "Audio reconnected",
        "fix_failed": "Could not restore audio",
        "find": "Find earbud",
        "find_sub": "Take out of ears first: sound is loud",
        "stop": "Stop",
    },
}

def load_lang() -> str:
    try:
        v = LANG_FILE.read_text().strip().lower()
        if v in STRINGS:
            return v
    except Exception:
        pass
    return "ru"

def load_saved_low_latency():
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        value = data.get("low_latency")
        return None if value is None else bool(value)
    except Exception:
        return None

def load_keep_awake() -> bool:
    try:
        return bool(json.loads(STATE_FILE.read_text(encoding="utf-8")).get("keep_awake", True))
    except Exception:
        return True

def save_keep_awake(val: bool) -> None:
    try:
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        data["keep_awake"] = bool(val)
        STATE_FILE.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass

def load_volume_sound() -> bool:
    try:
        return bool(json.loads(STATE_FILE.read_text(encoding="utf-8")).get("volume_sound", False))
    except Exception:
        return False

def save_volume_sound(val: bool) -> None:
    try:
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        data["volume_sound"] = bool(val)
        STATE_FILE.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass

VOL_GAINS = (0.6, 1.0, 1.7)  # тихо / средне / громко

def load_volume_level() -> int:
    try:
        v = json.loads(STATE_FILE.read_text(encoding="utf-8")).get("volume_sound_level", 1)
        return v if v in (0, 1, 2) else 1
    except Exception:
        return 1

def save_volume_level(val: int) -> None:
    try:
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        data["volume_sound_level"] = int(val)
        STATE_FILE.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass

def load_audio_fix() -> bool:
    try:
        return bool(json.loads(STATE_FILE.read_text(encoding="utf-8")).get("audio_autofix", True))
    except Exception:
        return True

def save_audio_fix(val: bool) -> None:
    try:
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        data["audio_autofix"] = bool(val)
        STATE_FILE.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass

INTERVALS = (60, 300, 900, 0)  # секунды; 0 = только при подключении и по запросу

def load_interval() -> int:
    try:
        value = json.loads(STATE_FILE.read_text(encoding="utf-8")).get("battery_interval", 300)
        return value if value in INTERVALS else 300
    except Exception:
        return 300

def save_interval(val: int) -> None:
    try:
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        data["battery_interval"] = val
        STATE_FILE.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass

def save_low_latency(val: bool) -> None:
    try:
        data = {}
        if STATE_FILE.exists():
            try:
                data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    data = {}
            except Exception:
                data = {}
        data["low_latency"] = bool(val)
        STATE_FILE.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass

lang = load_lang()

def tr(key: str) -> str:
    return STRINGS[lang][key]

def get_launch_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --tray'
    script_path = Path(__file__).resolve()
    python_exe = Path(sys.executable)
    pythonw = python_exe.with_name("pythonw.exe")
    runner = pythonw if pythonw.exists() else python_exe
    return f'"{runner}" "{script_path}" --tray'

def is_autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, APP_REG_NAME)
            return bool(val)
    except FileNotFoundError:
        return False
    except Exception:
        return False

def set_autostart_enabled(enable: bool) -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enable:
                winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, get_launch_command())
            else:
                try:
                    winreg.DeleteValue(key, APP_REG_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception as e:
        if sys.stdout:
            print("AUTOSTART_ERR:", e, flush=True)
        return False

try:  # чёткий текст на Windows при масштабе больше 100%
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# вторая копия не нужна; по этому имени установщик видит запущенную программу
try:
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Eli10iFitUtilityMutex")
    if ctypes.windll.kernel32.GetLastError() == 183:  # уже запущена
        sys.exit(0)
except AttributeError:
    pass

class _WaveFormat(ctypes.Structure):
    _fields_ = [("tag", ctypes.c_ushort), ("channels", ctypes.c_ushort),
                ("rate", ctypes.c_uint), ("bytes_per_sec", ctypes.c_uint),
                ("align", ctypes.c_ushort), ("bits", ctypes.c_ushort), ("extra", ctypes.c_ushort)]

class _WaveHeader(ctypes.Structure):
    _fields_ = [("data", ctypes.c_void_p), ("length", ctypes.c_uint), ("recorded", ctypes.c_uint),
                ("user", ctypes.c_size_t), ("flags", ctypes.c_uint), ("loops", ctypes.c_uint),
                ("next", ctypes.c_void_p), ("reserved", ctypes.c_size_t)]

class KeepAwake:
    """Крутит тишину на звуковом устройстве по умолчанию, пока включено wanted.

    Пока в Windows открыт звуковой поток, она не усыпляет Bluetooth-наушники,
    и они не щёлкают при пробуждении. Каждые 30 секунд поток открывается заново,
    чтобы он следовал за сменой устройства вывода (старый закрывается после нового).
    """
    REOPEN_SECONDS = 30

    def __init__(self):
        self.wanted = threading.Event()
        self.failures = 0  # подряд неудачных открытий потока: признак зависшего звука
        threading.Thread(target=self._run, daemon=True).start()

    @staticmethod
    def _open():
        try:
            winmm = ctypes.windll.winmm
            winmm.waveOutOpen.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint,
                                          ctypes.POINTER(_WaveFormat), ctypes.c_size_t,
                                          ctypes.c_size_t, ctypes.c_uint]
            for name in ("waveOutPrepareHeader", "waveOutWrite", "waveOutUnprepareHeader"):
                getattr(winmm, name).argtypes = [ctypes.c_void_p, ctypes.POINTER(_WaveHeader), ctypes.c_uint]
            winmm.waveOutReset.argtypes = [ctypes.c_void_p]
            winmm.waveOutClose.argtypes = [ctypes.c_void_p]
            fmt = _WaveFormat(1, 2, 44100, 44100 * 4, 4, 16, 0)  # PCM, стерео, 16 бит
            handle = ctypes.c_void_p()
            if winmm.waveOutOpen(ctypes.byref(handle), 0xFFFFFFFF, ctypes.byref(fmt), 0, 0, 0):
                return None  # WAVE_MAPPER = устройство по умолчанию
            buf = ctypes.create_string_buffer(44100 * 4)  # 1 секунда нулей
            hdr = _WaveHeader(ctypes.cast(buf, ctypes.c_void_p), len(buf), 0, 0, 0, 0xFFFFFFFF, None, 0)
            size = ctypes.sizeof(hdr)
            winmm.waveOutPrepareHeader(handle, ctypes.byref(hdr), size)
            hdr.flags |= 0x4 | 0x8  # WHDR_BEGINLOOP | WHDR_ENDLOOP: играть по кругу
            if winmm.waveOutWrite(handle, ctypes.byref(hdr), size):
                winmm.waveOutClose(handle)
                return None
            return handle, hdr, buf
        except Exception:
            return None

    @staticmethod
    def _close(stream):
        try:
            winmm = ctypes.windll.winmm
            handle, hdr, _ = stream
            winmm.waveOutReset(handle)
            winmm.waveOutUnprepareHeader(handle, ctypes.byref(hdr), ctypes.sizeof(hdr))
            winmm.waveOutClose(handle)
        except Exception:
            pass

    def _run(self):
        stream, opened = None, 0.0
        while True:
            if self.wanted.is_set():
                if stream is None or time.monotonic() - opened > self.REOPEN_SECONDS:
                    new = self._open()
                    if new:
                        self.failures = 0
                        if stream:
                            self._close(stream)
                        stream, opened = new, time.monotonic()
                    else:
                        self.failures += 1  # не вышло: повторим через 5 секунд, старый поток не трогаем
                        opened = time.monotonic() - self.REOPEN_SECONDS + 5
            else:
                self.failures = 0
                if stream:
                    self._close(stream)
                    stream = None
            time.sleep(1)

keep_awake_engine = KeepAwake()

# ---- автоисправление зависшего Bluetooth-звука ----
def probe_default_output() -> bool:
    """True, если устройство вывода по умолчанию принимает обычный формат (звук жив)."""
    try:
        winmm = ctypes.windll.winmm
        winmm.waveOutOpen.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint,
                                      ctypes.POINTER(_WaveFormat), ctypes.c_size_t,
                                      ctypes.c_size_t, ctypes.c_uint]
        fmt = _WaveFormat(1, 2, 44100, 44100 * 4, 4, 16, 0)
        return winmm.waveOutOpen(None, 0xFFFFFFFF, ctypes.byref(fmt), 0, 0, 0x1) == 0  # WAVE_FORMAT_QUERY
    except Exception:
        return True  # не Windows или нет winmm: не считаем это поломкой

def fix_audio() -> bool:
    """Выключает и снова включает службу A2DP Sink у наушников: Windows заново открывает звуковой поток."""
    try:
        class SYSTEMTIME(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ushort) for n in
                        ("y", "mo", "dow", "d", "h", "mi", "s", "ms")]

        class DEVICE_INFO(ctypes.Structure):
            _fields_ = [("size", ctypes.c_uint), ("address", ctypes.c_ulonglong),
                        ("cod", ctypes.c_uint), ("connected", ctypes.c_int),
                        ("remembered", ctypes.c_int), ("authenticated", ctypes.c_int),
                        ("last_seen", SYSTEMTIME), ("last_used", SYSTEMTIME),
                        ("name", ctypes.c_wchar * 248)]

        class SEARCH_PARAMS(ctypes.Structure):
            _fields_ = [("size", ctypes.c_uint), ("return_authenticated", ctypes.c_int),
                        ("return_remembered", ctypes.c_int), ("return_unknown", ctypes.c_int),
                        ("return_connected", ctypes.c_int), ("issue_inquiry", ctypes.c_int),
                        ("timeout_multiplier", ctypes.c_ubyte), ("radio", ctypes.c_void_p)]

        class GUID(ctypes.Structure):
            _fields_ = [("d1", ctypes.c_uint), ("d2", ctypes.c_ushort), ("d3", ctypes.c_ushort),
                        ("d4", ctypes.c_ubyte * 8)]

        a2dp_sink = GUID(0x0000110B, 0, 0x1000, (ctypes.c_ubyte * 8)(0x80, 0, 0, 0x80, 0x5F, 0x9B, 0x34, 0xFB))
        bt = ctypes.WinDLL("bthprops.cpl")
        bt.BluetoothFindFirstDevice.restype = ctypes.c_void_p
        bt.BluetoothFindFirstDevice.argtypes = [ctypes.POINTER(SEARCH_PARAMS), ctypes.POINTER(DEVICE_INFO)]
        bt.BluetoothFindNextDevice.argtypes = [ctypes.c_void_p, ctypes.POINTER(DEVICE_INFO)]
        bt.BluetoothFindDeviceClose.argtypes = [ctypes.c_void_p]
        bt.BluetoothSetServiceState.argtypes = [ctypes.c_void_p, ctypes.POINTER(DEVICE_INFO),
                                                ctypes.POINTER(GUID), ctypes.c_uint]

        params = SEARCH_PARAMS(ctypes.sizeof(SEARCH_PARAMS), 1, 1, 0, 1, 0, 0, None)
        info = DEVICE_INFO()
        info.size = ctypes.sizeof(DEVICE_INFO)
        found = []
        h = bt.BluetoothFindFirstDevice(ctypes.byref(params), ctypes.byref(info))
        if h:
            try:
                while True:
                    if "eli 10i" in info.name.lower():
                        copy = DEVICE_INFO.from_buffer_copy(info)
                        found.append(copy)
                    if not bt.BluetoothFindNextDevice(h, ctypes.byref(info)):
                        break
            finally:
                bt.BluetoothFindDeviceClose(h)
        if not found:
            return False
        found.sort(key=lambda d: not d.connected)
        dev = found[0]
        r1 = bt.BluetoothSetServiceState(None, ctypes.byref(dev), ctypes.byref(a2dp_sink), 0)
        time.sleep(2)
        r2 = bt.BluetoothSetServiceState(None, ctypes.byref(dev), ctypes.byref(a2dp_sink), 1)
        time.sleep(3)
        return r1 == 0 and r2 == 0
    except Exception:
        return False

class AudioGuard:
    """Следит за звуком, пока наушники подключены, и чинит его, если он завис."""
    STEP = 1
    PROBE_SECONDS = 5
    FAILS_NEEDED = 3
    COOLDOWN = 60
    MAX_TRIES = 3

    def __init__(self, notify):
        self.notify = notify
        self.active = threading.Event()
        self.manual = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def _fix(self) -> bool:
        self.notify("fixing")
        ok = fix_audio()
        time.sleep(5)
        ok = ok and probe_default_output()
        self.notify("fixed" if ok else "fix_failed")
        return ok

    def _run(self):
        fails, tries, last_fix, waited = 0, 0, 0.0, 0.0
        was_active = False
        while True:
            time.sleep(self.STEP)
            if self.manual.is_set():
                self.manual.clear()
                self._fix()
                fails, last_fix = 0, time.monotonic()
                keep_awake_engine.failures = 0
                continue
            if not self.active.is_set():
                if was_active:
                    fails, tries, waited, was_active = 0, 0, 0.0, False
                continue
            was_active = True
            waited += self.STEP
            if waited < self.PROBE_SECONDS:
                continue
            waited = 0.0
            if probe_default_output() and keep_awake_engine.failures < self.FAILS_NEEDED:
                fails, tries = 0, 0
                continue
            fails += 1
            if fails < self.FAILS_NEEDED or tries >= self.MAX_TRIES:
                continue
            if time.monotonic() - last_fix < self.COOLDOWN:
                continue
            tries += 1
            last_fix = time.monotonic()
            fails = 0
            keep_awake_engine.failures = 0
            if self._fix():
                tries = 0

# ---- звук изменения громкости Windows (по умолчанию выключен) ----
import atexit, io, math, shutil, struct, tempfile, wave

class VolumeReader:
    """Читает общую громкость Windows (0..100) через COM, без сторонних библиотек."""
    def __init__(self):
        ole = ctypes.windll.ole32
        ole.CoInitializeEx(None, 0)
        self.ole = ole
        self.dev = None
        self.ep = None
        self.got = 0.0

    def _guid(self, text):
        g = (ctypes.c_ubyte * 16)()
        self.ole.CLSIDFromString(text, g)
        return g

    def _call(self, obj, index, *args):
        vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        proto = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *[a[0] for a in args])
        return proto(vtbl[index])(obj, *[a[1] for a in args])

    def _release(self):
        for obj in (self.ep, self.dev):
            if obj:
                try:
                    self._call(obj, 2)
                except Exception:
                    pass
        self.dev = self.ep = None

    def _acquire(self):
        self._release()
        enum, dev, ep = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
        hr = self.ole.CoCreateInstance(self._guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}"), None, 23,
                                       self._guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}"), ctypes.byref(enum))
        if hr != 0 or not enum.value:
            raise OSError("CoCreateInstance failed")
        try:  # GetDefaultAudioEndpoint(eRender, eMultimedia)
            self._call(enum, 4, (ctypes.c_uint, 0), (ctypes.c_uint, 1), (ctypes.POINTER(ctypes.c_void_p), ctypes.byref(dev)))
        finally:
            self._call(enum, 2)
        # Activate(IAudioEndpointVolume)
        self._call(dev, 3, (ctypes.c_void_p, ctypes.cast(self._guid("{5CDF2C82-841E-4546-9722-0CF74078229A}"), ctypes.c_void_p)),
                   (ctypes.c_uint, 23), (ctypes.c_void_p, None), (ctypes.POINTER(ctypes.c_void_p), ctypes.byref(ep)))
        self.dev, self.ep, self.got = dev, ep, time.monotonic()

    def level(self) -> int:
        if self.ep is None or time.monotonic() - self.got > 2:  # следим за сменой устройства вывода
            self._acquire()
        v = ctypes.c_float()
        self._call(self.ep, 9, (ctypes.POINTER(ctypes.c_float), ctypes.byref(v)))
        return round(v.value * 100)

    def close(self):
        self._release()

def vs_wav(p: int, mult: float = 1.0) -> bytes:
    """Один короткий щелчок: тон растёт с громкостью, сам щелчок тише на высоких уровнях."""
    R = 44100
    f = 700 + p / 100 * 900
    gain = min(1.0, (0.85 * math.exp(-1.8 * p / 100) + 0.14) * mult)
    pcm = []
    for i in range(int(R * 0.035)):
        t = i / R
        pcm.append((math.sin(2 * math.pi * f * t) + 0.08 * math.sin(4 * math.pi * f * t))
                   * math.exp(-t * 220) * min(1, t / 0.0015))
    m = max(abs(x) for x in pcm)
    # тишина перед щелчком: пока устройство «просыпается», начало звука иначе съедается
    pcm = [0.0] * int(R * 0.03) + [x / m for x in pcm] + [0.0] * int(R * 0.01)
    buf = io.BytesIO()
    w = wave.open(buf, "wb")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
    w.writeframes(b"".join(struct.pack("<h", int(x * gain * 32767)) for x in pcm))
    w.close()
    return buf.getvalue()

class VolumeSound:
    """Щелчок на каждый шаг громкости; при зажатой кнопке получается «расчёска».
    Работает, только пока включён wanted."""
    def __init__(self):
        self.wanted = threading.Event()
        self.level = load_volume_level()  # индекс в VOL_GAINS
        self.dir = None
        self.files = {}
        threading.Thread(target=self._run, daemon=True).start()

    def _path(self, p):
        if self.dir is None:
            self.dir = tempfile.mkdtemp(prefix="eli10i_vol_")
            atexit.register(shutil.rmtree, self.dir, True)
        key = (self.level, p)
        if key not in self.files:
            path = os.path.join(self.dir, f"{self.level}_{p}.wav")
            with open(path, "wb") as f:
                f.write(vs_wav(p, VOL_GAINS[self.level]))
            self.files[key] = path
        return self.files[key]

    def _run(self):
        reader, last = None, None
        pending, started = False, 0.0
        while True:
            if not self.wanted.is_set():
                if reader:
                    reader.close()
                    reader = None
                last, pending = None, False
                time.sleep(0.3)
                continue
            try:
                import winsound
                if reader is None:
                    reader = VolumeReader()
                level = reader.level()
                if last is not None and level != last and level > 0:
                    pending = True
                last = level
                # новый щелчок не раньше, чем прошлый дозвучал: иначе он обрывается и трещит;
                # при быстром кручении лишние шаги пропускаются, а на последнем звук доигрывается
                now = time.monotonic()
                if pending and level > 0 and now - started >= 0.075:
                    winsound.PlaySound(self._path(max(1, level)), winsound.SND_FILENAME | winsound.SND_ASYNC)
                    started, pending = now, False
            except Exception:
                if reader:
                    reader.close()
                reader, last = None, None
                time.sleep(1)
            time.sleep(0.015)

volume_sound_engine = VolumeSound()

poll_interval = load_interval()
refresh_event = threading.Event()  # «проверь заряд сейчас»

cmds, events = queue.Queue(), queue.Queue()
audio_guard = AudioGuard(lambda k: events.put(("audio_note", k)))
audio_note = ["", 0.0]  # текст-ключ и время, до которого он показывается в строке статуса
status_key = "scanning"
status_detail = ""
connected = False

def push_status(key: str, detail: str = ""):
    global status_key, status_detail
    status_key, status_detail = key, detail
    events.put(("status", (key, detail)))

def on_data(_, d):
    events.put(("data", bytes(d)))

async def find():
    found_event = asyncio.Event()
    found_dev = None

    def callback(dev, adv):
        nonlocal found_dev
        if found_event.is_set():
            return
        name = (adv.local_name or dev.name or "").lower()
        uuids = [u.lower() for u in (adv.service_uuids or [])]
        if "eli 10i" in name or "eli10i" in name or SERVICE in uuids:
            found_dev = dev
            found_event.set()

    scanner = BleakScanner(detection_callback=callback)
    await scanner.start()
    try:
        await asyncio.wait_for(found_event.wait(), timeout=6.0)
    except asyncio.TimeoutError:
        pass
    finally:
        await scanner.stop()
    return found_dev

async def worker():
    failed = False
    while True:
        direct = False
        try:
            direct = SAVED.exists() and not failed
            if direct:
                dev = BLEDevice(SAVED.read_text().strip(), "Eli 10i Fit", None)
            else:
                push_status("scanning")
                dev = await find()
                if not dev:
                    failed = False
                    push_status("not_found")
                    await asyncio.sleep(5)  # реже сканируем, пока наушников нет
                    continue
            push_status("connecting")
            async with BleakClient(dev, timeout=10) as c:
                failed = False
                try:
                    SAVED.write_text(dev.address)
                except Exception:
                    pass
                await c.start_notify(NOTIFY, on_data)
                push_status("connected")
                while not cmds.empty():
                    cmds.get()
                # синхронизируем сохранённое состояние низкой задержки после подключения
                wanted = load_saved_low_latency()
                if wanted is not None:
                    await c.write_gatt_char(WRITE, bytes([0xBA, 0x24, wanted]), response=True)
                    await asyncio.sleep(0.1)
                last_read, first = 0.0, True
                while c.is_connected:
                    now = time.monotonic()
                    if first or refresh_event.is_set() or (poll_interval and now - last_read >= poll_interval):
                        first = False
                        refresh_event.clear()
                        last_read = now
                        events.put(("checking", None))
                        for q in (b"\xba\x02", b"\xba\x27"):
                            await c.write_gatt_char(WRITE, q, response=True)
                            await asyncio.sleep(0.2)
                    while not cmds.empty():
                        cmd_bytes = cmds.get()
                        if sys.stdout:
                            print("TX:", cmd_bytes.hex(), flush=True)
                        await c.write_gatt_char(WRITE, cmd_bytes, response=True)
                        await asyncio.sleep(0.05)
                    await asyncio.sleep(0.25)
        except Exception as e:
            failed = direct
            push_status("err_prefix", str(e) or type(e).__name__)
            await asyncio.sleep(2)

BG, CARD, FG, MUTED, ACCENT, OFF = "#0f1115", "#1a1d24", "#f2f3f5", "#8b909c", "#ffd60a", "#3a3f4a"
FONT = "Bahnschrift"  # есть в Windows 10 и 11
SIZES = {11: 13, 12: 14, 14: 16, 15: 18, 17: 22, 26: 30}
SS = 8  # сглаживание; картинки маленькие и кэшируются

root = tk.Tk()
root.title(tr("title"))
root.configure(bg=BG)
root.resizable(False, False)
S = root.winfo_fpixels("1i") / 96  # масштаб экрана

photo_cache = {}

def aa_round_rect(w_dp, h_dp, r_dp, fill, bg=BG):
    w_px = max(1, round(w_dp * S))
    h_px = max(1, round(h_dp * S))
    r_px = max(0.0, min(r_dp * S, w_px / 2, h_px / 2))
    im = Image.new("RGBA", (w_px * SS, h_px * SS), bg)
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle(
        (0, 0, w_px * SS - 1, h_px * SS - 1),
        radius=r_px * SS,
        fill=fill,
    )
    im = im.resize((w_px, h_px), Image.Resampling.BOX)
    return ImageTk.PhotoImage(im)

def aa_ring(diam_dp, stroke_dp, pct, active_color, track_color=OFF, bg=CARD):
    d_px = max(8, round(diam_dp * S))
    st_px = max(1.0, stroke_dp * S)
    im = Image.new("RGBA", (d_px * SS, d_px * SS), bg)
    draw = ImageDraw.Draw(im)
    pad = (st_px * SS) / 2
    box = (pad, pad, d_px * SS - 1 - pad, d_px * SS - 1 - pad)
    draw.arc(box, start=0, end=360, fill=track_color, width=round(st_px * SS))
    if pct > 0:
        sweep = 360.0 if pct >= 100 else max(0.0, min(100.0, pct)) * 3.6
        draw.arc(box, start=-90, end=-90 + sweep, fill=active_color, width=round(st_px * SS))
    im = im.resize((d_px, d_px), Image.Resampling.BOX)
    return ImageTk.PhotoImage(im)

def aa_dot(diam_dp, fill, bg=BG):
    d_px = max(4, round(diam_dp * S))
    im = Image.new("RGBA", (d_px * SS, d_px * SS), bg)
    draw = ImageDraw.Draw(im)
    draw.ellipse((0, 0, d_px * SS - 1, d_px * SS - 1), fill=fill)
    im = im.resize((d_px, d_px), Image.Resampling.BOX)
    return ImageTk.PhotoImage(im)

def canvas(parent, w, h, bg=CARD):
    return tk.Canvas(parent, width=w * S, height=h * S, bg=bg, highlightthickness=0, bd=0)

def text(c, x, y, s, size, color=FG, bold=False, anchor="center", tag=""):
    font = (FONT, -round(SIZES.get(size, size) * S), "bold" if bold else "normal")
    return c.create_text(x * S, y * S, text=s, fill=color, font=font, anchor=anchor, tags=tag)

def card(h):
    c = canvas(root, 360, h, BG)
    c.pack(padx=int(16 * S), pady=int(6 * S))
    key = ("card", 360, h, 18, CARD, BG)
    if key not in photo_cache:
        photo_cache[key] = aa_round_rect(360, h, 18, CARD, BG)
    c.create_image(0, 0, image=photo_cache[key], anchor="nw")
    return c

def make_toggle_card(title_key, sub_key, initial_state, on_click, extra_rect=None, on_extra=None):
    c = card(72)
    c.config(cursor="hand2")
    title_id = text(c, 18, 26, tr(title_key), 15, bold=True, anchor="w")
    sub_id = text(c, 18, 49, tr(sub_key), 12, MUTED, anchor="w")
    state = {"val": bool(initial_state), "last_click": 0.0}

    def draw():
        c.delete("sw")
        track_color = ACCENT if state["val"] else OFF
        t_key = ("sw_track", 52, 28, 14, track_color, CARD)
        if t_key not in photo_cache:
            photo_cache[t_key] = aa_round_rect(52, 28, 14, track_color, CARD)
        c.create_image(290 * S, 22 * S, image=photo_cache[t_key], anchor="nw", tags="sw")

        thumb_color = BG if state["val"] else FG
        th_key = ("sw_thumb", 20, 20, 10, thumb_color, track_color)
        if th_key not in photo_cache:
            photo_cache[th_key] = aa_round_rect(20, 20, 10, thumb_color, track_color)
        tx = 318 if state["val"] else 294
        c.create_image(tx * S, 26 * S, image=photo_cache[th_key], anchor="nw", tags="sw")

    def set_val(v):
        state["val"] = bool(v)
        draw()

    def handle_click(e=None):
        if extra_rect and e is not None and extra_rect[0] * S <= e.x <= extra_rect[2] * S \
                and extra_rect[1] * S <= e.y <= extra_rect[3] * S:
            on_extra()  # нажатие на «чип» внутри карточки, не на переключатель
            return
        now = time.monotonic()
        if now - state["last_click"] < 0.25:
            return
        state["last_click"] = now
        on_click(state)

    c.bind("<Button-1>", handle_click)
    draw()
    return c, title_id, sub_id, state, set_val

# шапка + переключатель языка
head = canvas(root, 360, 62, BG)
head.pack(padx=int(16 * S), pady=(int(10 * S), 0))
text(head, 4, 20, "Eli 10i Fit", 26, bold=True, anchor="w")

dot_img_key = ("dot", 8, MUTED, BG)
photo_cache[dot_img_key] = aa_dot(8, MUTED, BG)
dot_item = head.create_image(6 * S, 45 * S, image=photo_cache[dot_img_key], anchor="nw")
status = text(head, 22, 49, "", 12, MUTED, anchor="w")

# переключатель RU / EN в правом верхнем углу
lang_box = (284, 8, 356, 34)

def draw_lang_switch():
    head.delete("lang_ui")
    x1, y1, x2, y2 = lang_box
    w_box, h_box = x2 - x1, y2 - y1
    bg_key = ("lang_bg", w_box, h_box, 10, CARD, BG)
    if bg_key not in photo_cache:
        photo_cache[bg_key] = aa_round_rect(w_box, h_box, 10, CARD, BG)
    img_bg = head.create_image(x1 * S, y1 * S, image=photo_cache[bg_key], anchor="nw", tags="lang_ui")
    head.tag_bind(img_bg, "<Button-1>", toggle_lang)

    mid = (x1 + x2) / 2
    cy = (y1 + y2) / 2
    for idx, code in enumerate(("ru", "en")):
        active = (lang == code)
        bx1 = x1 + 3 if idx == 0 else mid + 1
        bx2 = mid - 1 if idx == 0 else x2 - 3
        bw, bh = bx2 - bx1, h_box - 6
        if active:
            pill_key = ("lang_pill", bw, bh, 7, ACCENT, CARD)
            if pill_key not in photo_cache:
                photo_cache[pill_key] = aa_round_rect(bw, bh, 7, ACCENT, CARD)
            p_id = head.create_image(bx1 * S, (y1 + 3) * S, image=photo_cache[pill_key], anchor="nw", tags="lang_ui")
            head.tag_bind(p_id, "<Button-1>", toggle_lang)
        t_id = text(
            head,
            (bx1 + bx2) / 2,
            cy,
            code.upper(),
            11,
            BG if active else MUTED,
            bold=active,
            tag="lang_ui",
        )
        head.tag_bind(t_id, "<Button-1>", toggle_lang)

def apply_language():
    root.title(tr("title"))
    draw_lang_switch()
    refresh_status_text()
    for k, lbl in bat_labels.items():
        bat.itemconfig(lbl, text=tr(bat_keys[k]))
    auto_card.itemconfig(auto_title_id, text=tr("autostart"))
    auto_card.itemconfig(auto_sub_id, text=tr("autostart_sub"))
    sw.itemconfig(low_title_id, text=tr("low_latency"))
    sw.itemconfig(low_sub_id, text=tr("low_latency_sub"))
    bat.itemconfig(bat_check_label, text=tr("battery_check"))
    draw_chip()
    place_spinner()
    keep_card.itemconfig(keep_title_id, text=tr("keep_awake"))
    keep_card.itemconfig(keep_sub_id, text=tr("keep_awake_sub"))
    vol_card.itemconfig(vol_title_id, text=tr("volume_sound"))
    vol_card.itemconfig(vol_sub_id, text=tr("volume_sound_sub"))
    draw_vol_chip()
    audio_card.itemconfig(audio_title_id, text=tr("audio_fix"))
    audio_card.itemconfig(audio_sub_id, text=tr("audio_fix_sub"))
    fc.itemconfig(find_title_id, text=tr("find"))
    fc.itemconfig(find_sub_id, text=tr("find_sub"))
    draw_button(0)
    draw_button(1)
    tray.update_menu()

def toggle_lang(_=None):
    global lang
    lang = "en" if lang == "ru" else "ru"
    try:
        LANG_FILE.write_text(lang)
    except Exception:
        pass
    apply_language()

head.tag_bind("lang_ui", "<Enter>", lambda e: head.config(cursor="hand2"))
head.tag_bind("lang_ui", "<Leave>", lambda e: head.config(cursor=""))

# заряд
bat = card(196)
ring_items, values, bat_labels = {}, {}, {}
bat_keys = {"L": "left", "C": "case", "R": "right"}
bat_levels = {}

for i, k in enumerate(("L", "C", "R")):
    x = 64 + i * 116
    r_key = ("ring", 76, 6, 0, ACCENT, OFF, CARD)
    if r_key not in photo_cache:
        photo_cache[r_key] = aa_ring(76, 6, 0, ACCENT, OFF, CARD)
    ring_items[k] = bat.create_image((x - 38) * S, 14 * S, image=photo_cache[r_key], anchor="nw")
    values[k] = text(bat, x, 52, "—", 17, bold=True)
    bat_labels[k] = text(bat, x, 104, tr(bat_keys[k]), 12, MUTED)

def set_battery(k, v):
    if bat_levels.get(k) == v:
        return
    bat_levels[k] = v
    color = "#32d74b" if v > 40 else ACCENT if v > 15 else "#ff453a"
    r_key = ("ring", 76, 6, v, color, OFF, CARD)
    if r_key not in photo_cache:
        photo_cache[r_key] = aa_ring(76, 6, v, color, OFF, CARD)
    bat.itemconfig(ring_items[k], image=photo_cache[r_key])
    bat.itemconfig(values[k], text=f"{v}%")

FOOT_Y = 148
bat.create_line(18 * S, 124 * S, 342 * S, 124 * S, fill="#2b2f39")
bat_check_label = text(bat, 18, FOOT_Y, tr("battery_check"), 15, FG, True, anchor="w")
bat_sub_label = text(bat, 18, FOOT_Y + 25, "", 12, MUTED, anchor="w")

def draw_chip():
    bat.delete("chip")
    key = ("chip", 96, 30, 15, OFF, CARD)
    if key not in photo_cache:
        photo_cache[key] = aa_round_rect(96, 30, 15, OFF, CARD)
    bat.create_image(246 * S, (FOOT_Y - 15) * S, image=photo_cache[key], anchor="nw", tags="chip")
    # шрифт даёт лишний отступ снизу, поэтому текст на 1 пункт выше центра
    text(bat, 294, FOOT_Y - 1, tr(f"int{poll_interval}"), 12, FG, True, tag="chip")
    bat.itemconfig(bat_sub_label, text=tr(f"int_sub{poll_interval}"))

def cycle_interval(_=None):
    global poll_interval
    poll_interval = INTERVALS[(INTERVALS.index(poll_interval) + 1) % len(INTERVALS)]
    save_interval(poll_interval)
    draw_chip()

bat.tag_bind("chip", "<Button-1>", cycle_interval)
bat.tag_bind("chip", "<Enter>", lambda e: bat.config(cursor="hand2"))
bat.tag_bind("chip", "<Leave>", lambda e: bat.config(cursor=""))
bat.bind("<Button-1>", lambda e: refresh_event.set(), add="+")  # клик по карточке: проверить сейчас
draw_chip()

# крутилка, пока идёт проверка заряда
def aa_spinner(d_dp, stroke_dp, start, color, bg=CARD, track=OFF):
    d_px = max(8, round(d_dp * S))
    st_px = max(1.0, stroke_dp * S)
    im = Image.new("RGBA", (d_px * SS, d_px * SS), bg)
    draw = ImageDraw.Draw(im)
    pad = (st_px * SS) / 2
    box = (pad, pad, d_px * SS - 1 - pad, d_px * SS - 1 - pad)
    draw.arc(box, start=0, end=360, fill=track, width=round(st_px * SS))
    draw.arc(box, start=start, end=start + 100, fill=color, width=round(st_px * SS))
    im = im.resize((d_px, d_px), Image.Resampling.BOX)
    return ImageTk.PhotoImage(im)

SPIN_FRAMES = 12
MIN_SPIN_SECONDS = 1.0   # чтобы быстрый ответ не мелькал
MAX_SPIN_SECONDS = 6.0   # ответа нет: не крутим бесконечно

def spinner_frame(i):
    key = ("spin", i)
    if key not in photo_cache:
        photo_cache[key] = aa_spinner(18, 3, i * (360 // SPIN_FRAMES), ACCENT)
    return photo_cache[key]

spinner_item = bat.create_image(0, FOOT_Y * S, image=spinner_frame(0), state="hidden")

def place_spinner():
    """Крутилка стоит сразу за названием, на любом языке."""
    right_edge = bat.bbox(bat_check_label)[2] / S
    bat.coords(spinner_item, (right_edge + 16) * S, FOOT_Y * S)

place_spinner()
check = {"on": False, "done": False, "start": 0.0, "frame": 0}

def ui_visible():
    """Анимация нужна, только пока видно окно или меню трея."""
    return root.state() == "normal" or popup is not None

def start_check():
    if not ui_visible():
        return
    now = time.monotonic()
    check["done"] = False
    if check["on"]:
        return
    check.update(on=True, start=now)
    bat.itemconfig(spinner_item, state="normal")
    spin()

def finish_check():
    check["done"] = True  # крутилка сама остановится, когда пройдёт минимальное время

def stop_check():
    check["on"] = False
    bat.itemconfig(spinner_item, state="hidden")
    if popup is not None and "spin" in popup_ui:
        popup_ui["spin"].config(image=popup_frame(-1))

def spin():
    if not check["on"]:
        return
    elapsed = time.monotonic() - check["start"]
    if (check["done"] and elapsed >= MIN_SPIN_SECONDS) or elapsed >= MAX_SPIN_SECONDS or not ui_visible():
        stop_check()
        return
    check["frame"] = (check["frame"] + 1) % SPIN_FRAMES
    bat.itemconfig(spinner_item, image=spinner_frame(check["frame"]))
    if popup is not None and "spin" in popup_ui:
        popup_ui["spin"].config(image=popup_frame(check["frame"]))
    root.after(70, spin)

def reset_battery():
    bat_levels.clear()
    empty = photo_cache[("ring", 76, 6, 0, ACCENT, OFF, CARD)]
    for k in values:
        bat.itemconfig(ring_items[k], image=empty)
        bat.itemconfig(values[k], text="—")

# автозапуск с windows
def on_autostart_click(state):
    target = not state["val"]
    if set_autostart_enabled(target):
        set_auto(target)

auto_card, auto_title_id, auto_sub_id, auto_state, set_auto = make_toggle_card(
    "autostart", "autostart_sub", is_autostart_enabled(), on_autostart_click
)

# низкая задержка
low = bool(load_saved_low_latency())
last_user_toggle = 0.0

def on_low_click(state):
    global last_user_toggle
    new_val = not low
    last_user_toggle = time.monotonic()
    set_low(new_val)
    save_low_latency(new_val)
    if not connected:
        if sys.stdout:
            print("LOW_TOGGLE: saved for next connection", new_val, flush=True)
        return
    cmd = bytes([0xBA, 0x24, 1 if new_val else 0])
    if sys.stdout:
        print("LOW_TOGGLE -> queued:", cmd.hex(), flush=True)
    cmds.put(cmd)

sw, low_title_id, low_sub_id, low_state, set_low_ui = make_toggle_card(
    "low_latency", "low_latency_sub", low, on_low_click
)

def set_low(v):
    global low
    low = bool(v)
    set_low_ui(low)

# не давать наушникам засыпать
keep_awake_on = load_keep_awake()

def sync_keep_awake():
    if keep_awake_on and connected:
        keep_awake_engine.wanted.set()
    else:
        keep_awake_engine.wanted.clear()

def on_keep_click(state):
    global keep_awake_on
    keep_awake_on = not keep_awake_on
    save_keep_awake(keep_awake_on)
    set_keep_ui(keep_awake_on)
    sync_keep_awake()

keep_card, keep_title_id, keep_sub_id, keep_state, set_keep_ui = make_toggle_card(
    "keep_awake", "keep_awake_sub", keep_awake_on, on_keep_click
)

volume_sound_on = load_volume_sound()
if volume_sound_on:
    volume_sound_engine.wanted.set()

def on_volume_sound_click(state):
    global volume_sound_on
    volume_sound_on = not volume_sound_on
    save_volume_sound(volume_sound_on)
    set_vol_ui(volume_sound_on)
    if volume_sound_on:
        volume_sound_engine.wanted.set()
    else:
        volume_sound_engine.wanted.clear()

VOL_CHIP = (198, 22, 282, 50)  # x1, y1, x2, y2 в dp

def draw_vol_chip():
    vol_card.delete("vchip")
    w, h = VOL_CHIP[2] - VOL_CHIP[0], VOL_CHIP[3] - VOL_CHIP[1]
    key = ("vchip", w, h, h // 2, OFF, CARD)
    if key not in photo_cache:
        photo_cache[key] = aa_round_rect(w, h, h // 2, OFF, CARD)
    vol_card.create_image(VOL_CHIP[0] * S, VOL_CHIP[1] * S, image=photo_cache[key], anchor="nw", tags="vchip")
    text(vol_card, (VOL_CHIP[0] + VOL_CHIP[2]) / 2, (VOL_CHIP[1] + VOL_CHIP[3]) / 2 - 1,
         tr(f"vol{volume_sound_engine.level}"), 12, FG, True, tag="vchip")

def cycle_vol_level():
    volume_sound_engine.level = (volume_sound_engine.level + 1) % len(VOL_GAINS)
    save_volume_level(volume_sound_engine.level)
    draw_vol_chip()

vol_card, vol_title_id, vol_sub_id, vol_state, set_vol_ui = make_toggle_card(
    "volume_sound", "volume_sound_sub", volume_sound_on, on_volume_sound_click,
    extra_rect=VOL_CHIP, on_extra=cycle_vol_level
)
draw_vol_chip()

audio_fix_on = load_audio_fix()

def sync_guard():
    if audio_fix_on and connected:
        audio_guard.active.set()
    else:
        audio_guard.active.clear()

def on_audio_fix_click(state):
    global audio_fix_on
    audio_fix_on = not audio_fix_on
    save_audio_fix(audio_fix_on)
    set_audio_ui(audio_fix_on)
    sync_guard()

audio_card, audio_title_id, audio_sub_id, audio_state, set_audio_ui = make_toggle_card(
    "audio_fix", "audio_fix_sub", audio_fix_on, on_audio_fix_click
)

# поиск наушников
fc = card(118)
find_title_id = text(fc, 18, 24, tr("find"), 15, bold=True, anchor="w")
find_sub_id = text(fc, 18, 46, tr("find_sub"), 12, MUTED, anchor="w")
playing = [False, False]

def draw_button(side):
    tag, x = f"b{side}", 18 + side * 168
    fc.delete(tag)
    on = playing[side]
    btn_color = ACCENT if on else OFF
    b_key = ("btn", 156, 38, 12, btn_color, CARD)
    if b_key not in photo_cache:
        photo_cache[b_key] = aa_round_rect(156, 38, 12, btn_color, CARD)
    b_id = fc.create_image(x * S, 64 * S, image=photo_cache[b_key], anchor="nw", tags=tag)
    fc.tag_bind(b_id, "<Button-1>", lambda e, s=side: beep(s))

    name = tr("left" if side == 0 else "right")
    label = f"■  {tr('stop')}" if on else f"♪  {name}"
    t_id = text(fc, x + 78, 83, label, 14, BG if on else FG, True, tag=tag)
    fc.tag_bind(t_id, "<Button-1>", lambda e, s=side: beep(s))

def beep(side):
    if connected:
        playing[side] = not playing[side]
        cmds.put(bytes([0xBA, 0x10, side, playing[side]]))
        draw_button(side)

for side in (0, 1):
    draw_button(side)
    fc.tag_bind(f"b{side}", "<Enter>", lambda e: fc.config(cursor="hand2"))
    fc.tag_bind(f"b{side}", "<Leave>", lambda e: fc.config(cursor=""))

tk.Frame(root, bg=BG, height=int(10 * S)).pack()

# тёмный заголовок окна (Windows)
try:
    root.update_idletasks()
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    value = ctypes.c_int(1)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), 4)
except Exception:
    pass

def refresh_status_text():
    if audio_note[0] and time.monotonic() < audio_note[1]:
        txt = tr(audio_note[0])
    elif status_key == "err_prefix":
        txt = f"{tr('err_prefix')}{status_detail}"
    else:
        txt = tr(status_key)
    head.itemconfig(status, text=txt[:50])
    d_color = "#32d74b" if connected else MUTED
    d_key = ("dot", 8, d_color, BG)
    if d_key not in photo_cache:
        photo_cache[d_key] = aa_dot(8, d_color, BG)
    head.itemconfig(dot_item, image=photo_cache[d_key])

draw_lang_switch()
refresh_status_text()

# трей
low_confirmed = None  # состояние режима, о котором сообщили сами наушники

def update_tooltip():
    if not connected:
        tip = "Eli 10i Fit: " + tr(status_key if status_key != "err_prefix" else "connecting")
    else:
        levels = [f"{tr(name)}: {str(bat_levels[k]) + '%' if k in bat_levels else '—'}"
                  for k, name in bat_keys.items()]
        mode = "—" if low_confirmed is None else tr("on" if low_confirmed else "off")
        tip = "\n".join(levels + [f"{tr('low_latency')}: {mode}"])
    tip = tip[:127]  # предел подсказки Windows
    if tray.title != tip:
        tray.title = tip

def load_icon():
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    try:
        return Image.open(base / "favicon.ico").convert("RGBA")
    except Exception:
        im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((2, 2, 62, 62), fill=CARD)
        d.arc((14, 14, 50, 50), -90, 180, fill=ACCENT, width=7)
        return im

def system_is_light():
    try:
        path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            return bool(winreg.QueryValueEx(key, "SystemUsesLightTheme")[0])
    except Exception:
        return False

class TrayIcon(pystray.Icon):
    """Вместо системного меню по правой кнопке показываем своё."""
    def _on_notify(self, wparam, lparam):
        if lparam == 0x205:  # WM_RBUTTONUP
            events.put(("menu", None))
        else:
            super()._on_notify(wparam, lparam)

popup = None

popup_ui = {}  # виджеты меню, которые обновляются на ходу

def popup_frame(i):
    """Кадр крутилки в цветах меню; -1 = пустое место такого же размера."""
    key = ("pspin", popup_ui.get("bg"), i)
    if key not in photo_cache:
        bg = popup_ui["bg"]
        if i < 0:
            d = max(8, round(16 * S))
            photo_cache[key] = ImageTk.PhotoImage(Image.new("RGBA", (d, d), bg))
        else:
            photo_cache[key] = aa_spinner(16, 2.5, i * (360 // SPIN_FRAMES), popup_ui["accent"], bg, popup_ui["track"])
    return photo_cache[key]

def popup_battery_text():
    v = {k: f"{bat_levels[k]}%" if k in bat_levels else "—" for k in bat_keys}
    return f"L {v['L']}   C {v['C']}   R {v['R']}"

def popup_mode_text():
    mode = "—" if low_confirmed is None else tr("on" if low_confirmed else "off")
    return f"{tr('low_latency')}: {mode}"

def update_popup():
    """Пока меню открыто, новые числа появляются в нём сами."""
    if popup is None or "bat" not in popup_ui:
        return
    for key, new in (("bat", popup_battery_text()), ("mode", popup_mode_text())):
        if popup_ui[key].cget("text") != new:
            popup_ui[key].config(text=new)

def close_popup(_=None):
    global popup
    if popup is not None:
        popup.destroy()
        popup = None
    popup_ui.clear()

def show_popup():
    global popup
    refresh_event.set()
    close_popup()
    light = system_is_light()
    bg, fg, muted, hover = (("#f6f6f8", "#16181d", "#6b707c", "#e4e5ea")
                            if light else (CARD, FG, MUTED, OFF))
    popup_ui.update(bg=bg, accent="#c99700" if light else ACCENT, track="#d5d7de" if light else OFF)
    popup = tk.Toplevel(root, bg=bg)
    popup.withdraw()
    popup.overrideredirect(True)
    popup.attributes("-topmost", True)

    def line(parent_text, size, color, bold=False, pady=1):
        w = tk.Label(popup, text=parent_text, bg=bg, fg=color, anchor="w", padx=round(16 * S),
                     font=(FONT, -round(size * S), "bold" if bold else "normal"))
        w.pack(fill="x", pady=round(pady * S))
        return w

    min_width = 0
    if connected:
        row = tk.Frame(popup, bg=bg)
        row.pack(fill="x", pady=round(6 * S))
        battery_font = (FONT, -round(15 * S), "bold")
        popup_ui["bat"] = tk.Label(row, text=popup_battery_text(), bg=bg, fg=fg, anchor="w",
                                   padx=round(16 * S), font=battery_font)
        popup_ui["bat"].pack(side="left")
        popup_ui["spin"] = tk.Label(row, image=popup_frame(check["frame"] if check["on"] else -1), bg=bg)
        popup_ui["spin"].pack(side="left", padx=(0, round(12 * S)))
        popup_ui["mode"] = line(popup_mode_text(), 13, muted)
        # ширина с запасом под самые длинные числа, чтобы меню не обрезало текст
        widest = tkfont.Font(family=FONT, size=battery_font[1], weight="bold").measure("L 100%   C 100%   R 100%")
        min_width = widest + 2 * round(16 * S) + round(40 * S)
    else:
        line(tr("connecting" if status_key == "err_prefix" else status_key), 13, muted, False, 6)
    tk.Frame(popup, bg=hover, height=1).pack(fill="x", pady=round(4 * S))

    for key, event in (("open", "open"), ("fix_now", "fix"), ("quit", "quit")):
        item = line(tr(key), 14, fg)
        item.config(pady=round(3 * S), cursor="hand2")
        item.bind("<Enter>", lambda e: e.widget.config(bg=hover))
        item.bind("<Leave>", lambda e: e.widget.config(bg=bg))
        item.bind("<Button-1>", lambda e, ev=event: (close_popup(), events.put((ev, None))))
    tk.Frame(popup, bg=bg, height=round(4 * S)).pack()

    popup.update_idletasks()
    w = max(popup.winfo_reqwidth() + round(8 * S), round(170 * S), min_width)
    h = popup.winfo_reqheight()
    x = max(0, min(popup.winfo_pointerx(), popup.winfo_screenwidth() - w))
    y = max(0, popup.winfo_pointery() - h - round(8 * S))
    popup.geometry(f"{w}x{h}+{x}+{y}")
    popup.deiconify()
    try:  # скруглённые углы в Windows 11
        hwnd = int(popup.wm_frame(), 16)
        corner = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corner), 4)
        ctypes.windll.user32.SetForegroundWindow(hwnd)
    except Exception:
        pass
    popup.focus_force()
    popup.bind("<FocusOut>", close_popup)
    popup.bind("<Escape>", close_popup)

def show_window():
    refresh_event.set()
    root.deiconify()
    root.lift()
    root.focus_force()

icon_image = load_icon()
window_icon = ImageTk.PhotoImage(icon_image.resize((64, 64)))
root.iconphoto(True, window_icon)
# обработчики меню работают в другом потоке, поэтому только кладут событие в очередь
tray = TrayIcon("eli10i", icon_image, "Eli 10i Fit Utility", pystray.Menu(
    pystray.MenuItem(lambda item: tr("open"), lambda: events.put(("open", None)), default=True),
    pystray.MenuItem(lambda item: tr("quit"), lambda: events.put(("quit", None))),
))
tray.run_detached()
root.protocol("WM_DELETE_WINDOW", root.withdraw)
if "--tray" in sys.argv:
    root.withdraw()

def poll():
    global connected, low_confirmed
    while not events.empty():
        kind, d = events.get()
        if kind == "menu":
            show_popup()
            continue
        if kind == "open":
            show_window()
            continue
        if kind == "checking":
            start_check()
            continue
        if kind == "fix":
            audio_guard.manual.set()
            continue
        if kind == "audio_note":
            audio_note[:] = [d, time.monotonic() + (60 if d == "fixing" else 6)]
            refresh_status_text()
            root.after(6500, refresh_status_text)
            continue
        if kind == "quit":
            tray.stop()
            os._exit(0)
        if kind == "status":
            key, _ = d
            connected = key == "connected"
            sync_keep_awake()
            sync_guard()
            refresh_status_text()
            if not connected:
                stop_check()
                reset_battery()
                low_confirmed = None
                playing[:] = [False, False]
                draw_button(0)
                draw_button(1)
            continue
        if sys.stdout:
            print("RX:", d.hex(), flush=True)
        if d[:2] == b"\xaa\x02" and len(d) >= 5:
            finish_check()
            set_battery("L", d[2])
            set_battery("R", d[4])
        elif d[:2] == b"\xaa\x27" and len(d) >= 3:
            set_battery("C", d[2])
        elif d[:2] == b"\xaa\x23" and len(d) >= 3:
            low_confirmed = d[2] == 1
            if time.monotonic() - last_user_toggle > 1.2:
                set_low(d[2] == 1)
    update_tooltip()
    update_popup()
    # в трее окно обновлять часто незачем
    root.after(150 if root.state() == "normal" or popup is not None else 400, poll)

threading.Thread(target=lambda: asyncio.run(worker()), daemon=True).start()
poll()
root.mainloop()
