# Contract: esptool Invocation

## Command

```text
python -m esptool --chip esp32s3 --port {PORT} --baud 921600 write_flash -z 0x0 {BIN_PATH}
```

## Parameters

| Param | Value |
|-------|-------|
| chip | `esp32s3` |
| baud | `921600` |
| offset | `0x0` |
| compression | `-z` enabled |
| timeout | 120 seconds |

## Success indicators

- Process exit code `0`
- Output contains `Hash of data verified` OR `Leaving...`
- Output does NOT contain `A fatal error occurred`

## MAC extraction

Apply regex to combined stdout+stderr:

```regex
(?i)mac[:\s]+([0-9a-f]{2}(?::[0-9a-f]{2}){5})
```

## Failure codes

| Condition | User message |
|-----------|--------------|
| Timeout | Gravação expirou (timeout) |
| Port not found | Porta COM não encontrada |
| Non-zero exit | Falha na gravação (ver log) |
