import datetime
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np

try:
    import pyaudiowpatch as pyaudio
except Exception:
    pyaudio = None


TARGET_SR = 16000
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
RECOMMENDED_GEMINI_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-2.5-flash-lite",
    "gemini-3-flash",
]


def _read_env_gemini_key(base_dir: Path) -> str:
    env_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if env_key:
        return env_key
    env_file = base_dir / ".env"
    if env_file.exists():
        try:
            for line in env_file.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                if k.strip() == "GEMINI_API_KEY":
                    return v.strip().strip("\"'")
        except Exception:
            pass
    return ""


def _parse_http_error(err: urllib.error.HTTPError) -> str:
    try:
        raw = err.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
        if isinstance(data, dict) and isinstance(data.get("error"), dict):
            msg = data["error"].get("message") or data["error"].get("status")
            if msg:
                return f"HTTP {err.code}: {msg}"
        return f"HTTP {err.code}: {raw[:220]}"
    except Exception:
        return f"HTTP {err.code}: {err.reason}"


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9\s_-]+", "", text or "meeting").strip().lower()
    s = re.sub(r"[\s-]+", "_", s)[:42].strip("_")
    return s or "meeting"


def _parse_participants(raw) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        parts = re.split(r"[,;\n]+", raw)
    elif isinstance(raw, (list, tuple)):
        parts = [str(x) for x in raw]
    else:
        parts = [str(raw)]
    out = []
    seen = set()
    for p in parts:
        ps = p.strip()
        if ps and ps.lower() not in seen:
            seen.add(ps.lower())
            out.append(ps[:60])
    return out


def _compact_transcript_for_llm(transcript: str) -> str:
    """Strip [MM:SS] / [HH:MM:SS] timestamps and group into compact paragraphs to save ~35% LLM tokens."""
    lines = []
    for raw_line in (transcript or "").splitlines():
        cleaned = re.sub(r"^\s*\[\d{1,2}:\d{2}(?::\d{2})?\]\s*", "", raw_line).strip()
        if cleaned:
            lines.append(cleaned)
    if not lines:
        return (transcript or "").strip()
    paras = []
    buf = []
    for ln in lines:
        buf.append(ln)
        if len(buf) >= 8:
            paras.append(" ".join(buf))
            buf = []
    if buf:
        paras.append(" ".join(buf))
    return "\n\n".join(paras)


def _split_text_chunks(text: str, max_chunk_chars: int = 12000, max_chunks: int = 4) -> list[str]:
    """Split long compacted transcript into at most max_chunks balanced chunks covering start to end."""
    t = (text or "").strip()
    if not t:
        return []
    if len(t) <= max_chunk_chars:
        return [t]

    paras = [p.strip() for p in t.split("\n\n") if p.strip()]
    chunks = []
    cur = []
    cur_len = 0
    for p in paras:
        if cur and cur_len + len(p) + 2 > max_chunk_chars:
            chunks.append("\n\n".join(cur))
            cur = [p]
            cur_len = len(p)
        else:
            cur.append(p)
            cur_len += len(p) + (2 if cur_len else 0)
    if cur:
        chunks.append("\n\n".join(cur))

    if len(chunks) <= max_chunks:
        return chunks

    # Evenly sample max_chunks across the full meeting (always keeping first and last)
    idxs = [round(i * (len(chunks) - 1) / (max_chunks - 1)) for i in range(max_chunks)]
    picked = []
    seen = set()
    for idx in idxs:
        if idx not in seen:
            seen.add(idx)
            picked.append(chunks[idx][:max_chunk_chars])
    return picked


