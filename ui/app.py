import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from tkinter.scrolledtext import ScrolledText
import threading

from services.downloader import download_video, download_audio
from services.clipper import download_clip
from services.editor import cut_local_video
from services.utils import detect_playlist
from config import OUTPUT_DIR


AUDIO_FORMATS = ["mp3", "m4a", "opus", "flac", "wav"]
AUDIO_QUALITIES = [
    ("Mejor", "0"),
    ("320 kbps", "320K"),
    ("256 kbps", "256K"),
    ("192 kbps", "192K"),
    ("128 kbps", "128K"),
]


class _TabLog:
    def __init__(self, parent):
        self.progress = ttk.Progressbar(parent, mode="determinate", value=0)
        self.progress.pack(fill="x", pady=(0, 4))

        self.text = ScrolledText(parent, height=10, state="disabled",
                                 font=("Consolas", 9), wrap="word")
        self.text.pack(fill="both", expand=True)

    def clear(self):
        self.text.config(state="normal")
        self.text.delete("1.0", tk.END)
        self.text.config(state="disabled")
        self.progress["value"] = 0

    def log(self, msg: str):
        self.text.config(state="normal")
        self.text.insert(tk.END, msg + "\n")
        self.text.see(tk.END)
        self.text.config(state="disabled")

    def set_progress(self, pct: float):
        self.progress["value"] = pct


class PlaylistDialog(tk.Toplevel):
    def __init__(self, parent, playlist_info):
        super().__init__(parent)
        self.title("Lista de reproducción detectada")
        self.geometry("480x320")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.result = "no"

        info = playlist_info
        ttk.Label(self, text=f"Se detectó una lista con {info['count']} videos:",
                  font=("", 10, "bold")).pack(anchor="w", padx=12, pady=(12, 4))

        listbox = tk.Listbox(self, height=6, font=("Consolas", 8))
        scroll = ttk.Scrollbar(self, orient="vertical", command=listbox.yview)
        listbox.configure(yscrollcommand=scroll.set)
        for title in info["entries"][:50]:
            listbox.insert(tk.END, title)
        if info["count"] > 50:
            listbox.insert(tk.END, f"... y {info['count'] - 50} más")
        listbox.pack(fill="both", expand=True, padx=12)
        scroll.pack(side="right", fill="y")

        self.mode = tk.StringVar(value="single")

        frame = ttk.Frame(self)
        frame.pack(fill="x", padx=12, pady=8)
        ttk.Radiobutton(frame, text="Solo este video", variable=self.mode,
                        value="single").pack(anchor="w")
        ttk.Radiobutton(frame, text="Lista completa", variable=self.mode,
                        value="all").pack(anchor="w")

        range_frame = ttk.Frame(frame)
        range_frame.pack(fill="x", anchor="w")
        self.range_rb = ttk.Radiobutton(range_frame, text="Rango:",
                                        variable=self.mode, value="range")
        self.range_rb.pack(side="left")
        self.range_entry = ttk.Entry(range_frame, width=20)
        self.range_entry.pack(side="left", padx=(4, 0))
        ttk.Label(range_frame, text="ej: 1,3,5-10",
                  foreground="#888").pack(side="left", padx=(4, 0))

        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Button(btn_frame, text="Aceptar", command=self._accept).pack(side="right", padx=(6, 0))
        ttk.Button(btn_frame, text="Cancelar", command=self.destroy).pack(side="right")

    def _accept(self):
        mode = self.mode.get()
        if mode == "single":
            self.result = "no"
        elif mode == "all":
            self.result = "yes"
        elif mode == "range":
            val = self.range_entry.get().strip()
            if not val:
                messagebox.showwarning("Rango vacío", "Ingresa un rango (ej: 1-5, 8, 10-12)", parent=self)
                return
            self.result = val
        self.destroy()


class VideoToolkitApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Video Toolkit — Downloader & Editor")
        self.root.geometry("720x640")
        self.root.resizable(False, False)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)

        self._build_downloader_tab()
        self._build_clip_tab()
        self._build_editor_tab()

    # ─── helpers ────────────────────────────────────────────────────

    def _ask_playlist(self, url: str) -> str:
        info = detect_playlist(url)
        if info is None:
            return "no"
        dlg = PlaylistDialog(self.root, info)
        self.root.wait_window(dlg)
        return getattr(dlg, "result", "no")

    # ─── Tab 1: Downloader ──────────────────────────────────────────

    def _build_downloader_tab(self):
        frame = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(frame, text="  Downloader  ")

        ttk.Label(frame, text="URL de YouTube:").pack(anchor="w")
        self.dl_url = ttk.Entry(frame, width=80)
        self.dl_url.pack(fill="x", pady=(2, 4))

        ttk.Label(frame, text="Nombre personalizado (opcional):").pack(anchor="w")
        self.dl_name = ttk.Entry(frame, width=80)
        self.dl_name.pack(fill="x", pady=(2, 4))

        self.dl_audio_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text="Solo audio", variable=self.dl_audio_only,
                        command=self._toggle_audio_opts).pack(anchor="w")

        self.dl_audio_frame = ttk.LabelFrame(frame, text="Opciones de audio", padding=8)
        row1 = ttk.Frame(self.dl_audio_frame)
        row1.pack(fill="x")
        ttk.Label(row1, text="Formato:").pack(side="left")
        self.dl_audio_fmt = ttk.Combobox(row1, values=AUDIO_FORMATS, state="readonly", width=10)
        self.dl_audio_fmt.set("mp3")
        self.dl_audio_fmt.pack(side="left", padx=(8, 20))
        ttk.Label(row1, text="Calidad:").pack(side="left")
        self.dl_audio_qty = ttk.Combobox(row1, values=[q[0] for q in AUDIO_QUALITIES],
                                         state="readonly", width=16)
        self.dl_audio_qty.set("Mejor")
        self.dl_audio_qty.pack(side="left", padx=(8, 0))

        ttk.Label(self.dl_audio_frame,
                  text="m4a/opus → descarga directa nativa  |  mp3/flac/wav → requiere conversión",
                  foreground="#888", font=("", 7)).pack(anchor="w", pady=(4, 0))

        self.dl_audio_frame.pack_forget()

        self.dl_btn = ttk.Button(frame, text="Descargar", command=self._on_download)
        self.dl_btn.pack(pady=4)

        self.dl_log = _TabLog(frame)
        self.dl_log.text.configure(height=8)

    def _toggle_audio_opts(self):
        if self.dl_audio_only.get():
            self.dl_audio_frame.pack(fill="x", pady=(4, 6), before=self.dl_btn)
        else:
            self.dl_audio_frame.pack_forget()

    def _on_download(self):
        url = self.dl_url.get().strip()
        if not url:
            messagebox.showwarning("Campo vacío", "Ingresa una URL de YouTube.")
            return

        playlist_mode = self._ask_playlist(url)

        name = self.dl_name.get().strip()
        audio_only = self.dl_audio_only.get()
        self.dl_btn.config(state="disabled")
        self.dl_log.clear()
        self.dl_log.log("Iniciando descarga...")
        args = (url, name, audio_only, playlist_mode)
        threading.Thread(target=self._run_download, args=args, daemon=True).start()

    def _run_download(self, url, name, audio_only, playlist_mode):
        log = self.dl_log
        try:
            if audio_only:
                fmt = self.dl_audio_fmt.get()
                qty_label = self.dl_audio_qty.get()
                qty_val = "0"
                for label, val in AUDIO_QUALITIES:
                    if label == qty_label:
                        qty_val = val
                        break
                dest = download_audio(url, fmt, qty_val, name,
                                      playlist_mode=playlist_mode,
                                      log_callback=lambda m: self.root.after(0, log.log, m),
                                      progress_callback=lambda p: self.root.after(0, log.set_progress, p))
                self.root.after(0, log.log, f"Audio listo: {dest}")
            else:
                dest = download_video(url, name,
                                      playlist_mode=playlist_mode,
                                      log_callback=lambda m: self.root.after(0, log.log, m),
                                      progress_callback=lambda p: self.root.after(0, log.set_progress, p))
                self.root.after(0, log.log, f"Video listo: {dest}")
        except Exception as e:
            self.root.after(0, log.log, f"ERROR: {e}")
        finally:
            self.root.after(0, lambda: self.dl_btn.config(state="normal"))

    # ─── Tab 2: Clip Downloader ─────────────────────────────────────

    def _build_clip_tab(self):
        frame = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(frame, text="  Clip Downloader  ")

        ttk.Label(frame, text="URL de YouTube:").pack(anchor="w")
        self.cl_url = ttk.Entry(frame, width=80)
        self.cl_url.pack(fill="x", pady=(2, 4))

        row = ttk.Frame(frame)
        row.pack(fill="x", pady=(0, 6))
        ttk.Label(row, text="Inicio (HH:MM:SS):").pack(side="left")
        self.cl_start = ttk.Entry(row, width=12)
        self.cl_start.pack(side="left", padx=(4, 20))
        ttk.Label(row, text="Fin (HH:MM:SS):").pack(side="left")
        self.cl_end = ttk.Entry(row, width=12)
        self.cl_end.pack(side="left", padx=(4, 0))

        self.cl_btn = ttk.Button(frame, text="Descargar clip", command=self._on_clip)
        self.cl_btn.pack(pady=4)

        self.cl_log = _TabLog(frame)

    def _on_clip(self):
        url = self.cl_url.get().strip()
        start = self.cl_start.get().strip()
        end = self.cl_end.get().strip()
        if not url or not start or not end:
            messagebox.showwarning("Campos vacíos", "Completa URL, inicio y fin.")
            return
        self.cl_btn.config(state="disabled")
        self.cl_log.clear()
        self.cl_log.log("Iniciando descarga de clip...")
        threading.Thread(target=self._run_clip, args=(url, start, end), daemon=True).start()

    def _run_clip(self, url, start, end):
        log = self.cl_log
        try:
            filename = download_clip(url, start, end,
                                     log_callback=lambda m: self.root.after(0, log.log, m),
                                     progress_callback=lambda p: self.root.after(0, log.set_progress, p))
            self.root.after(0, log.log, f"Clip listo: {filename}")
        except Exception as e:
            self.root.after(0, log.log, f"ERROR: {e}")
        finally:
            self.root.after(0, lambda: self.cl_btn.config(state="normal"))

    # ─── Tab 3: Video Editor ────────────────────────────────────────

    def _build_editor_tab(self):
        frame = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(frame, text="  Video Editor  ")

        ttk.Label(frame, text="Archivo de video local:").pack(anchor="w")
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=(2, 4))
        self.ed_path = ttk.Entry(row, width=65)
        self.ed_path.pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Examinar", command=self._browse_file).pack(side="left", padx=(6, 0))

        row2 = ttk.Frame(frame)
        row2.pack(fill="x", pady=(0, 6))
        ttk.Label(row2, text="Inicio (HH:MM:SS):").pack(side="left")
        self.ed_start = ttk.Entry(row2, width=12)
        self.ed_start.pack(side="left", padx=(4, 20))
        ttk.Label(row2, text="Fin (HH:MM:SS):").pack(side="left")
        self.ed_end = ttk.Entry(row2, width=12)
        self.ed_end.pack(side="left", padx=(4, 0))

        self.ed_btn = ttk.Button(frame, text="Cortar video", command=self._on_cut)
        self.ed_btn.pack(pady=4)

        self.ed_log = _TabLog(frame)

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title="Seleccionar video",
            filetypes=[("Video", "*.mp4 *.mkv *.avi *.mov *.webm"), ("Todos", "*.*")],
        )
        if path:
            self.ed_path.delete(0, tk.END)
            self.ed_path.insert(0, path)

    def _on_cut(self):
        file_path = self.ed_path.get().strip()
        start = self.ed_start.get().strip()
        end = self.ed_end.get().strip()
        if not file_path or not start or not end:
            messagebox.showwarning("Campos vacíos", "Completa archivo, inicio y fin.")
            return
        self.ed_btn.config(state="disabled")
        self.ed_log.clear()
        self.ed_log.log("Iniciando corte...")
        threading.Thread(target=self._run_cut, args=(file_path, start, end), daemon=True).start()

    def _run_cut(self, file_path, start, end):
        log = self.ed_log
        try:
            filename = cut_local_video(file_path, start, end,
                                       log_callback=lambda m: self.root.after(0, log.log, m),
                                       progress_callback=lambda p: self.root.after(0, log.set_progress, p))
            self.root.after(0, log.log, f"Corte listo: {filename}")
        except Exception as e:
            self.root.after(0, log.log, f"ERROR: {e}")
        finally:
            self.root.after(0, lambda: self.ed_btn.config(state="normal"))

    # ─── Run ────────────────────────────────────────────────────────

    def run(self):
        self.root.mainloop()
