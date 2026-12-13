# GenshinRichPresence 1.1.1 — XXMI/GIMI adaptation

This source tree is adapted to work with GIMI installed and managed by XXMI Launcher.

## Your configuration

`config.ini` is preconfigured with:

- `GIMI_DIRECTORY = C:\\Users\\LEGION\\AppData\\Roaming\\XXMI Launcher\\GIMI`
- `GIMI_LOG_NAME = d3d11_log.txt`
- `START_GAME_AND_GIMI = False` (launch Genshin from XXMI Launcher, not from this app)
- `COPY_REQUIRED_DATA = True`

If your XXMI GIMI folder is elsewhere, edit `GIMI_DIRECTORY`.

## Required XXMI setting

XXMI/GIMI does not necessarily write `d3d11_log.txt` when log output is disabled.

1. Open XXMI Launcher settings (gear icon).
2. Open the GIMI tab.
3. Set **Log File Output Verbosity** to **Warning**.
4. Start Genshin Impact using XXMI Launcher.
5. Verify that this file appears:
   `%AppData%\\XXMI Launcher\\GIMI\\d3d11_log.txt`

Do not put any RPC files in `Core` or `ShaderFixes`, and do not edit `d3dx.ini`.

## Running

1. Install Python 3.9 or newer.
2. From this project directory, run:
   `python -m pip install -r requirements.txt`
3. Make sure Discord desktop is running and you are logged in.
4. Start Genshin Impact from XXMI Launcher.
5. Run `pythonw src/main.py` from the project root.

The program waits for the Genshin process and then waits up to 120 seconds for the GIMI log file.

## Data folder

The app copies its two required data files into:

`%AppData%\\XXMI Launcher\\GIMI\\Mods\\RichPresenceData`

This is a normal mod-data folder. The adaptation does not replace, patch, or modify XXMI's DLLs, `Core`, `ShaderFixes`, or launcher configuration.

## Important limitation

This adaptation relies on GIMI's `d3d11_log.txt` containing `TextureOverride` entries that mention `RichPresenceData`, as the original project does. If the log exists but does not contain those entries, the RPC cannot identify the active character/region; collect a sample log and report it for further adjustment.


### XXMI path validation fix

The source validates `GIMI_DIRECTORY` by checking for `d3d11.dll` rather than the legacy `3DMigoto Loader.exe`. XXMI does not ship the legacy loader executable in its managed GIMI folder.


## Crear el ejecutable de Windows

Para compilar en Windows, instala Python 3.12 o 3.13 de 64 bits. Haz doble clic en `build_windows.bat`. El proceso crea `.venv`, instala dependencias y PyInstaller, y genera `dist\\GenshinRichPresence\\`.

Ejecuta `GenshinRichPresence.exe` desde esa carpeta y conserva todos los archivos y subcarpetas de `dist\\GenshinRichPresence`. La compilación debe hacerse en Windows; PyInstaller no genera ejecutables de Windows desde Linux.
