@echo off
REM Abre o Gravador DIPONTO (modo desenvolvimento)
setlocal
cd /d "%~dp0.."

if not exist ".venv\Scripts\python.exe" (
  echo Ambiente nao instalado. Rode scripts\install_dev.bat primeiro.
  pause
  exit /b 1
)

if not exist "config.json" (
  copy /Y "config.json.example" "config.json" >nul
)

".venv\Scripts\python.exe" "src\main.py"
if errorlevel 1 pause
