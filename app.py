import collections
import ctypes
import ctypes.wintypes as wintypes
import datetime
import email.utils
import hashlib
import http.server
import io
import json
import mimetypes
import os
import random
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
import winreg
import xml.etree.ElementTree as ET
from pathlib import Path

from gcal_sync import GoogleCalendarSync
from meeting_ai import MeetingAIAssistant

import win32api
import win32con
import win32event
import win32gui
import win32process
import winerror
from PIL import Image, ImageDraw

# Make process Per-Monitor DPI Aware so coordinates match physical pixels cleanly
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

APP_NAME = "GenZ-Wallboard"
BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
DATA_DIR = BASE_DIR / "data"
WALLPAPER_DIR = BASE_DIR / "wallpapers"
CACHE_DIR = WALLPAPER_DIR / "cache"
NATURE_DIR = WALLPAPER_DIR / "nature"
CUSTOM_DIR = WALLPAPER_DIR / "custom"
PROFILE_DIR = BASE_DIR / "edge_profile"
STATE_FILE = DATA_DIR / "state.json"
CONFIG_FILE = DATA_DIR / "config.json"
ICON_FILE = DATA_DIR / "wallboard.ico"

for d in (DATA_DIR, WALLPAPER_DIR, CACHE_DIR, NATURE_DIR, CUSTOM_DIR, PROFILE_DIR):
    d.mkdir(parents=True, exist_ok=True)

DEFAULT_STATE = {
    "theme": "bento-glass",
    "userName": "Bestie",
    "clock24h": True,
    "clockStyle": "modern",
    "effect": "sunbeams",
    "kenBurns": True,
    "wallpaperMode": "nature",
    "dimLevel": 24,
    "blurLevel": 0,
    "cardOpacity": 34,
    "noteOpacity": 72,
    "cardBlur": 18,
    "notesLayout": "compact",
    "mood": "🔥 Locked In",
    "customQuote": "",
    "noteFont": "hand",
    "notes": [
        {
            "id": "note-1",
            "title": "Welcome to your Wallboard ✨",
            "body": "Klik langsung di catatan ini untuk mulai ngetik!\n\n• Tambah sticky note pakai tombol + Note\n• Ganti tema di pojok kanan atas\n• Wallpaper berganti otomatis tiap hari",
            "color": "butter",
            "pinned": True,
            "tilt": -1.2,
            "updatedAt": "2026-11-30T10:00:00",
        },
        {
            "id": "note-2",
            "title": "Focus Hari Ini 🎯",
            "body": "1. Beresin kerjaan prioritas\n2. Minum air putih yang cukup 💧\n3. Istirahat mata tiap 25 menit",
            "color": "matcha",
            "pinned": False,
            "tilt": 1.1,
            "updatedAt": "2026-11-30T10:00:00",
        },
        {
            "id": "note-3",
            "title": "Ide Random 💡",
            "body": "Drop ide, link, atau pengingat cepat di sini biar nggak lupa pas lagi multitasking di Monitor 1.",
            "color": "blush",
            "pinned": False,
            "tilt": -0.7,
            "updatedAt": "2026-11-30T10:00:00",
        },
    ],
    "todos": [
        {"id": "todo-1", "text": "Cek jadwal & prioritas hari ini", "done": False},
        {"id": "todo-2", "text": "Minum kopi / matcha dulu ☕", "done": True},
        {"id": "todo-3", "text": "Rapikan meja kerja biar makin fokus", "done": False},
    ],
    "weeklyTodos": {},
    "events": {},
    "gcalUrls": [],
    "meetingNotify": True,
    "meetingAiProvider": "ollama",
    "meetingOllamaModel": "",
    "meetingGeminiApiKey": "",
    "meetingGeminiModel": "gemini-2.5-flash",
    "wallpaperIndex": 0,
}

DEFAULT_CONFIG = {
    "monitorIndex": 1,  # 1 = Monitor 2 (secondary)
    "desktopMode": True,  # True = pinned behind windows (HWND_BOTTOM, hidden from Alt+Tab)
    "port": 18420,
}

STATE_LOCK = threading.Lock()
WALLPAPER_LOCK = threading.Lock()
WEATHER_CACHE = {"ts": 0, "data": None}
WEATHER_LOC_CACHE = {"ts": 0, "data": None}
GCAL_SYNC = GoogleCalendarSync(DATA_DIR)
MEETING_AI = MeetingAIAssistant(BASE_DIR)


def load_json(path: Path, default: dict) -> dict:
    if path.exists():
        try:
            with path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(default)
            merged.update(data)
            return merged
        except Exception:
            pass
    return dict(default)


def save_json(path: Path, data: dict) -> None:
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def sync_meeting_ai_from_state(state: dict) -> dict:
    return MEETING_AI.configure_ai(
        provider=state.get("meetingAiProvider", "ollama"),
        ollama_model=state.get("meetingOllamaModel", ""),
        gemini_api_key=state.get("meetingGeminiApiKey", ""),
        gemini_model=state.get("meetingGeminiModel", "gemini-2.5-flash"),
    )


sync_meeting_ai_from_state(load_json(STATE_FILE, DEFAULT_STATE))


def get_monitors():
    """Return list of monitor dicts sorted with primary first, secondary second."""
    monitors = []
    for hmon, hdc, rect in win32api.EnumDisplayMonitors(None, None):
        info = win32api.GetMonitorInfo(hmon)
        m_rect = info["Monitor"]
        w_rect = info["Work"]
        is_primary = bool(info["Flags"] & win32con.MONITORINFOF_PRIMARY)
        monitors.append(
            {
                "device": info.get("Device", ""),
                "primary": is_primary,
                "x": m_rect[0],
                "y": m_rect[1],
                "w": m_rect[2] - m_rect[0],
                "h": m_rect[3] - m_rect[1],
                "work_x": w_rect[0],
                "work_y": w_rect[1],
                "work_w": w_rect[2] - w_rect[0],
                "work_h": w_rect[3] - w_rect[1],
            }
        )
    monitors.sort(key=lambda m: (not m["primary"], m["x"], m["y"]))
    return monitors


def get_startup_shortcut_path() -> Path:
    appdata = os.environ.get("APPDATA", str(Path.home() / "AppData/Roaming"))
    return Path(appdata) / "Microsoft/Windows/Start Menu/Programs/Startup/GenZ-Wallboard.lnk"


def get_startmenu_shortcut_path() -> Path:
    appdata = os.environ.get("APPDATA", str(Path.home() / "AppData/Roaming"))
    return Path(appdata) / "Microsoft/Windows/Start Menu/Programs/GenZ Wallboard.lnk"


RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_REG_NAME = "GenZWallboard"


def _is_registry_autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, RUN_REG_NAME)
            return bool(val)
    except OSError:
        return False


def is_autostart_enabled() -> bool:
    return get_startup_shortcut_path().exists() or _is_registry_autostart_enabled()


def create_shortcut(lnk_path: Path, target: str, args: str, workdir: str, icon: str):
    lnk_path.parent.mkdir(parents=True, exist_ok=True)
    ps_script = f"""
$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut('{str(lnk_path).replace("'", "''")}')
$sc.TargetPath = '{target.replace("'", "''")}'
$sc.Arguments = '{args.replace("'", "''")}'
$sc.WorkingDirectory = '{workdir.replace("'", "''")}'
$sc.IconLocation = '{icon.replace("'", "''")}'
$sc.Description = 'Gen-Z Bento Desktop Wallboard for Monitor 2'
$sc.Save()
"""
    subprocess.run(
        ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=False,
    )


