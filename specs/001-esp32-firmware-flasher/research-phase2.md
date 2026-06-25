# Research (Phase 2): Produtividade e Engenharia

**Feature**: 001-esp32-firmware-flasher Phase 2 | **Date**: 2026-06-25

## 1. Contadores de produção

**Decision**: Arquivo `stats.json` na raiz com `{ "date": "2026-06-25", "ok": 42, "nok": 3 }`; reset automático quando `date` ≠ hoje.

**Rationale**: Append no `config.json` a cada placa causaria I/O desnecessário e risco de corrupção; stats é descartável.

**Alternatives considered**:
- Recontar do CSV ao abrir — lento com log grande.
- Só contador em memória — perde ao fechar app.

## 2. Atalho Enter

**Decision**: `bind("<Return>", ...)` na janela principal; guard `if self._busy: return`.

**Rationale**: Padrão industrial em estações Windows; operador usa leitor de código de barras que emula Enter.

**Alternatives considered**:
- F1 dedicado — menos intuitivo.

## 3. Feedback sonoro

**Decision**: `winsound.MessageBeep(winsound.MB_OK)` sucesso; `MB_ICONHAND` falha; flag `sound_enabled` em config (default true).

**Rationale**: Stdlib Windows; zero dependência; operador não precisa olhar tela.

**Alternatives considered**:
- Arquivos .wav customizados — melhoria Wave C opcional.

## 4. Validação pré-flash

**Decision**: `validate_product_folder(path) -> ValidationResult` checa: `Onde Gravar.txt` parseável, cada segmento com arquivo existente, aliases (`BIN_ALIASES`), áudio se `requires_audio_selection`.

**Rationale**: Falha em &lt; 1 s local; mensagem clara ("Falta: partition-table.bin @ 0x8000").

**Alternatives considered**:
- Validar só no cache após sync — insuficiente se sync parcial.

## 5. Progresso durante gravação

**Decision**: Etapas discretas na UI (0–100%): Resolver COM (5%) → Sync cache (20%) → Validar (10%) → Erase+Flash (65%) via `on_progress(step, label)` callback; barra CTkProgressBar indeterminada durante subprocess se percentual esptool não parseado.

**Rationale**: esptool 5.x não emite progresso estruturado confiável em todos os modos; etapas já ajudam operador.

**Alternatives considered**:
- Parse regex `%` do stdout — frágil entre versões.

## 6. Sincronizar produtos na UI

**Decision**: Refatorar `scripts/gen_config.py` para `config_sync.scan_production_root(path) -> list[Product]`; UI chama merge preservando keys globais.

**Rationale**: Uma fonte de verdade; técnico não precisa terminal.

## 7. Testar conexão ESP

**Decision**: `esptool --chip esp32s3 --port X --baud Y chip_id` em subprocess timeout 15s; exibir MAC se presente no output.

**Rationale**: Rápido; não altera flash; confirma cabo/COM.

**Alternatives considered**:
- `flash_id` — mais verboso, similar.

## 8. Erase only

**Decision**: Comando separado `esptool erase_flash` com confirmação dupla em engenharia (dialog).

**Rationale**: Operação destrutiva; não misturar com botão produção.

## 9. CSV estendido (`estacao_id`)

**Decision**: Nova coluna opcional no fim; leitores antigos ignoram; default `socket.gethostname()`.

**Rationale**: Rastreabilidade multi-PC sem quebrar Excel existente.

## 10. Senha engenharia

**Decision**: `engineering_password_hash` SHA-256 em config; ausente → fallback `admin123` com aviso no primeiro login engenharia.

**Rationale**: Melhoria segurança sem forçar migração imediata.

**Alternatives considered**:
- bcrypt — dependência extra desnecessária para estação fechada.

## 11. Histórico recente

**Decision**: Ler últimas 10 linhas do CSV ao abrir/atualizar; exibir em `CTkTextbox` read-only na produção.

**Rationale**: Simples; sem banco de dados.

## 12. Log viewer engenharia

**Decision**: Carregar CSV completo em memória (&lt; 10k linhas típico); filtros ComboBox produto/status; botão "Exportar" = `shutil.copy` para path escolhido.

**Rationale**: Adequado para escala atual da linha.
