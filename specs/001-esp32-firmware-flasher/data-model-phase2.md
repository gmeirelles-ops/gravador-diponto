# Data Model (Phase 2): Produtividade e Engenharia

**Feature**: 001-esp32-firmware-flasher Phase 2 | **Date**: 2026-06-25

## Extensions to AppConfig

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| flash_baud | int | no | 1152000 | Já implementado Phase 1.5 |
| erase_flash_before | bool | no | true | Já implementado |
| estacao_id | string | no | hostname | Identificador da bancada |
| sound_enabled | bool | no | true | Beeps sucesso/falha |
| engineering_password_hash | string | no | null | SHA-256 hex; null = admin123 |
| production_root | string | no | path Gravação_produção | Para sync UI |

## DailyStats (`stats.json`)

| Field | Type | Description |
|-------|------|-------------|
| date | string | YYYY-MM-DD local |
| ok | int | Gravações OK no dia |
| nok | int | Gravações NOK no dia |

## ProductionLogEntry (extended)

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| data_hora | string | yes | Existente |
| produto | string | yes | Existente |
| mac_address | string | yes | Existente |
| status | enum | yes | OK / NOK |
| estacao_id | string | no | **Phase 2** — nova coluna |

## ValidationResult

| Field | Type | Description |
|-------|------|-------------|
| valid | bool | Pasta pronta para gravar |
| errors | string[] | Bloqueios |
| warnings | string[] | Não bloqueiam |

## FlashProgress

| Field | Type | Description |
|-------|------|-------------|
| step | int | 0–100 |
| label | string | Etapa humana |

## State Transitions (extended)

```text
Idle → Validating → [Invalid → Idle]
     → SyncingCache → Flashing → Success/Failed → UpdateStats → Idle
```

## UI Modes (extended)

**Production**: + contadores, histórico, progress bar, som

**Engineering**: + sync, validate, probe, erase-only, log viewer, verbose