def set_autostart(enabled: bool):
    lnk = get_startup_shortcut_path()
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    if not pythonw.exists():
        pythonw = Path(sys.executable)
    cmd_str = f'"{pythonw}" "{BASE_DIR / "app.py"}"'

    if enabled:
        create_shortcut(
            lnk,
            str(pythonw),
            f'"{BASE_DIR / "app.py"}"',
            str(BASE_DIR),
            str(ICON_FILE),
        )
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
                winreg.SetValueEx(key, RUN_REG_NAME, 0, winreg.REG_SZ, cmd_str)
        except OSError:
            pass
    else:
        if lnk.exists():
            try:
                lnk.unlink()
            except Exception:
                pass
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, RUN_REG_NAME)
        except OSError:
            pass


def ensure_tray_icon():
    """Generate a crisp modern Gen-Z Bento Glass tray icon (.ico)."""
    if ICON_FILE.exists():
        return str(ICON_FILE)
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Soft gradient-like rounded squircle background
    draw.rounded_rectangle([4, 4, 60, 60], radius=16, fill=(24, 24, 38, 255), outline=(255, 180, 140, 230), width=3)
    # Bento mini tiles inside icon
    draw.rounded_rectangle([12, 12, 34, 34], radius=6, fill=(255, 159, 128, 255))
    draw.rounded_rectangle([38, 12, 52, 26], radius=5, fill=(148, 226, 213, 255))
    draw.rounded_rectangle([38, 30, 52, 52], radius=5, fill=(203, 166, 247, 255))
    draw.rounded_rectangle([12, 38, 34, 52], radius=5, fill=(249, 226, 175, 255))
    img.save(ICON_FILE, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    return str(ICON_FILE)


# -------------------- Daily Wallpaper Engine --------------------
class WallpaperEngine:
    def __init__(self):
        self.meta_file = CACHE_DIR / "bing_meta.json"
        self.items = []
        self.last_fetch_date = ""

    def _http_get(self, url: str, timeout: int = 10) -> bytes:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()

    def _list_folder_media(self, folder: Path, route_prefix: str, source_tag: str, catalog_meta: dict | None = None):
        img_exts = {".jpg", ".jpeg", ".png", ".webp"}
        vid_exts = {".mp4", ".webm"}
        items = []
        if not folder.exists():
            return items
        for p in sorted(folder.iterdir()):
            ext = p.suffix.lower()
            if not p.is_file() or (ext not in img_exts and ext not in vid_exts):
                continue
            meta = (catalog_meta or {}).get(p.name, {})
            media_type = "video" if ext in vid_exts else "image"
            items.append(
                {
                    "id": f"{source_tag}-{p.name}",
                    "url": f"/wallpapers/{route_prefix}/{urllib.parse.quote(p.name)}",
                    "title": meta.get("title") or p.stem.replace("_", " ").replace("-", " "),
                    "credit": meta.get("credit") or ("Nature Collection" if source_tag == "nature" else "Custom Wallpaper"),
                    "source": source_tag,
                    "mediaType": media_type,
                }
            )
        return items

    def _list_nature_wallpapers(self):
        meta_map = {}
        cat_file = NATURE_DIR / "catalog.json"
        if cat_file.exists():
            try:
                for entry in json.loads(cat_file.read_text(encoding="utf-8")):
                    if entry.get("filename"):
                        meta_map[entry["filename"]] = entry
            except Exception:
                pass
        return self._list_folder_media(NATURE_DIR, "nature", "nature", meta_map)

    def _list_custom_wallpapers(self):
        return self._list_folder_media(CUSTOM_DIR, "custom", "custom")

    def refresh_daily_catalog(self, force: bool = False, mode: str = "nature"):
        today = datetime.date.today().isoformat()
        with WALLPAPER_LOCK:
            nature_items = self._list_nature_wallpapers()
            custom_items = self._list_custom_wallpapers()

            if mode == "nature":
                combined = custom_items + nature_items
                if combined:
                    self.items = combined
                    self.last_fetch_date = today
                    return combined

            bing_items = []
            # Try cached Bing metadata for today first
            if not force and self.meta_file.exists():
                try:
                    cached = json.loads(self.meta_file.read_text(encoding="utf-8"))
                    if cached.get("date") == today and cached.get("items"):
                        bing_items = cached["items"]
                except Exception:
                    pass

            if not bing_items:
                try:
                    raw = self._http_get(
                        "https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=8&mkt=en-US",
                        timeout=8,
                    )
                    payload = json.loads(raw.decode("utf-8"))
                    for img in payload.get("images", []):
                        urlbase = img.get("urlbase", "")
                        startdate = img.get("startdate", today)
                        if not urlbase:
                            continue
                        full_url = f"https://www.bing.com{urlbase}_1920x1080.jpg"
                        fname = f"bing_{startdate}_{hashlib.md5(urlbase.encode()).hexdigest()[:6]}.jpg"
                        copyright_text = img.get("copyright", "Daily Curated Photo")
                        title = img.get("title") or copyright_text.split("(")[0].strip()
                        bing_items.append(
                            {
                                "id": f"bing-{startdate}",
                                "remote_url": full_url,
                                "filename": fname,
                                "url": f"/wallpapers/cache/{fname}",
                                "title": title,
                                "credit": copyright_text,
                                "date": startdate,
                                "source": "bing",
                                "mediaType": "image",
                            }
                        )
                    if bing_items:
                        save_json(self.meta_file, {"date": today, "items": bing_items})
                except Exception:
                    if self.meta_file.exists():
                        try:
                            cached = json.loads(self.meta_file.read_text(encoding="utf-8"))
                            bing_items = cached.get("items", [])
                        except Exception:
                            pass
                    if not bing_items:
                        for p in sorted(CACHE_DIR.glob("*.jpg"), reverse=True):
                            bing_items.append(
                                {
                                    "id": p.stem,
                                    "filename": p.name,
                                    "url": f"/wallpapers/cache/{p.name}",
                                    "title": "Cached Daily Wallpaper",
                                    "credit": "Offline Cache",
                                    "source": "cache",
                                    "mediaType": "image",
                                }
                            )

            if mode == "bing":
                self.items = bing_items or nature_items
            else:
                self.items = custom_items + nature_items + bing_items
            self.last_fetch_date = today
            return self.items

    def ensure_downloaded(self, item: dict) -> dict:
        if item.get("source") == "bing" and item.get("filename"):
            local_path = CACHE_DIR / item["filename"]
            if not local_path.exists() and item.get("remote_url"):
                try:
                    data = self._http_get(item["remote_url"], timeout=12)
                    tmp = local_path.with_suffix(".tmp")
                    tmp.write_bytes(data)
                    os.replace(tmp, local_path)
                except Exception:
                    return {**item, "url": item.get("remote_url", "")}
        return item

    def get_wallpaper(self, index: int = 0, force_refresh: bool = False, mode: str = "nature") -> dict:
        items = self.refresh_daily_catalog(force=force_refresh, mode=mode)
        if not items:
            return {
                "id": "procedural-aurora",
                "url": "",
                "title": "Ambient Aurora Mesh",
                "credit": "Live Procedural Wallpaper",
                "source": "procedural",
                "mediaType": "image",
                "mode": mode,
                "total": 1,
                "index": 0,
            }
        # Auto-rotate nature scenery daily by day-of-year + user shuffle offset
        day_offset = datetime.date.today().timetuple().tm_yday if mode == "nature" else 0
        idx = (day_offset + index) % len(items)
        chosen = self.ensure_downloaded(items[idx])
        return {
            **chosen,
            "mediaType": chosen.get("mediaType", "image"),
            "mode": mode,
            "index": idx,
            "total": len(items),
            "date": datetime.date.today().isoformat(),
        }


WALLPAPER_ENGINE = WallpaperEngine()


def _detect_weather_location(force: bool = False) -> tuple[float, float, str]:
    now = time.time()
    if not force and WEATHER_LOC_CACHE["data"] and (now - WEATHER_LOC_CACHE["ts"] < 21600):
        return WEATHER_LOC_CACHE["data"]

    providers = (
        (
            "https://ipwho.is/",
            lambda d: (d.get("latitude"), d.get("longitude"), d.get("city")) if d.get("success", True) else (None, None, None),
        ),
        (
            "http://ip-api.com/json/?fields=status,city,lat,lon",
            lambda d: (d.get("lat"), d.get("lon"), d.get("city")) if d.get("status") == "success" else (None, None, None),
        ),
        (
            "https://ipapi.co/json/",
            lambda d: (d.get("latitude"), d.get("longitude"), d.get("city")),
        ),
    )
    for url, extractor in providers:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "GenZWallboard/1.0"})
            with urllib.request.urlopen(req, timeout=5) as r:
                loc = json.loads(r.read().decode("utf-8"))
            lat, lon, city = extractor(loc)
            if lat is not None and lon is not None:
                resolved = (float(lat), float(lon), str(city or "Local").strip() or "Local")
                WEATHER_LOC_CACHE["ts"] = now
                WEATHER_LOC_CACHE["data"] = resolved
                return resolved
        except Exception:
            continue

    if WEATHER_LOC_CACHE["data"]:
        return WEATHER_LOC_CACHE["data"]
    raise ValueError("Unable to detect location")


