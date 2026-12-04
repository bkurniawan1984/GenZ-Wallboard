import datetime
import html
import json
import os
import re
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

from dateutil.rrule import rrulestr
from dateutil.tz import gettz, tzlocal

MEET_URL_RE = re.compile(
    r"https?://(?:meet\.google\.com/[^\s<>\"'\\]+|(?:[\w-]+\.)?zoom\.us/(?:j|my)/[^\s<>\"'\\]+|teams\.microsoft\.com/l/meetup-join/[^\s<>\"'\\]+)",
    re.IGNORECASE,
)


def _find_gcalendar_cli() -> str | None:
    found = shutil.which("gcalendar")
    if found:
        return found
    candidates = [
        Path.home() / ".gemini/antigravity/bin/gcalendar.cmd",
        Path.home() / ".gemini/antigravity/bin/gcalendar.exe",
        Path.home() / ".gemini/config/plugins/gcalendar/skills/gcalendar/scripts/gcalendar.cmd",
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return None


def _run_gcalendar_json(cli: str, args: list[str], timeout: int = 18):
    cmd = [cli] + args
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=creationflags,
    )
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "gcalendar error").strip())
    out = proc.stdout.strip()
    if not out:
        return []
    return json.loads(out)


def _extract_meet_link(*texts: str) -> str:
    for hay in texts:
        if not hay:
            continue
        m = MEET_URL_RE.search(html.unescape(hay))
        if m:
            return m.group(0).rstrip(".,);]")
    return ""


def _convert_google_api_event(ev: dict, cal_summary: str, is_holiday: bool, local_tz) -> dict | None:
    if ev.get("status") == "cancelled":
        return None
    start_obj = ev.get("start") or {}
    end_obj = ev.get("end") or {}
    title = (ev.get("summary") or "Google Event").strip()

    if "dateTime" in start_obj:
        all_day = False
        dt_start = datetime.datetime.fromisoformat(start_obj["dateTime"].replace("Z", "+00:00")).astimezone(local_tz)
        date_str = dt_start.strftime("%Y-%m-%d")
        time_str = dt_start.strftime("%H:%M")
        end_str = ""
        if "dateTime" in end_obj:
            dt_end = datetime.datetime.fromisoformat(end_obj["dateTime"].replace("Z", "+00:00")).astimezone(local_tz)
            end_str = dt_end.strftime("%H:%M")
    elif "date" in start_obj:
        all_day = True
        date_str = start_obj["date"][:10]
        time_str = "Holiday" if is_holiday else "All day"
        end_str = ""
    else:
        return None

    conf_entries = (ev.get("conferenceData") or {}).get("entryPoints") or []
    conf_uri = next((e.get("uri", "") for e in conf_entries if e.get("entryPointType") == "video" and e.get("uri")), "")
    meet_link = _extract_meet_link(
        ev.get("hangoutLink", ""),
        conf_uri,
        ev.get("location", ""),
        ev.get("description", ""),
    )
    location = (ev.get("location") or "").strip()
    if MEET_URL_RE.match(location):
        location = ""

    return {
        "id": f"gcal-{ev.get('id', hash(title))}",
        "date": date_str,
        "time": time_str,
        "endTime": end_str,
        "allDay": all_day,
        "isHoliday": is_holiday,
        "calendar": cal_summary,
        "title": title,
        "location": location,
        "meetLink": meet_link,
        "source": "google",
    }


def _unescape_ics(val: str) -> str:
    return (
        val.replace("\\n", "\n")
        .replace("\\N", "\n")
        .replace("\\,", ",")
        .replace("\\;", ";")
        .replace("\\\\", "\\")
        .strip()
    )


def _unfold_ics(text: str) -> list[str]:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    raw_lines = text.split("\n")
    lines = []
    for line in raw_lines:
        if line.startswith((" ", "\t")) and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)
    return lines


def _parse_ics_dt(val: str, params: dict, local_tz):
    """Return (datetime_in_local_tz, is_all_day)."""
    val = val.strip()
    is_date_only = params.get("VALUE", "").upper() == "DATE" or (len(val) == 8 and val.isdigit())
    if is_date_only:
        d = datetime.datetime.strptime(val[:8], "%Y%m%d").date()
        return datetime.datetime(d.year, d.month, d.day, 0, 0, tzinfo=local_tz), True

    if val.endswith("Z"):
        dt = datetime.datetime.strptime(val, "%Y%m%dT%H%M%SZ").replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(local_tz), False

    dt_naive = datetime.datetime.strptime(val[:15], "%Y%m%dT%H%M%S")
    tzid = params.get("TZID")
    src_tz = gettz(tzid) if tzid else local_tz
    if src_tz is None:
        src_tz = local_tz
    return dt_naive.replace(tzinfo=src_tz).astimezone(local_tz), False


