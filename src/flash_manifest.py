"""Parse Onde Gravar.txt manifest for multi-segment ESP32 flashing."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

MANIFEST_FILENAMES = ("Onde Gravar.txt", "onde gravar.txt")
AUDIO_SUBFOLDER_NAMES = ("Audios", "audios", "pasaudios", "PastaAudios")
DEFAULT_AUDIO_SLOT = "audio_tone.bin"

# Nome no manifest -> nomes alternativos na pasta do produto
BIN_ALIASES: dict[str, tuple[str, ...]] = {
    "esp32-dp-sound-hw-2x.bin": ("esp32-dp-30.bin", "esp32-dp-sound-hw-2x.bin"),
}

LINE_PATTERN = re.compile(
    r"^\s*(?:"
    r"(?P<addr1>0x[0-9a-fA-F]+)\s+(?P<file1>[^\s#;|]+\.bin)"
    r"|(?P<file2>[^\s#;|]+\.bin)\s+(?P<addr2>0x[0-9a-fA-F]+)"
    r"|(?P<file3>[^\s#;|]+\.bin)\s*[@:=]\s*(?P<addr3>0x[0-9a-fA-F]+)"
    r"|(?P<file4>[^\s#;|]+\.bin)\s*\|\s*(?P<addr4>0x[0-9a-fA-F]+)"
    r")\s*(?:#.*)?$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class FlashSegment:
    file_path: Path
    address: int
    filename: str


def find_manifest_path(folder: Path) -> Path:
    for name in MANIFEST_FILENAMES:
        candidate = folder / name
        if candidate.is_file():
            return candidate
    for entry in folder.iterdir():
        if entry.is_file() and entry.name.lower() == "onde gravar.txt":
            return entry
    raise FileNotFoundError(
        f"'Onde Gravar.txt' não encontrado em:\n  {folder}\n"
        "Crie o arquivo com uma linha por segmento: nome.bin 0x10000"
    )


def find_audio_subfolder(product_folder: Path) -> Path | None:
    for name in AUDIO_SUBFOLDER_NAMES:
        folder = product_folder / name
        if folder.is_dir():
            return folder
    for entry in product_folder.iterdir():
        if entry.is_dir() and entry.name.lower() in {n.lower() for n in AUDIO_SUBFOLDER_NAMES}:
            return entry
    return None


def list_audio_options(product_folder: Path) -> list[str]:
    audio_dir = find_audio_subfolder(product_folder)
    if not audio_dir:
        return []
    return sorted(p.name for p in audio_dir.glob("*.bin") if p.is_file())


def product_requires_audio_selection(product_folder: Path) -> bool:
    return bool(list_audio_options(product_folder))


def get_audio_slot_filename(product_folder: Path) -> str:
    manifest = find_manifest_path(product_folder)
    for line in manifest.read_text(encoding="utf-8").splitlines():
        parsed = _parse_line(line)
        if parsed and parsed[0].lower() in (
            DEFAULT_AUDIO_SLOT.lower(),
            "audio_tone.bin",
        ):
            return parsed[0]
    return DEFAULT_AUDIO_SLOT


def _parse_line(line: str) -> tuple[str, int] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#") or stripped.startswith("//"):
        return None
    if set(stripped) <= set("-| "):
        return None
    if "arquivo" in stripped.lower() and "endere" in stripped.lower():
        return None

    match = LINE_PATTERN.match(stripped)
    if match:
        if match.group("file1"):
            return match.group("file1"), int(match.group("addr1"), 16)
        if match.group("file2"):
            return match.group("file2"), int(match.group("addr2"), 16)
        if match.group("file3"):
            return match.group("file3"), int(match.group("addr3"), 16)
        return match.group("file4"), int(match.group("addr4"), 16)

    parts = re.split(r"[\t,;|]+", stripped)
    parts = [p.strip() for p in parts if p.strip()]
    if len(parts) >= 2:
        a, b = parts[0], parts[1]
        if a.lower().startswith("0x") and b.lower().endswith(".bin"):
            return b, int(a, 16)
        if b.lower().startswith("0x") and a.lower().endswith(".bin"):
            return a, int(b, 16)
    return None


def _resolve_bin_path(
    product_folder: Path,
    filename: str,
    file_overrides: dict[str, Path] | None,
) -> Path:
    if file_overrides and filename in file_overrides:
        override = file_overrides[filename]
        if override.is_file():
            return override

    direct = product_folder / filename
    if direct.is_file():
        return direct

    for alias in BIN_ALIASES.get(filename, ()):
        candidate = product_folder / alias
        if candidate.is_file():
            return candidate

    raise FileNotFoundError(
        f"Arquivo '{filename}' não encontrado em:\n  {product_folder}"
    )


def load_flash_segments(
    product_folder: Path,
    file_overrides: dict[str, Path] | None = None,
) -> list[FlashSegment]:
    """Read Onde Gravar.txt and resolve .bin paths inside product_folder."""
    manifest = find_manifest_path(product_folder)
    segments: list[FlashSegment] = []

    for line in manifest.read_text(encoding="utf-8").splitlines():
        parsed = _parse_line(line)
        if not parsed:
            continue
        filename, address = parsed
        bin_path = _resolve_bin_path(product_folder, filename, file_overrides)
        segments.append(
            FlashSegment(file_path=bin_path, address=address, filename=filename)
        )

    if not segments:
        raise ValueError(
            f"Nenhum segmento válido em {manifest.name}. "
            "Use linhas como: bootloader.bin 0x0"
        )

    segments.sort(key=lambda s: s.address)
    return segments