def _resample_to_16k_mono(pcm_bytes: bytes, channels: int, src_sr: int) -> np.ndarray:
    """Convert raw int16 PCM bytes to float32 mono 16kHz numpy array."""
    if not pcm_bytes:
        return np.zeros(0, dtype=np.float32)
    arr = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    if channels > 1:
        usable = (len(arr) // channels) * channels
        arr = arr[:usable].reshape(-1, channels).mean(axis=1)
    if src_sr == TARGET_SR or len(arr) == 0:
        return arr
    dst_len = max(1, int(round(len(arr) * TARGET_SR / src_sr)))
    x_old = np.linspace(0.0, 1.0, len(arr), endpoint=False)
    x_new = np.linspace(0.0, 1.0, dst_len, endpoint=False)
    return np.interp(x_new, x_old, arr).astype(np.float32)


def _format_ts(seconds: float) -> str:
    s = max(0, int(seconds))
    m, sec = divmod(s, 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{sec:02d}"
    return f"{m:02d}:{sec:02d}"


class MeetingAIAssistant:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.meetings_dir = base_dir / "meetings"
        self.meetings_dir.mkdir(parents=True, exist_ok=True)
        # Ensure current year folder exists
        self._year_dir(str(datetime.date.today().year))

        self._lock = threading.Lock()
        self._state = "idle"  # idle | recording | transcribing | summarizing | done | error
        self._status_msg = "Siap merekam meeting (Offline / Zoom / GMeet)"
        self._error = None
        self._title = ""
        self._auto_title = False
        self._participants = []
        self._mode = "online"  # online (mic + speaker) | offline (mic only)
        self._started_at = 0.0
        self._level = 0.0
        self._last_meeting_id = None

        self._stop_event = threading.Event()
        self._rec_thread = None
        self._mic_chunks = []
        self._sys_chunks = []
        self._whisper_model = None
        self._active_devices = {}

        # AI Summarizer settings (local Ollama vs Gemini Web API)
        self._ai_provider = "ollama"
        self._ollama_model = ""
        self._gemini_api_key = ""
        self._gemini_model = DEFAULT_GEMINI_MODEL

    def configure_ai(
        self,
        provider: str | None = None,
        ollama_model: str | None = None,
        gemini_api_key: str | None = None,
        gemini_model: str | None = None,
    ) -> dict:
        with self._lock:
            if provider is not None:
                p = str(provider).strip().lower()
                self._ai_provider = "gemini" if p == "gemini" else "ollama"
            if ollama_model is not None:
                self._ollama_model = str(ollama_model).strip()
            if gemini_api_key is not None:
                self._gemini_api_key = str(gemini_api_key).strip()
            if gemini_model is not None:
                gm = str(gemini_model).strip()
                if gm.startswith("models/"):
                    gm = gm[len("models/") :]
                self._gemini_model = gm or DEFAULT_GEMINI_MODEL
        return self.get_status()

    def _effective_gemini_key(self, override: str = "") -> str:
        return (override or "").strip() or self._gemini_api_key.strip() or _read_env_gemini_key(self.base_dir)

    def get_status(self) -> dict:
        with self._lock:
            elapsed = int(time.time() - self._started_at) if self._state == "recording" and self._started_at else 0
            return {
                "state": self._state,
                "message": self._status_msg,
                "error": self._error,
                "title": self._title,
                "mode": self._mode,
                "elapsed": elapsed,
                "level": round(self._level, 2),
                "lastMeetingId": self._last_meeting_id,
                "devices": dict(self._active_devices),
                "audioReady": pyaudio is not None,
                "aiProvider": self._ai_provider,
                "ollamaModel": self._ollama_model,
                "geminiModel": self._gemini_model,
                "geminiConfigured": bool(self._effective_gemini_key()),
            }

    def _year_dir(self, year: str | int) -> Path:
        y = str(year).strip()
        if not re.fullmatch(r"\d{4}", y):
            y = str(datetime.date.today().year)
        d = self.meetings_dir / y
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _year_audio_dir(self, year: str | int) -> Path:
        d = self._year_dir(year) / "audio"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _extract_year(self, meeting_id: str, fallback_date: str = "") -> str:
        for text in (meeting_id or "", fallback_date or ""):
            m = re.match(r"(\d{4})-", str(text).strip())
            if m:
                return m.group(1)
        return str(datetime.date.today().year)

    def _find_meeting_json(self, meeting_id: str) -> Path | None:
        safe_id = Path(meeting_id).name
        yr = self._extract_year(safe_id)
        cand = self.meetings_dir / yr / f"{safe_id}.json"
        if cand.exists():
            return cand
        root_cand = self.meetings_dir / f"{safe_id}.json"
        if root_cand.exists():
            return root_cand
        for p in self.meetings_dir.glob(f"*/{safe_id}.json"):
            return p
        return None

    def list_meetings(self) -> list[dict]:
        json_files = list(self.meetings_dir.glob("*/2*.json")) + list(self.meetings_dir.glob("*.json"))
        # Deduplicate & sort newest first by filename (YYYY-MM-DD_HHMM_...)
        seen = set()
        unique_files = []
        for p in sorted(json_files, key=lambda x: x.name, reverse=True):
            if p.stem not in seen:
                seen.add(p.stem)
                unique_files.append(p)

        items = []
        for p in unique_files[:40]:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                items.append(
                    {
                        "id": data.get("id", p.stem),
                        "title": data.get("title", p.stem),
                        "date": data.get("date", ""),
                        "time": data.get("time", ""),
                        "mode": data.get("mode", "online"),
                        "duration": data.get("duration", 0),
                        "summary": data.get("summary", ""),
                        "actionCount": len(data.get("actionItems", [])),
                        "aiProvider": data.get(
                            "aiProvider",
                            "gemini" if str(data.get("model", "")).lower().startswith("gemini") else "ollama",
                        ),
                        "model": data.get("model", ""),
                        "mdFile": data.get("mdFile", ""),
                        "docxFile": data.get("docxFile", ""),
                    }
                )
            except Exception:
                continue
        return items

    def get_meeting(self, meeting_id: str) -> dict | None:
        p = self._find_meeting_json(meeting_id)
        if not p:
            return None
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return None

    def _unique_meeting_id(self, year_dir: Path, prefix: str, title: str, exclude_id: str = "") -> str:
        base = f"{prefix}_{_slugify(title)}"
        if base == exclude_id or not (year_dir / f"{base}.json").exists():
            return base
        idx = 2
        while True:
            cand = f"{base}_{idx}"
            if cand == exclude_id or not (year_dir / f"{cand}.json").exists():
                return cand
            idx += 1

    def _render_markdown(self, record: dict) -> str:
        title = record.get("title") or "Meeting Notes"
        date_str = str(record.get("date") or "")
        time_str = str(record.get("time") or "")
        try:
            dt = datetime.datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            date_disp = dt.strftime("%d %B %Y, %H:%M WIB")
        except Exception:
            date_disp = f"{date_str}, {time_str} WIB".strip(", ")

        mode = record.get("mode", "online")
        duration_sec = int(record.get("duration") or 0)
        participants_str = ", ".join(record.get("participants") or []) or "-"
        model_name = record.get("model", "qwen2.5")
        ai_provider = record.get("aiProvider") or (
            "gemini" if str(model_name).lower().startswith("gemini") else "ollama"
        )
        ai_label = (
            f"Whisper Local + Gemini Web API (`{model_name}`)"
            if ai_provider == "gemini"
            else f"Whisper Local + Ollama Lokal (`{model_name}`)"
        )
        md_lines = [
            f"# {title}",
            f"- **Tanggal**: {date_disp}",
            f"- **Peserta**: {participants_str}",
            f"- **Mode**: {'Zoom / GMeet (Mic + Speaker)' if mode == 'online' else 'Meeting Offline (Mic)'}",
            f"- **Durasi**: {_format_ts(duration_sec)}",
            f"- **AI Model**: {ai_label}",
            "",
            "## Ringkasan (Summary)",
            record.get("summary", ""),
            "",
            "## Poin Penting & Keputusan",
        ]
        if record.get("keyPoints"):
            for kp in record["keyPoints"]:
                md_lines.append(f"- {kp}")
        else:
            md_lines.append("- *(Tidak ada poin khusus)*")

        md_lines.extend(["", "## Take Action (Action Items)"])
        if record.get("actionItems"):
            for item in record["actionItems"]:
                pic = f" — **PIC**: {item['pic']}" if item.get("pic") and item["pic"] != "-" else ""
                dl = f" *(Target: {item['deadline']})*" if item.get("deadline") and item["deadline"] != "-" else ""
                md_lines.append(f"- [ ] {item['task']}{pic}{dl}")
        else:
            md_lines.append("- *(Belum ada action item spesifik)*")

        md_lines.extend(["", "## Transkrip Lengkap", "```text", record.get("transcript") or "(Kosong)", "```", ""])
        return "\n".join(md_lines)

    def rename_meeting(self, meeting_id: str, new_title: str) -> dict:
        clean_title = (new_title or "").strip()[:100]
        if not clean_title:
            return {"ok": False, "error": "Judul meeting tidak boleh kosong."}

        safe_id = Path(meeting_id or "").name
        jp = self._find_meeting_json(safe_id)
        if not jp:
            return {"ok": False, "error": "Meeting tidak ditemukan."}

        try:
            record = json.loads(jp.read_text(encoding="utf-8"))
        except Exception as e:
            return {"ok": False, "error": f"Gagal membaca data meeting: {e}"}

        old_id = str(record.get("id") or jp.stem)
        year_dir = jp.parent
        m = re.match(r"^(\d{4}-\d{2}-\d{2}_\d{4})_", old_id)
        if m:
            prefix = m.group(1)
        else:
            d_part = str(record.get("date") or datetime.date.today().strftime("%Y-%m-%d"))
            t_part = str(record.get("time") or "00:00").replace(":", "")
            prefix = f"{d_part}_{t_part}"

        new_id = self._unique_meeting_id(year_dir, prefix, clean_title, exclude_id=old_id)
        record["title"] = clean_title
        record["id"] = new_id

        # Rename audio file if meeting_id changed
        old_audio_str = str(record.get("audioFile") or "")
        old_audio = Path(old_audio_str) if old_audio_str else (year_dir / "audio" / f"{old_id}.wav")
        if new_id != old_id and old_audio.exists():
            new_audio = old_audio.parent / f"{new_id}.wav"
            try:
                old_audio.rename(new_audio)
                record["audioFile"] = str(new_audio)
            except Exception:
                record["audioFile"] = str(old_audio)

        # Write updated Markdown
        md_path = year_dir / f"{new_id}.md"
        md_path.write_text(self._render_markdown(record), encoding="utf-8")
        record["mdFile"] = str(md_path)

        # Regenerate Word (.docx)
        warning = ""
        try:
            docx_path = self.save_docx_mom(record)
            record["docxFile"] = str(docx_path)
        except Exception as e:
            warning = f"Judul tersimpan, tetapi file Word (.docx) tidak bisa diperbarui (mungkin sedang dibuka): {e}"

        # Write updated JSON
        new_jp = year_dir / f"{new_id}.json"
        new_jp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

        # Clean up old files if ID changed
        if new_id != old_id:
            for old_p in (
                jp,
                year_dir / f"{old_id}.md",
                year_dir / f"{old_id}.docx",
            ):
                if old_p.exists() and old_p.resolve() != new_jp.resolve():
                    try:
                        old_p.unlink(missing_ok=True)
                    except Exception:
                        pass

        with self._lock:
            if self._last_meeting_id == old_id:
                self._last_meeting_id = new_id

        res = {"ok": True, "item": record}
        if warning:
            res["warning"] = warning
        return res

    def update_participants(self, meeting_id: str, participants) -> dict:
        safe_id = Path(meeting_id or "").name
        jp = self._find_meeting_json(safe_id)
        if not jp:
            return {"ok": False, "error": "Meeting tidak ditemukan."}

        try:
            record = json.loads(jp.read_text(encoding="utf-8"))
        except Exception as e:
            return {"ok": False, "error": f"Gagal membaca data meeting: {e}"}

        clean_list = _parse_participants(participants)
        record["participants"] = clean_list

        year_dir = jp.parent
        mid = str(record.get("id") or jp.stem)
        md_path = year_dir / f"{mid}.md"
        md_path.write_text(self._render_markdown(record), encoding="utf-8")
        record["mdFile"] = str(md_path)

        warning = ""
        try:
            docx_path = self.save_docx_mom(record)
            record["docxFile"] = str(docx_path)
        except Exception as e:
            warning = f"Peserta tersimpan, tetapi file Word (.docx) tidak bisa diperbarui (mungkin sedang dibuka): {e}"

        jp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        res = {"ok": True, "item": record}
        if warning:
            res["warning"] = warning
        return res

    def delete_meeting(self, meeting_id: str) -> bool:
        safe_id = Path(meeting_id).name
        removed = False
        jp = self._find_meeting_json(safe_id)
        search_dirs = [jp.parent] if jp else [self._year_dir(self._extract_year(safe_id)), self.meetings_dir]
        for folder in search_dirs:
            for ext in (".json", ".md", ".docx"):
                p = folder / f"{safe_id}{ext}"
                if p.exists():
                    p.unlink(missing_ok=True)
                    removed = True
            wav = folder / "audio" / f"{safe_id}.wav"
            if wav.exists():
                wav.unlink(missing_ok=True)
        return removed

    def save_docx_mom(self, record: dict) -> Path:
        """Generate a polished corporate Minutes of Meeting (.docx) Word document."""
        from docx import Document
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.oxml import OxmlElement, parse_xml
        from docx.oxml.ns import nsdecls, qn
        from docx.shared import Cm, Pt, RGBColor

        doc = Document()
        for sec in doc.sections:
            sec.top_margin = Cm(1.8)
            sec.bottom_margin = Cm(1.8)
            sec.left_margin = Cm(2.0)
            sec.right_margin = Cm(2.0)

        normal = doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(10.5)
        normal.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

        def shade_cell(cell, hex_color: str):
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))

        def set_cell_margins(cell, top=90, bottom=90, left=140, right=140):
            tcPr = cell._tc.get_or_add_tcPr()
            tcMar = OxmlElement("w:tcMar")
            for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
                node = OxmlElement(f"w:{side}")
                node.set(qn("w:w"), str(val))
                node.set(qn("w:type"), "dxa")
                tcMar.append(node)
            tcPr.append(tcMar)

        def set_table_borders(table, color="CBD5E1"):
            tblPr = table._tbl.tblPr
            borders = parse_xml(
                f'<w:tblBorders {nsdecls("w")}>'
                f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
                f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
                f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
                f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
                f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
                f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
                f"</w:tblBorders>"
            )
            tblPr.append(borders)

        # 1. Navy Header Banner
        banner = doc.add_table(rows=1, cols=1)
        banner.alignment = WD_TABLE_ALIGNMENT.CENTER
        bcell = banner.cell(0, 0)
        shade_cell(bcell, "0F172A")
        set_cell_margins(bcell, top=160, bottom=160, left=200, right=200)
        p_kicker = bcell.paragraphs[0]
        p_kicker.paragraph_format.space_after = Pt(2)
        rk = p_kicker.add_run("MINUTES OF MEETING (MoM)")
        rk.bold = True
        rk.font.size = Pt(9)
        rk.font.color.rgb = RGBColor(0x38, 0xBD, 0xF8)

        p_title = bcell.add_paragraph()
        p_title.paragraph_format.space_after = Pt(0)
        rt = p_title.add_run(record.get("title") or "Meeting Notes")
        rt.bold = True
        rt.font.size = Pt(16)
        rt.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        # 2. Metadata Table
        spacer = doc.add_paragraph()
        spacer.paragraph_format.space_before = Pt(4)
        spacer.paragraph_format.space_after = Pt(4)

        mode_label = (
            "Zoom / Google Meet (Mic + Audio Sistem)"
            if record.get("mode", "online") == "online"
            else "Meeting Offline (Mikrofon)"
        )
        participants_list = record.get("participants") or []
        participants_str = ", ".join(str(p) for p in participants_list if str(p).strip()) or "-"
        model_name = str(record.get("model") or "qwen2.5")
        ai_provider = record.get("aiProvider") or (
            "gemini" if model_name.lower().startswith("gemini") else "ollama"
        )
        ai_engine_str = (
            f"Gemini Web API ({model_name})"
            if ai_provider == "gemini"
            else f"Ollama Lokal ({model_name})"
        )
        meta_rows = [
            ("Tanggal & Waktu", f"{record.get('date', '')}, {record.get('time', '')} WIB"),
            ("Peserta Meeting", participants_str),
            ("Mode Rekaman", mode_label),
            ("Durasi Meeting", _format_ts(int(record.get("duration") or 0))),
            ("AI Engine", ai_engine_str),
            ("Take Action", f"{len(record.get('actionItems') or [])} item tindak lanjut"),
        ]
        meta_tbl = doc.add_table(rows=len(meta_rows), cols=2)
        meta_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(meta_tbl, color="E2E8F0")
        for idx, (k, v) in enumerate(meta_rows):
            c0, c1 = meta_tbl.rows[idx].cells
            c0.width = Cm(4.5)
            c1.width = Cm(12.5)
            shade_cell(c0, "F1F5F9")
            set_cell_margins(c0, top=60, bottom=60, left=120, right=120)
            set_cell_margins(c1, top=60, bottom=60, left=120, right=120)
            r0 = c0.paragraphs[0].add_run(k)
            r0.bold = True
            r0.font.size = Pt(9.5)
            r0.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
            r1 = c1.paragraphs[0].add_run(v)
            r1.font.size = Pt(9.5)

        def add_section_heading(text: str):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
            r = p.add_run(text)
            r.bold = True
            r.font.size = Pt(12)
            r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

        # 3. Executive Summary Box
        add_section_heading("1. Ringkasan Eksekutif (Summary)")
        sum_tbl = doc.add_table(rows=1, cols=1)
        sum_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_table_borders(sum_tbl, color="BAE6FD")
        scell = sum_tbl.cell(0, 0)
        shade_cell(scell, "F0F9FF")
        set_cell_margins(scell, top=110, bottom=110, left=160, right=160)
        sp = scell.paragraphs[0]
        sp.paragraph_format.line_spacing = 1.25
        sr = sp.add_run(record.get("summary") or "-")
        sr.font.size = Pt(10.5)

        # 4. Key Points
        add_section_heading("2. Poin Pembahasan & Keputusan Penting")
        points = record.get("keyPoints") or []
        if points:
            for kp in points:
                p = doc.add_paragraph(style="List Bullet")
                p.paragraph_format.space_after = Pt(3)
                p.add_run(str(kp))
        else:
            doc.add_paragraph("Tidak ada poin khusus.").italic = True

        # 5. Action Items Table
        add_section_heading("3. Take Action (Action Items)")
        actions = record.get("actionItems") or []
        if actions:
            act_tbl = doc.add_table(rows=len(actions) + 1, cols=5)
            act_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_table_borders(act_tbl, color="CBD5E1")
            headers = ["No", "Tindak Lanjut / Action Item", "PIC", "Target", "Status"]
            widths = [Cm(1.1), Cm(8.4), Cm(3.3), Cm(2.5), Cm(1.7)]
            for i, h_text in enumerate(headers):
                cell = act_tbl.rows[0].cells[i]
                cell.width = widths[i]
                shade_cell(cell, "1E293B")
                set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
                rh = cell.paragraphs[0].add_run(h_text)
                rh.bold = True
                rh.font.size = Pt(9.5)
                rh.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

            for r_idx, a in enumerate(actions, start=1):
                vals = [
                    str(r_idx),
                    str(a.get("task") or ""),
                    str(a.get("pic") or "-"),
                    str(a.get("deadline") or "-"),
                    "☐ Open",
                ]
                for c_idx, val in enumerate(vals):
                    cell = act_tbl.rows[r_idx].cells[c_idx]
                    cell.width = widths[c_idx]
                    if r_idx % 2 == 0:
                        shade_cell(cell, "F8FAFC")
                    set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
                    rv = cell.paragraphs[0].add_run(val)
                    rv.font.size = Pt(9.5)
                    if c_idx == 2:
                        rv.bold = True
        else:
            doc.add_paragraph("Belum ada action item spesifik.")

        safe_id = Path(str(record.get("id") or "meeting")).name
        yr = self._extract_year(safe_id, str(record.get("date") or ""))
        docx_path = self._year_dir(yr) / f"{safe_id}.docx"
        doc.save(str(docx_path))
        return docx_path

    def ensure_docx(self, meeting_id: str) -> Path | None:
        safe_id = Path(meeting_id).name
        rec = self.get_meeting(safe_id)
        if rec and rec.get("docxFile"):
            p = Path(rec["docxFile"])
            if p.exists():
                return p
        yr = self._extract_year(safe_id)
        for cand in (self.meetings_dir / yr / f"{safe_id}.docx", self.meetings_dir / f"{safe_id}.docx"):
            if cand.exists():
                return cand
        if not rec:
            return None
        return self.save_docx_mom(rec)

    def start_recording(
        self,
        title: str = "",
        mode: str = "online",
        participants=None,
        ai_provider: str | None = None,
        ai_model: str | None = None,
        gemini_api_key: str | None = None,
    ) -> dict:
        if pyaudio is None:
            return {"ok": False, "error": "Paket pyaudiowpatch belum terpasang."}

        with self._lock:
            if self._state in ("recording", "transcribing", "summarizing"):
                return {"ok": False, "error": f"Sedang dalam proses: {self._state}"}
            self._state = "recording"
            self._error = None
            clean_title = (title or "").strip()
            self._mode = "offline" if mode == "offline" else "online"
            self._auto_title = not bool(clean_title)
            self._title = clean_title
            self._participants = _parse_participants(participants)
            self._started_at = time.time()
            self._level = 0.0
            self._mic_chunks = []
            self._sys_chunks = []
            self._active_devices = {}
            self._status_msg = (
                "Merekam Zoom/GMeet (Mic + Speaker)..."
                if self._mode == "online"
                else "Merekam Meeting Offline (Mikrofon)..."
            )
            self._stop_event.clear()

            prov = (ai_provider or self._ai_provider or "ollama").strip().lower()
            eff_provider = "gemini" if prov == "gemini" else "ollama"
            eff_ollama_model = (ai_model if eff_provider == "ollama" and ai_model else self._ollama_model).strip()
            eff_gemini_model = (ai_model if eff_provider == "gemini" and ai_model else self._gemini_model).strip()
            eff_gemini_key = self._effective_gemini_key(gemini_api_key or "")

        self._rec_thread = threading.Thread(
            target=self._record_worker,
            args=(eff_provider, eff_ollama_model, eff_gemini_key, eff_gemini_model),
            daemon=True,
        )
        self._rec_thread.start()
        return {"ok": True, "status": self.get_status()}

    def stop_recording(self) -> dict:
        with self._lock:
            if self._state != "recording":
                return {"ok": False, "error": "Tidak sedang merekam."}
            self._status_msg = "Menyimpan rekaman & memulai transkripsi Whisper AI..."
        self._stop_event.set()
        return {"ok": True, "status": self.get_status()}

    def _record_worker(
        self,
        ai_provider: str = "ollama",
        ollama_model: str = "",
        gemini_api_key: str = "",
        gemini_model: str = DEFAULT_GEMINI_MODEL,
    ):
        pa = None
        mic_stream = None
        sys_stream = None
        mic_buf = []
        sys_buf = []
        buf_lock = threading.Lock()

        try:
            pa = pyaudio.PyAudio()

            # 1. Open default microphone
            try:
                mic_info = pa.get_default_input_device_info()
                mic_sr = int(mic_info.get("defaultSampleRate", 44100))
                mic_ch = max(1, min(2, int(mic_info.get("maxInputChannels", 1))))
                self._active_devices["mic"] = mic_info.get("name", "Microphone")

                def mic_cb(in_data, frame_count, time_info, status):
                    if not self._stop_event.is_set():
                        samples = _resample_to_16k_mono(in_data, mic_ch, mic_sr)
                        with buf_lock:
                            mic_buf.append(samples)
                        if len(samples):
                            rms = float(np.sqrt(np.mean(samples * samples)))
                            with self._lock:
                                self._level = max(self._level * 0.6, min(1.0, rms * 6.5))
                    return (None, pyaudio.paContinue)

                mic_stream = pa.open(
                    format=pyaudio.paInt16,
                    channels=mic_ch,
                    rate=mic_sr,
                    input=True,
                    input_device_index=int(mic_info["index"]),
                    frames_per_buffer=1024,
                    stream_callback=mic_cb,
                )
                mic_stream.start_stream()
            except Exception as e:
                self._active_devices["mic_error"] = str(e)

            # 2. Open Windows WASAPI loopback (system speaker / Zoom / GMeet audio) when mode == "online"
            if self._mode == "online":
                try:
                    wasapi_info = pa.get_host_api_info_by_type(pyaudio.paWASAPI)
                    default_speakers = pa.get_device_info_by_index(int(wasapi_info["defaultOutputDevice"]))
                    loopback_dev = default_speakers
                    if not default_speakers.get("isLoopbackDevice", False):
                        for lb in pa.get_loopback_device_info_generator():
                            if default_speakers["name"] in lb["name"]:
                                loopback_dev = lb
                                break

                    sys_sr = int(loopback_dev.get("defaultSampleRate", 48000))
                    sys_ch = max(1, int(loopback_dev.get("maxInputChannels", 2)))
                    self._active_devices["speaker"] = loopback_dev.get("name", "System Audio")

                    def sys_cb(in_data, frame_count, time_info, status):
                        if not self._stop_event.is_set():
                            samples = _resample_to_16k_mono(in_data, sys_ch, sys_sr)
                            with buf_lock:
                                sys_buf.append(samples)
                            if len(samples):
                                rms = float(np.sqrt(np.mean(samples * samples)))
                                with self._lock:
                                    self._level = max(self._level * 0.6, min(1.0, rms * 6.0))
                        return (None, pyaudio.paContinue)

                    sys_stream = pa.open(
                        format=pyaudio.paInt16,
                        channels=sys_ch,
                        rate=sys_sr,
                        input=True,
                        input_device_index=int(loopback_dev["index"]),
                        frames_per_buffer=1024,
                        stream_callback=sys_cb,
                    )
                    sys_stream.start_stream()
                except Exception as e:
                    self._active_devices["speaker_error"] = str(e)

            if mic_stream is None and sys_stream is None:
                raise RuntimeError("Tidak ada perangkat mikrofon atau speaker loopback yang bisa dibuka.")

            # Keep recording until stop_recording() is called (also gently decay meter when silent)
            while not self._stop_event.wait(0.15):
                with self._lock:
                    self._level *= 0.82

            duration_sec = max(1, int(time.time() - self._started_at))

            # Cleanly stop audio streams
            for st in (mic_stream, sys_stream):
                if st:
                    try:
                        st.stop_stream()
                        st.close()
                    except Exception:
                        pass
            if pa:
                try:
                    pa.terminate()
                except Exception:
                    pass
                pa = None

            # Mix mic + speaker cleanly into 16kHz mono WAV
            with buf_lock:
                mic_audio = np.concatenate(mic_buf) if mic_buf else np.zeros(0, dtype=np.float32)
                sys_audio = np.concatenate(sys_buf) if sys_buf else np.zeros(0, dtype=np.float32)

            max_len = max(len(mic_audio), len(sys_audio))
            if max_len < TARGET_SR // 2:
                raise RuntimeError("Rekaman terlalu singkat atau tidak ada suara yang tertangkap.")

            mixed = np.zeros(max_len, dtype=np.float32)
            if len(mic_audio):
                mixed[: len(mic_audio)] += mic_audio
            if len(sys_audio):
                mixed[: len(sys_audio)] += sys_audio

            # Gentle soft peak normalization so both quiet mic & loud Zoom voices stay crystal-clear
            peak = float(np.max(np.abs(mixed))) if max_len else 0.0
            if peak > 0.98:
                mixed = mixed / peak * 0.95

            pcm16 = (np.clip(mixed, -1.0, 1.0) * 32767.0).astype(np.int16)

            now = datetime.datetime.now()
            year_dir = self._year_dir(now.year)
            init_slug_src = self._title or ("meeting_offline" if self._mode == "offline" else "meeting")
            meeting_id = self._unique_meeting_id(year_dir, now.strftime("%Y-%m-%d_%H%M"), init_slug_src)
            wav_path = self._year_audio_dir(now.year) / f"{meeting_id}.wav"
            with wave.open(str(wav_path), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(TARGET_SR)
                wf.writeframes(pcm16.tobytes())

            # Process pipeline: Whisper -> AI (Ollama / Gemini) -> Save Markdown + Word + JSON
            self._process_audio_file(
                wav_path,
                meeting_id,
                self._title,
                self._mode,
                duration_sec,
                now,
                auto_title=self._auto_title,
                participants=list(self._participants),
                ai_provider=ai_provider,
                ollama_model=ollama_model,
                gemini_api_key=gemini_api_key,
                gemini_model=gemini_model,
            )

        except Exception as e:
            with self._lock:
                self._state = "error"
                self._error = str(e)
                self._status_msg = f"Gagal: {e}"
        finally:
            for st in (mic_stream, sys_stream):
                if st:
                    try:
                        st.stop_stream()
                        st.close()
                    except Exception:
                        pass
            if pa:
                try:
                    pa.terminate()
                except Exception:
                    pass

    def _get_whisper_model(self):
        if self._whisper_model is not None:
            return self._whisper_model
        from faster_whisper import WhisperModel

        threads = min(8, os.cpu_count() or 4)
        # "small" gives strong Indonesian + English accuracy; int8 + multi-thread stays fast locally
        try:
            self._whisper_model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=threads)
        except Exception:
            self._whisper_model = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=threads)
        return self._whisper_model

    def _load_wav_as_16k_float32(self, wav_path: Path) -> np.ndarray:
        """Read PCM WAV directly via stdlib wave -> 16kHz float32 numpy array (bypasses PyAV completely)."""
        with wave.open(str(wav_path), "rb") as wf:
            ch = wf.getnchannels()
            sr = wf.getframerate()
            frames = wf.readframes(wf.getnframes())
        return _resample_to_16k_mono(frames, ch, sr)

    def _transcribe(self, wav_path: Path, total_sec: int = 0) -> str:
        model = self._get_whisper_model()
        audio_arr = self._load_wav_as_16k_float32(wav_path)
        segments, _info = model.transcribe(
            audio_arr,
            beam_size=1,
            vad_filter=True,
            initial_prompt="Rapat kerja Bahasa Indonesia dan English. Ringkasan meeting, proyek, GIS, IUP, MPE, lidar, shapefile, deadline, action item.",
        )
        lines = []
        total_lbl = _format_ts(total_sec) if total_sec else ""
        for seg in segments:
            txt = (seg.text or "").strip()
            if txt:
                lines.append(f"[{_format_ts(seg.start)}] {txt}")
                if total_lbl:
                    with self._lock:
                        self._status_msg = f"Transkripsi Whisper AI: {_format_ts(seg.end)} / {total_lbl}..."
        return "\n".join(lines)

    def _pick_ollama_model(self, preferred_model: str = "") -> str:
        pref_override = (preferred_model or self._ollama_model or "").strip()
        try:
            with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=4) as r:
                tags = json.loads(r.read().decode("utf-8"))
            names = [m.get("name", "") for m in tags.get("models", []) if m.get("name")]
            if pref_override:
                for n in names:
                    if n == pref_override or n.startswith(pref_override):
                        return n
                return pref_override
            for pref in ("qwen2.5:latest", "qwen2.5", "llama3:latest", "gemma:latest", "qwen2.5:1.5b"):
                for n in names:
                    if n == pref or n.startswith(pref):
                        return n
            if names:
                return names[0]
        except Exception:
            if pref_override:
                return pref_override
        return "qwen2.5:latest"

    def list_ollama_models(self) -> dict:
        try:
            with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=4) as r:
                tags = json.loads(r.read().decode("utf-8"))
            names = [m.get("name", "") for m in tags.get("models", []) if m.get("name")]
            return {"ok": True, "models": names, "selected": self._ollama_model}
        except Exception as e:
            return {"ok": False, "models": [], "error": f"Ollama lokal tidak aktif: {e}"}

    def list_gemini_models(self, api_key: str = "") -> dict:
        key = self._effective_gemini_key(api_key)
        if not key:
            return {
                "ok": False,
                "models": list(RECOMMENDED_GEMINI_MODELS),
                "error": "Gemini API Key belum diisi.",
            }
        try:
            req = urllib.request.Request(
                "https://generativelanguage.googleapis.com/v1beta/models?pageSize=100",
                headers={"x-goog-api-key": key},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            models = []
            for m in data.get("models", []):
                methods = m.get("supportedGenerationMethods") or []
                if "generateContent" not in methods:
                    continue
                raw_name = str(m.get("name") or "")
                mid = raw_name[len("models/") :] if raw_name.startswith("models/") else raw_name
                low = mid.lower()
                if "gemini" not in low:
                    continue
                if any(skip in low for skip in ("embedding", "tts", "image", "robotics", "computer-use", "customtools")):
                    continue
                models.append(mid)
            if not models:
                models = list(RECOMMENDED_GEMINI_MODELS)
            return {"ok": True, "models": models, "selected": self._gemini_model}
        except urllib.error.HTTPError as e:
            return {"ok": False, "models": list(RECOMMENDED_GEMINI_MODELS), "error": _parse_http_error(e)}
        except Exception as e:
            return {"ok": False, "models": list(RECOMMENDED_GEMINI_MODELS), "error": str(e)}

    def _build_mom_schema(self, auto_title: bool = False, extract_participants: bool = True) -> dict:
        props = {}
        required = []
        if auto_title:
            props["title"] = {"type": "string"}
            required.append("title")
        if extract_participants:
            props["participants"] = {"type": "array", "items": {"type": "string"}}
            required.append("participants")
        props["summary"] = {"type": "string"}
        props["keyPoints"] = {"type": "array", "items": {"type": "string"}}
        props["actionItems"] = {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "task": {"type": "string"},
                    "pic": {"type": "string"},
                    "deadline": {"type": "string"},
                },
                "required": ["task", "pic", "deadline"],
            },
        }
        required.extend(["summary", "keyPoints", "actionItems"])
        return {
            "type": "object",
            "properties": props,
            "required": required,
        }

    def _build_mom_instructions(
        self,
        title: str,
        auto_title: bool = False,
        extract_participants: bool = True,
        is_merged: bool = False,
    ) -> str:
        header_line = (
            "Analisis catatan rapat berikut."
            if auto_title
            else f'Analisis {"rangkuman bagian-bagian" if is_merged else "transkrip"} rapat berikut untuk meeting berjudul "{title}".'
        )
        req_lines = []
        schema_lines = []
        if auto_title:
            req_lines.append(
                '"title": judul rapat singkat, jelas, dan profesional dalam Bahasa Indonesia (3 sampai 8 kata, tanpa tanda kutip) yang merangkum topik utama pembicaraan.'
            )
            schema_lines.append('  "title": "Judul Singkat Topik Rapat",')
        if extract_participants:
            req_lines.append(
                '"participants": daftar unik nama peserta atau tim yang disebut/terlibat dalam rapat (mis. "Pak Budi", "Bu Sari", "Tim Produk", "Tim Operasional").'
            )
            schema_lines.append('  "participants": ["Nama / Tim 1", "Nama / Tim 2"],')
        req_lines.append(
            '"summary": 3-5 kalimat ringkasan eksekutif dalam Bahasa Indonesia yang padat, rapi, dan mencakup topik utama rapat.'
        )
        schema_lines.append('  "summary": "...",')
        req_lines.append('"keyPoints": 4 sampai 8 poin pembahasan, angka penting, & keputusan kunci dalam rapat.')
        schema_lines.append('  "keyPoints": [\n    "Poin penting 1",\n    "Poin penting 2"\n  ],')
        req_lines.append(
            '"actionItems": 2 sampai 8 tindak lanjut konkret (termasuk komitmen implisit seperti siapa yang akan kirim data, follow-up, verifikasi, atau koordinasi).'
        )
        schema_lines.append(
            '  "actionItems": [\n    {"task": "Tindak lanjut konkret", "pic": "Nama orang atau Tim (mis. Tim Produk / Pak Budi)", "deadline": "Target waktu jika disebut, atau -"}\n  ]'
        )

        numbered_reqs = "\n".join(f"{i}. {line}" for i, line in enumerate(req_lines, start=1))
        schema_body = "\n".join(schema_lines)
        return f"""Kamu adalah asisten notulen rapat profesional berbahasa Indonesia.
{header_line}
Catatan: transkrip berasal dari speech-to-text otomatis, jadi perbaiki istilah teknis atau nama yang salah ketik berdasarkan konteks kerja.

WAJIB isi semua bagian berikut secara konkret berdasarkan isi rapat (jangan kosong):
{numbered_reqs}

Balas HANYA dalam format JSON valid persis seperti ini:
{{
{schema_body}
}}"""

    def _build_mom_prompt(
        self,
        title: str,
        transcript: str,
        auto_title: bool = False,
        extract_participants: bool = True,
        max_chars: int = 120000,
    ) -> str:
        compact = _compact_transcript_for_llm(transcript)[:max_chars]
        instructions = self._build_mom_instructions(
            title,
            auto_title=auto_title,
            extract_participants=extract_participants,
        )
        return f"{instructions}\n\nTranskrip Rapat:\n{compact}\n"

    def _parse_mom_json(
        self,
        text: str,
        provider: str,
        model: str,
        auto_title: bool = False,
        extract_participants: bool = True,
    ) -> dict:
        clean_text = (text or "").strip()
        if clean_text.startswith("```"):
            clean_text = re.sub(r"^```(?:json)?\s*", "", clean_text)
            clean_text = re.sub(r"\s*```$", "", clean_text).strip()
        try:
            parsed = json.loads(clean_text)
        except Exception:
            m = re.search(r"\{.*\}", clean_text, re.S)
            parsed = json.loads(m.group(0)) if m else {"summary": clean_text, "keyPoints": [], "actionItems": []}

        if not isinstance(parsed, dict):
            parsed = {"summary": clean_text, "keyPoints": [], "actionItems": []}

        raw_participants = parsed.get("participants") or parsed.get("peserta") or []
        participants = _parse_participants(raw_participants) if extract_participants else []
        ai_title = (
            str(parsed.get("title") or parsed.get("judul") or "").strip().strip('"\' ')[:80]
            if auto_title
            else ""
        )
        summary = str(parsed.get("summary") or parsed.get("ringkasan") or "").strip()
        raw_kp = parsed.get("keyPoints") or parsed.get("key_points") or parsed.get("poinPenting") or []
        key_points = [str(x).strip() for x in raw_kp if str(x).strip()] if isinstance(raw_kp, list) else []
        raw_ai = parsed.get("actionItems") or parsed.get("action_items") or []
        action_items = []
        if isinstance(raw_ai, list):
            for a in raw_ai:
                if isinstance(a, dict) and (a.get("task") or a.get("action")):
                    action_items.append(
                        {
                            "task": str(a.get("task") or a.get("action") or "").strip(),
                            "pic": str(a.get("pic", "-") or "-").strip(),
                            "deadline": str(a.get("deadline", "-") or "-").strip(),
                        }
                    )
                elif isinstance(a, str) and a.strip():
                    action_items.append({"task": a.strip(), "pic": "-", "deadline": "-"})

        if not summary and not key_points and not action_items:
            raise RuntimeError("Model AI mengembalikan respons JSON kosong atau tidak sesuai skema MoM.")

        if not summary and key_points:
            summary = " ".join(key_points[:3])

        return {
            "aiProvider": provider,
            "model": model,
            "title": ai_title,
            "participants": participants,
            "summary": summary,
            "keyPoints": key_points,
            "actionItems": action_items,
        }

    def _call_ollama_json(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        schema: dict,
        num_ctx: int = 8192,
        num_predict: int = 1200,
    ) -> str:
        req_body = json.dumps(
            {
                "model": model,
                "system": system_prompt,
                "prompt": user_prompt,
                "stream": False,
                "format": schema,
                "options": {
                    "temperature": 0.2,
                    "num_ctx": num_ctx,
                    "num_predict": num_predict,
                },
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/generate",
            data=req_body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=300) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        return (raw.get("response") or "").strip()

    def _summarize_with_ollama(
        self,
        title: str,
        transcript: str,
        auto_title: bool = False,
        extract_participants: bool = True,
        model_override: str = "",
    ) -> dict:
        model = self._pick_ollama_model(model_override)
        compact = _compact_transcript_for_llm(transcript)
        final_schema = self._build_mom_schema(auto_title=auto_title, extract_participants=extract_participants)

        # Single-pass when compacted transcript fits comfortably inside 8192-token context
        if len(compact) <= 13500:
            system_prompt = self._build_mom_instructions(
                title,
                auto_title=auto_title,
                extract_participants=extract_participants,
            )
            text = self._call_ollama_json(
                model=model,
                system_prompt=system_prompt,
                user_prompt=f"Transkrip Rapat:\n{compact}",
                schema=final_schema,
                num_ctx=8192,
                num_predict=1400,
            )
            return self._parse_mom_json(
                text,
                provider="ollama",
                model=model,
                auto_title=auto_title,
                extract_participants=extract_participants,
            )

        # Multi-chunk map-reduce for long meetings (e.g. 30-60+ minutes) so entire meeting is covered
        chunks = _split_text_chunks(compact, max_chunk_chars=11500, max_chunks=4)
        chunk_schema = self._build_mom_schema(auto_title=False, extract_participants=extract_participants)
        chunk_system = self._build_mom_instructions(
            title or "Rapat Kerja",
            auto_title=False,
            extract_participants=extract_participants,
        )

        partial_notes = []
        for idx, chunk_text in enumerate(chunks, start=1):
            with self._lock:
                if self._state == "summarizing":
                    self._status_msg = f"Merangkum bagian {idx}/{len(chunks)} dengan Ollama Lokal..."
            c_raw = self._call_ollama_json(
                model=model,
                system_prompt=chunk_system,
                user_prompt=f"Bagian {idx} dari {len(chunks)} Transkrip Rapat:\n{chunk_text}",
                schema=chunk_schema,
                num_ctx=8192,
                num_predict=800,
            )
            c_parsed = self._parse_mom_json(
                c_raw,
                provider="ollama",
                model=model,
                auto_title=False,
                extract_participants=extract_participants,
            )
            partial_notes.append(
                {
                    "bagian": f"{idx}/{len(chunks)}",
                    "participants": c_parsed.get("participants", []),
                    "summary": c_parsed.get("summary", ""),
                    "keyPoints": c_parsed.get("keyPoints", []),
                    "actionItems": c_parsed.get("actionItems", []),
                }
            )

        with self._lock:
            if self._state == "summarizing":
                self._status_msg = "Menyusun MoM final dari seluruh bagian rapat..."

        merge_system = self._build_mom_instructions(
            title,
            auto_title=auto_title,
            extract_participants=extract_participants,
            is_merged=True,
        )
        merge_prompt = (
            "Gabungkan seluruh rangkuman bagian rapat berikut menjadi satu Minutes of Meeting (MoM) final yang utuh, "
            "tanpa duplikasi, mencakup seluruh topik penting dari awal sampai akhir rapat:\n\n"
            + json.dumps(partial_notes, ensure_ascii=False, indent=2)
        )
        final_text = self._call_ollama_json(
            model=model,
            system_prompt=merge_system,
            user_prompt=merge_prompt,
            schema=final_schema,
            num_ctx=8192,
            num_predict=1500,
        )
        return self._parse_mom_json(
            final_text,
            provider="ollama",
            model=model,
            auto_title=auto_title,
            extract_participants=extract_participants,
        )

    def _summarize_with_gemini(
        self,
        title: str,
        transcript: str,
        auto_title: bool = False,
        extract_participants: bool = True,
        api_key_override: str = "",
        model_override: str = "",
    ) -> dict:
        api_key = self._effective_gemini_key(api_key_override)
        if not api_key:
            raise RuntimeError("Gemini API Key belum diisi. Masukkan API Key di panel Meet AI.")

        model = (model_override or self._gemini_model or DEFAULT_GEMINI_MODEL).strip()
        if model.startswith("models/"):
            model = model[len("models/") :]

        prompt = self._build_mom_prompt(
            title,
            transcript,
            auto_title=auto_title,
            extract_participants=extract_participants,
            max_chars=120000,
        )
        req_body = json.dumps(
            {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0.2,
                    "responseMimeType": "application/json",
                },
            }
        ).encode("utf-8")

        safe_model = urllib.parse.quote(model, safe="")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{safe_model}:generateContent"
        req = urllib.request.Request(
            url,
            data=req_body,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise RuntimeError(_parse_http_error(e)) from e

        candidates = raw.get("candidates") or []
        if not candidates:
            block_reason = (raw.get("promptFeedback") or {}).get("blockReason") or "Tidak ada respons dari Gemini."
            raise RuntimeError(f"Gemini tidak mengembalikan hasil ({block_reason}).")

        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        text_chunks = [
            str(p.get("text") or "")
            for p in parts
            if isinstance(p, dict) and p.get("text") and not p.get("thought")
        ]
        if not text_chunks:
            text_chunks = [str(p.get("text") or "") for p in parts if isinstance(p, dict) and p.get("text")]
        text = "\n".join(text_chunks).strip()
        if not text:
            raise RuntimeError("Gemini mengembalikan teks kosong.")

        return self._parse_mom_json(
            text,
            provider="gemini",
            model=model,
            auto_title=auto_title,
            extract_participants=extract_participants,
        )

    def _summarize_transcript(
        self,
        provider: str,
        title: str,
        transcript: str,
        auto_title: bool = False,
        extract_participants: bool = True,
        ollama_model: str = "",
        gemini_api_key: str = "",
        gemini_model: str = "",
    ) -> dict:
        eff_provider = "gemini" if str(provider).strip().lower() == "gemini" else "ollama"
        if not transcript.strip():
            return {
                "aiProvider": eff_provider,
                "model": gemini_model or self._gemini_model if eff_provider == "gemini" else (ollama_model or "qwen2.5"),
                "title": "",
                "participants": [],
                "summary": "Tidak ada percakapan suara yang terdeteksi pada rekaman ini.",
                "keyPoints": [],
                "actionItems": [],
            }

        if eff_provider == "gemini":
            return self._summarize_with_gemini(
                title,
                transcript,
                auto_title=auto_title,
                extract_participants=extract_participants,
                api_key_override=gemini_api_key,
                model_override=gemini_model,
            )
        return self._summarize_with_ollama(
            title,
            transcript,
            auto_title=auto_title,
            extract_participants=extract_participants,
            model_override=ollama_model,
        )

    def regenerate_mom(
        self,
        meeting_id: str,
        ai_provider: str | None = None,
        ai_model: str | None = None,
        gemini_api_key: str | None = None,
    ) -> dict:
        safe_id = Path(meeting_id or "").name
        jp = self._find_meeting_json(safe_id)
        if not jp:
            return {"ok": False, "error": "Meeting tidak ditemukan."}
        try:
            record = json.loads(jp.read_text(encoding="utf-8"))
        except Exception as e:
            return {"ok": False, "error": f"Gagal membaca data meeting: {e}"}

        transcript = str(record.get("transcript") or "")
        if not transcript.strip():
            audio_str = str(record.get("audioFile") or "")
            audio_p = Path(audio_str) if audio_str else (jp.parent / "audio" / f"{safe_id}.wav")
            if audio_p.exists():
                transcript = self._transcribe(audio_p, total_sec=int(record.get("duration") or 0))
                record["transcript"] = transcript

        if not transcript.strip():
            return {"ok": False, "error": "Transkrip kosong sehingga MoM tidak dapat dibuat ulang."}

        prov = (ai_provider or self._ai_provider or "ollama").strip().lower()
        eff_provider = "gemini" if prov == "gemini" else "ollama"
        eff_ollama_model = (ai_model if eff_provider == "ollama" and ai_model else self._ollama_model).strip()
        eff_gemini_model = (ai_model if eff_provider == "gemini" and ai_model else self._gemini_model).strip()
        eff_gemini_key = self._effective_gemini_key(gemini_api_key or "")

        existing_participants = _parse_participants(record.get("participants"))
        extract_participants = record.get("mode") != "offline" and not existing_participants

        try:
            ai = self._summarize_transcript(
                eff_provider,
                str(record.get("title") or "Meeting"),
                transcript,
                auto_title=False,
                extract_participants=extract_participants,
                ollama_model=eff_ollama_model,
                gemini_api_key=eff_gemini_key,
                gemini_model=eff_gemini_model,
            )
        except Exception as e:
            engine_lbl = "Gemini API" if eff_provider == "gemini" else "Ollama Lokal"
            return {"ok": False, "error": f"Gagal membuat MoM dengan {engine_lbl}: {e}"}

        record["aiProvider"] = ai.get("aiProvider", eff_provider)
        record["model"] = ai.get("model", eff_gemini_model if eff_provider == "gemini" else "qwen2.5")
        record["summary"] = ai.get("summary", "")
        record["keyPoints"] = ai.get("keyPoints", [])
        record["actionItems"] = ai.get("actionItems", [])
        if not existing_participants and ai.get("participants"):
            record["participants"] = ai["participants"]

        md_path = jp.parent / f"{record.get('id') or jp.stem}.md"
        md_path.write_text(self._render_markdown(record), encoding="utf-8")
        record["mdFile"] = str(md_path)

        warning = ""
        try:
            docx_path = self.save_docx_mom(record)
            record["docxFile"] = str(docx_path)
        except Exception as e:
            warning = f"MoM diperbarui, tetapi file Word (.docx) tidak bisa diperbarui (mungkin sedang dibuka): {e}"

        jp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        res = {"ok": True, "item": record}
        if warning:
            res["warning"] = warning
        return res

    def _process_audio_file(
        self,
        wav_path: Path,
        meeting_id: str,
        title: str,
        mode: str,
        duration_sec: int,
        now: datetime.datetime,
        auto_title: bool = False,
        participants: list[str] | None = None,
        ai_provider: str = "ollama",
        ollama_model: str = "",
        gemini_api_key: str = "",
        gemini_model: str = DEFAULT_GEMINI_MODEL,
    ):
        with self._lock:
            self._state = "transcribing"
            self._status_msg = "Transkripsi suara dengan Whisper AI lokal..."

        transcript = self._transcribe(wav_path, total_sec=duration_sec)

        eff_provider = "gemini" if str(ai_provider).strip().lower() == "gemini" else "ollama"
        engine_name = "Gemini Web API" if eff_provider == "gemini" else "Ollama Lokal"

        with self._lock:
            self._state = "summarizing"
            self._status_msg = (
                f"Membuat Judul, Summary & Action Items dengan {engine_name}..."
                if auto_title
                else f"Membuat Summary & Action Items dengan {engine_name}..."
            )

        manual_participants = _parse_participants(participants)
        extract_participants = mode != "offline" and not manual_participants

        try:
            ai = self._summarize_transcript(
                eff_provider,
                title,
                transcript,
                auto_title=auto_title,
                extract_participants=extract_participants,
                ollama_model=ollama_model,
                gemini_api_key=gemini_api_key,
                gemini_model=gemini_model,
            )
        except Exception as e:
            hint = (
                "Periksa Gemini API Key & koneksi internet."
                if eff_provider == "gemini"
                else "Pastikan Ollama lokal berjalan."
            )
            ai = {
                "aiProvider": eff_provider,
                "model": "offline",
                "title": "",
                "participants": [],
                "summary": f"Transkrip selesai, namun {engine_name} gagal dihubungi ({e}). {hint}",
                "keyPoints": [],
                "actionItems": [],
            }

        year_dir = self._year_dir(now.year)
        if auto_title:
            fallback_label = "Meeting Offline" if mode == "offline" else "Meeting"
            final_title = (ai.get("title") or "").strip() or f"{fallback_label} {now.strftime('%d %b %H:%M')}"
            new_meeting_id = self._unique_meeting_id(year_dir, now.strftime("%Y-%m-%d_%H%M"), final_title)
            if new_meeting_id != meeting_id:
                new_wav_path = self._year_audio_dir(now.year) / f"{new_meeting_id}.wav"
                try:
                    if wav_path.exists():
                        wav_path.rename(new_wav_path)
                        wav_path = new_wav_path
                    meeting_id = new_meeting_id
                except Exception:
                    pass
            with self._lock:
                self._title = final_title
        else:
            final_title = title or f"Meeting {now.strftime('%d %b %H:%M')}"

        final_participants = manual_participants if (mode == "offline" or manual_participants) else ai.get("participants", [])

        md_path = year_dir / f"{meeting_id}.md"
        record = {
            "id": meeting_id,
            "title": final_title,
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M"),
            "mode": mode,
            "duration": duration_sec,
            "aiProvider": ai.get("aiProvider", eff_provider),
            "model": ai.get("model", "qwen2.5"),
            "participants": final_participants,
            "summary": ai.get("summary", ""),
            "keyPoints": ai.get("keyPoints", []),
            "actionItems": ai.get("actionItems", []),
            "transcript": transcript,
            "mdFile": str(md_path),
            "audioFile": str(wav_path),
        }
        md_path.write_text(self._render_markdown(record), encoding="utf-8")

        try:
            docx_path = self.save_docx_mom(record)
            record["docxFile"] = str(docx_path)
        except Exception:
            record["docxFile"] = ""

        json_path = year_dir / f"{meeting_id}.json"
        json_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

        with self._lock:
            self._state = "done"
            self._last_meeting_id = meeting_id
            self._status_msg = f"Selesai ({engine_name})! Word (.docx) & {len(record['actionItems'])} action items siap."
