# DIPONTO Firmware Flasher

Ferramenta de gravação ESP32-S3 para linha de produção (UI Poka-yoke).

## Windows (produção)

Guia completo: **[WINDOWS-INSTALACAO.md](./WINDOWS-INSTALACAO.md)**

### Desenvolvimento (rápido)

```bat
scripts\install_dev.bat
scripts\run.bat
```

### Gerar .exe (PC Windows)

```powershell
.\scripts\build_exe.ps1
```

Saída: `dist\DIPONTO-Gravador\` — copie a pasta inteira para a bancada.

## DPSin — data/hora após gravar

Produtos com `"set_rtc_after_flash": true` recebem automaticamente a hora do PC via USB após o flash.

Exemplo em `config.json`:

```json
{
  "id": "dpsin-ap-hw-1x",
  "label": "DPSin AP 1.x",
  "drive_folder_id": "...",
  "set_rtc_after_flash": true,
  "timezone": "auto"
}
```

## Layout

- `src/main.py` — UI (Produção + Engenharia)
- `src/flasher.py` — esptool + log CSV
- `src/rtc_factory.py` — ajuste de RTC pós-flash (DPSin)
- `src/drive_manager.py` — sync Drive / pasta local
- `config.json.example` — modelo de configuração
