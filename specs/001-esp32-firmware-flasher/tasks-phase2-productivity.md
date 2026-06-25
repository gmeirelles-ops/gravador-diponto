---
description: "Lista de tarefas — Fase 2: Produtividade e Engenharia"
---

# Tarefas: Fase 2 — Produtividade e Engenharia

**Entrada**: Documentos de design em `/specs/001-esp32-firmware-flasher/`

**Pré-requisitos**: MVP da Fase 1 concluído (`tasks.md`); [spec-phase2-productivity.md](./spec-phase2-productivity.md), [plan-phase2-productivity.md](./plan-phase2-productivity.md), [research-phase2.md](./research-phase2.md), [data-model-phase2.md](./data-model-phase2.md), [contracts/config-schema-phase2.json](./contracts/config-schema-phase2.json), [contracts/production-log-csv-phase2.md](./contracts/production-log-csv-phase2.md)

**Testes**: Não incluídos — pytest opcional conforme plan-phase2-productivity.md; TDD não solicitado na spec.

**Organização**: Tarefas agrupadas por user story (US1–US13) para implementação e teste independentes.

## Formato: `[ID] [P?] [Story] Descrição`

- **[P]**: Pode executar em paralelo (arquivos diferentes, sem dependência de tarefas incompletas)
- **[Story]**: Corresponde às user stories em spec-phase2-productivity.md
- Incluir caminhos exatos de arquivo nas descrições

## Convenções de caminho

- **Código-fonte**: `src/` na raiz do repositório
- **Config/runtime**: `config.json`, `config.json.example`, `stats.json`, `log_producao.csv` na raiz
- **Scripts**: `scripts/gen_config.py` refatorado para usar `src/config_sync.py`

---

## Fase 1: Setup (módulos da Fase 2)

**Objetivo**: Criar novos módulos e estender o contrato de config antes das user stories

- [ ] T001 [P] Criar `src/stats.py` com dataclass `DailyStats` e constante `STATS_PATH` conforme specs/001-esp32-firmware-flasher/data-model-phase2.md
- [ ] T002 [P] Criar `src/validators.py` com stub da dataclass `ValidationResult` conforme specs/001-esp32-firmware-flasher/data-model-phase2.md
- [ ] T003 [P] Criar `src/config_sync.py` com placeholder vazio `scan_production_root` conforme specs/001-esp32-firmware-flasher/plan-phase2-productivity.md
- [ ] T004 [P] Criar `src/auth.py` com `hash_password` e `verify_password` usando SHA-256 conforme specs/001-esp32-firmware-flasher/research-phase2.md
- [ ] T005 [P] Adicionar campos da Fase 2 em `config.json.example` (`estacao_id`, `sound_enabled`, `production_root`, `engineering_password_hash`) na raiz conforme specs/001-esp32-firmware-flasher/contracts/config-schema-phase2.json

---

## Fase 2: Fundação (pré-requisitos bloqueantes)

**Objetivo**: Infraestrutura compartilhada exigida por várias user stories

**⚠️ CRÍTICO**: Concluir antes das fases de user story (exceto US2 só com Enter, que pode rodar após T006)

- [ ] T006 Estender defaults de `load_config` para chaves da Fase 2 (`estacao_id`, `sound_enabled`, `production_root`) em `src/main.py`
- [ ] T007 Adicionar callback opcional `on_progress(step: int, label: str)` em `flash_product` e no fluxo de `_flash_worker` em `src/flasher.py`
- [ ] T008 Corrigir `_save_engineering` para mesclar e preservar chaves extras do produto (ex.: `requires_audio_selection`) em `src/main.py`

**Checkpoint**: Fundação pronta — pode iniciar o trabalho nas user stories

---

## Fase 3: User Story 1 — Contador OK/NOK (Prioridade: P1) 🎯 Onda A MVP

**Objetivo**: Operador vê contadores diários OK/NOK na tela de produção

**Teste independente**: Gravar 2 OK + 1 NOK; contadores atualizam; reiniciar o app no mesmo dia mantém valores; novo dia zera

### Implementação da User Story 1

- [ ] T009 [US1] Implementar `load_stats`, `save_stats`, `increment_ok`, `increment_nok` com reset diário por data em `src/stats.py`
- [ ] T010 [US1] Adicionar rótulos de contador OK/NOK no cabeçalho ou seção de status da produção em `src/main.py`
- [ ] T011 [US1] Chamar `increment_ok`/`increment_nok` após resultado da gravação em `src/main.py` `_flash_worker`

