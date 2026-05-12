import re
import os
from yt_dlp import YoutubeDL
from config import FFMPEG_DIR

YTDLP_PCT_RE = re.compile(r"\[download\]\s+(\d+\.?\d*)%")
FFMPEG_TIME_RE = re.compile(r"time=(\d+):(\d+):(\d+)\.\d+")


def parse_ytdlp_progress(line: str) -> float | None:
    m = YTDLP_PCT_RE.search(line)
    if m:
        return float(m.group(1))
    return None


def parse_ffmpeg_progress(line: str, total_secs: float = 0) -> float | None:
    m = FFMPEG_TIME_RE.search(line)
    if m and total_secs > 0:
        h, mi, s = int(m.group(1)), int(m.group(2)), int(m.group(3))
        elapsed = h * 3600 + mi * 60 + s
        return min((elapsed / total_secs) * 100, 99.9)
    return None


PlaylistInfo = dict | None


def detect_playlist(url: str) -> PlaylistInfo:
    opts = {
        "extract_flat": True,
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": FFMPEG_DIR,
    }
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
            entries = info.get("entries")
            if entries and len(entries) > 1:
                titles = [e.get("title", "?") for e in entries]
                return {
                    "title": titles[0] + "...",
                    "entries": titles,
                    "count": len(titles),
                }
    except Exception:
        pass
    return None


def ytdlp_env() -> dict:
    env = os.environ.copy()
    if FFMPEG_DIR and FFMPEG_DIR not in env["PATH"]:
        env["PATH"] = FFMPEG_DIR + os.pathsep + env["PATH"]
    return env


class LogEmitter:
    def __init__(self, log_cb=None, prog_cb=None):
        self.log_cb = log_cb
        self.prog_cb = prog_cb

    def debug(self, msg):
        if self.log_cb:
            self.log_cb(msg)

    def warning(self, msg):
        if self.log_cb:
            self.log_cb(f"WARNING: {msg}")

    def error(self, msg):
        if self.log_cb:
            self.log_cb(f"ERROR: {msg}")

    def progress(self, d):
        if d["status"] == "downloading":
            raw = d.get("_percent_str", "0%").strip().strip("%")
            try:
                pct = float(raw)
                if self.prog_cb:
                    self.prog_cb(pct)
            except ValueError:
                pass
            desc = (
                f"{d.get('_percent_str','').strip()} "
                f"{d.get('_speed_str','').strip()} "
                f"ETA {d.get('_eta_str','').strip()}"
            )
            if self.log_cb:
                self.log_cb(desc)
        elif d["status"] == "finished":
            if self.prog_cb:
                self.prog_cb(100)
            if self.log_cb:
                self.log_cb(f"Descarga completada")


def build_ydl_opts(base_opts: dict, log: LogEmitter,
                   playlist_mode: str = "") -> dict:
    opts = {
        **base_opts,
        "quiet": False,
        "no_warnings": True,
        "ffmpeg_location": FFMPEG_DIR,
        "progress_hooks": [log.progress],
        "logger": log,
    }
    if playlist_mode == "no":
        opts["noplaylist"] = True
    elif playlist_mode and playlist_mode != "yes":
        opts["playlist_items"] = playlist_mode
    return opts
