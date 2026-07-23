@echo off
REM Empacota a pasta do gravador para copiar ao PC Windows (fonte + scripts)
setlocal
cd /d "%~dp0.."

set OUT=%TEMP%\DIPONTO-Gravador-fonte
if exist "%OUT%" rmdir /s /q "%OUT%"
mkdir "%OUT%"

echo Copiando arquivos...
xcopy /E /I /Y "src" "%OUT%\src" >nul
xcopy /E /I /Y "scripts" "%OUT%\scripts" >nul
copy /Y "requirements.txt" "%OUT%\" >nul
copy /Y "requirements-build.txt" "%OUT%\" >nul
copy /Y "config.json.example" "%OUT%\" >nul
copy /Y "Onde Gravar.example.txt" "%OUT%\" >nul
copy /Y "diponto.spec" "%OUT%\" >nul
copy /Y "README.md" "%OUT%\" >nul
copy /Y "WINDOWS-INSTALACAO.md" "%OUT%\" >nul

echo.
echo Pasta pronta: %OUT%
echo Compacte essa pasta em ZIP e leve ao Windows.
echo No Windows: scripts\install_dev.bat  depois  scripts\run.bat
echo Ou gere o .exe com: powershell -File scripts\build_exe.ps1
explorer "%OUT%"
pause
