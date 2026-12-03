param([Parameter(ValueFromRemainingArguments=$true)][string[]]$TrackerArgs)
$ErrorActionPreference = 'Stop'
$taskRoot = $PSScriptRoot
$taskCandidates = @((Join-Path $taskRoot '.venv\Scripts\python.exe'))
$taskLocalRoots = @($env:LOCALAPPDATA, (Join-Path $env:USERPROFILE 'AppData\Local')) | Select-Object -Unique
foreach ($taskLocal in $taskLocalRoots) {
    $taskCandidates += @(Get-ChildItem -Path "$taskLocal\Python\pythoncore-*\python.exe", "$taskLocal\Programs\Python\Python*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName)
}
$taskPython = $taskCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $taskPython) {
    $taskCommand = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($taskCommand -and $taskCommand.Source -notlike '*\Microsoft\WindowsApps\*') { $taskPython = $taskCommand.Source }
}
if (-not $taskPython) {
    Write-Host 'Chua tim thay Python. Cai Python 3.10 tro len, sau do mo lai Terminal. Xem README.md.'
    exit 1
}
Push-Location -LiteralPath $taskRoot
try {
    if (-not $TrackerArgs) { $TrackerArgs = @('--help') }
    & $taskPython (Join-Path $taskRoot 'tracker.py') @TrackerArgs
    exit $LASTEXITCODE
} finally { Pop-Location }
