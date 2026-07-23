#Requires -Version 5.1
<#
.SYNOPSIS
    Gera o executável Windows do DIPONTO Gravador (pasta dist/DIPONTO-Gravador).

.USAGE
    .\scripts\build_exe.ps1
#>
Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Error "Ambiente virtual não encontrado. Execute: python -m venv .venv; pip install -r requirements.txt"
}

Write-Host "==> Instalando dependências de build..." -ForegroundColor Cyan
& $Python -m pip install -q -r requirements.txt -r requirements-build.txt

Write-Host "==> Compilando DIPONTO-Gravador (PyInstaller onedir)..." -ForegroundColor Cyan
& $Python -m PyInstaller --noconfirm --clean diponto.spec

Write-Host "==> Compilando esptool.exe (sidecar)..." -ForegroundColor Cyan
& $Python -m PyInstaller --noconfirm --clean --onefile --name esptool --console `
    --hidden-import esptool `
    --collect-all esptool `
    scripts\esptool_entry.py

$DistDir = Join-Path $Root "dist\DIPONTO-Gravador"
$EsptoolSrc = Join-Path $Root "dist\esptool.exe"
$EsptoolDst = Join-Path $DistDir "esptool.exe"

if (-not (Test-Path $DistDir)) {
    Write-Error "Pasta de saída não encontrada: $DistDir"
}
Copy-Item -Force $EsptoolSrc $EsptoolDst
Copy-Item -Force (Join-Path $Root "config.json.example") $DistDir
Copy-Item -Force (Join-Path $Root "Onde Gravar.example.txt") $DistDir

$Readme = @"
DIPONTO — Gravador ESP32-S3
===========================

1. Copie config.json.example para config.json e configure os produtos.
2. Nos produtos DPSin, use:
     ""set_rtc_after_flash"": true,
     ""timezone"": ""auto""
   (ajusta data/hora pelo PC apos gravar).
3. (Opcional) Coloque credentials.json para sync Google Drive.
4. Execute DIPONTO-Gravador.exe

Arquivos gerados ao lado do .exe:
  config.json, cache/, log_producao.csv

Nao apague esptool.exe — necessario para gravacao.
Confira WINDOWS-INSTALACAO.md no repositorio para detalhes.
"@
Set-Content -Path (Join-Path $DistDir "LEIA-ME.txt") -Value $Readme -Encoding UTF8

# Incluir guia Windows se existir na raiz do projeto
$WinGuide = Join-Path $Root "WINDOWS-INSTALACAO.md"
if (Test-Path $WinGuide) {
    Copy-Item -Force $WinGuide $DistDir
}

Write-Host ""
Write-Host "Pronto: $DistDir" -ForegroundColor Green
Write-Host "  DIPONTO-Gravador.exe" -ForegroundColor Green
Write-Host "  esptool.exe" -ForegroundColor Green
