# Feature Specification: ESP32-S3 Production Firmware Flasher

**Feature Branch**: `001-esp32-firmware-flasher`

**Created**: 2026-06-25

**Status**: Draft

**Input**: User description: "Software de gravação de firmware ESP32-S3 para linha de produção com interface Poka-yoke (CustomTkinter), download de firmware via Google Drive (Service Account), cache local, gravação via esptool e rastreabilidade em CSV."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gravar placa em produção (Priority: P1)

Operador de linha seleciona o produto na lista, conecta a placa ESP32-S3 e pressiona **GRAVAR PLACA**. O sistema baixa (ou usa cache) o firmware correto, grava a placa e exibe painel verde **SUCESSO** ou vermelho **FALHA**.

**Why this priority**: É o fluxo principal que entrega valor na linha de produção.

**Independent Test**: Selecionar produto configurado, placa conectada, executar gravação e verificar status visual + linha no CSV.

**Acceptance Scenarios**:

1. **Given** produto configurado e placa conectada, **When** operador clica GRAVAR PLACA, **Then** firmware é gravado e painel exibe SUCESSO em verde.
2. **Given** falha na gravação (porta ausente ou esptool erro), **When** operador clica GRAVAR PLACA, **Then** painel exibe FALHA em vermelho e log resumido mostra motivo.
3. **Given** firmware já em cache válido, **When** operador grava sem internet, **Then** gravação usa cache silenciosamente.

---

### User Story 2 - Configuração em modo Engenharia (Priority: P2)

Técnico acessa modo Engenharia com senha, configura porta COM, mapeia produtos para pastas do Google Drive e limpa cache.

**Why this priority**: Necessário para setup inicial e manutenção sem alterar código.

**Independent Test**: Login com senha, alterar COM e produto, salvar config.json, limpar cache.

**Acceptance Scenarios**:

1. **Given** senha correta, **When** técnico abre Engenharia, **Then** vê configurações de COM e produtos.
2. **Given** novo mapeamento produto/pasta Drive, **When** técnico salva, **Then** config.json é atualizado e OptionMenu reflete produtos.

---

### User Story 3 - Rastreabilidade de produção (Priority: P1)

Cada tentativa de gravação registra data/hora, produto, MAC address (se disponível) e status OK/NOK em log_producao.csv.

**Why this priority**: Rastreabilidade é requisito de qualidade em linha de produção.

**Independent Test**: Após gravação, verificar nova linha no CSV com campos corretos.

**Acceptance Scenarios**:

1. **Given** gravação bem-sucedida com MAC no output do esptool, **When** processo termina, **Then** CSV contém MAC e status OK.
2. **Given** gravação falhou, **When** processo termina, **Then** CSV contém status NOK.

---

### Edge Cases

- Sem internet e sem cache: exibir falha clara ao operador.
- Múltiplas portas COM: auto-detect preferir adaptadores USB-Serial comuns.
- credentials.json ausente: mensagem de erro orientando colocação do arquivo.
- Pasta Drive sem firmware_master.bin: erro descritivo no log.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Sistema MUST exibir modo Produção minimalista com OptionMenu de produtos, botão GRAVAR PLACA e painel de status verde/vermelho.
- **FR-002**: Sistema MUST baixar `firmware_master.bin` do Google Drive por `drive_folder_id` do produto usando Service Account.
- **FR-003**: Sistema MUST cachear firmware em `./cache/{product_id}/` e pular download se hash/tamanho coincidir; usar cache offline se disponível.
- **FR-004**: Sistema MUST gravar via `python -m esptool --chip esp32s3 --port {porta} --baud 921600 write_flash -z 0x0 {bin}`.
- **FR-005**: Sistema MUST extrair MAC address do output do esptool via regex quando disponível.
- **FR-006**: Sistema MUST appendar linha em `log_producao.csv` com data/hora, produto, MAC, status OK/NOK.
- **FR-007**: Modo Engenharia MUST ser protegido por senha `admin123` e permitir COM, mapeamento produto/Drive e limpar cache.
- **FR-008**: UI MUST permanecer responsiva durante download e gravação (thread em background).
- **FR-009**: Configuração MUST persistir em `config.json` local na raiz do projeto.

### Key Entities

- **Product**: id, label, drive_folder_id
- **AppConfig**: products[], com_port
- **ProductionLogEntry**: timestamp, product, mac_address, status
- **CachedFirmware**: product_id, local_path, sha256, size_bytes

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Operador completa ciclo selecionar-produto-gravar em menos de 3 interações na tela de produção.
- **SC-002**: 100% das gravações geram entrada no CSV de produção.
- **SC-003**: Com cache válido, gravação funciona sem conectividade à internet.
- **SC-004**: Status visual (SUCESSO/FALHA) visível a 2 metros de distância (fontes grandes).

## Assumptions

- Ambiente Windows 10/11 com Python 3.10+ instalado.
- Pastas Google Drive compartilhadas com e-mail da Service Account.
- Firmware unificado sempre nomeado `firmware_master.bin` em offset 0x0.
- Um operador por estação; sem concorrência multi-usuário no mesmo CSV.
