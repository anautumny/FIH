# Use an existing Python environment with requirements-build.txt installed.
$ErrorActionPreference = 'Stop'
$fihBuildPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $fihBuildPython)) {
    $fihBuildPython = Join-Path $PSScriptRoot '.runtime\python.exe'
}
if (-not (Test-Path -LiteralPath $fihBuildPython)) {
    $fihBuildCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $fihBuildCommand) { throw 'Install Python 3.12 and requirements-build.txt first.' }
    $fihBuildPython = $fihBuildCommand.Source
}
& $fihBuildPython (Join-Path $PSScriptRoot 'tools\build_exe.py')
exit $LASTEXITCODE
