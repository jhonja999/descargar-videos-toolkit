import os
from yt_dlp import YoutubeDL
from config import OUTPUT_DIR
from services.utils import LogEmitter, build_ydl_opts


AUDIO_PRESETS = {
    "mp3":  {"native": False, "fmt": "mp3"},
    "m4a":  {"native": True,  "ext": "m4a"},
    "opus": {"native": True,  "ext": "opus"},
    "flac": {"native": False, "fmt": "flac"},
    "wav":  {"native": False, "fmt": "wav"},
}


def download_video(url: str, custom_name: str = "",
                   playlist_mode: str = "",
                   log_callback=None, progress_callback=None) -> str:
    if custom_name:
        template = custom_name + r".%(ext)s"
    else:
        template = r"%(title)s.%(ext)s"
    output_template = os.path.join(OUTPUT_DIR, template)

    log = LogEmitter(log_callback, progress_callback)

    opts = build_ydl_opts(
        {
            "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
            "merge_output_format": "mp4",
            "outtmpl": output_template,
        },
        log,
        playlist_mode,
    )

    with YoutubeDL(opts) as ydl:
        ydl.download([url])

    if progress_callback:
        progress_callback(100)
    return "Completado"


def download_audio(url: str, audio_format: str = "mp3", quality: str = "0",
                   custom_name: str = "",
                   playlist_mode: str = "",
                   log_callback=None, progress_callback=None) -> str:
    preset = AUDIO_PRESETS.get(audio_format, AUDIO_PRESETS["mp3"])

    if custom_name:
        template = custom_name + r".%(ext)s"
    else:
        template = r"%(title)s.%(ext)s"
    output_template = os.path.join(OUTPUT_DIR, template)

    log = LogEmitter(log_callback, progress_callback)

    if preset["native"]:
        ext = preset["ext"]
        base_opts = {
            "format": f"bestaudio[ext={ext}]",
            "outtmpl": output_template,
        }
    else:
        q = quality.rstrip("K") if quality != "0" else "0"
        base_opts = {
            "format": "bestaudio",
            "outtmpl": output_template,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": preset["fmt"],
                "preferredquality": q,
            }],
        }

    opts = build_ydl_opts(base_opts, log, playlist_mode)

    with YoutubeDL(opts) as ydl:
        ydl.download([url])

    if progress_callback:
        progress_callback(100)
    return "Completado"
