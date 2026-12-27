# Gera dist\FotoBlitz\ (PyInstaller) e dist\FotoBlitz-Setup-<versão>.exe (Inno Setup).
# Uso (na pasta do projeto):  powershell -ExecutionPolicy Bypass -File packaging\build.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root

$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { $py = 'python' }
$version = & $py -c "import sys; sys.path.insert(0, 'src'); import fotoblitz; print(fotoblitz.__version__)"

if (-not (Test-Path 'models\yolo11n-pose.onnx')) { & $py scripts\export_model.py }

& $py -m PyInstaller --noconfirm --clean --distpath dist --workpath build\pyinstaller packaging\fotoblitz.spec
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller falhou' }

$iscc = @(
  (Get-Command iscc -ErrorAction SilentlyContinue).Source,
  "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
  "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
  "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 não encontrado. Instale com:  winget install JRSoftware.InnoSetup' }

& $iscc "/DAppVersion=$version" packaging\fotoblitz.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup falhou' }

$setup = Get-Item "dist\FotoBlitz-Setup-$version.exe"
"Instalador pronto: $($setup.FullName)  ($([math]::Round($setup.Length / 1MB, 1)) MB)"
