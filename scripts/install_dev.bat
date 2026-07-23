@echo off
REM Instala dependencias do Gravador DIPONTO (Windows)
setlocal
cd /d "%~dp0.."

where python >nul 2>&1
if errorlevel 1 (
  echo Python nao encontrado. Instale Python 3.11+ de https://www.python.org/downloads/
  echo Marque a opcao "Add Python to PATH" na instalacao.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Criando ambiente virtual .venv ...
  python -m venv .venv
)

echo Instalando dependencias...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt

if not exist "config.json" (
  copy /Y "config.json.example" "config.json" >nul
  echo.
  echo Criado config.json a partir do exemplo.
  echo Edite config.json e marque set_rtc_after_flash=true nos produtos DPSin.
)

echo.
echo Pronto. Para abrir o gravador: scripts\run.bat
echo Para gerar .exe: powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1
pause
