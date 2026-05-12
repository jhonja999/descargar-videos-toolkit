import subprocess
import os
from config import OUTPUT_DIR, FFMPEG_PATH


def _parse_ffmpeg_duration(file_path: str) -> float:
    cmd = [
        FFMPEG_PATH,
        "-i", file_path,
        "-f", "null",
        "-"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, stderr=subprocess.STDOUT)
    for line in result.stdout.splitlines():
        if "Duration:" in line:
            parts = line.strip().split("Duration:")[1].split(",")[0].strip()
            h, m, s = parts.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0


def _time_to_secs(t: str) -> float:
    parts = t.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    elif len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(parts[0])


def cut_local_video(file_path: str, start: str, end: str,
                    log_callback=None, progress_callback=None) -> str:
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"El archivo no existe: {file_path}")

    total_secs = _parse_ffmpeg_duration(file_path)
    cut_secs = _time_to_secs(end) - _time_to_secs(start)

    if log_callback:
        log_callback(f"Input: {file_path}")
        log_callback(f"Duración total: {total_secs:.1f}s  |  Corte: {cut_secs:.1f}s")

    basename = os.path.splitext(os.path.basename(file_path))[0]
    output_filename = f"{basename}_cut_{start.replace(':', '')}-{end.replace(':', '')}.mp4"
    output_path = os.path.join(OUTPUT_DIR, output_filename)

    cmd = [
        FFMPEG_PATH,
        "-i", file_path,
        "-ss", start,
        "-to", end,
        "-c", "copy",
        "-avoid_negative_ts", "make_zero",
        output_path,
    ]

    process = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1, encoding="utf-8", errors="replace"
    )

    ffmpeg_time_re = __import__("re").compile(r"time=(\d+):(\d+):(\d+)\.\d+")

    for line in process.stdout:
        line = line.rstrip()
        if log_callback:
            log_callback(f"  {line}")
        if progress_callback and cut_secs > 0:
            m = ffmpeg_time_re.search(line)
            if m:
                h, mi, s = int(m.group(1)), int(m.group(2)), int(m.group(3))
                elapsed = h * 3600 + mi * 60 + s
                pct = min((elapsed / cut_secs) * 100, 99.9)
                progress_callback(pct)

    process.wait()
    if progress_callback:
        progress_callback(100)

    if process.returncode != 0:
        raise RuntimeError(f"FFmpeg terminó con código {process.returncode}")

    if not os.path.exists(output_path):
        raise RuntimeError("No se generó el archivo de salida.")

    return output_filename
