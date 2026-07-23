# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec — DIPONTO Gravador ESP32-S3."""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules

ROOT = Path(SPECPATH)
SRC = ROOT / "src"

ctk_datas, ctk_binaries, ctk_hidden = collect_all("customtkinter")

esp_datas, esp_binaries, esp_hidden = collect_all("esptool")

hiddenimports = (
    ctk_hidden
    + esp_hidden
    + collect_submodules("googleapiclient")
    + collect_submodules("google.auth")
    + [
        "app_paths",
        "drive_manager",
        "flash_manifest",
        "flasher",
        "rtc_factory",
        "serial.tools.list_ports",
        "serial.tools.list_ports_common",
        "serial.tools.list_ports_windows",
    ]
)

a = Analysis(
    [str(SRC / "main.py")],
    pathex=[str(SRC)],
    binaries=ctk_binaries + esp_binaries,
    datas=ctk_datas + esp_datas,
    hiddenimports=hiddenimports,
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
    name="DIPONTO-Gravador",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="DIPONTO-Gravador",
)