**Checkpoint**: Contadores funcionam independentemente das demais stories da Fase 2

---

## Fase 4: User Story 2 — Atalho Enter (Prioridade: P1)

**Objetivo**: Operador inicia gravação com a tecla Enter

**Teste independente**: Selecionar produto válido, pressionar Enter → gravação inicia; durante `_busy` o Enter é ignorado

### Implementação da User Story 2

- [ ] T012 [US2] Associar `<Return>` a `_on_flash_clicked` com proteção `_busy` em `src/main.py`

**Checkpoint**: Atalho Enter funcional

---

## Fase 5: User Story 4 — Validação pré-gravação (Prioridade: P1)

**Objetivo**: Validar manifesto e `.bin` antes de invocar o esptool

**Teste independente**: Remover um `.bin` do cache; gravar → falha imediata com arquivo ausente listado

### Implementação da User Story 4

- [ ] T013 [P] [US4] Implementar `validate_product_folder(path, selected_audio=None)` em `src/validators.py` usando `flash_manifest.load_flash_segments` e `BIN_ALIASES`
- [ ] T014 [US4] Executar validação após sync do cache e antes de `resolve_port`/esptool em `src/main.py` `_flash_worker`; bloquear gravação se houver `errors`

**Checkpoint**: Firmware incompleto detectado em &lt; 1 s localmente

---

## Fase 6: User Story 3 — Progresso e som (Prioridade: P1)

**Objetivo**: Barra de progresso por etapas e beep de sucesso/falha

**Teste independente**: Iniciar gravação; barra avança por etapas; OK emite beep de sucesso; NOK emite beep de erro; `sound_enabled: false` silencia

### Implementação da User Story 3

- [ ] T015 [P] [US3] Adicionar `CTkProgressBar` e rótulo de etapa na UI de produção em `src/main.py`
- [ ] T016 [US3] Emitir etapas de progresso (validar 10%, sync 20%, gravar 70%) a partir de `_flash_worker` via `on_progress` em `src/main.py`
- [ ] T017 [P] [US3] Implementar `play_success_sound` e `play_failure_sound` com `winsound` em `src/main.py`
- [ ] T018 [US3] Conectar sons ao fim da gravação respeitando `sound_enabled` do config em `src/main.py`

**Checkpoint**: Feedback visual e sonoro completo

---

## Fase 7: User Story 7 — Sincronizar produtos (Prioridade: P1)

**Objetivo**: Técnico sincroniza produtos da pasta `Gravação_produção` pela UI

**Teste independente**: Nova pasta na rede → Sincronizar → produto aparece no menu após Salvar

### Implementação da User Story 7

- [ ] T019 [P] [US7] Implementar `scan_production_root(path) -> list[dict]` em `src/config_sync.py` (extrair lógica de `scripts/gen_config.py`)
- [ ] T020 [US7] Refatorar `scripts/gen_config.py` para importar e chamar `src/config_sync.py`
- [ ] T021 [US7] Adicionar campo `production_root` e botão **Sincronizar produtos** na UI de engenharia em `src/main.py`
- [ ] T022 [US7] Mesclar produtos escaneados preservando chaves globais do config (`com_port`, `flash_baud`, `erase_flash_before`) em `src/main.py`

**Checkpoint**: Sync na UI equivalente ao `gen_config.py`

---

## Fase 8: User Story 8 — Validar pasta (Prioridade: P1)

**Objetivo**: Relatório de validação da pasta do produto no modo Engenharia

**Teste independente**: Clicar Validar em produto com bin ausente → diálogo lista erros

### Implementação da User Story 8

- [ ] T023 [US8] Adicionar `format_validation_report(result: ValidationResult) -> str` em `src/validators.py`
- [ ] T024 [US8] Adicionar botão **Validar pasta** por linha de produto na UI de engenharia em `src/main.py`

**Checkpoint**: Validação sob demanda para técnicos

---

## Fase 9: User Story 9 — Testar ESP (Prioridade: P1)

**Objetivo**: Testar conexão chip/MAC sem gravar firmware

**Teste independente**: Conectar ESP32, clicar Testar ESP → log exibe chip_id e MAC

### Implementação da User Story 9

