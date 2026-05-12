import os
import subprocess
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

_CANDIDATES = [
    r"C:\ffmpeg\bin",
    r"C:\ffmpeg",
    os.path.join(BASE_DIR, "bin"),
    BASE_DIR,
]

def _find_ffmpeg_dir() -> str:
    for d in _CANDIDATES:
        exe = os.path.join(d, "ffmpeg.exe")
        if not os.path.isfile(exe):
            continue
        try:
            subprocess.run([exe, "-version"], capture_output=True, timeout=5, check=True)
            return d
        except (subprocess.CalledProcessError, FileNotFoundError, OSError):
            continue
    return _CANDIDATES[0]

FFMPEG_DIR = _find_ffmpeg_dir()
FFMPEG_PATH = os.path.join(FFMPEG_DIR, "ffmpeg.exe")

os.makedirs(OUTPUT_DIR, exist_ok=True)
