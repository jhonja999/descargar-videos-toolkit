# Video Toolkit GUI

Aplicación de escritorio en Python con interfaz gráfica (Tkinter) para descargar videos/audio de YouTube y editar clips locales usando **yt-dlp** + **FFmpeg**.

## Requisitos del sistema

- Windows 10 u 11
- Python 3.9+
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) instalado (`pip install yt-dlp`)
- [FFmpeg](https://ffmpeg.org/) en `C:\ffmpeg\bin\` (build compartido con DLLs)

## Funcionalidades

### 1. Downloader — Descarga de videos y audio

- Ingresar URL de YouTube
- Nombre personalizado opcional
- **Modo video**: descarga en máxima calidad (video + audio) en MP4
- **Modo solo audio**: elige formato y calidad:
  - `m4a` / `opus` → descarga directa nativa (sin conversión)
  - `mp3` / `flac` / `wav` → requiere conversión con FFmpeg
- Detecta listas de reproducción y pregunta qué hacer:
  - Solo este video
  - Lista completa
  - Rango personalizado (ej: `1,3,5-10`)
- Barra de progreso y log en tiempo real

### 2. Clip Downloader — Descarga y recorte de fragmentos

- Ingresar URL de YouTube
- Definir inicio y fin en formato `HH:MM:SS`
- Descarga el video completo con yt-dlp
- Corta automáticamente con FFmpeg usando `-c copy` (sin recodificar)
- Elimina el archivo temporal
- Log paso a paso con progreso

### 3. Video Editor — Corte de videos locales

- Seleccionar archivo local con file picker (`.mp4`, `.mkv`, `.avi`, `.mov`, `.webm`)
- Definir inicio y fin en formato `HH:MM:SS`
- Corta con FFmpeg usando `-c copy` (sin pérdida de calidad)
- Barra de progreso calculada desde la duración del segmento

## Interfaz

- Tkinter nativo (sin frameworks externos)
- 3 pestañas organizadas con `ttk.Notebook`
- Log en tiempo real con `ScrolledText` (fuente Consolas)
- Barra de progreso determinista
- Todo funciona en hilos separados — la UI nunca se congela

## Estructura del proyecto

```
descargarvideos/
├── main.py              ← Punto de entrada
├── config.py            ← Configuración (rutas, detección de FFmpeg)
├── README.md
├── services/
│   ├── __init__.py
│   ├── utils.py         ← parseo de progreso, detección de playlists, entorno FFmpeg
│   ├── downloader.py    ← download_video(), download_audio()
│   ├── clipper.py       ← download_clip()
│   └── editor.py        ← cut_local_video()
└── ui/
    ├── __init__.py
    └── app.py           ← VideoToolkitApp (interfaz completa)
```

## Cómo ejecutar

```powershell
cd ruta\del\proyecto
python main.py
```

## Cómo empaquetar en un solo .exe

### 1. Instalar PyInstaller

```powershell
pip install pyinstaller
```

### 2. Generar el ejecutable

```powershell
pyinstaller --onefile --windowed --name "VideoToolkit" --add-data "config.py;." --add-data "services;services" --add-data "ui;ui" main.py
```

> **Explicación de flags:**
> - `--onefile` → todo en un solo `.exe`
> - `--windowed` → no muestra consola (solo ventana GUI)
> - `--name` → nombre del ejecutable
> - `--add-data` → incluye módulos y config en el bundle

### 3. Opcional: personalizar ícono

```powershell
pyinstaller --onefile --windowed --icon="icono.ico" --name "VideoToolkit" main.py
```

### 4. El ejecutable quedará en

```
dist/VideoToolkit.exe
```

> **Nota sobre FFmpeg:** El empaquetado **no incluye** FFmpeg. Debe estar instalado por separado en `C:\ffmpeg\bin\`. El ejecutable buscará automáticamente ahí al iniciar.

## Solución de problemas

| Problema | Causa | Solución |
|---|---|---|
| `ffprobe and ffmpeg not found` | FFmpeg no se encuentra o falta DLLs | Instalar FFmpeg en `C:\ffmpeg\bin\` con todas las DLLs |
| `No supported JavaScript runtime` | Falta runtime JS (opcional) | `pip install yt-dlp[default]` o ignorar (algunos formatos pueden fallar) |
| La descarga se queda en 0% | URL inválida o sin conexión | Verificar la URL y la conexión a YouTube |

## Nombre del repositorio sugerido

```
video-toolkit-gui
```

Alternativas:
- `yt-dlp-desktop-toolkit`
- `youtube-downloader-editor`
- `descargar-videos-toolkit`
