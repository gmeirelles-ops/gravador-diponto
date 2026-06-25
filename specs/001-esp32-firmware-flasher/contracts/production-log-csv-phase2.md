# Contract: Production Log CSV (Phase 2)

## Format

UTF-8, comma-separated, header row required.

## Columns

| Column | Required | Example | Notes |
|--------|----------|---------|-------|
| data_hora | yes | 2026-06-25 14:32:01 | Local time |
| produto | yes | DP30-1T | Product label |
| mac_address | yes | aa:bb:cc:dd:ee:ff | or N/A |
| status | yes | OK | OK or NOK |
| estacao_id | no | LINHA-01 | Phase 2; appended as 5th column |

## Backward compatibility

- Readers MUST accept 4-column files (Phase 1).
- Writers SHOULD append `estacao_id` when configured.
- New imports in Excel: column E optional.

## Example

```csv
data_hora,produto,mac_address,status,estacao_id
2026-06-25 14:32:01,DP30-1T,24:6f:28:ab:cd:ef,OK,BANCADA-03
```
