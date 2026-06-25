# Research: ESP32-S3 Production Firmware Flasher

**Feature**: 001-esp32-firmware-flasher | **Date**: 2026-06-25

## 1. Autenticação Google Drive (Service Account)

**Decision**: Usar Service Account com `credentials.json` na raiz do projeto e `google.oauth2.service_account.Credentials`.

**Rationale**: Operador de linha não deve fazer login OAuth. Service Account permite acesso headless a pastas compartilhadas explicitamente com o e-mail da conta de serviço.

**Alternatives considered**:
- OAuth usuário final — rejeitado (interação humana na linha).
- API Key — insuficiente para acesso a arquivos privados no Drive.

**Setup**: Compartilhar cada pasta de produto no Drive com `client_email` do JSON da Service Account (permissão Leitor).

## 2. Invalidação de cache

**Decision**: Comparar SHA-256 local com `md5Checksum` do Drive API (convertido) quando online; aceitar cache por tamanho + existência quando offline.

**Rationale**: SHA-256 local é confiável; Drive expõe MD5 em base64 — converter para hex e comparar, ou comparar tamanho (`size` field) como fallback rápido antes do download.

**Alternatives considered**:
- Apenas tamanho — rejeitado (colisão improvável mas possível).
- Sem cache — rejeitado (requisito offline).

**Implementação**: `hashlib.sha256()` no arquivo local; `files().get(fileId=..., fields="md5Checksum,size")` remoto.

## 3. Localização do firmware no Drive

**Decision**: Nome fixo `firmware_master.bin` dentro da pasta identificada por `drive_folder_id`.

**Rationale**: Padronização na linha de produção; query Drive: `'FOLDER_ID' in parents and name='firmware_master.bin'`.

**Alternatives considered**:
- File ID por produto no config — mais flexível mas mais erro humano na configuração.

## 4. Extração de MAC Address (esptool)

**Decision**: Regex `(?i)mac[:\s]+([0-9a-f]{2}(?::[0-9a-f]{2}){5})` aplicada a stdout+stderr concatenados.

**Rationale**: esptool imprime MAC durante conexão/chip detect, formato comum `MAC: aa:bb:cc:dd:ee:ff`.

**Alternatives considered**:
- Comando separado `read_mac` — round-trip extra desnecessário.
- Só exit code — insuficiente para rastreabilidade.

## 5. Threading na UI CustomTkinter

**Decision**: `threading.Thread` para workflow download+flash; atualizações UI via `root.after(0, callback)`.

**Rationale**: `subprocess.run` e HTTP bloqueiam; Tk não é thread-safe para widgets.

**Alternatives considered**:
- `asyncio` — complexidade sem benefício neste escopo.
- Process pool — overkill.

## 6. Auto-detecção porta COM (Windows)

**Decision**: `serial.tools.list_ports.comports()`; preferir portas cuja description contenha (case-insensitive): `USB`, `Silicon Labs`, `CH340`, `CP210`, `UART`, `Serial`.

**Rationale**: Heurística comum em bancadas ESP32; fallback para primeira porta listada se nenhum match.

**Alternatives considered**:
- Sempre primeira porta — arriscado com múltiplos dispositivos.

## 7. Invocação esptool

**Decision**: `[sys.executable, "-m", "esptool", "--chip", "esp32s3", "--port", port, "--baud", "921600", "write_flash", "-z", "0x0", str(bin_path)]`

**Rationale**: Garante uso do mesmo Python/venv; `-z` comprime na transferência; 921600 baud balanceia velocidade e estabilidade.

**Alternatives considered**:
- `esptool` no PATH — pode divergir do venv.
- baud 460800 — mais lento, mais estável em cabos ruins (documentado em quickstart).

## 8. Critério de sucesso do flash

**Decision**: `returncode == 0` E ausência de `"A fatal error occurred"` E presença de `"Hash of data verified"` ou `"Leaving..."` no output.

**Rationale**: esptool pode retornar 0 em alguns warnings; strings de conclusão confirmam gravação.

**Alternatives considered**:
- Só returncode — insuficiente.

## 9. Senha modo Engenharia

**Decision**: Constante `admin123` em código v1.

**Rationale**: Requisito explícito do usuário; documentar limitação em quickstart.

**Alternatives considered**:
- Hash em config — melhoria futura.
