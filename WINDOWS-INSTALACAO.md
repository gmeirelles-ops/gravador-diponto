# Gravador DIPONTO — Instalação no Windows

## O que levar para o PC da produção

Copie a pasta inteira `gravador-diponto` (ou o `dist\DIPONTO-Gravador` depois de gerar o `.exe`).

### Opção A — Rápida (com Python no PC)

1. Instale **Python 3.11 ou 3.12** (marque **Add Python to PATH**).
2. Na pasta do gravador, dê dois cliques em:
   - `scripts\install_dev.bat`
3. Depois rode:
   - `scripts\run.bat`
4. Edite `config.json` (criado na primeira instalação).

### Opção B — Executável (sem Python na produção)

No PC de **engenharia** (Windows), na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-build.txt
.\scripts\build_exe.ps1
```

Saída: `dist\DIPONTO-Gravador\`

Copie **a pasta inteira** para a bancada:

| Arquivo | Função |
|---------|--------|
| `DIPONTO-Gravador.exe` | Programa |
| `esptool.exe` | Gravação (não apagar) |
| `config.json` | Produtos (criar a partir do `.example`) |
| `LEIA-ME.txt` | Instruções |

Arquivos gerados na bancada (ao lado do `.exe`): `cache\`, `log_producao.csv`

---

## Configurar DPSin (hora automática)

No `config.json`, no produto DPSin:

```json
{
  "id": "dpsin-ap-hw-1x",
  "label": "DPSin AP 1.x",
  "drive_folder_id": "CAMINHO_OU_ID_DA_PASTA",
  "set_rtc_after_flash": true,
  "timezone": "auto"
}
```

- `"timezone": "auto"` → usa o fuso do Windows da bancada (ok para outras regiões).
- Ou fixe: `"GMT-03:00"`, `"GMT-05:00"`, etc.

No modo **Engenharia** do app, marque o checkbox **RTC** no produto.

Outros produtos (sem RTC) continuam só gravando firmware.

---

## Firmware necessário

A placa DPSin precisa do firmware com o comando de fábrica (`prj_factory` / `FACTORY SET_TIME`).  
Grave o `.bin` atualizado na pasta do produto (Drive / `Onde Gravar.txt`).

---

## Checklist da bancada

1. Driver USB-UART instalado (CP210x / CH340 / Silicon Labs).
2. Relógio do Windows correto (hora + fuso).
3. `config.json` com DPSin e `set_rtc_after_flash: true`.
4. Cabo USB na COM certa (ou `auto`).
5. Clicar **GRAVAR PLACA** → flash + ajuste de data/hora.

Se aparecer *Flash OK, RTC falhou*: feche outros monitores seriais e confira se o firmware tem o módulo factory.
