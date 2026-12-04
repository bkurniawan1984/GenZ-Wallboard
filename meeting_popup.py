import ctypes
import json
import sys
import time
import tkinter as tk
import urllib.request
import webbrowser
import winsound

# Per-monitor DPI awareness so popup renders razor-sharp on 100%/125%/150% displays
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def apply_win11_polish(hwnd: int):
    """Apply Windows 11 rounded corners, hide from taskbar/Alt+Tab, and prevent stealing typing focus."""
    try:
        # DWMWA_WINDOW_CORNER_PREFERENCE = 33, DWMWCP_ROUND = 2
        pref = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
    except Exception:
        pass
    try:
        GWL_EXSTYLE = -20
        WS_EX_TOOLWINDOW = 0x00000080
        WS_EX_TOPMOST = 0x00000008
        WS_EX_NOACTIVATE = 0x08000000
        user32 = ctypes.windll.user32
        ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE)
    except Exception:
        pass


def play_gentle_chime():
    try:
        winsound.MessageBeep(winsound.MB_ICONASTERISK)
    except Exception:
        pass


def show_popup(payload: dict):
    title = str(payload.get("title") or "Meeting / Agenda")
    ev_time = str(payload.get("time") or "")
    meet_link = str(payload.get("meetLink") or "").strip()
    start_ts = float(payload.get("startTs") or (time.time() + 60))
    api_base = str(payload.get("apiBase") or "http://127.0.0.1:18420/").rstrip("/")

    root = tk.Tk()
    root.overrideredirect(True)
    root.configure(bg="#0f172a")
    root.attributes("-topmost", True)
    root.attributes("-alpha", 0.96)

    width = 450
    height = 152

    # Place cleanly at top-right of Primary Monitor (Monitor 1 / layar depan)
    screen_w = root.winfo_screenwidth()
    x = max(20, screen_w - width - 26)
    y = 26
    root.geometry(f"{width}x{height}+{x}+{y}")

    # Outer glowing accent border frame
    border = tk.Frame(root, bg="#38bdf8", padx=2, pady=2)
    border.pack(fill="both", expand=True)

    card = tk.Frame(border, bg="#111827", padx=18, pady=14)
    card.pack(fill="both", expand=True)

    # Top row: pulsing bell + live countdown kicker + close X
    top_row = tk.Frame(card, bg="#111827")
    top_row.pack(fill="x")

    kicker_var = tk.StringVar(value="🔔 MEETING 1 MENIT LAGI")
    kicker_lbl = tk.Label(
        top_row,
        textvariable=kicker_var,
        bg="#111827",
        fg="#7dd3fc",
        font=("Segoe UI Semibold", 9, "bold"),
        anchor="w",
    )
    kicker_lbl.pack(side="left", fill="x", expand=True)

    close_x = tk.Button(
        top_row,
        text="✕",
        command=root.destroy,
        bg="#1f2937",
        fg="#cbd5e1",
        activebackground="#334155",
        activeforeground="#ffffff",
        relief="flat",
        bd=0,
        font=("Segoe UI", 9, "bold"),
        width=3,
        cursor="hand2",
    )
    close_x.pack(side="right")

    # Meeting title
    display_title = f"{ev_time} · {title}" if ev_time else title
    title_lbl = tk.Label(
        card,
        text=display_title,
        bg="#111827",
        fg="#f8fafc",
        font=("Segoe UI Semibold", 12, "bold"),
        anchor="w",
        justify="left",
        wraplength=width - 44,
    )
    title_lbl.pack(fill="x", pady=(8, 12))

    # Bottom action buttons
    btn_row = tk.Frame(card, bg="#111827")
    btn_row.pack(fill="x", side="bottom")

    if meet_link.startswith(("http://", "https://")):
        def on_join():
            try:
                webbrowser.open(meet_link)
            except Exception:
                pass
            root.destroy()

        join_btn = tk.Button(
            btn_row,
            text="🚀 Join Meeting",
            command=on_join,
            bg="#38bdf8",
            fg="#0b1120",
            activebackground="#7dd3fc",
            activeforeground="#0b1120",
            relief="flat",
            bd=0,
            padx=14,
            pady=5,
            font=("Segoe UI Semibold", 9, "bold"),
            cursor="hand2",
        )
        join_btn.pack(side="left", padx=(0, 8))

    def on_record():
        try:
            mode = "online" if meet_link else "offline"
            body = json.dumps({"title": title, "mode": mode}).encode("utf-8")
            req = urllib.request.Request(
                f"{api_base}/api/meeting/start",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=4)
            kicker_var.set("🎙️ AI SEDANG MEREKAM MEETING...")
            kicker_lbl.config(fg="#fb7185")
            rec_btn.config(text="● Merekam...", state="disabled", bg="#9f1239", fg="#ffffff")
        except Exception:
            pass

    rec_btn = tk.Button(
        btn_row,
        text="🎙️ Rekam AI",
        command=on_record,
        bg="#f43f5e",
        fg="#ffffff",
        activebackground="#fb7185",
        activeforeground="#ffffff",
        relief="flat",
        bd=0,
        padx=12,
        pady=5,
        font=("Segoe UI Semibold", 9, "bold"),
        cursor="hand2",
    )
    rec_btn.pack(side="left", padx=(0, 8))

    dismiss_btn = tk.Button(
        btn_row,
        text="Tutup",
        command=root.destroy,
        bg="#1e293b",
        fg="#e2e8f0",
        activebackground="#334155",
        activeforeground="#ffffff",
        relief="flat",
        bd=0,
        padx=14,
        pady=5,
        font=("Segoe UI Semibold", 9),
        cursor="hand2",
    )
    dismiss_btn.pack(side="left")

    # Apply Win11 rounded corners & non-focus-stealing topmost flags
    root.update_idletasks()
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id()) or root.winfo_id()
    apply_win11_polish(hwnd)
    play_gentle_chime()

    def tick():
        sec_left = int(round(start_ts - time.time()))
        if sec_left > 0:
            kicker_var.set(f"🔔 MEETING DIMULAI DALAM {sec_left} DETIK")
            kicker_lbl.config(fg="#7dd3fc")
        elif sec_left >= -120:
            kicker_var.set("🔔 MEETING SEDANG DIMULAI SEKARANG!")
            kicker_lbl.config(fg="#fbbf24")
        else:
            root.destroy()
            return
        # Re-assert topmost gently so even newly raised windows never cover it
        root.attributes("-topmost", True)
        root.after(1000, tick)

    tick()
    root.mainloop()


if __name__ == "__main__":
    data = {}
    if len(sys.argv) > 1:
        try:
            data = json.loads(sys.argv[1])
        except Exception:
            data = {"title": sys.argv[1]}
    show_popup(data)