def _parse_prop(line: str):
    if ":" not in line:
        return None, {}, ""
    left, value = line.split(":", 1)
    parts = left.split(";")
    name = parts[0].upper()
    params = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            params[k.upper()] = v.strip('"')
    return name, params, value


def parse_ics_events(ics_text: str, window_start: datetime.datetime, window_end: datetime.datetime) -> list[dict]:
    local_tz = tzlocal()
    lines = _unfold_ics(ics_text)
    events = []
    in_event = False
    cur = {}

    for line in lines:
        upper = line.strip().upper()
        if upper == "BEGIN:VEVENT":
            in_event = True
            cur = {"exdates": set()}
            continue
        if upper == "END:VEVENT":
            if in_event:
                events.extend(_expand_event(cur, window_start, window_end, local_tz))
            in_event = False
            cur = {}
            continue
        if not in_event:
            continue

        name, params, val = _parse_prop(line)
        if not name:
            continue
        if name == "EXDATE":
            for part in val.split(","):
                try:
                    ex_dt, _ = _parse_ics_dt(part, params, local_tz)
                    cur["exdates"].add(ex_dt.date())
                except Exception:
                    pass
        elif name in ("DTSTART", "DTEND"):
            cur[name] = (val, params)
        elif name in ("SUMMARY", "LOCATION", "DESCRIPTION", "STATUS", "RRULE", "UID", "X-GOOGLE-CONFERENCE", "URL"):
            cur[name] = val

    return events


def _expand_event(ev: dict, window_start: datetime.datetime, window_end: datetime.datetime, local_tz) -> list[dict]:
    if ev.get("STATUS", "").upper() == "CANCELLED":
        return []
    if "DTSTART" not in ev:
        return []

    try:
        dtstart, all_day = _parse_ics_dt(ev["DTSTART"][0], ev["DTSTART"][1], local_tz)
    except Exception:
        return []

    duration = datetime.timedelta(hours=1)
    if "DTEND" in ev:
        try:
            dtend, _ = _parse_ics_dt(ev["DTEND"][0], ev["DTEND"][1], local_tz)
            if dtend > dtstart:
                duration = dtend - dtstart
        except Exception:
            pass

    summary = _unescape_ics(ev.get("SUMMARY", "Google Meeting")) or "Google Meeting"
    location = _unescape_ics(ev.get("LOCATION", ""))
    desc = _unescape_ics(ev.get("DESCRIPTION", ""))
    meet_link = _extract_meet_link(
        _unescape_ics(ev.get("X-GOOGLE-CONFERENCE", "")),
        location,
        desc,
        ev.get("URL", ""),
    )

    occurrences = []
    rrule_raw = ev.get("RRULE")
    if rrule_raw:
        try:
            dtstart_naive = dtstart.replace(tzinfo=None)
            win_s = window_start.replace(tzinfo=None)
            win_e = window_end.replace(tzinfo=None)
            cleaned_rule = re.sub(r"UNTIL=(\d{8}T\d{6})Z", r"UNTIL=\1", rrule_raw)
            rule = rrulestr(cleaned_rule, dtstart=dtstart_naive)
            for occ_naive in rule.between(win_s, win_e, inc=True):
                occ = occ_naive.replace(tzinfo=local_tz)
                if occ.date() not in ev.get("exdates", set()):
                    occurrences.append(occ)
        except Exception:
            if window_start <= dtstart <= window_end:
                occurrences.append(dtstart)
    else:
        if window_start <= dtstart <= window_end:
            occurrences.append(dtstart)

    uid = ev.get("UID", str(hash(summary)))
    out = []
    for occ in occurrences:
        occ_end = occ + duration
        out.append(
            {
                "id": f"gcal-{uid}-{occ.strftime('%Y%m%d%H%M')}",
                "date": occ.strftime("%Y-%m-%d"),
                "time": "All day" if all_day else occ.strftime("%H:%M"),
                "endTime": "" if all_day else occ_end.strftime("%H:%M"),
                "allDay": all_day,
                "isHoliday": False,
                "title": summary,
                "location": location if not MEET_URL_RE.match(location) else "",
                "meetLink": meet_link,
                "source": "google",
            }
        )
    return out


