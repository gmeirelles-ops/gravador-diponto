"""
DIPONTO — Gravador de Firmware ESP32-S3 (Linha de Produção)

CONFIG.JSON SETUP
-----------------
Copy config.json.example to config.json in the project root and edit.

Each product folder on Drive must contain:
  - Onde Gravar.txt  (one line per .bin: filename.bin 0x10000)
  - All .bin files listed in that manifest

See Onde Gravar.example.txt in the project root.
"""

from __future__ import annotations

import json
import shutil
import threading
from pathlib import Path
from typing import Any, Callable, Optional

import customtkinter as ctk
from serial.tools import list_ports

from app_paths import get_app_root
from drive_manager import DriveManager
from flash_manifest import list_audio_options, product_requires_audio_selection
from flasher import Flasher
from rtc_factory import product_wants_rtc, set_rtc_after_flash

PROJECT_ROOT = get_app_root()
CONFIG_PATH = PROJECT_ROOT / "config.json"
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
CACHE_DIR = PROJECT_ROOT / "cache"
LOG_PATH = PROJECT_ROOT / "log_producao.csv"
ENGINEERING_PASSWORD = "admin123"

# (rótulo no menu, valor numérico)
FLASH_BAUD_OPTIONS: list[tuple[str, int]] = [
    ("460800 — estável", 460800),
    ("921600 — rápido", 921600),
    ("1152000 — recomendado", 1152000),
    ("1500000", 1500000),
    ("2000000 — máximo", 2000000),
]
DEFAULT_FLASH_BAUD = 1152000

PREFERRED_PORT_KEYWORDS = ("usb", "silicon labs", "ch340", "cp210", "uart", "serial")
EXCLUDED_PORT_KEYWORDS = (
    "bluetooth",
    "bthenum",
    "standard serial over bluetooth",
)


def _port_text(port: list_ports.ListPortInfo) -> str:
    return f"{port.description or ''} {port.hwid or ''}".lower()


def is_bluetooth_port(port: list_ports.ListPortInfo) -> bool:
    return any(kw in _port_text(port) for kw in EXCLUDED_PORT_KEYWORDS)


def port_priority_score(port: list_ports.ListPortInfo) -> int:
    if is_bluetooth_port(port):
        return -1000
    desc = (port.description or "").lower()
    hwid = (port.hwid or "").lower()
    score = 0
    if "usb serial device" in desc:
        score += 100
    if "303a:" in hwid:
        score += 200
    if "10c4:" in hwid:
        score += 150
    if "1a86:" in hwid:
        score += 150
    if any(kw in desc for kw in ("ch340", "cp210", "silicon labs", "esp32", "espressif")):
        score += 80
    if "usb" in hwid:
        score += 20
    return score


def list_com_ports() -> list[str]:
    return [p.device for p in list_ports.comports() if not is_bluetooth_port(p)]


def list_com_port_choices() -> list[str]:
    """Rótulos para OptionMenu: COM14 — USB Serial Device"""
    choices: list[str] = []
    for port in list_ports.comports():
        if is_bluetooth_port(port):
            continue
        short = (port.description or "Serial").split("(")[0].strip()
        choices.append(f"{port.device} — {short}")
    return sorted(choices, key=lambda label: label.split(" — ")[0])


def parse_com_choice(choice: str) -> str:
    if not choice or choice.lower().startswith("auto"):
        return "auto"
    return choice.split(" — ")[0].strip()


def auto_detect_port() -> Optional[str]:
    candidates = [p for p in list_ports.comports() if not is_bluetooth_port(p)]
    if not candidates:
        return None
    best = max(candidates, key=port_priority_score)
    if port_priority_score(best) < 0:
        return None
    return best.device


def resolve_port(com_port_setting: str) -> str:
    setting = parse_com_choice(com_port_setting)
    if setting.lower() == "auto":
        port = auto_detect_port()
        if not port:
            raise RuntimeError(
                "Nenhuma porta USB de gravação detectada. "
                "Conecte a placa ESP32 e selecione a COM correta."
            )
        return port
    return setting


def baud_option_labels() -> list[str]:
    return [label for label, _ in FLASH_BAUD_OPTIONS]


def parse_baud_choice(choice: str, fallback: int = DEFAULT_FLASH_BAUD) -> int:
    if not choice:
        return fallback
    head = choice.split("—")[0].strip().split()[0]
    try:
        return int(head)
    except ValueError:
        return fallback