def fetch_weather(force: bool = False):
    now = time.time()
    if not force and WEATHER_CACHE["data"] and (now - WEATHER_CACHE["ts"] < 1800):
        return WEATHER_CACHE["data"]
    try:
        lat, lon, city = _detect_weather_location(force=force)
        w_url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            "&current=temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,is_day,wind_speed_10m"
            "&hourly=temperature_2m,weather_code,precipitation_probability,is_day"
            "&forecast_days=2&timezone=auto"
        )
        req2 = urllib.request.Request(w_url, headers={"User-Agent": "GenZWallboard/1.0"})
        with urllib.request.urlopen(req2, timeout=6) as r2:
            w = json.loads(r2.read().decode("utf-8"))
        cur = w.get("current", {})
        cur_time = str(cur.get("time") or "")
        cur_hour_key = cur_time[:13]

        hourly_raw = w.get("hourly", {})
        h_times = hourly_raw.get("time") or []
        h_temps = hourly_raw.get("temperature_2m") or []
        h_codes = hourly_raw.get("weather_code") or []
        h_rains = hourly_raw.get("precipitation_probability") or []
        h_days = hourly_raw.get("is_day") or []

        hourly = []
        for idx, t_str in enumerate(h_times):
            if cur_hour_key and str(t_str)[:13] <= cur_hour_key:
                continue
            hhmm = str(t_str)[11:16] if len(str(t_str)) >= 16 else str(t_str)
            hourly.append(
                {
                    "time": hhmm,
                    "temp": round(h_temps[idx]) if idx < len(h_temps) and h_temps[idx] is not None else 0,
                    "code": int(h_codes[idx]) if idx < len(h_codes) and h_codes[idx] is not None else 0,
                    "rainProb": int(h_rains[idx]) if idx < len(h_rains) and h_rains[idx] is not None else 0,
                    "isDay": bool(h_days[idx]) if idx < len(h_days) and h_days[idx] is not None else True,
                }
            )
            if len(hourly) >= 5:
                break

        result = {
            "ok": True,
            "city": city,
            "temp": round(cur.get("temperature_2m", 0)),
            "feelsLike": round(cur.get("apparent_temperature", cur.get("temperature_2m", 0))),
            "humidity": int(round(cur.get("relative_humidity_2m", 0))),
            "windSpeed": round(cur.get("wind_speed_10m", 0)),
            "code": int(cur.get("weather_code", 0)),
            "isDay": bool(cur.get("is_day", 1)),
            "hourly": hourly,
            "updatedAt": datetime.datetime.now().strftime("%H:%M"),
        }
        WEATHER_CACHE["ts"] = now
        WEATHER_CACHE["data"] = result
        return result
    except Exception as e:
        if WEATHER_CACHE["data"]:
            return WEATHER_CACHE["data"]
        return {"ok": False, "error": str(e)}


class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_uint32),
        ("dwMemoryLoad", ctypes.c_uint32),
        ("ullTotalPhys", ctypes.c_uint64),
        ("ullAvailPhys", ctypes.c_uint64),
        ("ullTotalPageFile", ctypes.c_uint64),
        ("ullAvailPageFile", ctypes.c_uint64),
        ("ullTotalVirtual", ctypes.c_uint64),
        ("ullAvailVirtual", ctypes.c_uint64),
        ("ullAvailExtendedVirtual", ctypes.c_uint64),
    ]


class SystemMonitor:
    """Lightweight Win32 CPU & RAM usage monitor with rolling history buffer."""

    def __init__(self, max_points: int = 36):
        self._lock = threading.Lock()
        self._prev_times = self._read_cpu_times()
        self._cpu_hist = collections.deque(maxlen=max_points)
        self._mem_hist = collections.deque(maxlen=max_points)
        self._last_sample = {"cpu": 0.0, "mem": 0.0, "memUsedGb": 0.0, "memTotalGb": 0.0}
        self._started = False

    @staticmethod
    def _ft_to_int(ft: _FILETIME) -> int:
        return (ft.dwHighDateTime << 32) | ft.dwLowDateTime

    def _read_cpu_times(self) -> tuple[int, int, int]:
        idle, kernel, user = _FILETIME(), _FILETIME(), _FILETIME()
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
        return self._ft_to_int(idle), self._ft_to_int(kernel), self._ft_to_int(user)

    def _read_memory(self) -> tuple[float, float, float]:
        mem = _MEMORYSTATUSEX()
        mem.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
        total_gb = mem.ullTotalPhys / (1024**3)
        used_gb = max(0.0, (mem.ullTotalPhys - mem.ullAvailPhys) / (1024**3))
        pct = (used_gb / total_gb * 100.0) if total_gb > 0 else float(mem.dwMemoryLoad)
        return round(pct, 1), round(used_gb, 1), round(total_gb, 1)

    def sample(self) -> dict:
        with self._lock:
            cur = self._read_cpu_times()
            prev = self._prev_times
            self._prev_times = cur
            di = cur[0] - prev[0]
            dk = cur[1] - prev[1]
            du = cur[2] - prev[2]
            total = dk + du
            cpu_pct = round(max(0.0, min(100.0, (1.0 - di / total) * 100.0)), 1) if total > 0 else self._last_sample["cpu"]
            mem_pct, used_gb, total_gb = self._read_memory()
            self._cpu_hist.append(cpu_pct)
            self._mem_hist.append(mem_pct)
            self._last_sample = {
                "cpu": cpu_pct,
                "mem": mem_pct,
                "memUsedGb": used_gb,
                "memTotalGb": total_gb,
            }
            return self._build_payload()

    def _build_payload(self) -> dict:
        return {
            "ok": True,
            "cpu": self._last_sample["cpu"],
            "mem": self._last_sample["mem"],
            "memUsedGb": self._last_sample["memUsedGb"],
            "memTotalGb": self._last_sample["memTotalGb"],
            "cores": os.cpu_count() or 1,
            "history": {
                "cpu": list(self._cpu_hist),
                "mem": list(self._mem_hist),
            },
        }

    def start_background(self, interval_sec: float = 2.0):
        with self._lock:
            if self._started:
                return
            self._started = True

        def _loop():
            time.sleep(0.35)
            while True:
                try:
                    self.sample()
                except Exception:
                    pass
                time.sleep(interval_sec)

        threading.Thread(target=_loop, daemon=True).start()

    def snapshot(self) -> dict:
        with self._lock:
            if self._cpu_hist:
                return self._build_payload()
        return self.sample()


