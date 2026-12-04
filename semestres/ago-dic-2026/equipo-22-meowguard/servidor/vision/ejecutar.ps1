# MEOWGUARD — Sistemas Programables
# Integrantes: Mónica Moreno Torres (23241119) y Leonardo Gael Niño Cabrera (23240382)
# Archivo: vision/ejecutar.ps1
# Objetivo: Coordinar preparación y entrenamiento usando el entorno vision/.venv.

param(
    [string]$Device = 'cpu',
    [ValidateRange(1, 1000)][int]$Epochs = 12,
    [ValidateRange(1, 64)][int]$Downloads = 24
)

$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
$dataset = Join-Path $PSScriptRoot 'data/meowguard/dataset.yaml'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'Crea el entorno de Python siguiendo vision/README.md.'
}

if (-not (Test-Path -LiteralPath $dataset -PathType Leaf)) {
    for ($attempt = 1; $attempt -le 10; $attempt++) {
        & $python -u (Join-Path $PSScriptRoot 'preparar.py') --workers $Downloads
        if ($LASTEXITCODE -eq 0) { break }
        if ($LASTEXITCODE -ne 75 -or $attempt -eq 10) { exit $LASTEXITCODE }
        Write-Output 'La descarga se reintentará en 60 segundos usando el caché.'
        Start-Sleep -Seconds 60
    }
}

& $python -u (Join-Path $PSScriptRoot 'entrenar.py') --data $dataset --epochs $Epochs --device $Device
exit $LASTEXITCODE