class GoogleCalendarSync:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.imported_file = data_dir / "gcal_imported.json"
        self.cache_ts = 0.0
        self.cache_urls = []
        self.cache_result = None

    def _load_imported_events(self) -> tuple[list[dict], str]:
        if not self.imported_file.exists():
            return [], ""
        try:
            data = json.loads(self.imported_file.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data, ""
            return data.get("events", []), data.get("account", "")
        except Exception:
            return [], ""

    def _save_imported_events(self, events: list[dict], account: str = ""):
        tmp = self.imported_file.with_suffix(".tmp")
        payload = {
            "account": account,
            "syncedAt": datetime.datetime.now().isoformat(),
            "events": events,
        }
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.imported_file)

    def sync_from_gcalendar_cli(self, window_start: datetime.datetime, window_end: datetime.datetime) -> tuple[list[dict], str, str | None]:
        cli = _find_gcalendar_cli()
        if not cli:
            return [], "", None
        try:
            cals = _run_gcalendar_json(cli, ["readonly", "calendars", "--json"], timeout=15)
        except Exception as e:
            return [], "", str(e)

        local_tz = tzlocal()
        start_iso = window_start.isoformat(timespec="seconds")
        end_iso = window_end.isoformat(timespec="seconds")
        account = ""
        collected = []

        for cal in cals:
            if not cal.get("selected", True):
                continue
            cal_id = cal.get("id")
            cal_summary = cal.get("summary") or cal_id or "Google"
            if cal.get("primary"):
                account = cal_id or cal_summary
            is_holiday = "holiday@" in (cal_id or "").lower()
            try:
                raw_events = _run_gcalendar_json(
                    cli,
                    [
                        "readonly",
                        "events",
                        "--cal",
                        cal_id,
                        "--start",
                        start_iso,
                        "--end",
                        end_iso,
                        "--max",
                        "150",
                        "--json",
                    ],
                    timeout=18,
                )
            except Exception:
                continue

            for ev in raw_events or []:
                converted = _convert_google_api_event(ev, cal_summary, is_holiday, local_tz)
                if converted:
                    collected.append(converted)

        if collected or account:
            self._save_imported_events(collected, account=account)
        return collected, account, None

    def get_events(self, ical_urls: list[str], force: bool = False) -> dict:
        clean_urls = [u.strip() for u in (ical_urls or []) if u and u.strip().startswith(("http://", "https://"))]
        now_ts = time.time()

        if (
            not force
            and self.cache_result is not None
            and clean_urls == self.cache_urls
            and (now_ts - self.cache_ts) < 600
        ):
            return self.cache_result

        local_tz = tzlocal()
        now_dt = datetime.datetime.now(local_tz)
        window_start = now_dt - datetime.timedelta(days=30)
        window_end = now_dt + datetime.timedelta(days=120)

        all_events = []
        errors = []
        account = ""
        cli_connected = False

        # 1. Live sync directly from authenticated Google Calendar plugin CLI
        cli_events, cli_account, cli_err = self.sync_from_gcalendar_cli(window_start, window_end)
        if cli_account or cli_events:
            cli_connected = True
            account = cli_account
            all_events.extend(cli_events)
        else:
            # Offline fallback: reuse last saved CLI snapshot
            cached_events, cached_acc = self._load_imported_events()
            if cached_events or cached_acc:
                cli_connected = True
                account = cached_acc
                all_events.extend(cached_events)

        # 2. Optional extra iCal (.ics) URLs pasted in Settings
        for url in clean_urls:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "GenZWallboard/1.0 (GoogleCalendarSync)"},
                )
                with urllib.request.urlopen(req, timeout=12) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                if "BEGIN:VCALENDAR" not in raw:
                    errors.append("URL bukan format iCal (.ics) yang valid.")
                    continue
                all_events.extend(parse_ics_events(raw, window_start, window_end))
            except Exception as e:
                errors.append(f"Gagal ambil kalender: {e}")

        # Deduplicate by (date, time, title)
        seen = set()
        deduped = []
        for ev in all_events:
            key = (ev.get("date"), ev.get("time"), ev.get("title"))
            if key not in seen:
                seen.add(key)
                deduped.append(ev)

        deduped.sort(key=lambda e: (e.get("date", ""), "00:00" if e.get("allDay") else e.get("time", "99:99")))

        by_date = {}
        for ev in deduped:
            d = ev.get("date")
            if d:
                by_date.setdefault(d, []).append(ev)

        today_str = now_dt.strftime("%Y-%m-%d")
        now_hm = now_dt.strftime("%H:%M")
        upcoming = [
            ev
            for ev in deduped
            if not ev.get("isHoliday")
            and (
                ev.get("date", "") > today_str
                or (ev.get("date", "") == today_str and (ev.get("allDay") or ev.get("time", "23:59") >= now_hm))
            )
        ][:6]

        result = {
            "ok": len(errors) == 0,
            "configured": bool(cli_connected or clean_urls),
            "account": account,
            "count": len(deduped),
            "eventsByDate": by_date,
            "upcoming": upcoming,
            "syncedAt": now_dt.strftime("%H:%M"),
            "error": "; ".join(errors) if errors else None,
        }
        self.cache_ts = now_ts
        self.cache_urls = clean_urls
        self.cache_result = result
        return result