- [ ] T025 [P] [US9] Implementar `probe_chip(port: str) -> FlashResult` usando `esptool chip_id` em `src/flasher.py`
- [ ] T026 [US9] Adicionar botão **Testar ESP** e log de resultado na seção de hardware da engenharia em `src/main.py`

**Checkpoint**: Diagnóstico de COM/cabo sem gravação

---

## Fase 10: User Story 5 — estacao_id no CSV (Prioridade: P2)

**Objetivo**: Coluna `estacao_id` no log de produção

**Teste independente**: Gravar placa; nova linha do CSV tem 5 colunas com `estacao_id`

### Implementação da User Story 5

- [ ] T027 [P] [US5] Estender `append_production_log` com coluna opcional `estacao_id` em `src/flasher.py` conforme specs/001-esp32-firmware-flasher/contracts/production-log-csv-phase2.md
- [ ] T028 [US5] Passar `estacao_id` do config (padrão `socket.gethostname()`) em `src/main.py` `_flash_worker`

**Checkpoint**: Rastreabilidade multi-estação

---

## Fase 11: User Story 6 — Histórico recente (Prioridade: P2)

**Objetivo**: Últimas 10 gravações visíveis na produção

**Teste independente**: Após 3 gravações, painel lista 3 entradas com hora/produto/MAC/status

### Implementação da User Story 6

- [ ] T029 [P] [US6] Implementar `read_recent_log_entries(path, limit=10)` em `src/stats.py`
- [ ] T030 [US6] Adicionar `CTkTextbox` somente leitura com histórico recente na UI de produção em `src/main.py`; atualizar após cada gravação

**Checkpoint**: Histórico sem abrir CSV externo

---

## Fase 12: User Story 10 — Apenas apagar flash (Prioridade: P2)

**Objetivo**: Apagar flash sem gravar (rework)

**Teste independente**: Apenas apagar com confirmação → esptool erase_flash OK; gravação não executada

### Implementação da User Story 10

- [ ] T031 [P] [US10] Implementar `erase_flash_only(port: str) -> FlashResult` em `src/flasher.py`
- [ ] T032 [US10] Adicionar botão **Apagar flash** com diálogo de dupla confirmação na UI de engenharia em `src/main.py`

**Checkpoint**: Rework sem gravação completa

---

## Fase 13: User Story 11 — Visualizar/exportar log (Prioridade: P2)

**Objetivo**: Visualizador de CSV com filtros e exportação

**Teste independente**: Abrir visualizador de log; filtrar por produto; exportar cópia para pasta escolhida

### Implementação da User Story 11

- [ ] T033 [P] [US11] Criar `src/log_viewer.py` com carregamento de CSV, filtro por produto/status e helpers de exibição
- [ ] T034 [US11] Adicionar janela **Ver log** com filtros e ação **Exportar** (cópia) na UI de engenharia em `src/main.py`

**Checkpoint**: Análise de produção na própria UI

---

## Fase 14: User Story 12 — Senha com hash e config seguro (Prioridade: P2)

**Objetivo**: Senha de engenharia configurável via hash; campos extras preservados

**Teste independente**: Definir hash no config; login com senha nova funciona; `admin123` falha; salvar produto mantém `requires_audio_selection`

### Implementação da User Story 12

- [ ] T035 [US12] Atualizar `_open_engineering_login` para usar `verify_password` de `src/auth.py` com fallback `admin123` quando hash ausente em `src/main.py`
- [ ] T036 [US12] Adicionar fluxo **Alterar senha** no modo engenharia gravando `engineering_password_hash` em `config.json` em `src/main.py`

**Checkpoint**: Senha configurável (T008 já cobre preservação de campos extras)

---

## Fase 15: User Story 13 — Log verbose do esptool (Prioridade: P3)

**Objetivo**: Exibir saída completa do esptool em engenharia

**Teste independente**: Ativar verbose; Testar ESP ou gravar → Textbox mostra stdout/stderr completo

### Implementação da User Story 13

- [ ] T037 [US13] Adicionar checkbox `verbose_esptool` na UI de engenharia em `src/main.py`
- [ ] T038 [US13] Exibir saída completa do esptool em Textbox expansível quando verbose ativado em `src/main.py`

**Checkpoint**: Debug avançado para técnicos

---

## Fase 16: Acabamento e transversal

**Objetivo**: Documentação e melhorias que afetam várias áreas

