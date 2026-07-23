"""Post-flash RTC/timezone setup for DPSin (FACTORY SET_TIME protocol)."""

from __future__ import annotations

import datetime as dt
import time
from dataclasses import dataclass
from typing import Optional

import serial


@dataclass
class RtcSetResult:
    success: bool
    message: str
    command: str = ""


def build_tz(forced: Optional[str] = None) -> str:
    """Build GMT±HH:MM. forced='auto' or None uses the PC local offset."""
    if forced and forced.lower() != "auto":
        return forced
    offset = dt.datetime.now().astimezone().utcoffset() or dt.timedelta(0)
    total_minutes = int(offset.total_seconds() // 60)
    sign = "+" if total_minutes >= 0 else "-"
    total_minutes = abs(total_minutes)
    hours, minutes = divmod(total_minutes, 60)
    if minutes:
        return f"GMT{sign}{hours:02d}:{minutes:02d}"
    return f"GMT{sign}{hours:02d}:00"


def build_command(now: dt.datetime, tz: str) -> str:
    return (
        f"FACTORY SET_TIME {now.strftime('%Y-%m-%d')} "
        f"{now.strftime('%H:%M:%S')} {tz}\n"
    )


def product_wants_rtc(product: dict) -> bool:
    """True when product config enables RTC setup (DPSin only)."""
    if product.get("set_rtc_after_flash") is True:
        return True
    pid = str(product.get("id", "")).lower()
    label = str(product.get("label", "")).lower()
    # Heuristic fallback if flag missing in old configs
    return "dpsin" in pid or "dpsin" in label or "dp-sin" in pid or "dp sin" in label


def set_rtc_after_flash(
    port: str,
    *,
    timezone: str = "auto",
    console_baud: int = 115200,
    boot_wait: float = 10.0,
    resp_timeout: float = 15.0,
) -> RtcSetResult:
    """
    After esptool flash, open the same COM at console baud and send FACTORY SET_TIME.
    Uses PC local wall clock + timezone (auto = PC offset).
    """
    tz = build_tz(timezone)
    now = dt.datetime.now()
    cmd = build_command(now, tz)

    try:
        ser = serial.Serial(port=port, baudrate=console_baud, timeout=0.2)
    except serial.SerialException as exc:
        return RtcSetResult(False, f"Porta serial indisponível: {exc}", cmd.strip())

    try:
        # Hard reset so firmware boots and factory UART task starts
        try:
            ser.dtr = False
            ser.rts = True
            time.sleep(0.1)
            ser.rts = False
            ser.dtr = False
        except Exception:
            pass

        time.sleep(boot_wait)
        # Drain boot logs
        deadline = time.time() + min(2.0, boot_wait)
        while time.time() < deadline:
            pending = ser.in_waiting
            if pending:
                ser.read(pending)
            time.sleep(0.05)

        ser.reset_input_buffer()
        ser.write(cmd.encode("ascii"))
        ser.flush()

        buf = ""
        end = time.time() + resp_timeout
        while time.time() < end:
            chunk = ser.read(256)
            if chunk:
                buf += chunk.decode("utf-8", errors="ignore")
                if "FACTORY_TIME_OK" in buf:
                    return RtcSetResult(
                        True,
                        f"Hora/fuso OK — {now.strftime('%Y-%m-%d %H:%M:%S')} {tz}",
                        cmd.strip(),
                    )
                if "FACTORY_TIME_ERR" in buf:
                    err_line = next(
                        (ln for ln in buf.splitlines() if "FACTORY_TIME_ERR" in ln),
                        "FACTORY_TIME_ERR",
                    )
                    return RtcSetResult(False, err_line.strip(), cmd.strip())
            time.sleep(0.05)

        detail = buf.strip()[:180] if buf.strip() else "sem resposta"
        return RtcSetResult(
            False,
            f"Timeout aguardando FACTORY_TIME_OK ({detail})",
            cmd.strip(),
        )
    finally:
        ser.close()
