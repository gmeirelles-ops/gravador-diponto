# Data Model: ESP32-S3 Production Firmware Flasher

**Feature**: 001-esp32-firmware-flasher | **Date**: 2026-06-25

## Entity Relationship

```mermaid
erDiagram
    AppConfig ||--o{ Product : contains
    Product ||--o| CachedFirmware : caches
    Product ||--o{ ProductionLogEntry : logged_as
    FlashResult ||--|| ProductionLogEntry : produces
```

## Entities

### Product

Representa um SKU/variante gravável na linha.

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| id | string | yes | Unique, lowercase slug |
| label | string | yes | Non-empty; exibido no OptionMenu |
| drive_folder_id | string | yes | Non-empty Google Drive folder ID |

### AppConfig

Configuração persistente em `config.json` na raiz do projeto.

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| com_port | string | yes | `auto` ou `COM` + dígitos |
| products | Product[] | yes | Min 1 produto |

### CachedFirmware

Artefato em disco `./cache/{product_id}/firmware_master.bin`.

| Field | Type | Source |
|-------|------|--------|
| product_id | string | Product.id |
| local_path | Path | cache dir |
| sha256 | string | Computed on download |
| size_bytes | int | File size |
| downloaded_at | datetime | ISO 8601 local |

### ProductionLogEntry

Linha append em `log_producao.csv`.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| data_hora | string | yes | YYYY-MM-DD HH:MM:SS local |
| produto | string | yes | Product.label |
| mac_address | string | yes | MAC ou N/A |
| status | enum | yes | OK ou NOK |

### FlashResult

Retorno de Flasher.flash().

| Field | Type | Description |
|-------|------|-------------|
| success | bool | Gravação OK |
| mac | string or null | Extraído do output |
| stdout | string | Saída capturada |
| stderr | string | Erro capturado |
| exit_code | int | Código subprocess |

## State Transitions

Idle -> Downloading -> Flashing -> Success/Failed -> Idle

## UI Modes

Production (default) e Engineering (senha admin123).
