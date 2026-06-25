# Contract: Production Log CSV

**File**: `log_producao.csv` (project root, append-only)

## Encoding

UTF-8

## Header (first write only)

```csv
data_hora,produto,mac_address,status
```

## Row format

| Column | Type | Example |
|--------|------|---------|
| data_hora | `YYYY-MM-DD HH:MM:SS` local | `2026-06-25 14:30:00` |
| produto | string | `DIPONTO V1` |
| mac_address | MAC or `N/A` | `aa:bb:cc:dd:ee:ff` |
| status | `OK` or `NOK` | `OK` |

## Example

```csv
data_hora,produto,mac_address,status
2026-06-25 14:30:00,DIPONTO V1,aa:bb:cc:dd:ee:ff,OK
2026-06-25 14:31:12,DIPONTO V1,N/A,NOK
```

## Rules

- One row per flash attempt (success or failure)
- Fields with commas must be quoted (RFC 4180)
- File created on first log if missing
