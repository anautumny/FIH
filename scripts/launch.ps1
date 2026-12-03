# Prefer a standard virtual environment, then the tested project-local runtime.
param(
    [switch]$NoAudio,
    [ValidateSet(1, 2, 3, 4)][int]$Scale = 3,
    [ValidateRange(0, 1000000)][int]$Frames = 0
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$fihPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $fihPython)) {
    $fihPython = Join-Path $projectRoot '.runtime\python.exe'
}
if (-not (Test-Path -LiteralPath $fihPython)) {
    $fihCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $fihCommand) {
        throw 'Install Python 3.12, then run: python -m pip install -r requirements.txt'
    }
    $fihPython = $fihCommand.Source
}
$fihArguments = @((Join-Path $projectRoot 'main.py'))
$fihArguments += @('--scale', $Scale)
if ($NoAudio) { $fihArguments += '--no-audio' }
if ($Frames -gt 0) { $fihArguments += @('--frames', $Frames) }
& $fihPython @fihArguments
exit $LASTEXITCODE
