# Instala o Ar Midea: cria o ambiente Python, baixa as dependências, faz a configuração inicial,
# cria o atalho na Área de Trabalho e abre o app.
#
# O jeito mais simples é dar dois cliques em "instalar.bat", na pasta do projeto.
# Pelo PowerShell:  powershell -ExecutionPolicy Bypass -File scripts\instalar.ps1 [-SemAtalho]
param(
    [switch]$SemAtalho  # não cria atalho nem abre o app (útil para testar a instalação)
)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$venvPython = Join-Path $root "venv\Scripts\python.exe"
Set-Location $root

# Mensagens em português para Windows em português; em inglês para os demais.
# (A configuração do ar, feita pelo Python, tem mais idiomas: ver ar_midea/i18n.py.)
$texts = @{
    pt = @{
        start    = "Instalando o Ar Midea em {0}"
        noPython = "Python 3.11 ou mais novo não encontrado.`nInstale pelo site https://www.python.org/downloads/ marcando a opção `"Add python.exe to PATH`" e rode o instalador de novo."
        venv     = "Criando o ambiente Python..."
        venvFail = "Não foi possível criar o ambiente Python (pasta venv)."
        deps     = "Baixando as dependências (cerca de um minuto)..."
        depsFail = "Falha ao baixar as dependências. Confira a internet e rode o instalador de novo."
        already  = "O ar já está configurado. Para refazer: venv\Scripts\python.exe -m ar_midea configurar"
        linkFail = "Não foi possível criar o atalho na Área de Trabalho."
        noLink   = "Instalação concluída (sem atalho)."
        done     = "Tudo pronto! O Ar Midea está aberto na bandeja, ao lado do relógio.`nNas próximas vezes, use o atalho 'Ar Midea' na Área de Trabalho."
    }
    en = @{
        start    = "Installing Ar Midea in {0}"
        noPython = "Python 3.11 or newer was not found.`nInstall it from https://www.python.org/downloads/ with the `"Add python.exe to PATH`" option checked, then run the installer again."
        venv     = "Creating the Python environment..."
        venvFail = "Could not create the Python environment (venv folder)."
        deps     = "Downloading dependencies (about a minute)..."
        depsFail = "Could not download the dependencies. Check your internet connection and run the installer again."
        already  = "The air conditioner is already set up. To redo it: venv\Scripts\python.exe -m ar_midea configurar"
        linkFail = "Could not create the Desktop shortcut."
        noLink   = "Installation finished (no shortcut)."
        done     = "All set! Ar Midea is open in the system tray, next to the clock.`nNext time, use the 'Ar Midea' shortcut on the Desktop."
    }
}
$T = if ((Get-UICulture).Name -like "pt*") { $texts.pt } else { $texts.en }

function Stop-WithMessage([string]$message) {
    Write-Host ""
    Write-Host $message -ForegroundColor Red
    exit 1
}

function Test-Python([string[]]$command) {
    # Confere se o comando é um Python de verdade, na versão mínima. O "python" que o Windows
    # traz de fábrica sem Python instalado é só um atalho para a Microsoft Store e falha aqui.
    $rest = @($command | Select-Object -Skip 1)
    try {
        & $command[0] @rest -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" 2>$null | Out-Null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

function Find-Python {
    foreach ($candidate in @(@("py", "-3"), @("python"), @("python3"))) {
        if ((Get-Command $candidate[0] -ErrorAction SilentlyContinue) -and (Test-Python $candidate)) {
            return , $candidate
        }
    }
    return $null
}

Write-Host ($T.start -f $root) -ForegroundColor Cyan

if (-not (Test-Path $venvPython)) {
    $python = Find-Python
    if (-not $python) { Stop-WithMessage $T.noPython }
    Write-Host $T.venv
    $rest = @($python | Select-Object -Skip 1)
    & $python[0] @rest -m venv venv
    if ($LASTEXITCODE -ne 0) { Stop-WithMessage $T.venvFail }
}

Write-Host $T.deps
& $venvPython -m pip install --disable-pip-version-check --quiet --upgrade pip
& $venvPython -m pip install --disable-pip-version-check --quiet --editable .   # instala o projeto desta pasta, com as dependências
if ($LASTEXITCODE -ne 0) { Stop-WithMessage $T.depsFail }

$cred = Join-Path $env:LOCALAPPDATA "ArMidea\cred.json"
if (Test-Path $cred) {
    Write-Host $T.already
} else {
    Write-Host ""
    & $venvPython -m ar_midea configurar   # explica o próprio erro, no idioma do Windows
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

if ($SemAtalho) {
    Write-Host ""
    Write-Host $T.noLink -ForegroundColor Green
    exit 0
}

& $venvPython -m ar_midea atalho | Out-Null
if ($LASTEXITCODE -ne 0) { Stop-WithMessage $T.linkFail }
Start-Process -FilePath (Join-Path $root "venv\Scripts\pythonw.exe") -ArgumentList "-m", "ar_midea" -WorkingDirectory $root
Write-Host ""
Write-Host $T.done -ForegroundColor Green
