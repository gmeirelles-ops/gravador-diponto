# DIPONTO Firmware Flasher

Production-line ESP32-S3 firmware flashing tool with Poka-yoke UI.

## Run (development)

```powershell
pip install -r requirements.txt
copy config.json.example config.json
# Place credentials.json (Google Service Account) in project root
python src\main.py
```

## Executable (Windows)

Build a standalone folder (no Python required on the production PC):

```powershell
.\scripts\build_exe.ps1
```

Output: `dist\DIPONTO-Gravador\`

| File | Purpose |
|------|---------|
| `DIPONTO-Gravador.exe` | Main application |
| `esptool.exe` | Flash tool (must stay next to the main exe) |
| `config.json.example` | Copy to `config.json` and edit |

Place `config.json` (and optional `credentials.json`) **in the same folder** as `DIPONTO-Gravador.exe`.  
The app creates `cache/` and `log_producao.csv` beside the exe.

To deploy: copy the entire `DIPONTO-Gravador` folder to the production station.

## Project layout

- `src/main.py` — CustomTkinter UI (Production + Engineering modes)
- `src/drive_manager.py` — Google Drive download and cache
- `src/flasher.py` — esptool subprocess and production CSV log
