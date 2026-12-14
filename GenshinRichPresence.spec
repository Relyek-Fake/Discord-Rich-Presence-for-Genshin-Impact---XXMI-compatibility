# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

ROOT = Path(SPECPATH)

a = Analysis(
    [str(ROOT / "src" / "main.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[
        (str(ROOT / "config.ini"), "."),
        (str(ROOT / "logging.conf"), "."),
        (str(ROOT / "data" / "characters" / "PlayableCharacterData.ini"), "data/characters"),
        (str(ROOT / "data" / "characters" / "CustomCharacterData.ini"), "data/characters"),
        (str(ROOT / "data" / "world" / "WorldData.ini"), "data/world"),
        (str(ROOT / "data" / "world" / "CustomWorldData.ini"), "data/world"),
        (str(ROOT / "app.ico"), "."),
    ],
    hiddenimports=["win32timezone"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="GenshinRichPresence",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    # Put the executable, Python runtime, app.ico and config/data files
    # together in the same directory (no _internal subfolder).
    contents_directory=".",
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "app.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="GenshinRichPresence",
)
