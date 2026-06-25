# Quickstart: DIPONTO Firmware Flasher

## Prerequisites

- Windows 10/11
- Python 3.10+
- ESP32-S3 board with USB serial driver (CH340/CP210x/Silicon Labs)
- Google Cloud Service Account with Drive API enabled

## 1. Install dependencies

```powershell
cd DIPONTO-FIRMWARE
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Google Drive credentials

1. Create a Service Account in Google Cloud Console
2. Enable Google Drive API
3. Download JSON key as `credentials.json`
4. Place `credentials.json` in the **project root** (same level as `src/`)
5. Share each product firmware folder on Drive with the Service Account email (`client_email` in JSON) as **Viewer**
6. Each folder must contain `firmware_master.bin`

## 3. Configuration

```powershell
copy config.json.example config.json
```

Edit `config.json` — set `drive_folder_id` per product (from Drive folder URL).

## 4. Run

```powershell
python src\main.py
```

## 5. Production flow

1. Select product from dropdown
2. Connect ESP32-S3 board
3. Click **GRAVAR PLACA**
4. Wait for green **SUCESSO** or red **FALHA**

## 6. Engineering mode

- Click **Engenharia** (bottom corner)
- Password: `admin123`
- Configure COM port, product/Drive mapping, clear cache

## Offline operation

Pre-download firmwares while online (run flash once per product). Cached files in `./cache/` are used when internet is unavailable.

## Phase 2 (planned)

See [plan-phase2-productivity.md](./plan-phase2-productivity.md) for upcoming features:

- Production: daily OK/NOK counters, Enter shortcut, pre-flash validation, progress, sound
- Engineering: sync products from UI, validate folder, test ESP connection, log viewer

## Troubleshooting

| Issue | Fix |
|-------|-----|
| credentials.json not found | Copy file to project root |
| No COM port | Install USB driver; use Engenharia to select port |
| Drive download fails | Check folder sharing with Service Account |
| Slow/unstable flash | Try lower baud in code (460800) |
