# Implementation Plan (Phase 2): Produtividade e Engenharia

**Branch**: `001-esp32-firmware-flasher` | **Date**: 2026-06-25

**Spec**: [spec-phase2-productivity.md](./spec-phase2-productivity.md)

## Summary

Extensão do gravador DIPONTO focada em **velocidade do operador** (contadores, atalhos, progresso, som, validação pré-flash) e **autonomia da engenharia** (sync produtos, validar pastas, testar chip, log viewer, senha configurável). Entregas em 3 ondas para manter diffs revisáveis.

## Technical Context

**Language/Version**: Python 3.10+

**Primary Dependencies**: customtkinter, esptool, pyserial (existentes); `winsound` (stdlib, beeps Windows); opcional `pandas` evitado — CSV via stdlib

**Storage**: `config.json` estendido; `log_producao.csv` com coluna opcional `estacao_id`; `stats.json` ou seção em config para contadores diários

**Testing**: pytest — validação manifesto, parse stats, hash senha, merge gen_config

**Target Platform**: Windows 10/11

**Performance Goals**: Validação pré-flash &lt; 500 ms local; UI progress via polling thread + `after()`

**Constraints**: Sem novas dependências pesadas; manter 1 thread worker; poka-yoke (bloquear gravar se validação falhar)

## Constitution Check

Constituição não ratificada — gates provisórios Phase 2:

- [x] Simplicidade: novos módulos só se &gt; 200 linhas (`validators.py`, `stats.py` aceitáveis)
- [x] Separação: lógica fora de `main.py` onde possível
- [x] Segurança: senha hashed; sem secrets no log verbose por padrão
- [x] Rastreabilidade: CSV backward-compatible (nova coluna no fim)

**Post-design**: Contratos em `contracts/phase2-*` cobrem CSV estendido e config.

## Delivery Waves

### Wave A — Quick wins produção (1–2 dias)

| ID | Item | Módulo |
|----|------|--------|
| A1 | Contador OK/NOK dia | `stats.py` + UI header |
| A2 | Atalho Enter | `main.py` bind |
| A3 | Validação pré-flash | `flash_manifest.py` / `validators.py` |
| A4 | Beep sucesso/falha | `main.py` + config `sound_enabled` |
| A5 | Preservar `requires_audio_selection` no save engenharia | `main.py` |

### Wave B — Engenharia essencial (2–3 dias)

| ID | Item | Módulo |
|----|------|--------|
| B1 | Sincronizar produtos (UI) | extrair lógica de `gen_config.py` → `config_sync.py` |
| B2 | Validar pasta produto | `validators.py` + dialog resultado |
| B3 | Testar ESP (chip_id / MAC) | `flasher.py` `probe_chip()` |
| B4 | Barra de progresso / etapas | `main.py` + callbacks worker |
| B5 | `estacao_id` no CSV | `flasher.py` + config |

### Wave C — Polish (2–3 dias)

| ID | Item | Módulo |
|----|------|--------|
| C1 | Histórico recente na produção | ler tail CSV |
| C2 | Visualizar/exportar log | janela CTkScrollableFrame |
| C3 | Erase only | `flasher.py` |
| C4 | Senha hash em config | `auth.py` |
| C5 | Versão firmware na UI | mtime/hash cache |
| C6 | Log verbose engenharia | checkbox + Textbox expand |

## Project Structure (Phase 2 additions)

```text
src/
├── main.py              # UI extensions
├── flasher.py           # probe_chip, erase_only, progress hooks
├── drive_manager.py     # unchanged mostly
├── flash_manifest.py    # validate_segments()
├── validators.py        # NEW — product folder validation
├── config_sync.py       # NEW — gen_config logic reusable
├── stats.py             # NEW — daily counters persist
└── auth.py              # NEW — engineering password hash
specs/001-esp32-firmware-flasher/
├── spec-phase2-productivity.md
├── plan-phase2-productivity.md
├── research-phase2.md
├── data-model-phase2.md
└── contracts/
    ├── config-schema-phase2.json
    └── production-log-csv-phase2.md
```

## Complexity Tracking

| Item | Justificativa |
|------|---------------|
| `stats.json` separado | Evita reescrever config.json a cada placa |
| `config_sync.py` | DRY com `gen_config.py`; UI e CLI compartilham |

## Recommended Priority for User

**Implementar primeiro (maior ROI):**

1. Validação pré-flash (evita erro na bancada)
2. Contador OK/NOK (motivação + controle visual)
3. Enter para gravar (menos cliques)
4. Sincronizar produtos na engenharia (menos edição manual)
5. Testar ESP / validar pasta (debug rápido)

**Depois:** progresso, som, histórico, log viewer, erase-only, senha hash.