- [ ] T039 [P] Exibir resumo do cache de firmware (mtime da pasta ou hash curto) abaixo do seletor de produto em `src/main.py` conforme FR-P2-006
- [ ] T040 [P] Atualizar `specs/001-esp32-firmware-flasher/quickstart.md` com fluxos da Fase 2 para operador e engenharia
- [ ] T041 [P] Adicionar entrada `stats.json` no `.gitignore` na raiz se estatísticas não devem ser versionadas

---

## Dependências e ordem de execução

### Dependências entre fases

- **Fase 1 (Setup)**: Sem dependências — iniciar imediatamente
- **Fase 2 (Fundação)**: Depende da Fase 1 — **bloqueia** a maioria das user stories
- **Fases 3–15 (User stories)**: Dependem da Fase 2; ordem recomendada por ROI:
  1. US4 (validação) → US1 (contador) → US2 (Enter) → US3 (progresso/som)
  2. US7 → US8 → US9 (engenharia essencial)
  3. US5 → US6 → US10 → US11 → US12 → US13
- **Fase 16 (Acabamento)**: Após concluir as user stories desejadas

### Dependências entre user stories

| Story | Depende de | Independente? |
|-------|------------|---------------|
| US1 Contador | T009 stats.py | Sim |
| US2 Enter | T006 main.py apenas | Sim |
| US4 Validação | T013 validators.py | Sim — **maior ROI** |
| US3 Progresso/som | T007 callback de progresso | Sim |
| US7 Sync | T019 config_sync.py | Sim |
| US8 Validar pasta | US4 T013 validators | Em grande parte sim |
| US9 Testar ESP | T025 flasher.py | Sim |
| US5 estacao_id | T027 flasher.py | Sim |
| US6 Histórico | T029 stats.py | Sim |
| US10 Apagar flash | T031 flasher.py | Sim |
| US11 Visualizador de log | — | Sim |
| US12 Senha | T004 auth.py | Sim |
| US13 Verbose | Caminhos US9/US3 de gravação | Parcial |

### Oportunidades de paralelismo

**Onda A (produção rápida)** — após Fase 2:

```text
Paralelo: T013 [US4] validators.py  +  T009 [US1] stats.py  +  T012 [US2] atalho Enter
Depois: T014, T010-T011, T015-T018
```

**Onda B (engenharia)** — após T013:

```text
Paralelo: T019 [US7] config_sync.py  +  T025 [US9] probe_chip  +  T027 [US5] estacao_id
Depois: T021-T026, T023-T024
```

**Onda C (acabamento)**:

```text
Paralelo: T029 [US6]  +  T031 [US10]  +  T033 [US11]  +  T035 [US12]
```

---

## Exemplo de paralelismo: Onda A

```bash
# Após checkpoint da Fase 2, executar em paralelo:
# T013 — validate_product_folder em src/validators.py
# T009 — persistência de stats em src/stats.py
# T012 — atalho Enter em src/main.py

# Depois integração sequencial:
# T014 — conectar validação em _flash_worker
# T011 — conectar incremento de stats
```

---

## Estratégia de implementação

### MVP primeiro (Onda A — ~1–2 dias)

1. Concluir Fase 1 + Fase 2
2. Concluir **US4** (validação pré-gravação) — evita erro na bancada
3. Concluir **US1** (contador) + **US2** (Enter)
4. Concluir **US3** (progresso + som)
5. **PARAR E VALIDAR** com placa real

### Entrega incremental

| Entrega | Stories | Valor |
|---------|---------|-------|
| Onda A | US4, US1, US2, US3 | Operador mais rápido e seguro |
| Onda B | US7, US8, US9, US5 | Engenharia autônoma |
| Onda C | US6, US10, US11, US12, US13 | Acabamento e rastreabilidade |

### Escopo MVP sugerido

**Mínimo**: Fase 1 + Fase 2 + **US4** (validação) + **US2** (Enter) = 14 tarefas (T001–T014)

**Onda A recomendada**: + US1 + US3 = tarefas T001–T018 (18 tarefas)

---

## Notas

- MVP da Fase 1 (`tasks.md`) permanece como referência histórica — esta lista cobre apenas a Fase 2
- Tarefas `[P]` = arquivos diferentes, sem dependência entre si
- T008 (preservar campos do produto) pode ser feita cedo na Fundação — desbloqueia DP30-1T na engenharia
- Commit após cada checkpoint de user story
- Total: **41 tarefas** (T001–T041)
