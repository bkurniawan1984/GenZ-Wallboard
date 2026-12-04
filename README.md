# Gen-Z Desktop Wallboard (Windows Multi-Monitor)

Aesthetic Gen-Z Bento Glass desktop wallboard designed for Windows 11 dual-monitor setups (automatically pinned to Monitor 2 and seamlessly falls back to the laptop desktop when disconnected).

## Features
- **Live Daily Nature Wallpapers**: 12 curated 1920x1080 nature vistas with daily auto-rotation, Ken Burns breathing motion, `.mp4`/`.webm` live video support, and animated atmospheric overlays (`Sunbeams`, `Mist`, `Leaves`, `Fireflies`, `Rain`, `Petals`, `Aurora`).
- **5 Instant Themes + Glass Controls**: Bento Glass, Matcha Study Desk, Cozy Lo-Fi Night, Y2K Pop, and Golden Sunset — with real-time card transparency, glass blur, wallpaper dim/blur sliders, and 1-click Zen Mode.
- **24-Hour Clock & Focus Timer**: Statement 24-hour clock with day/year progress bars, Pomodoro timer (`25m / 5m / 15m`), live weather badge, and clickable desk mood pill.
- **Google Calendar Sync + 1-Minute Foreground Meeting Alerts**: Syncs Google Calendar schedules (via `gcalendar` CLI or `.ics` URLs), displays clickable `Join` buttons for Zoom/Google Meet/Teams, and triggers an **Always-On-Top Monitor 1 popup** + Windows notification 1 minute before meetings start.
- **5-Day Weekly Checklist (Mon–Fri)**: Inline click-to-edit tasks, clickable day tags, drag-and-drop reordering, card swap (`⇅`), multi-week archive (`‹ Minggu Ini ›`), and 1-click carry-over of unfinished tasks to next week.
- **Live Indonesian News & FM Radio Player**: Top / Bisnis / Tekno Indonesian news feed plus a floating 10-station Indonesian FM radio dock (Delta FM, FeMale Radio, Prambors FM, Hard Rock FM, Gen FM, Jak FM, I-Radio, KIS FM, Mustang FM, Radio Elshinta).
- **100% Local AI Meeting Assistant**: Records Zoom/Google Meet (Mic + Windows WASAPI Speaker Loopback) or Offline meetings (Mic), transcribes locally with `faster-whisper`, generates structured Indonesian Summaries, Key Points, Participants, and Action Items via local Ollama (`qwen2.5`), exports corporate 1-page Word MoM (`.docx`) organized by year (`meetings/YYYY/`), and pushes action items straight to Weekly Checklist.
- **Auto-Start & Display Auto-Switch**: Boots automatically with Windows, recovers after sleep/wake, and automatically moves between External Monitor 2 and Laptop Desktop on connect/disconnect.

## Quick Start
```powershell
pip install -r requirements.txt
python app.py --setup-shortcuts
pythonw app.py
```

> Private data (`meetings/`, `data/state.json`, `data/gcal_imported.json`, `edge_profile/`, `.env`, tokens, and credentials) is excluded via `.gitignore` and `.aiexclude`.
