# Use an existing Python environment with requirements-build.txt installed.
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$fihBuildPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $fihBuildPython)) {
    $fihBuildPython = Join-Path $projectRoot '.runtime\python.exe'
}
if (-not (Test-Path -LiteralPath $fihBuildPython)) {
    $fihBuildCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $fihBuildCommand) { throw 'Install Python 3.12 and requirements-build.txt first.' }
    $fihBuildPython = $fihBuildCommand.Source
}
& $fihBuildPython (Join-Path $projectRoot 'scripts\build_exe.py')
exit $LASTEXITCODE
