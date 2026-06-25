# Feature Specification (Phase 2): Produtividade e Engenharia

**Feature Branch**: `001-esp32-firmware-flasher` (extensão Phase 2)

**Created**: 2026-06-25

**Status**: Draft

**Input**: Melhorias para aumentar produtividade na linha de produção e capacidades do modo Engenharia.

**Baseline**: MVP Phase 1 implementado — multi-segment flash (`Onde Gravar.txt`), seleção de áudio DP30-1T, COM/baud/erase configuráveis, UI industrial, cache local, CSV.

---

## User Scenarios & Testing

### User Story P2-1 — Contador e feedback imediato (Priority: P1)

Operador vê na tela quantas placas foram gravadas com sucesso e quantas falharam no turno/dia, sem abrir o CSV.

**Independent Test**: Gravar 2 placas OK e 1 NOK; contadores atualizam; reiniciar app mantém contadores do dia.

**Acceptance Scenarios**:

1. **Given** tela de produção, **When** gravação termina OK, **Then** contador OK incrementa e painel de status permanece verde.
2. **Given** gravação NOK, **When** processo termina, **Then** contador NOK incrementa.
3. **Given** novo dia (meia-noite local), **When** app abre ou grava, **Then** contadores diários zeram (contador de turno opcional via config).

---

### User Story P2-2 — Atalhos e fluxo mãos-livres (Priority: P1)

Operador confirma gravação com **Enter** após selecionar produto (e áudio se aplicável), reduzindo cliques.

**Independent Test**: Focar app, selecionar produto, pressionar Enter → gravação inicia se pré-condições OK.

**Acceptance Scenarios**:

1. **Given** produto válido selecionado e não ocupado, **When** operador pressiona Enter, **Then** gravação inicia.
2. **Given** gravação em andamento, **When** Enter pressionado, **Then** ignorado.

---

### User Story P2-3 — Progresso e som na gravação (Priority: P1)

Operador vê barra de progresso ou etapa atual (sync cache / apagar / gravar / verificar) e ouve beep distinto em sucesso ou falha.

**Independent Test**: Iniciar flash; barra avança; ao terminar OK toca som sucesso; ao NOK toca som erro.

---

### User Story P2-4 — Validação antes de gravar (Priority: P1)

Sistema verifica manifesto e arquivos `.bin` antes de conectar na placa, evitando perda de tempo com firmware incompleto.

**Independent Test**: Remover um `.bin` da pasta cache; clicar gravar → falha imediata com mensagem indicando arquivo ausente.

---

### User Story P2-5 — Identificação da estação no log (Priority: P2)

Cada linha do CSV inclui `estacao_id` (nome do PC ou ID configurado) para rastreabilidade multi-estação.

---

### User Story P2-6 — Histórico recente na UI (Priority: P2)

Painel mostra últimas 5–10 gravações (hora, produto, MAC, OK/NOK) sem sair do app.

---

### User Story E2-1 — Sincronizar produtos pela UI (Priority: P1)

Técnico em Engenharia clica **Sincronizar produtos** para regenerar lista a partir de `Gravação_produção` (equivalente a `gen_config.py`), preservando `com_port`, `flash_baud`, `erase_flash_before`.

**Independent Test**: Adicionar pasta nova na rede; sincronizar; novo produto aparece no menu produção após salvar.

---

### User Story E2-2 — Validar pasta de produto (Priority: P1)

Técnico seleciona produto e executa **Validar** — relatório lista: manifesto OK, bins presentes/ausentes, áudios se aplicável.

---

### User Story E2-3 — Testar conexão / ler chip (Priority: P1)

Botão **Testar ESP** executa `esptool chip_id` (ou `read_mac`) na COM selecionada e exibe chip, MAC e flash size no log de engenharia.

---

### User Story E2-4 — Apenas apagar flash (Priority: P2)

Botão **Erase only** para rework sem gravar firmware completo.

---

### User Story E2-5 — Visualizar e exportar log (Priority: P2)

Engenharia abre visualizador do `log_producao.csv` com filtro por data/produto/status e exportação para cópia na rede.

---

### User Story E2-6 — Senha e campos de config seguros (Priority: P2)

Senha de engenharia configurável em `config.json` (hash SHA-256, não plaintext). Salvar produtos preserva `requires_audio_selection` e campos extras.

---

### User Story E2-7 — Log verbose esptool (Priority: P3)

Checkbox em engenharia para exibir saída completa do esptool na UI (debug).

---

## Functional Requirements (Phase 2)

### Produção

- **FR-P2-001**: MUST exibir contadores OK/NOK (dia; turno opcional via config).
- **FR-P2-002**: MUST suportar atalho Enter para iniciar gravação.
- **FR-P2-003**: MUST exibir indicador de progresso ou etapa durante operação.
- **FR-P2-004**: MUST emitir feedback sonoro configurável em sucesso/falha.
- **FR-P2-005**: MUST validar manifesto e bins antes de invocar esptool.
- **FR-P2-006**: SHOULD exibir versão/resumo do firmware (data pasta ou hash curto).
- **FR-P2-007**: SHOULD incluir `estacao_id` no CSV.
- **FR-P2-008**: SHOULD listar últimas N entradas do log na tela.

### Engenharia

- **FR-E2-001**: MUST integrar sincronização de produtos (`gen_config` logic) na UI.
- **FR-E2-002**: MUST validar pasta de produto sob demanda.
- **FR-E2-003**: MUST permitir teste de conexão chip/MAC sem gravação.
- **FR-E2-004**: SHOULD permitir erase-only.
- **FR-E2-005**: SHOULD visualizar/filtrar/exportar CSV.
- **FR-E2-006**: SHOULD senha engenharia via hash em config.
- **FR-E2-007**: SHOULD preservar campos extras de produto ao salvar.
- **FR-E2-008**: MAY log verbose esptool em engenharia.

## Non-Goals (Phase 2)

- Integração ERP/MES completa
- OAuth usuário para Drive (manter Service Account / pasta local)
- Suporte Linux/macOS
- Flash em lote paralelo (múltiplas placas simultâneas)

## Success Metrics

| Métrica | Meta |
|---------|------|
| Tempo médio por placa (operador experiente) | −15% vs Phase 1 (menos cliques, validação antecipada) |
| Falhas por firmware incompleto | 0 após validação pré-flash |
| Setup novo produto (engenharia) | &lt; 2 min via sincronizar UI |
| Rastreabilidade multi-estação | 100% linhas com `estacao_id` |