SYSTEM_MONITOR = SystemMonitor(max_points=36)


NEWS_CACHE = {}
NEWS_FEEDS = {
    "top": [
        "https://news.google.com/rss?hl=id&gl=ID&ceid=ID:id",
        "https://www.antaranews.com/rss/terkini.xml",
    ],
    "bisnis": [
        "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=id&gl=ID&ceid=ID:id",
        "https://www.antaranews.com/rss/ekonomi.xml",
    ],
    "tekno": [
        "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=id&gl=ID&ceid=ID:id",
        "https://www.antaranews.com/rss/tekno.xml",
    ],
}


def _relative_time_id(pub_str: str) -> str:
    if not pub_str:
        return ""
    try:
        dt = email.utils.parsedate_to_datetime(pub_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        now = datetime.datetime.now(datetime.timezone.utc)
        diff_sec = max(0, int((now - dt.astimezone(datetime.timezone.utc)).total_seconds()))
        if diff_sec < 120:
            return "Baru saja"
        if diff_sec < 3600:
            return f"{diff_sec // 60}m lalu"
        if diff_sec < 86400:
            return f"{diff_sec // 3600}j lalu"
        return f"{diff_sec // 86400}h lalu"
    except Exception:
        return ""


def fetch_indonesia_news(category: str = "top", force: bool = False) -> dict:
    cat = category if category in NEWS_FEEDS else "top"
    now = time.time()
    cached = NEWS_CACHE.get(cat)
    if not force and cached and (now - cached["ts"] < 900):
        return cached["data"]

    for feed_url in NEWS_FEEDS[cat]:
        try:
            req = urllib.request.Request(
                feed_url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read()
            root = ET.fromstring(raw)
            items = []
            for el in root.findall("./channel/item")[:15]:
                raw_title = (el.findtext("title") or "").strip()
                link = (el.findtext("link") or "").strip()
                source = (el.findtext("source") or "").strip()
                pub = (el.findtext("pubDate") or "").strip()

                title = raw_title
                if not source and " - " in raw_title:
                    parts = raw_title.rsplit(" - ", 1)
                    title, source = parts[0].strip(), parts[1].strip()
                elif source and raw_title.endswith(f" - {source}"):
                    title = raw_title[: -(len(source) + 3)].strip()

                if not title:
                    continue
                items.append(
                    {
                        "title": title,
                        "source": source or "Berita ID",
                        "timeAgo": _relative_time_id(pub),
                        "link": link,
                    }
                )
            if items:
                result = {
                    "ok": True,
                    "category": cat,
                    "updatedAt": datetime.datetime.now().strftime("%H:%M"),
                    "items": items,
                }
                NEWS_CACHE[cat] = {"ts": now, "data": result}
                return result
        except Exception:
            continue

    if cached:
        return cached["data"]
    return {"ok": False, "category": cat, "items": []}


# -------------------- Local HTTP Server --------------------
class WallboardHTTPHandler(http.server.BaseHTTPRequestHandler):
    controller = None

    def log_message(self, format, *args):
        pass  # keep silent in background

    def _send_json(self, obj, status=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_file(self, path: Path):
        if not path.exists() or not path.is_file():
            self.send_error(404)
            return
        ctype, _ = mimetypes.guess_type(str(path))
        if not ctype:
            ctype = "application/octet-stream"
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path

        if route == "/api/ping":
            return self._send_json({"ok": True})

        if route == "/api/debug":
            ctrl = self.controller
            return self._send_json(ctrl.get_debug_info() if ctrl else {})

        if route == "/api/state":
            with STATE_LOCK:
                state = load_json(STATE_FILE, DEFAULT_STATE)
            return self._send_json(state)

        if route == "/api/wallpaper/today":
            qs = urllib.parse.parse_qs(parsed.query)
            force = qs.get("force", ["0"])[0] == "1"
            with STATE_LOCK:
                state = load_json(STATE_FILE, DEFAULT_STATE)
            idx = int(state.get("wallpaperIndex", 0))
            mode = qs.get("mode", [state.get("wallpaperMode", "nature")])[0]
            wp = WALLPAPER_ENGINE.get_wallpaper(idx, force_refresh=force, mode=mode)
            return self._send_json(wp)

        if route == "/api/weather":
            qs = urllib.parse.parse_qs(parsed.query)
            force = qs.get("force", ["0"])[0] == "1"
            return self._send_json(fetch_weather(force=force))

        if route == "/api/system":
            return self._send_json(SYSTEM_MONITOR.snapshot())

        if route == "/api/news":
            qs = urllib.parse.parse_qs(parsed.query)
            cat = qs.get("cat", ["top"])[0]
            force = qs.get("force", ["0"])[0] == "1"
            return self._send_json(fetch_indonesia_news(cat, force=force))

        if route == "/api/gcal":
            qs = urllib.parse.parse_qs(parsed.query)
            force = qs.get("force", ["0"])[0] == "1"
            with STATE_LOCK:
                state = load_json(STATE_FILE, DEFAULT_STATE)
            urls = state.get("gcalUrls", [])
            return self._send_json(GCAL_SYNC.get_events(urls, force=force))

        if route == "/api/meeting/status":
            return self._send_json(MEETING_AI.get_status())

        if route == "/api/meeting/models":
            qs = urllib.parse.parse_qs(parsed.query)
            provider = qs.get("provider", ["ollama"])[0]
            if provider == "gemini":
                return self._send_json(MEETING_AI.list_gemini_models())
            return self._send_json(MEETING_AI.list_ollama_models())

        if route == "/api/meeting/list":
            return self._send_json({"ok": True, "items": MEETING_AI.list_meetings()})

        if route == "/api/meeting/item":
            qs = urllib.parse.parse_qs(parsed.query)
            mid = qs.get("id", [""])[0]
            item = MEETING_AI.get_meeting(mid)
            if not item:
                return self._send_json({"ok": False, "error": "Not found"}, status=404)
            return self._send_json({"ok": True, "item": item})

        if route.startswith("/wallpapers/"):
            rel = urllib.parse.unquote(route[len("/wallpapers/"):]).lstrip("/")
            target = (WALLPAPER_DIR / rel).resolve()
            if WALLPAPER_DIR.resolve() in target.parents:
                return self._send_file(target)
            self.send_error(403)
            return

        # Serve static frontend from web/
        if route == "/" or route == "":
            return self._send_file(WEB_DIR / "index.html")
        rel = urllib.parse.unquote(route).lstrip("/")
        target = (WEB_DIR / rel).resolve()
        if WEB_DIR.resolve() in target.parents:
            return self._send_file(target)
        self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        length = int(self.headers.get("Content-Length", "0") or 0)
        body = self.rfile.read(length) if length > 0 else b""

        if route == "/api/state":
            try:
                incoming = json.loads(body.decode("utf-8"))
                with STATE_LOCK:
                    current = load_json(STATE_FILE, DEFAULT_STATE)
                    current.update(incoming)
                    save_json(STATE_FILE, current)
                sync_meeting_ai_from_state(current)
                return self._send_json({"ok": True})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/wallpaper/next":
            with STATE_LOCK:
                state = load_json(STATE_FILE, DEFAULT_STATE)
                mode = state.get("wallpaperMode", "nature")
                items = WALLPAPER_ENGINE.refresh_daily_catalog(mode=mode)
                total = max(len(items), 1)
                new_idx = (int(state.get("wallpaperIndex", 0)) + 1) % total
                state["wallpaperIndex"] = new_idx
                save_json(STATE_FILE, state)
            wp = WALLPAPER_ENGINE.get_wallpaper(new_idx, mode=mode)
            return self._send_json(wp)

        if route == "/api/wallpaper/mode":
            try:
                payload = json.loads(body.decode("utf-8"))
                mode = payload.get("mode", "nature")
                if mode not in ("nature", "bing", "all"):
                    mode = "nature"
                with STATE_LOCK:
                    state = load_json(STATE_FILE, DEFAULT_STATE)
                    state["wallpaperMode"] = mode
                    state["wallpaperIndex"] = 0
                    save_json(STATE_FILE, state)
                wp = WALLPAPER_ENGINE.get_wallpaper(0, force_refresh=True, mode=mode)
                return self._send_json(wp)
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/wallpaper/upload":
            try:
                payload = json.loads(body.decode("utf-8"))
                import base64

                filename = Path(payload.get("name", "custom.jpg")).name
                ext = Path(filename).suffix.lower()
                if ext not in {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".webm"}:
                    ext = ".jpg"
                safe_name = f"custom_{int(time.time())}{ext}"
                b64 = payload.get("data", "")
                if "," in b64:
                    b64 = b64.split(",", 1)[1]
                raw = base64.b64decode(b64)
                dest = CUSTOM_DIR / safe_name
                dest.write_bytes(raw)
                with STATE_LOCK:
                    state = load_json(STATE_FILE, DEFAULT_STATE)
                    mode = state.get("wallpaperMode", "nature")
                    items = WALLPAPER_ENGINE.refresh_daily_catalog(force=True, mode=mode)
                    day_offset = datetime.date.today().timetuple().tm_yday if mode == "nature" else 0
                    target_pos = next((i for i, it in enumerate(items) if it["id"] == f"custom-{safe_name}"), 0)
                    new_idx = (target_pos - day_offset) % max(len(items), 1)
                    state["wallpaperIndex"] = new_idx
                    save_json(STATE_FILE, state)
                wp = WALLPAPER_ENGINE.get_wallpaper(new_idx, mode=mode)
                return self._send_json({"ok": True, "wallpaper": wp})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/open-wallpapers-folder":
            os.startfile(str(CUSTOM_DIR))
            return self._send_json({"ok": True})

        if route == "/api/open-url":
            try:
                payload = json.loads(body.decode("utf-8"))
                url = str(payload.get("url", "")).strip()
                if url.startswith(("http://", "https://")):
                    webbrowser.open(url)
                    return self._send_json({"ok": True})
                return self._send_json({"ok": False, "error": "Invalid URL"}, status=400)
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/meeting/start":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                title = str(payload.get("title") or "")
                mode = str(payload.get("mode") or "online")
                participants = payload.get("participants")
                ai_provider = payload.get("aiProvider")
                ai_model = payload.get("aiModel")
                gemini_api_key = payload.get("geminiApiKey")
                return self._send_json(
                    MEETING_AI.start_recording(
                        title=title,
                        mode=mode,
                        participants=participants,
                        ai_provider=ai_provider,
                        ai_model=ai_model,
                        gemini_api_key=gemini_api_key,
                    )
                )
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/meeting/config":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                with STATE_LOCK:
                    current = load_json(STATE_FILE, DEFAULT_STATE)
                    if "aiProvider" in payload:
                        current["meetingAiProvider"] = "gemini" if payload["aiProvider"] == "gemini" else "ollama"
                    if "ollamaModel" in payload:
                        current["meetingOllamaModel"] = str(payload["ollamaModel"] or "").strip()
                    if "geminiApiKey" in payload:
                        current["meetingGeminiApiKey"] = str(payload["geminiApiKey"] or "").strip()
                    if "geminiModel" in payload:
                        current["meetingGeminiModel"] = str(payload["geminiModel"] or "gemini-2.5-flash").strip()
                    save_json(STATE_FILE, current)
                status = sync_meeting_ai_from_state(current)
                return self._send_json({"ok": True, "status": status})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/meeting/models":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                provider = str(payload.get("provider") or "ollama").strip().lower()
                if provider == "gemini":
                    api_key = str(payload.get("geminiApiKey") or "")
                    return self._send_json(MEETING_AI.list_gemini_models(api_key=api_key))
                return self._send_json(MEETING_AI.list_ollama_models())
            except Exception as e:
                return self._send_json({"ok": False, "models": [], "error": str(e)}, status=400)

        if route == "/api/meeting/regenerate":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                mid = str(payload.get("id") or "")
                res = MEETING_AI.regenerate_mom(
                    mid,
                    ai_provider=payload.get("aiProvider"),
                    ai_model=payload.get("aiModel"),
                    gemini_api_key=payload.get("geminiApiKey"),
                )
                return self._send_json(res, status=200 if res.get("ok") else 400)
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/meeting/stop":
            return self._send_json(MEETING_AI.stop_recording())

        if route == "/api/meeting/delete":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                ok = MEETING_AI.delete_meeting(str(payload.get("id") or ""))
                return self._send_json({"ok": ok})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/meeting/rename":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                mid = str(payload.get("id") or "")
                new_title = str(payload.get("title") or "")
                res = MEETING_AI.rename_meeting(mid, new_title)
                return self._send_json(res, status=200 if res.get("ok") else 400)
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/meeting/participants":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                mid = str(payload.get("id") or "")
                participants = payload.get("participants", [])
                res = MEETING_AI.update_participants(mid, participants)
                return self._send_json(res, status=200 if res.get("ok") else 400)
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/meeting/open-folder":
            os.startfile(str(MEETING_AI.meetings_dir))
            return self._send_json({"ok": True})

        if route == "/api/meeting/open-docx":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                mid = str(payload.get("id") or "")
                docx_path = MEETING_AI.ensure_docx(mid)
                if not docx_path or not docx_path.exists():
                    return self._send_json({"ok": False, "error": "File Word tidak ditemukan"}, status=404)
                os.startfile(str(docx_path))
                return self._send_json({"ok": True, "path": str(docx_path)})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        if route == "/api/notify/test":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                ev_title = str(payload.get("eventTitle") or payload.get("message") or "Tes Pengingat Meeting Google Calendar")
                ev_time = str(payload.get("time") or datetime.datetime.now().strftime("%H:%M"))
                meet_link = str(payload.get("meetLink") or "")
                if self.controller:
                    self.controller.show_foreground_meeting_popup(
                        title=ev_title,
                        ev_time=ev_time,
                        meet_link=meet_link,
                        start_ts=time.time() + 60,
                    )
                    self.controller.show_tray_notification("🔔 Meeting 1 Menit Lagi!", f"{ev_time} — {ev_title}")
                return self._send_json({"ok": True})
            except Exception as e:
                return self._send_json({"ok": False, "error": str(e)}, status=400)

        self.send_error(404)


# -------------------- Edge Host + Desktop Pinning + Tray Icon --------------------
def find_edge_exe() -> str:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise FileNotFoundError("Microsoft Edge or Chrome not found.")


class WallboardController:
    def __init__(self):
        self.config = load_json(CONFIG_FILE, DEFAULT_CONFIG)
        self.port = self._pick_port(self.config.get("port", 18420))
        self.url = f"http://127.0.0.1:{self.port}/"
        self.server = None
        self.browser_proc = None
        self.browser_hwnd = None
        self.running = True
        self.tray_hwnd = None
        self.window_title_marker = "Gen-Z Wallboard"

    def _pick_port(self, preferred: int) -> int:
        for p in [preferred] + list(range(18421, 18440)):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(("127.0.0.1", p))
                    return p
                except OSError:
                    continue
        return 18420

    def start_server(self):
        SYSTEM_MONITOR.start_background(interval_sec=2.0)
        WallboardHTTPHandler.controller = self
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", self.port), WallboardHTTPHandler)
        t = threading.Thread(target=self.server.serve_forever, daemon=True)
        t.start()

    def get_target_monitor(self):
        monitors = get_monitors()
        idx = self.config.get("monitorIndex", 1)
        if idx >= len(monitors):
            idx = len(monitors) - 1
        return monitors[idx]

    def _kill_existing_wallboard_browser(self):
        # Terminate any stray Edge instance running with our dedicated profile dir
        if self.browser_proc and self.browser_proc.poll() is None:
            try:
                self.browser_proc.terminate()
                self.browser_proc.wait(timeout=3)
            except Exception:
                pass
        # Also kill any leftover window with our exact title
        def cb(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if self.window_title_marker in title and "Chrome_WidgetWin" in win32gui.GetClassName(hwnd):
                    try:
                        _, pid = win32process.GetWindowThreadProcessId(hwnd)
                        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                    except Exception:
                        pass
            return True

        try:
            win32gui.EnumWindows(cb, None)
        except Exception:
            pass
        self.browser_hwnd = None

    def find_desktop_shell_hwnd(self):
        """Find the top-level Desktop window (Progman or WorkerW owning SHELLDLL_DefView)."""
        progman = win32gui.FindWindow("Progman", None)
        if progman and win32gui.FindWindowEx(progman, 0, "SHELLDLL_DefView", None):
            return progman

        found = []

        def enum_cb(hwnd, _):
            if win32gui.GetClassName(hwnd) == "WorkerW":
                if win32gui.FindWindowEx(hwnd, 0, "SHELLDLL_DefView", None):
                    found.append(hwnd)
                    return False
            return True

        try:
            win32gui.EnumWindows(enum_cb, None)
        except Exception:
            pass
        if found:
            return found[0]
        return progman or 0

    def pin_just_above_desktop(self, hwnd, rect=None, extra_flags=0):
        """Place hwnd directly ABOVE the static desktop wallpaper (Progman/WorkerW) and BELOW all normal app windows."""
        desktop_hwnd = self.find_desktop_shell_hwnd()
        if desktop_hwnd:
            prev = win32gui.GetWindow(desktop_hwnd, win32con.GW_HWNDPREV)
            if prev == hwnd and rect is None and extra_flags == 0:
                return  # Already sitting directly on top of static wallpaper
            insert_after = prev if (prev and prev != hwnd) else win32con.HWND_TOP
        else:
            insert_after = win32con.HWND_BOTTOM

        flags = win32con.SWP_NOACTIVATE | extra_flags
        if rect is None:
            win32gui.SetWindowPos(
                hwnd, insert_after, 0, 0, 0, 0, flags | win32con.SWP_NOMOVE | win32con.SWP_NOSIZE
            )
        else:
            x, y, w, h = rect
            win32gui.SetWindowPos(hwnd, insert_after, x, y, w, h, flags | win32con.SWP_SHOWWINDOW)

    def get_debug_info(self):
        hwnd = self.browser_hwnd
        desktop_hwnd = self.find_desktop_shell_hwnd()
        z_order = []

        def cb(h, _):
            z_order.append(h)
            return True

        try:
            win32gui.EnumWindows(cb, None)
        except Exception:
            pass

        z_wb = z_order.index(hwnd) if hwnd in z_order else -1
        z_desk = z_order.index(desktop_hwnd) if desktop_hwnd in z_order else -1
        return {
            "hwnd": hwnd,
            "exists": bool(hwnd and win32gui.IsWindow(hwnd)),
            "visible": bool(hwnd and win32gui.IsWindow(hwnd) and win32gui.IsWindowVisible(hwnd)),
            "iconic": bool(hwnd and win32gui.IsWindow(hwnd) and win32gui.IsIconic(hwnd)),
            "rect": list(win32gui.GetWindowRect(hwnd)) if (hwnd and win32gui.IsWindow(hwnd)) else None,
            "desktop_hwnd": desktop_hwnd,
            "desktop_class": win32gui.GetClassName(desktop_hwnd) if desktop_hwnd else None,
            "z_wallboard": z_wb,
            "z_desktop": z_desk,
            "wallboard_above_desktop": (z_wb != -1 and z_desk != -1 and z_wb < z_desk),
            "desktop_mode": bool(self.config.get("desktopMode", True)),
            "monitors": get_monitors(),
        }

    def _monitor_signature(self):
        return tuple((m["device"], m["primary"], m["x"], m["y"], m["w"], m["h"]) for m in get_monitors())

    def wait_for_external_display(self, max_wait_sec: int = 5):
        """Wait briefly on laptop boot/wake for external Monitor 2; falls back smoothly to laptop display if unplugged."""
        target_idx = int(self.config.get("monitorIndex", 1))
        if target_idx == 0:
            return
        for _ in range(max_wait_sec * 2):
            if not self.running:
                return
            if len(get_monitors()) > target_idx:
                return
            time.sleep(0.5)

    def handle_display_change(self):
        """Relocate wallboard automatically between External Monitor 2 and Laptop Desktop on connect/disconnect."""
        def _relocate():
            time.sleep(0.7)
            hwnd = self.browser_hwnd
            if hwnd and win32gui.IsWindow(hwnd):
                self.apply_window_placement()
                time.sleep(1.2)
                if self.browser_hwnd and win32gui.IsWindow(self.browser_hwnd):
                    self.apply_window_placement()
            elif self.running:
                self.launch_browser()

        threading.Thread(target=_relocate, daemon=True).start()

    def launch_browser(self):
        self._kill_existing_wallboard_browser()
        self.wait_for_external_display(max_wait_sec=5)
        exe = find_edge_exe()
        mon = self.get_target_monitor()

        args = [
            exe,
            f"--user-data-dir={str(PROFILE_DIR)}",
            "--kiosk",
            self.url,
            "--edge-kiosk-type=fullscreen",
            f"--window-position={mon['x']},{mon['y']}",
            f"--window-size={mon['w']},{mon['h']}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-session-crashed-bubble",
            "--disable-infobars",
            "--disable-features=msEdgeSidebarV2,EdgeCollections,msUndersideButton",
        ]
        self.browser_proc = subprocess.Popen(args)
        self.browser_hwnd = self._wait_for_browser_window(timeout=18.0)
        if self.browser_hwnd:
            time.sleep(0.35)
            self.apply_window_placement()
            # Reinforce Monitor 2 placement after Edge finishes kiosk fullscreen init
            time.sleep(1.0)
            self.apply_window_placement()

    def _wait_for_browser_window(self, timeout: float = 18.0):
        deadline = time.time() + timeout
        found = []

        while time.time() < deadline:
            found.clear()

            def enum_cb(hwnd, _):
                if not win32gui.IsWindow(hwnd) or not win32gui.IsWindowVisible(hwnd):
                    return True
                cls = win32gui.GetClassName(hwnd)
                if not cls.startswith("Chrome_WidgetWin_"):
                    return True
                title = win32gui.GetWindowText(hwnd)
                if self.window_title_marker in title:
                    found.append(hwnd)
                return True

            win32gui.EnumWindows(enum_cb, None)
            if found:
                return found[0]
            time.sleep(0.15)
        return None

    def apply_window_placement(self):
        hwnd = self.browser_hwnd
        if not hwnd or not win32gui.IsWindow(hwnd):
            return
        mon = self.get_target_monitor()
        desktop_mode = bool(self.config.get("desktopMode", True))

        ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        if desktop_mode:
            # Hide from taskbar & Alt+Tab
            ex_style = (ex_style | win32con.WS_EX_TOOLWINDOW) & ~win32con.WS_EX_APPWINDOW
        else:
            ex_style = (ex_style | win32con.WS_EX_APPWINDOW) & ~win32con.WS_EX_TOOLWINDOW

        # Restore if minimized during display disconnect / Win+D
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

        # Briefly hide so Windows Explorer immediately updates Taskbar & Alt+Tab
        win32gui.ShowWindow(hwnd, win32con.SW_HIDE)
        win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, ex_style)

        # Strip any border/caption styles to stay 100% frameless
        style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
        style = (style & ~(win32con.WS_CAPTION | win32con.WS_THICKFRAME | win32con.WS_MINIMIZEBOX | win32con.WS_MAXIMIZEBOX | win32con.WS_SYSMENU)) | win32con.WS_POPUP
        win32gui.SetWindowLong(hwnd, win32con.GWL_STYLE, style)

        # Explicitly show again so Chromium compositor resumes painting!
        win32gui.ShowWindow(hwnd, win32con.SW_SHOWNOACTIVATE)

        rect = (mon["x"], mon["y"], mon["w"], mon["h"])
        if desktop_mode:
            self.pin_just_above_desktop(hwnd, rect=rect, extra_flags=win32con.SWP_FRAMECHANGED)
        else:
            win32gui.SetWindowPos(
                hwnd,
                win32con.HWND_NOTOPMOST,
                mon["x"],
                mon["y"],
                mon["w"],
                mon["h"],
                win32con.SWP_FRAMECHANGED | win32con.SWP_SHOWWINDOW,
            )

    def keep_behind_loop(self):
        """Keep wallboard visible above desktop wallpaper, handle Win+D, sleep/wake, and external monitor connect/disconnect."""
        last_check_rect = 0.0
        last_heartbeat = time.time()
        last_mon_sig = self._monitor_signature()
        missing_since = 0.0

        while self.running:
            time.sleep(0.4)
            now = time.time()
            delta = now - last_heartbeat
            last_heartbeat = now

            # 1. Laptop sleep / hibernate wake recovery
            if delta > 15.0:
                time.sleep(2.5)
                self.wait_for_external_display(max_wait_sec=5)
                hwnd = self.browser_hwnd
                if hwnd and win32gui.IsWindow(hwnd):
                    self.apply_window_placement()
                else:
                    threading.Thread(target=self.launch_browser, daemon=True).start()
                last_mon_sig = self._monitor_signature()
                missing_since = 0.0
                continue

            hwnd = self.browser_hwnd
            if not hwnd or not win32gui.IsWindow(hwnd):
                # Auto-revive if GPU/display disconnect closed the Edge window
                if missing_since == 0.0:
                    missing_since = now
                elif now - missing_since > 6.0 and self.running:
                    missing_since = 0.0
                    threading.Thread(target=self.launch_browser, daemon=True).start()
                continue
            missing_since = 0.0

            if not self.config.get("desktopMode", True):
                continue

            try:
                # 2. Recover if hidden or Win+D minimized it
                if not win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
                    win32gui.ShowWindow(hwnd, win32con.SW_SHOWNOACTIVATE)

                # 3. External monitor disconnect/reconnect & bounds check (every 1.2s)
                rect = None
                if now - last_check_rect > 1.2:
                    last_check_rect = now
                    sig = self._monitor_signature()
                    if sig != last_mon_sig:
                        last_mon_sig = sig
                        self.handle_display_change()
                        continue
                    mon = self.get_target_monitor()
                    l, t, r, b = win32gui.GetWindowRect(hwnd)
                    if (l, t, r - l, b - t) != (mon["x"], mon["y"], mon["w"], mon["h"]):
                        rect = (mon["x"], mon["y"], mon["w"], mon["h"])

                self.pin_just_above_desktop(hwnd, rect=rect)
            except Exception:
                pass

    def toggle_monitor(self):
        monitors = get_monitors()
        if len(monitors) < 2:
            return
        self.config["monitorIndex"] = (self.config.get("monitorIndex", 1) + 1) % len(monitors)
        save_json(CONFIG_FILE, self.config)
        self.apply_window_placement()

    def toggle_desktop_mode(self):
        self.config["desktopMode"] = not self.config.get("desktopMode", True)
        save_json(CONFIG_FILE, self.config)
        self.apply_window_placement()

    def next_wallpaper_from_tray(self):
        try:
            req = urllib.request.Request(f"{self.url}api/wallpaper/next", data=b"{}", method="POST")
            urllib.request.urlopen(req, timeout=5)
            # Reload page gently via relaunch or let frontend poll? Frontend polls/listens or user clicks reload
            self.reload_browser()
        except Exception:
            pass

    def show_foreground_meeting_popup(self, title: str, ev_time: str = "", meet_link: str = "", start_ts: float = 0.0):
        """Launch a native Always-On-Top floating alert card on Monitor 1 (above all open Windows apps)."""
        popup_script = BASE_DIR / "meeting_popup.py"
        if not popup_script.exists():
            return
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        if not pythonw.exists():
            pythonw = Path(sys.executable)
        payload = json.dumps(
            {
                "title": title,
                "time": ev_time,
                "meetLink": meet_link,
                "startTs": start_ts or (time.time() + 60),
                "apiBase": self.url,
            },
            ensure_ascii=False,
        )
        try:
            subprocess.Popen(
                [str(pythonw), str(popup_script), payload],
                cwd=str(BASE_DIR),
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except Exception:
            pass

    def show_tray_notification(self, title: str, message: str):
        """Show a native Windows toast/balloon notification from the System Tray icon."""
        if not self.tray_hwnd:
            return
        try:
            nid = (
                self.tray_hwnd,
                1,
                win32gui.NIF_INFO,
                0,
                0,
                "",
                message[:250],
                10,
                title[:60],
                win32gui.NIIF_INFO,
            )
            win32gui.Shell_NotifyIcon(win32gui.NIM_MODIFY, nid)
        except Exception:
            pass

    def meeting_reminder_loop(self):
        """Monitor Google Calendar & local agendas and fire a native Windows notification 1 minute before start."""
        notified = set()
        last_day = datetime.date.today().isoformat()

        while self.running:
            time.sleep(10.0)
            try:
                now = datetime.datetime.now()
                today = now.strftime("%Y-%m-%d")
                if today != last_day:
                    notified.clear()
                    last_day = today

                with STATE_LOCK:
                    state = load_json(STATE_FILE, DEFAULT_STATE)
                if not state.get("meetingNotify", True):
                    continue

                candidates = []
                # 1. Google Calendar events (uses 10-min cache, no extra spam)
                gcal_data = GCAL_SYNC.get_events(state.get("gcalUrls", []), force=False)
                for ev in (gcal_data.get("eventsByDate") or {}).get(today, []):
                    if not ev.get("allDay") and not ev.get("isHoliday"):
                        candidates.append(ev)

                # 2. Local calendar agendas
                for ev in (state.get("events") or {}).get(today, []):
                    candidates.append(ev)

                for ev in candidates:
                    t_str = str(ev.get("time", "")).strip()
                    if len(t_str) != 5 or ":" not in t_str:
                        continue
                    try:
                        hh, mm = map(int, t_str.split(":"))
                        start_dt = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
                    except Exception:
                        continue

                    diff = (start_dt - now).total_seconds()
                    # Trigger right at 1 minute before start (0..65 seconds window)
                    if 0 <= diff <= 65:
                        key = f"{today}|{t_str}|{ev.get('title', '')}"
                        if key not in notified:
                            notified.add(key)
                            ev_title = ev.get("title") or "Meeting / Agenda"
                            msg = f"{t_str} — {ev_title}"
                            if ev.get("meetLink"):
                                msg += " (Klik Join di Popup)"
                            self.show_foreground_meeting_popup(
                                title=ev_title,
                                ev_time=t_str,
                                meet_link=str(ev.get("meetLink") or ""),
                                start_ts=start_dt.timestamp(),
                            )
                            self.show_tray_notification("🔔 Meeting 1 Menit Lagi!", msg)
            except Exception:
                pass

    def reload_browser(self):
        threading.Thread(target=self.launch_browser, daemon=True).start()

    def shutdown(self):
        self.running = False
        self._kill_existing_wallboard_browser()
        if self.server:
            try:
                self.server.shutdown()
            except Exception:
                pass
        if self.tray_hwnd:
            try:
                win32gui.Shell_NotifyIcon(win32gui.NIM_DELETE, (self.tray_hwnd, 1))
            except Exception:
                pass
            try:
                win32gui.PostQuitMessage(0)
            except Exception:
                pass

    # -------------------- Native Win32 System Tray --------------------
    def run_tray(self):
        WM_TRAY = win32con.WM_USER + 20
        ID_NEXT_WP = 1001
        ID_SWITCH_MON = 1002
        ID_TOGGLE_MODE = 1003
        ID_RELOAD = 1004
        ID_OPEN_DIR = 1005
        ID_AUTOSTART = 1006
        ID_EXIT = 1007

        controller = self

        def wnd_proc(hwnd, msg, wparam, lparam):
            if msg == WM_TRAY:
                if lparam == win32con.WM_RBUTTONUP or lparam == win32con.WM_LBUTTONUP:
                    menu = win32gui.CreatePopupMenu()
                    monitors = get_monitors()
                    cur_mon = controller.config.get("monitorIndex", 1) + 1
                    desktop_mode = controller.config.get("desktopMode", True)
                    autostart = is_autostart_enabled()

                    win32gui.AppendMenu(menu, win32con.MF_STRING, ID_NEXT_WP, "Ganti Wallpaper Berikutnya")
                    if len(monitors) > 1:
                        win32gui.AppendMenu(
                            menu,
                            win32con.MF_STRING,
                            ID_SWITCH_MON,
                            f"Pindah Monitor (Saat ini: Monitor {cur_mon})",
                        )
                    win32gui.AppendMenu(
                        menu,
                        win32con.MF_STRING | (win32con.MF_CHECKED if desktop_mode else 0),
                        ID_TOGGLE_MODE,
                        "Mode Desktop Wallboard (Di Belakang Jendela)",
                    )
                    win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
                    win32gui.AppendMenu(menu, win32con.MF_STRING, ID_RELOAD, "Reload Wallboard")
                    win32gui.AppendMenu(menu, win32con.MF_STRING, ID_OPEN_DIR, "Buka Folder Wallboard")
                    win32gui.AppendMenu(
                        menu,
                        win32con.MF_STRING | (win32con.MF_CHECKED if autostart else 0),
                        ID_AUTOSTART,
                        "Otomatis Jalan Saat Windows Menyala",
                    )
                    win32gui.AppendMenu(menu, win32con.MF_SEPARATOR, 0, "")
                    win32gui.AppendMenu(menu, win32con.MF_STRING, ID_EXIT, "Tutup Gen-Z Wallboard")

                    pos = win32gui.GetCursorPos()
                    win32gui.SetForegroundWindow(hwnd)
                    win32gui.TrackPopupMenu(menu, win32con.TPM_LEFTALIGN, pos[0], pos[1], 0, hwnd, None)
                    win32gui.PostMessage(hwnd, win32con.WM_NULL, 0, 0)
                return 0

            elif msg == win32con.WM_COMMAND:
                cmd = win32api.LOWORD(wparam)
                if cmd == ID_NEXT_WP:
                    threading.Thread(target=controller.next_wallpaper_from_tray, daemon=True).start()
                elif cmd == ID_SWITCH_MON:
                    controller.toggle_monitor()
                elif cmd == ID_TOGGLE_MODE:
                    controller.toggle_desktop_mode()
                elif cmd == ID_RELOAD:
                    controller.reload_browser()
                elif cmd == ID_OPEN_DIR:
                    os.startfile(str(BASE_DIR))
                elif cmd == ID_AUTOSTART:
                    set_autostart(not is_autostart_enabled())
                elif cmd == ID_EXIT:
                    controller.shutdown()
                return 0

            elif msg == win32con.WM_DISPLAYCHANGE:
                controller.handle_display_change()
                return 0

            elif msg == win32con.WM_DESTROY:
                win32gui.PostQuitMessage(0)
                return 0

            return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

        wc = win32gui.WNDCLASS()
        hinst = win32api.GetModuleHandle(None)
        wc.hInstance = hinst
        wc.lpszClassName = "GenZWallboardTrayClass"
        wc.lpfnWndProc = wnd_proc
        try:
            win32gui.RegisterClass(wc)
        except Exception:
            pass

        self.tray_hwnd = win32gui.CreateWindow(
            wc.lpszClassName,
            "GenZWallboardTray",
            win32con.WS_OVERLAPPED | win32con.WS_SYSMENU,
            0,
            0,
            win32con.CW_USEDEFAULT,
            win32con.CW_USEDEFAULT,
            0,
            0,
            hinst,
            None,
        )
        icon_path = ensure_tray_icon()
        try:
            hicon = win32gui.LoadImage(
                0, icon_path, win32con.IMAGE_ICON, 0, 0, win32con.LR_LOADFROMFILE | win32con.LR_DEFAULTSIZE
            )
        except Exception:
            hicon = win32gui.LoadIcon(0, win32con.IDI_APPLICATION)

        nid = (
            self.tray_hwnd,
            1,
            win32gui.NIF_ICON | win32gui.NIF_MESSAGE | win32gui.NIF_TIP,
            WM_TRAY,
            hicon,
            "Gen-Z Wallboard — Klik kanan untuk pengaturan",
        )
        # Retry briefly in case Explorer shell is still initializing at Windows boot
        for _ in range(10):
            try:
                win32gui.Shell_NotifyIcon(win32gui.NIM_ADD, nid)
                break
            except Exception:
                time.sleep(0.5)
        win32gui.PumpMessages()


def main():
    if "--setup-shortcuts" in sys.argv:
        ensure_tray_icon()
        set_autostart(True)
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        if not pythonw.exists():
            pythonw = Path(sys.executable)
        create_shortcut(
            get_startmenu_shortcut_path(),
            str(pythonw),
            f'"{BASE_DIR / "app.py"}"',
            str(BASE_DIR),
            str(ICON_FILE),
        )
        print("Startup:", get_startup_shortcut_path(), get_startup_shortcut_path().exists())
        print("StartMenu:", get_startmenu_shortcut_path(), get_startmenu_shortcut_path().exists())
        return

    # Single instance guard
    mutex = win32event.CreateMutex(None, False, "Global\\GenZWallboardSingleInstanceMutex")
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        return

    ensure_tray_icon()

    # Pre-fetch today's wallpaper catalog in background
    threading.Thread(target=lambda: WALLPAPER_ENGINE.get_wallpaper(0), daemon=True).start()

    controller = WallboardController()
    controller.start_server()

    # Launch wallboard browser window in background thread so tray starts immediately
    threading.Thread(target=controller.launch_browser, daemon=True).start()
    threading.Thread(target=controller.keep_behind_loop, daemon=True).start()
    threading.Thread(target=controller.meeting_reminder_loop, daemon=True).start()

    try:
        controller.run_tray()
    finally:
        controller.shutdown()


if __name__ == "__main__":
    main()