def baud_label_for_value(baud: int) -> str:
    for label, value in FLASH_BAUD_OPTIONS:
        if value == baud:
            return label
    return str(baud)


# Paleta industrial — fundo escuro, acento âmbar, painéis tipo HMI
THEME = {
    "bg": "#12151a",
    "surface": "#1a1f27",
    "surface_raised": "#232933",
    "border": "#3a424f",
    "accent": "#f59e0b",
    "accent_hover": "#d97706",
    "accent_text": "#1a1200",
    "text": "#eceff4",
    "text_muted": "#8b95a5",
    "text_dim": "#5c6573",
    "success": "#4ade80",
    "success_bg": "#0f2e1a",
    "success_border": "#166534",
    "danger": "#f87171",
    "danger_bg": "#3b1212",
    "danger_border": "#991b1b",
    "idle_bg": "#1e2430",
    "idle_border": "#3a424f",
    "busy_bg": "#2a2210",
    "busy_border": "#b45309",
    "busy_text": "#fbbf24",
}

FONT_TITLE = ("Segoe UI", 11, "bold")
FONT_LABEL = ("Segoe UI", 12, "bold")
FONT_FIELD = ("Segoe UI", 15)
FONT_FIELD_SM = ("Segoe UI", 13)
FONT_STATUS = ("Segoe UI", 42, "bold")
FONT_LOG = ("Consolas", 12)
FONT_BTN_PRIMARY = ("Segoe UI", 28, "bold")
FONT_BTN = ("Segoe UI", 13, "bold")
FONT_CAPTION = ("Segoe UI", 10)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.is_file():
        example = PROJECT_ROOT / "config.json.example"
        raise FileNotFoundError(
            f"config.json não encontrado em {CONFIG_PATH}. "
            f"Copie {example.name} para config.json e configure os produtos."
        )
    with CONFIG_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def save_config(config: dict[str, Any]) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
        f.write("\n")


class ProductionApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("DIPONTO — Gravador ESP32-S3")
        self.geometry("980x820")
        self.minsize(900, 700)
        self.configure(fg_color=THEME["bg"])

        self.config_data = load_config()
        self._busy = False
        self._product_by_label: dict[str, dict[str, str]] = {}

        self.production_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.engineering_frame = ctk.CTkFrame(self, fg_color="transparent")

        self._build_production_ui()
        self._build_engineering_ui()
        self.production_frame.pack(fill="both", expand=True)
        self._refresh_product_menu()

    def _section_card(
        self,
        parent: ctk.CTkFrame,
        title: str,
        *,
        pady: tuple[int, int] = (0, 12),
        expand: bool = False,
    ) -> tuple[ctk.CTkFrame, ctk.CTkFrame]:
        outer = ctk.CTkFrame(
            parent,
            fg_color=THEME["surface"],
            corner_radius=6,
            border_width=1,
            border_color=THEME["border"],
        )
        outer.pack(fill="both" if expand else "x", padx=28, pady=pady, expand=expand)

        header = ctk.CTkFrame(
            outer, fg_color=THEME["surface_raised"], corner_radius=0, height=34
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkFrame(header, width=4, fg_color=THEME["accent"], corner_radius=0).pack(
            side="left", fill="y"
        )
        ctk.CTkLabel(
            header,
            text=title.upper(),
            font=FONT_TITLE,
            text_color=THEME["text_muted"],
            anchor="w",
        ).pack(side="left", padx=(10, 12))

        body = ctk.CTkFrame(outer, fg_color="transparent")
        body.pack(fill="both" if expand else "x", padx=18, pady=(14, 16), expand=expand)
        return outer, body

    def _field_label(self, parent: ctk.CTkFrame, text: str) -> None:
        ctk.CTkLabel(
            parent,
            text=text.upper(),
            font=FONT_LABEL,
            text_color=THEME["text_muted"],
            anchor="w",
        ).pack(anchor="w", pady=(0, 6))

    def _build_header(
        self, parent: ctk.CTkFrame, title: str, subtitle: str = ""
    ) -> None:
        bar = ctk.CTkFrame(
            parent,
            fg_color=THEME["surface_raised"],
            corner_radius=0,
            height=64,
            border_width=0,
        )
        bar.pack(fill="x")
        bar.pack_propagate(False)

        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=28, pady=10)

        ctk.CTkFrame(inner, width=5, fg_color=THEME["accent"], corner_radius=2).pack(
            side="left", fill="y", padx=(0, 14)
        )

        brand = ctk.CTkFrame(inner, fg_color="transparent")
        brand.pack(side="left", fill="y")
        ctk.CTkLabel(
            brand,
            text="DIPONTO",
            font=("Segoe UI", 20, "bold"),
            text_color=THEME["accent"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand,
            text=title,
            font=FONT_CAPTION,
            text_color=THEME["text_muted"],
            anchor="w",
        ).pack(anchor="w")

        if subtitle:
            ctk.CTkLabel(
                inner,
                text=subtitle,
                font=FONT_CAPTION,
                text_color=THEME["text_dim"],
            ).pack(side="right")

        ctk.CTkFrame(parent, height=1, fg_color=THEME["border"]).pack(fill="x")

    def _build_production_ui(self) -> None:
        frame = self.production_frame

        self._build_header(frame, "ESTAÇÃO DE GRAVAÇÃO", "ESP32-S3 · LINHA DE PRODUÇÃO")

        content = ctk.CTkFrame(frame, fg_color="transparent")
        content.pack(fill="both", expand=True, pady=(16, 0))

        _, config_body = self._section_card(content, "Produto", pady=(0, 10))

        self._field_label(config_body, "Modelo")
        self.product_var = ctk.StringVar(value="")
        self.product_menu = ctk.CTkOptionMenu(
            config_body,
            variable=self.product_var,
            values=["—"],
            width=520,
            height=48,
            font=FONT_FIELD,
            dropdown_font=FONT_FIELD_SM,
            fg_color=THEME["surface_raised"],
            button_color=THEME["border"],
            button_hover_color=THEME["accent_hover"],
            command=self._on_product_changed,
        )
        self.product_menu.pack(fill="x", pady=(0, 4))

        self.audio_frame = ctk.CTkFrame(config_body, fg_color="transparent")
        self._field_label(self.audio_frame, "Áudio / sirene")
        self.audio_var = ctk.StringVar(value="")
        self.audio_menu = ctk.CTkOptionMenu(
            self.audio_frame,
            variable=self.audio_var,
            values=["—"],
            width=520,
            height=48,
            font=FONT_FIELD,
            dropdown_font=FONT_FIELD_SM,
            fg_color=THEME["surface_raised"],
            button_color=THEME["border"],
            button_hover_color=THEME["accent_hover"],
        )
        self.audio_menu.pack(fill="x")

        _, conn_body = self._section_card(content, "Conexão", pady=(0, 10))

        conn_grid = ctk.CTkFrame(conn_body, fg_color="transparent")
        conn_grid.pack(fill="x")
        conn_grid.columnconfigure(0, weight=3)
        conn_grid.columnconfigure(1, weight=2)

        com_col = ctk.CTkFrame(conn_grid, fg_color="transparent")
        com_col.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        self._field_label(com_col, "Porta COM")
        com_row = ctk.CTkFrame(com_col, fg_color="transparent")
        com_row.pack(fill="x")
        self.prod_com_var = ctk.StringVar(value="auto")
        self.prod_com_menu = ctk.CTkOptionMenu(
            com_row,
            variable=self.prod_com_var,
            values=["auto"],
            height=42,
            font=FONT_FIELD_SM,
            dropdown_font=FONT_CAPTION,
            fg_color=THEME["surface_raised"],
            button_color=THEME["border"],
            button_hover_color=THEME["accent_hover"],
        )
        self.prod_com_menu.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            com_row,
            text="↻",
            width=42,
            height=42,
            font=FONT_BTN,
            fg_color=THEME["surface_raised"],
            hover_color=THEME["border"],
            border_width=1,
            border_color=THEME["border"],
            command=self._refresh_production_com_ports,
        ).pack(side="left", padx=(8, 0))

        baud_col = ctk.CTkFrame(conn_grid, fg_color="transparent")
        baud_col.grid(row=0, column=1, sticky="ew")
        self._field_label(baud_col, "Velocidade")
        self.prod_baud_var = ctk.StringVar(
            value=baud_label_for_value(DEFAULT_FLASH_BAUD)
        )
        self.prod_baud_menu = ctk.CTkOptionMenu(
            baud_col,
            variable=self.prod_baud_var,
            values=baud_option_labels(),
            height=42,
            font=FONT_FIELD_SM,
            dropdown_font=FONT_CAPTION,
            fg_color=THEME["surface_raised"],
            button_color=THEME["border"],
            button_hover_color=THEME["accent_hover"],
        )
        self.prod_baud_menu.pack(fill="x")
        self._refresh_production_com_ports()
        self._apply_saved_baud_to_production()

        erase_row = ctk.CTkFrame(conn_body, fg_color="transparent")
        erase_row.pack(fill="x", pady=(12, 0))
        self.erase_flash_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            erase_row,
            text="Apagar flash inteiro antes de gravar (erase all)",
            variable=self.erase_flash_var,
            font=FONT_FIELD_SM,
            text_color=THEME["text_muted"],
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            border_color=THEME["border"],
            checkmark_color=THEME["accent_text"],
        ).pack(anchor="w")
        self._apply_saved_erase_to_production()

        action_wrap = ctk.CTkFrame(content, fg_color="transparent")
        action_wrap.pack(fill="x", padx=28, pady=(6, 10))

        self.flash_btn = ctk.CTkButton(
            action_wrap,
            text="▶  GRAVAR PLACA",
            height=88,
            font=FONT_BTN_PRIMARY,
            corner_radius=6,
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color=THEME["accent_text"],
            border_width=2,
            border_color=THEME["accent_hover"],
            command=self._on_flash_clicked,
        )
        self.flash_btn.pack(fill="x")

        _, status_body = self._section_card(content, "Status", pady=(0, 10))

        self.status_panel = ctk.CTkFrame(
            status_body,
            height=110,
            corner_radius=4,
            fg_color=THEME["idle_bg"],
            border_width=2,
            border_color=THEME["idle_border"],
        )
        self.status_panel.pack(fill="x")
        self.status_panel.pack_propagate(False)

        status_inner = ctk.CTkFrame(self.status_panel, fg_color="transparent")
        status_inner.place(relx=0.5, rely=0.5, anchor="center")

        self.status_led = ctk.CTkFrame(
            status_inner, width=18, height=18, corner_radius=9, fg_color=THEME["text_dim"]
        )
        self.status_led.pack(side="left", padx=(0, 16))
        self.status_led.pack_propagate(False)

        self.status_label = ctk.CTkLabel(
            status_inner,
            text="AGUARDANDO",
            font=FONT_STATUS,
            text_color=THEME["text_muted"],
        )
        self.status_label.pack(side="left")

        _, log_body = self._section_card(content, "Registro", pady=(0, 8))
        self.log_box = ctk.CTkTextbox(
            log_body,
            height=72,
            font=FONT_LOG,
            fg_color=THEME["bg"],
            border_width=1,
            border_color=THEME["border"],
            text_color=THEME["text_muted"],
            activate_scrollbars=False,
        )
        self.log_box.pack(fill="x")
        self.log_box.configure(state="disabled")

        footer = ctk.CTkFrame(frame, fg_color="transparent", height=48)
        footer.pack(fill="x", side="bottom", padx=28, pady=(4, 12))
        footer.pack_propagate(False)

        ctk.CTkLabel(
            footer,
            text="v1.0 · DIPONTO Eletrônica",
            font=FONT_CAPTION,
            text_color=THEME["text_dim"],
        ).pack(side="left")

        ctk.CTkButton(
            footer,
            text="⚙  Engenharia",
            width=130,
            height=34,
            font=FONT_BTN,
            fg_color="transparent",
            hover_color=THEME["surface_raised"],
            border_width=1,
            border_color=THEME["border"],
            text_color=THEME["text_muted"],
            command=self._open_engineering_login,
        ).pack(side="right")

    def _build_engineering_ui(self) -> None:
        frame = self.engineering_frame

        self._build_header(frame, "MODO ENGENHARIA", "CONFIGURAÇÃO AVANÇADA")

        content = ctk.CTkFrame(frame, fg_color="transparent")
        content.pack(fill="both", expand=True, pady=(16, 0))

        _, hw_body = self._section_card(content, "Hardware", pady=(0, 10))

        hw_grid = ctk.CTkFrame(hw_body, fg_color="transparent")
        hw_grid.pack(fill="x")
        hw_grid.columnconfigure(0, weight=1)
        hw_grid.columnconfigure(1, weight=1)

        port_col = ctk.CTkFrame(hw_grid, fg_color="transparent")
        port_col.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self._field_label(port_col, "Porta COM padrão")
        port_row = ctk.CTkFrame(port_col, fg_color="transparent")
        port_row.pack(fill="x")
        self.eng_port_var = ctk.StringVar(
            value=self.config_data.get("com_port", "auto")
        )
        self.eng_port_menu = ctk.CTkOptionMenu(
            port_row,
            variable=self.eng_port_var,
            values=["auto"] + list_com_ports(),
            height=38,
            font=FONT_FIELD_SM,
            fg_color=THEME["surface_raised"],
            button_color=THEME["border"],
            button_hover_color=THEME["accent_hover"],
        )
        self.eng_port_menu.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(
            port_row,
            text="Atualizar",
            width=90,
            height=38,
            font=FONT_BTN,
            fg_color=THEME["surface_raised"],
            hover_color=THEME["border"],
            border_width=1,
            border_color=THEME["border"],
            command=self._refresh_com_ports,
        ).pack(side="left", padx=(8, 0))

        baud_col = ctk.CTkFrame(hw_grid, fg_color="transparent")
        baud_col.grid(row=0, column=1, sticky="ew")
        self._field_label(baud_col, "Velocidade padrão (baud)")
        saved_baud = int(self.config_data.get("flash_baud", DEFAULT_FLASH_BAUD))
        self.eng_baud_var = ctk.StringVar(value=baud_label_for_value(saved_baud))
        self.eng_baud_menu = ctk.CTkOptionMenu(
            baud_col,
            variable=self.eng_baud_var,
            values=baud_option_labels(),
            height=38,
            font=FONT_FIELD_SM,
            fg_color=THEME["surface_raised"],
            button_color=THEME["border"],
            button_hover_color=THEME["accent_hover"],
        )
        self.eng_baud_menu.pack(fill="x")

        self.eng_erase_var = ctk.BooleanVar(
            value=bool(self.config_data.get("erase_flash_before", True))
        )
        ctk.CTkCheckBox(
            hw_body,
            text="Apagar flash antes de gravar (padrão da estação)",
            variable=self.eng_erase_var,
            font=FONT_FIELD_SM,
            text_color=THEME["text_muted"],
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            border_color=THEME["border"],
            checkmark_color=THEME["accent_text"],
        ).pack(anchor="w", pady=(12, 0))

        _, prod_body = self._section_card(content, "Produtos", pady=(0, 10), expand=True)
        ctk.CTkLabel(
            prod_body,
            text="ID · rótulo · pasta  |  RTC = ajustar hora após gravar (DPSin)",
            font=FONT_CAPTION,
            text_color=THEME["text_dim"],
            anchor="w",
        ).pack(anchor="w", pady=(0, 8))

        self.products_scroll = ctk.CTkScrollableFrame(
            prod_body,
            height=260,
            fg_color=THEME["bg"],
            border_width=1,
            border_color=THEME["border"],
            corner_radius=4,
        )
        self.products_scroll.pack(fill="both", expand=True)
        self._product_rows: list[dict[str, Any]] = []

        btn_row = ctk.CTkFrame(content, fg_color="transparent")
        btn_row.pack(fill="x", padx=28, pady=(4, 12))

        ctk.CTkButton(
            btn_row,
            text="+ Produto",
            width=110,
            height=38,
            font=FONT_BTN,
            fg_color=THEME["surface_raised"],
            hover_color=THEME["border"],
            border_width=1,
            border_color=THEME["border"],
            command=self._add_product_row,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text="Salvar",
            width=100,
            height=38,
            font=FONT_BTN,
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color=THEME["accent_text"],
            command=self._save_engineering,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text="Limpar cache",
            width=120,
            height=38,
            font=FONT_BTN,
            fg_color=THEME["danger_bg"],
            hover_color=THEME["danger_border"],
            border_width=1,
            border_color=THEME["danger_border"],
            text_color=THEME["danger"],
            command=self._clear_cache,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text="← Voltar",
            width=100,
            height=38,
            font=FONT_BTN,
            fg_color="transparent",
            hover_color=THEME["surface_raised"],
            border_width=1,
            border_color=THEME["border"],
            text_color=THEME["text_muted"],
            command=self._show_production,
        ).pack(side="right")

        self._populate_product_rows()

    def _populate_product_rows(self) -> None:
        for row in self._product_rows:
            row["frame"].destroy()
        self._product_rows.clear()
        for product in self.config_data.get("products", []):
            self._add_product_row(product)

    def _add_product_row(self, product: Optional[dict[str, str]] = None) -> None:
        row_frame = ctk.CTkFrame(
            self.products_scroll,
            fg_color=THEME["surface_raised"],
            corner_radius=4,
            border_width=1,
            border_color=THEME["border"],
        )
        row_frame.pack(fill="x", pady=3, padx=2)

        id_entry = ctk.CTkEntry(
            row_frame,
            width=110,
            height=34,
            placeholder_text="id",
            font=FONT_FIELD_SM,
            fg_color=THEME["bg"],
            border_color=THEME["border"],
        )
        label_entry = ctk.CTkEntry(
            row_frame,
            width=130,
            height=34,
            placeholder_text="rótulo",
            font=FONT_FIELD_SM,
            fg_color=THEME["bg"],
            border_color=THEME["border"],
        )
        folder_entry = ctk.CTkEntry(
            row_frame,
            width=280,
            height=34,
            placeholder_text="caminho da pasta",
            font=FONT_FIELD_SM,
            fg_color=THEME["bg"],
            border_color=THEME["border"],
        )
        rtc_var = ctk.BooleanVar(value=False)
        rtc_check = ctk.CTkCheckBox(
            row_frame,
            text="RTC",
            variable=rtc_var,
            width=55,
            font=FONT_CAPTION,
            text_color=THEME["text_muted"],
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            border_color=THEME["border"],
            checkmark_color=THEME["accent_text"],
        )

        if product:
            id_entry.insert(0, product.get("id", ""))
            label_entry.insert(0, product.get("label", ""))
            folder_entry.insert(0, product.get("drive_folder_id", ""))
            rtc_var.set(bool(product.get("set_rtc_after_flash", False)))

        id_entry.pack(side="left", padx=(8, 4), pady=8)
        label_entry.pack(side="left", padx=4, pady=8)
        folder_entry.pack(side="left", fill="x", expand=True, padx=4, pady=8)
        rtc_check.pack(side="left", padx=(4, 4), pady=8)

        def remove() -> None:
            row_frame.destroy()
            self._product_rows[:] = [
                r for r in self._product_rows if r["frame"] is not row_frame
            ]

        ctk.CTkButton(
            row_frame,
            text="✕",
            width=34,
            height=34,
            font=FONT_BTN,
            fg_color=THEME["danger_bg"],
            hover_color=THEME["danger_border"],
            text_color=THEME["danger"],
            command=remove,
        ).pack(side="right", padx=8, pady=8)

        self._product_rows.append(
            {
                "frame": row_frame,
                "id": id_entry,
                "label": label_entry,
                "folder": folder_entry,
                "rtc": rtc_var,
            }
        )

    def _refresh_production_com_ports(self) -> None:
        choices = list_com_port_choices()
        menu_values = ["auto — detectar ESP32 USB"] + choices
        self.prod_com_menu.configure(values=menu_values)

        preferred = self.config_data.get("com_port", "auto")
        if preferred and preferred.lower() != "auto":
            match = next((c for c in choices if c.startswith(f"{preferred} ")), None)
            if match:
                self.prod_com_var.set(match)
                return
        detected = auto_detect_port()
        if detected:
            match = next((c for c in choices if c.startswith(f"{detected} ")), None)
            if match:
                self.prod_com_var.set(match)
                return
        self.prod_com_var.set(menu_values[0])

    def _apply_saved_baud_to_production(self) -> None:
        saved = int(self.config_data.get("flash_baud", DEFAULT_FLASH_BAUD))
        self.prod_baud_var.set(baud_label_for_value(saved))

    def _apply_saved_erase_to_production(self) -> None:
        self.erase_flash_var.set(bool(self.config_data.get("erase_flash_before", True)))

    def _refresh_com_ports(self) -> None:
        ports = ["auto"] + list_com_ports()
        self.eng_port_menu.configure(values=ports)

    def _product_needs_audio(self, product: dict[str, Any]) -> bool:
        if product.get("requires_audio_selection"):
            return True
        folder = Path(product.get("drive_folder_id", ""))
        return folder.is_dir() and product_requires_audio_selection(folder)

    def _on_product_changed(self, _choice: str = "") -> None:
        label = self.product_var.get()
        product = self._product_by_label.get(label)
        if not product or not self._product_needs_audio(product):
            self.audio_frame.pack_forget()
            return

        folder = Path(product["drive_folder_id"])
        audios = list_audio_options(folder)
        if not audios:
            self.audio_frame.pack_forget()
            return

        self.audio_menu.configure(values=audios)
        self.audio_var.set(audios[0])
        self.audio_frame.pack(fill="x", pady=(12, 0))

    def _refresh_product_menu(self) -> None:
        products = self.config_data.get("products", [])
        labels = [p["label"] for p in products if p.get("label")]
        if not labels:
            labels = ["—"]
        self._product_by_label = {p["label"]: p for p in products if p.get("label")}
        self.product_menu.configure(values=labels)
        self.product_var.set(labels[0])
        self._on_product_changed()

    def _set_log(self, message: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.insert("1.0", message)
        self.log_box.configure(state="disabled")

    def _set_status_idle(self) -> None:
        self.status_panel.configure(
            fg_color=THEME["idle_bg"], border_color=THEME["idle_border"]
        )
        self.status_led.configure(fg_color=THEME["text_dim"])
        self.status_label.configure(text="AGUARDANDO", text_color=THEME["text_muted"])

    def _set_status_busy(self) -> None:
        self.status_panel.configure(
            fg_color=THEME["busy_bg"], border_color=THEME["busy_border"]
        )
        self.status_led.configure(fg_color=THEME["busy_text"])
        self.status_label.configure(text="GRAVANDO", text_color=THEME["busy_text"])

    def _set_status_success(self) -> None:
        self.status_panel.configure(
            fg_color=THEME["success_bg"], border_color=THEME["success_border"]
        )
        self.status_led.configure(fg_color=THEME["success"])
        self.status_label.configure(text="SUCESSO", text_color=THEME["success"])

    def _set_status_failure(self) -> None:
        self.status_panel.configure(
            fg_color=THEME["danger_bg"], border_color=THEME["danger_border"]
        )
        self.status_led.configure(fg_color=THEME["danger"])
        self.status_label.configure(text="FALHA", text_color=THEME["danger"])

    def _ui(self, fn: Callable[[], None]) -> None:
        self.after(0, fn)

    def _on_flash_clicked(self) -> None:
        if self._busy:
            return
        label = self.product_var.get()
        product = self._product_by_label.get(label)
        if not product:
            self._set_log("Selecione um produto válido.")
            return
        if self._product_needs_audio(product):
            audio = self.audio_var.get()
            if not audio or audio == "—":
                self._set_log("Selecione o áudio da sirene.")
                return
        self._busy = True
        self.flash_btn.configure(state="disabled", text="⏳  GRAVANDO...")
        self._set_status_busy()
        self._set_log("Iniciando...")
        thread = threading.Thread(
            target=self._flash_worker, args=(product,), daemon=True
        )
        thread.start()

    def _flash_worker(self, product: dict[str, str]) -> None:
        label = product["label"]
        try:
            self._ui(lambda: self._set_log("Resolvendo porta COM..."))
            port = resolve_port(self.prod_com_var.get())

            drive = DriveManager(
                CREDENTIALS_PATH,
                CACHE_DIR,
                on_status=lambda msg: self._ui(lambda m=msg: self._set_log(m)),
            )
            selected_audio = None
            if self._product_needs_audio(product):
                selected_audio = self.audio_var.get()

            product_dir = drive.prepare_product_folder(
                product["drive_folder_id"],
                product["id"],
                selected_audio=selected_audio,
            )

            baud = parse_baud_choice(self.prod_baud_var.get())
            erase = self.erase_flash_var.get()
            if erase:
                self._ui(
                    lambda b=baud: self._set_log(
                        f"Apagando flash e gravando em {port} @ {b} baud..."
                    )
                )
            else:
                self._ui(
                    lambda b=baud: self._set_log(f"Gravando em {port} @ {b} baud...")
                )
            flasher = Flasher(LOG_PATH, baud=baud)
            result = flasher.flash_product(port, product_dir, erase_before=erase)

            rtc_msg = ""
            if result.success and product_wants_rtc(product):
                self._ui(lambda: self._set_log("Ajustando data/hora (RTC)..."))
                tz = str(product.get("timezone") or self.config_data.get("timezone") or "auto")
                rtc = set_rtc_after_flash(port, timezone=tz)
                if not rtc.success:
                    # Flash OK but RTC failed — treat as production failure for DPSin
                    flasher.append_production_log(label, result.mac, False)
                    err = rtc.message[:200]
                    self._ui(lambda: self._set_status_failure())
                    self._ui(lambda e=err: self._set_log(f"Flash OK, RTC falhou: {e}"))
                    return
                rtc_msg = f" · {rtc.message}"

            flasher.append_production_log(label, result.mac, result.success)

            if result.success:
                mac_msg = result.mac or "MAC não detectado"
                self._ui(lambda: self._set_status_success())
                self._ui(
                    lambda m=mac_msg, r=rtc_msg: self._set_log(f"Concluído — {m}{r}")
                )
            else:
                err = (result.stderr or result.stdout or "Erro desconhecido")[:200]
                self._ui(lambda: self._set_status_failure())
                self._ui(lambda e=err: self._set_log(f"Falha: {e}"))
        except Exception as exc:
            flasher = Flasher(LOG_PATH)
            flasher.append_production_log(label, None, False)
            msg = str(exc)[:200]
            self._ui(lambda: self._set_status_failure())
            self._ui(lambda m=msg: self._set_log(f"Falha: {m}"))
        finally:
            def done() -> None:
                self._busy = False
                self.flash_btn.configure(state="normal", text="▶  GRAVAR PLACA")

            self._ui(done)

    def _open_engineering_login(self) -> None:
        dialog = ctk.CTkInputDialog(
            text="Senha do modo Engenharia:", title="Acesso restrito"
        )
        password = dialog.get_input()
        if password == ENGINEERING_PASSWORD:
            self._show_engineering()
        elif password is not None:
            self._set_log("Senha incorreta.")

    def _show_engineering(self) -> None:
        self.production_frame.pack_forget()
        self.config_data = load_config()
        self.eng_port_var.set(self.config_data.get("com_port", "auto"))
        self.eng_baud_var.set(
            baud_label_for_value(int(self.config_data.get("flash_baud", DEFAULT_FLASH_BAUD)))
        )
        self.eng_erase_var.set(bool(self.config_data.get("erase_flash_before", True)))
        self._refresh_com_ports()
        self._populate_product_rows()
        self.engineering_frame.pack(fill="both", expand=True)

    def _show_production(self) -> None:
        self.engineering_frame.pack_forget()
        self.config_data = load_config()
        self._refresh_product_menu()
        self._refresh_production_com_ports()
        self._apply_saved_baud_to_production()
        self._apply_saved_erase_to_production()
        self.production_frame.pack(fill="both", expand=True)

    def _save_engineering(self) -> None:
        products = []
        for row in self._product_rows:
            pid = row["id"].get().strip()
            plabel = row["label"].get().strip()
            folder = row["folder"].get().strip()
            if pid and plabel and folder:
                entry = {"id": pid, "label": plabel, "drive_folder_id": folder}
                if row.get("rtc") is not None and row["rtc"].get():
                    entry["set_rtc_after_flash"] = True
                    entry["timezone"] = "auto"
                products.append(entry)
        if not products:
            self._set_log("Adicione ao menos um produto completo.")
            return
        self.config_data = {
            "com_port": self.eng_port_var.get().strip() or "auto",
            "flash_baud": parse_baud_choice(self.eng_baud_var.get()),
            "erase_flash_before": self.eng_erase_var.get(),
            "products": products,
        }
        save_config(self.config_data)
        self._set_log("Configuração salva.")
        self._refresh_product_menu()
        self._refresh_production_com_ports()
        self._apply_saved_baud_to_production()
        self._apply_saved_erase_to_production()

    def _clear_cache(self) -> None:
        if CACHE_DIR.exists():
            shutil.rmtree(CACHE_DIR)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self._set_log("Cache de firmwares limpo.")


def main() -> None:
    app = ProductionApp()
    app.mainloop()


if __name__ == "__main__":
    main()
