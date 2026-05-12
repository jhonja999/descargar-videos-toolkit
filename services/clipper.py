import subprocess
import os
import re
from yt_dlp import YoutubeDL
from config import OUTPUT_DIR, FFMPEG_PATH, FFMPEG_DIR
from services.utils import LogEmitter


def _find_video_id(url: str) -> str:
    patterns = [
        r"v=([a-zA-Z0-9_-]{11})",
        r"youtu\.be/([a-zA-Z0-9_-]{11})",
        r"shorts/([a-zA-Z0-9_-]{11})",
    ]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return "clip"


def _download_full_video(url: str, log_cb, prog_cb) -> str:
    temp_path = os.path.join(OUTPUT_DIR, "%(id)s_full.%(ext)s")

    log = LogEmitter(log_cb, lambda p: prog_cb(p * 0.85) if prog_cb else None)
    opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "merge_output_format": "mp4",
        "outtmpl": temp_path,
        "noplaylist": True,
        "quiet": False,
        "no_warnings": True,
        "ffmpeg_location": FFMPEG_DIR,
        "progress_hooks": [log.progress],
        "logger": log,
    }

    with YoutubeDL(opts) as ydl:
        ydl.download([url])

    for f in os.listdir(OUTPUT_DIR):
        if f.endswith("_full.mp4"):
            return os.path.join(OUTPUT_DIR, f)

    raise RuntimeError("No se pudo localizar el archivo descargado.")


def download_clip(url: str, start: str, end: str,
                  log_callback=None, progress_callback=None) -> str:
    video_id = _find_video_id(url)
    if log_callback:
        log_callback("Descargando video completo...")
    full_path = _download_full_video(url, log_callback, progress_callback)

    clip_filename = f"{video_id}_{start.replace(':', '')}-{end.replace(':', '')}.mp4"
    clip_path = os.path.join(OUTPUT_DIR, clip_filename)

    if log_callback:
        log_callback(f"Cortando: {clip_filename}")
        log_callback(f"  inicio={start}  fin={end}")

    cmd = [
        FFMPEG_PATH,
        "-i", full_path,
        "-ss", start,
        "-to", end,
        "-c", "copy",
        "-avoid_negative_ts", "make_zero",
        clip_path,
    ]

    process = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1, encoding="utf-8", errors="replace"
    )

    for line in process.stdout:
        line = line.rstrip()
        if log_callback:
            log_callback(f"  ffmpeg: {line}")
    process.wait()

    if progress_callback:
        progress_callback(100)

    if os.path.exists(full_path):
        os.remove(full_path)
        if log_callback:
            log_callback(f"Temp eliminado: {os.path.basename(full_path)}")

    if process.returncode != 0:
        raise RuntimeError(f"FFmpeg terminó con código {process.returncode}")

    if not os.path.exists(clip_path):
        raise RuntimeError("No se generó el archivo de clip.")

    return clip_filename
