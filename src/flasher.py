"""ESP32-S3 flashing via esptool subprocess and production logging."""

from __future__ import annotations

import csv
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from app_paths import resolve_esptool_argv_prefix
from flash_manifest import FlashSegment, load_flash_segments

MAC_PATTERN = re.compile(
    r"(?i)mac[:\s]+([0-9a-f]{2}(?::[0-9a-f]{2}){5})"
)
FLASH_TIMEOUT_SECONDS = 300
CSV_HEADER = ("data_hora", "produto", "mac_address", "status")


@dataclass
class FlashResult:
    success: bool
    mac: Optional[str]
    stdout: str
    stderr: str
    exit_code: int


class Flasher:
    def __init__(self, log_path: Path, baud: int = 1152000) -> None:
        self.log_path = log_path
        self.baud = baud

    @staticmethod
    def extract_mac(output: str) -> Optional[str]:
        match = MAC_PATTERN.search(output)
        if match:
            return match.group(1).lower()
        return None

    @staticmethod
    def _is_flash_successful(stdout: str, stderr: str, exit_code: int) -> bool:
        combined = f"{stdout}\n{stderr}"
        if exit_code != 0:
            return False
        if "A fatal error occurred" in combined:
            return False
        return "Hash of data verified" in combined or "Leaving..." in combined

    def _run_esptool(
        self, port: str, write_flash_args: list[str], *, erase_all: bool = False
    ) -> FlashResult:
        cmd = [
            *resolve_esptool_argv_prefix(),
            "--chip",
            "esp32s3",
            "--port",
            port,
            "--baud",
            str(self.baud),
            "write_flash",
            "-z",
        ]
        if erase_all:
            cmd.append("--erase-all")
        cmd.extend(write_flash_args)
        try:
            completed = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=FLASH_TIMEOUT_SECONDS,
            )
            stdout = completed.stdout or ""
            stderr = completed.stderr or ""
            combined = f"{stdout}\n{stderr}"
            mac = self.extract_mac(combined)
            success = self._is_flash_successful(stdout, stderr, completed.returncode)
            return FlashResult(
                success=success,
                mac=mac,
                stdout=stdout,
                stderr=stderr,
                exit_code=completed.returncode,
            )
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout.decode() if exc.stdout else ""
            stderr = exc.stderr.decode() if exc.stderr else ""
            return FlashResult(
                success=False,
                mac=self.extract_mac(f"{stdout}\n{stderr}"),
                stdout=stdout,
                stderr=stderr or "Timeout na gravação.",
                exit_code=-1,
            )
        except FileNotFoundError:
            return FlashResult(
                success=False,
                mac=None,
                stdout="",
                stderr="esptool não encontrado. Execute: pip install esptool",
                exit_code=-1,
            )

    @staticmethod
    def _segments_to_args(segments: list[FlashSegment]) -> list[str]:
        args: list[str] = []
        for segment in segments:
            args.append(hex(segment.address))
            args.append(str(segment.file_path))
        return args

    def flash_product(
        self, port: str, product_folder: Path, *, erase_before: bool = True
    ) -> FlashResult:
        """Flash all segments defined in Onde Gravar.txt inside product_folder."""
        segments = load_flash_segments(product_folder)
        return self._run_esptool(
            port, self._segments_to_args(segments), erase_all=erase_before
        )

    def append_production_log(
        self, product: str, mac: Optional[str], success: bool
    ) -> None:
        write_header = not self.log_path.exists() or self.log_path.stat().st_size == 0
        status = "OK" if success else "NOK"
        row = {
            "data_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "produto": product,
            "mac_address": mac if mac else "N/A",
            "status": status,
        }
        with self.log_path.open("a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_HEADER)
            if write_header:
                writer.writeheader()
            writer.writerow(row)
