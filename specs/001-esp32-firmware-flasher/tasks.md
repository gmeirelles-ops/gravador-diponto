---
description: "Task list for ESP32-S3 production firmware flasher"
---

# Tasks: ESP32-S3 Production Firmware Flasher

**Input**: Design documents from `/specs/001-esp32-firmware-flasher/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Not included — pytest marked optional in plan.md; TDD not requested in spec.

**Organization**: Tasks grouped by user story to enable independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/` at repository root
- **Config/runtime**: `config.json`, `config.json.example`, `cache/`, `log_producao.csv` at repository root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Create `src/` directory structure per implementation plan in specs/001-esp32-firmware-flasher/plan.md
- [x] T002 [P] Create requirements.txt with customtkinter, google-api-python-client, google-auth, pyserial, esptool at repository root
- [x] T003 [P] Create .gitignore excluding cache/, credentials.json, config.json, .venv/ at repository root
- [x] T004 [P] Create config.json.example with com_port and products array at repository root
- [x] T005 [P] Create README.md with link to specs/001-esp32-firmware-flasher/quickstart.md at repository root

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T006 Implement load_config and save_config helpers in src/main.py per specs/001-esp32-firmware-flasher/contracts/config-schema.json
- [x] T007 [P] Implement list_com_ports, auto_detect_port, and resolve_port helpers in src/main.py per specs/001-esp32-firmware-flasher/research.md
- [x] T008 Implement cache directory bootstrap in src/drive_manager.py

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 - Gravar placa em produção (Priority: P1) — MVP

**Goal**: Operador seleciona produto na lista, clica GRAVAR PLACA, sistema baixa/usar cache do firmware, grava via esptool e exibe painel SUCESSO/FALHA

**Independent Test**: Selecionar produto configurado, placa ESP32-S3 conectada, executar gravação e verificar painel verde/vermelho (specs/001-esp32-firmware-flasher/quickstart.md passo 5)

### Implementation for User Story 1

- [x] T009 [P] [US1] Implement DriveManager with Service Account auth, Drive download, MD5/size cache validation, and offline fallback in src/drive_manager.py
- [x] T010 [P] [US1] Implement Flasher.flash subprocess invoking esptool per specs/001-esp32-firmware-flasher/contracts/esptool-invocation.md in src/flasher.py
- [x] T011 [US1] Build Production mode UI with OptionMenu, GRAVAR PLACA button, status panel, and readonly log textbox in src/main.py
- [x] T012 [US1] Wire _flash_worker background thread connecting DriveManager and Flasher without blocking UI in src/main.py

**Checkpoint**: User Story 1 fully functional — operator can flash boards with visual feedback

---

## Phase 4: User Story 3 - Rastreabilidade de produção (Priority: P1)

**Goal**: Cada tentativa de gravação registra data/hora, produto, MAC address e status OK/NOK em log_producao.csv

**Independent Test**: Após gravação, verificar nova linha em log_producao.csv com campos corretos (specs/001-esp32-firmware-flasher/contracts/production-log-csv.md)

### Implementation for User Story 3

- [x] T013 [US3] Implement extract_mac regex parser in src/flasher.py per specs/001-esp32-firmware-flasher/research.md
- [x] T014 [US3] Implement append_production_log CSV writer with header-on-first-write in src/flasher.py per specs/001-esp32-firmware-flasher/contracts/production-log-csv.md
- [x] T015 [US3] Integrate append_production_log calls on success and failure paths in _flash_worker in src/main.py

**Checkpoint**: User Story 3 complete — 100% of flash attempts logged to CSV

---

## Phase 5: User Story 2 - Configuração em modo Engenharia (Priority: P2)

**Goal**: Técnico acessa modo Engenharia com senha, configura porta COM, mapeia produtos para pastas Drive e limpa cache

**Independent Test**: Login com senha admin123, alterar COM e produto, salvar config.json, verificar OptionMenu atualizado e limpar cache

