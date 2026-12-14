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


## Custom character hashes (preserved across updates)

The program supports a separate file for hashes you add manually:

`%AppData%\\XXMI Launcher\\GIMI\\Mods\\RichPresenceData\\CustomCharacterData.ini`

1. Start the program once so it creates `RichPresenceData` and the custom file.
2. Open `CustomCharacterData.ini` with a text editor.
3. Add each missing character using this format (replace the example hash with the real `draw_vb` value):

```ini
[TextureOverride__Character_Name__VertexLimitRaise]
hash = YOUR_DRAW_VB_HASH
```

For example, the section for a character named `Arlecchino` would be:

```ini
[TextureOverride__Arlecchino__VertexLimitRaise]
hash = YOUR_DRAW_VB_HASH
```

Keep one section per character. Use underscores in names containing spaces, following the existing `PlayableCharacterData.ini` convention.

On startup, the program first checks/downloads official character data and then merges `CustomCharacterData.ini` into `PlayableCharacterData.ini`. Custom entries are applied last, so they take precedence if the same section also exists in the official file. The automatic updater does not edit `CustomCharacterData.ini`.

**Important:** edit the file in GIMI's `Mods\\RichPresenceData` folder, not the copy inside the program's `data` folder. Back up `CustomCharacterData.ini` before reinstalling or moving the GIMI mod folder.


## Custom region hashes (`CustomWorldData.ini`)

The program creates `CustomWorldData.ini` in GIMI's
`Mods\RichPresenceData` folder on first setup. Add one section per world hash.
Keep the region name between the first two `__` separators; the final part is
a unique label for the object/hash.

Example:

```ini
[TextureOverride__Mondstadt__WolfhookIB]
hash = 01234567

[TextureOverride__Mondstadt__AnimalIB_2]
hash = 89abcdef

[TextureOverride__Mondstadt__StatueIB]
hash = fedcba98
```

All three entries identify Mondstadt. Use different final labels when adding
multiple hashes for the same region. `CustomWorldData.ini` is kept separate
from `WorldData.ini`; custom entries are merged after the official data is
updated. If a custom section has exactly the same full section name as an
official section, its hash takes precedence. Do not edit `WorldData.ini` for
custom entries.


## Multiple custom hashes for one character

`CustomCharacterData.ini` accepts any non-empty suffix after the character name.
The character name must remain between the first two `__` separators. Use a
different suffix for each form/hash:

```ini
[TextureOverride__Nombre__Forma_Humana]
hash = HASH1

[TextureOverride__Nombre__Forma_Sirena]
hash = HASH2
```

Both sections are interpreted as the same character (`Nombre`) in Discord.
Do not repeat the exact same section name; give each hash a unique suffix.
