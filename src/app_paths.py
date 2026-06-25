"""Caminhos da aplicação — desenvolvimento e executável PyInstaller."""

from __future__ import annotations

import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_app_root() -> Path:
    """Raiz onde ficam config.json, cache/ e log_producao.csv."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resolve_esptool_argv_prefix() -> list[str]:
    """Comando base para invocar esptool (dev ou .exe empacotado)."""
    if is_frozen():
        tool = get_app_root() / "esptool.exe"
        if tool.is_file():
            return [str(tool)]
        raise FileNotFoundError(
            f"esptool.exe não encontrado em {tool.parent}. "
            "Reinstale o pacote do gravador."
        )
    return [sys.executable, "-m", "esptool"]