### Implementation for User Story 2

- [x] T016 [US2] Add password-protected Engineering mode entry dialog and frame navigation in src/main.py
- [x] T017 [US2] Build COM port selector with refresh button in Engineering mode in src/main.py
- [x] T018 [US2] Build editable product mapping editor (id, label, drive_folder_id) with save to config.json in src/main.py
- [x] T019 [US2] Implement clear cache button using shutil.rmtree on cache/ in src/main.py

**Checkpoint**: User Story 2 complete — technicians can configure station without code changes

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, validation, and agent context

- [x] T020 [P] Add credentials.json setup comments and Service Account sharing instructions in src/drive_manager.py
- [x] T021 [P] Add config.json setup example comments in src/main.py module docstring
- [x] T022 Validate end-to-end flow against specs/001-esp32-firmware-flasher/quickstart.md
- [x] T023 [P] Confirm .cursor/rules/specify-rules.mdc references specs/001-esp32-firmware-flasher/plan.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Phase 2
- **User Story 3 (Phase 4)**: Depends on Phase 3 (logging integrated into flash flow)
- **User Story 2 (Phase 5)**: Depends on Phase 2; independent of US3
- **Polish (Phase 6)**: Depends on all user stories being complete

### User Story Dependencies

- **US1 (P1)**: Requires Foundational — core production flash path
- **US3 (P1)**: Requires US1 flash flow — CSV written after each flash attempt
- **US2 (P2)**: Requires Foundational — configuration UI; does not require US3

### Within Each User Story

- Backend modules (T009, T010) before UI integration (T011, T012)
- Flasher logging methods (T013, T014) before main.py integration (T015)
- Engineering entry (T016) before COM/products/cache editors (T017–T019)

### Parallel Opportunities

- **Phase 1**: T002, T003, T004, T005 in parallel
- **Phase 2**: T007 parallel with T006 (different concerns in same file — T007 after T006 skeleton or split helpers first)
- **Phase 3**: T009 and T010 in parallel (different files)
- **Phase 6**: T020, T021, T023 in parallel

---

## Parallel Example: User Story 1

```bash
# Launch backend modules together:
Task: "T009 [P] [US1] Implement DriveManager in src/drive_manager.py"
Task: "T010 [P] [US1] Implement Flasher.flash in src/flasher.py"

# Then sequentially:
Task: "T011 [US1] Build Production mode UI in src/main.py"
Task: "T012 [US1] Wire _flash_worker in src/main.py"
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Flash a board on the bench with visual SUCESSO/FALHA

### Production-Ready (add US3)

1. Complete Phase 4: User Story 3
2. **VALIDATE**: Every flash attempt appears in log_producao.csv

### Full Feature (add US2)

1. Complete Phase 5: User Story 2
2. Complete Phase 6: Polish
3. **VALIDATE**: Technician can configure COM, products, and cache without developer

### Parallel Team Strategy

With multiple developers after Phase 2:

- Developer A: US1 (T009–T012)
- Developer B: US3 (T013–T015) — starts after T010 complete
- Developer C: US2 (T016–T019) — can start after Phase 2 in parallel with US1

---

## Notes

- [P] tasks = different files or independent concerns
- [Story] label maps task to spec.md user story for traceability
- Each user story has independent test criteria in spec.md
- Commit after each phase checkpoint
- Avoid cross-story file conflicts: coordinate on src/main.py between US1, US3, and US2

---

## Phase 2: Produtividade e Engenharia

Phase 1 tasks above are **complete** (`[x]`). Active task list for enhancements:

→ **[tasks-phase2-productivity.md](./tasks-phase2-productivity.md)** — 41 tarefas (T001–T041), em português

**Onda A MVP** (recomendado): US4 validação + US1 contador + US2 Enter + US3 progresso/som — 18 tarefas após Setup + Fundação.
