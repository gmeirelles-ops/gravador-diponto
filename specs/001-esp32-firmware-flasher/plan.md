# Implementation Plan: ESP32-S3 Production Firmware Flasher

**Branch**: `001-esp32-firmware-flasher` | **Date**: 2026-06-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-esp32-firmware-flasher/spec.md`

## Summary

Aplicativo desktop Windows para gravação de firmware ESP32-S3 em linha de produção. Interface Poka-yoke com CustomTkinter (modo Produção minimalista + modo Engenharia protegido por senha). Firmware baixado do Google Drive via Service Account com cache local SHA-256; gravação via `esptool` em subprocess; rastreabilidade em `log_producao.csv`.

## Technical Context

**Language/Version**: Python 3.10+

**Primary Dependencies**: customtkinter, google-api-python-client, google-auth, pyserial, esptool

**Storage**: Arquivos locais — `config.json`, `./cache/`, `log_producao.csv`

**Testing**: pytest (opcional v1) — cache hash, regex MAC, config load

**Target Platform**: Windows 10/11 (estação de produção)

**Project Type**: desktop-app

**Performance Goals**: UI responsiva durante flash (thread worker); baud 921600 para gravação rápida

**Constraints**: Operação offline com cache; senha engenharia hardcoded v1; credentials.json fora do git

**Scale/Scope**: 1 operador/estação; lista de produtos configurável via config.json

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Constituição ainda não ratificada. Gates provisórios aplicados:

- [x] Simplicidade: 3 módulos em `src/` + requirements.txt
- [x] Separação UI / Drive / Flash
- [x] Segurança: credentials e cache no .gitignore
- [x] Rastreabilidade: CSV append-only

**Post-design re-check**: Contratos `config-schema.json`, `production-log-csv.md` e `esptool-invocation.md` cobrem FR-001 a FR-009.

## Project Structure

### Documentation (this feature)

```text
specs/001-esp32-firmware-flasher/
├── plan.md              # This file
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/
│   ├── config-schema.json
│   ├── production-log-csv.md
│   └── esptool-invocation.md
└── tasks.md             # Phase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
src/
├── main.py
├── drive_manager.py
└── flasher.py
config.json.example
requirements.txt
.gitignore
README.md
cache/                   # runtime, gitignored
credentials.json         # user-provided, gitignored
config.json              # user-provided, gitignored
log_producao.csv         # runtime
```

**Structure Decision**: Código em `src/`; artefatos Spec Kit em `specs/001-esp32-firmware-flasher/`.

## Complexity Tracking

Nenhuma violação de simplicidade que exija justificativa.

## Phase 2: Produtividade e Engenharia

Roadmap detalhado para melhorias pós-MVP:

| Documento | Descrição |
|-----------|-----------|
| [spec-phase2-productivity.md](./spec-phase2-productivity.md) | User stories e requisitos |
| [plan-phase2-productivity.md](./plan-phase2-productivity.md) | Ondas de entrega A/B/C |
| [research-phase2.md](./research-phase2.md) | Decisões técnicas |
| [data-model-phase2.md](./data-model-phase2.md) | Entidades estendidas |
| [contracts/config-schema-phase2.json](./contracts/config-schema-phase2.json) | Schema config |
| [contracts/production-log-csv-phase2.md](./contracts/production-log-csv-phase2.md) | CSV com estacao_id |

**Próximo passo**: `/speckit-tasks` → [tasks-phase2-productivity.md](./tasks-phase2-productivity.md) ou `/speckit-implement` Wave A.
