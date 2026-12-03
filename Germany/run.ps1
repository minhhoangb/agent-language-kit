param(
    [switch]$Install,
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$TrackerArgs
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$candidates = @((Join-Path $PSScriptRoot '.venv\Scripts\python.exe'))
foreach ($folder in @("$env:LOCALAPPDATA\Python", "$env:LOCALAPPDATA\Programs\Python", "$env:USERPROFILE\AppData\Local\Python", "$env:USERPROFILE\AppData\Local\Programs\Python")) {
    if (Test-Path -LiteralPath $folder) {
        $candidates += @(Get-ChildItem -LiteralPath $folder -Directory | ForEach-Object { Join-Path $_.FullName 'python.exe' })
    }
}
$pythonExe = $null
foreach ($candidate in $candidates) {
    if (Test-Path -LiteralPath $candidate) {
        $pythonExe = $candidate
        break
    }
}
if (-not $pythonExe) {
    $cmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notlike '*\WindowsApps\*') { $pythonExe = $cmd.Source }
}
if (-not $pythonExe) {
    Write-Host 'Chua tim thay Python. Cai Python 3.10+ theo README.md, roi chay lai.'
    exit 1
}
if ($Install) {
    $env:PIP_CACHE_DIR = Join-Path $PSScriptRoot 'data\pip_cache'
    $env:TEMP = Join-Path $PSScriptRoot 'data\install_tmp'
    $env:TMP = $env:TEMP
    New-Item -ItemType Directory -Path $env:TEMP -Force | Out-Null
    $venvExe = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $venvExe)) {
        & $pythonExe -m venv (Join-Path $PSScriptRoot '.venv')
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    & $venvExe -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
    exit $LASTEXITCODE
}
if (-not $TrackerArgs) { $TrackerArgs = @('status') }
& $pythonExe (Join-Path $PSScriptRoot 'tracker.py') @TrackerArgs
exit $LASTEXITCODE
