# Orca: powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup-worktree.ps1
[CmdletBinding()]
param([switch]$DryRun)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Invoke-SetupCommand {
    param([string]$Program, [string[]]$Arguments)
    Write-Host "> $Program $($Arguments -join ' ')"
    if ($DryRun) { return }
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Program failed with exit code $LASTEXITCODE. Fix the error above and rerun setup."
    }
}

try {
    foreach ($program in @('uv', 'node', 'npm.cmd')) {
        if (-not (Get-Command $program -CommandType Application -ErrorAction SilentlyContinue)) {
            throw "Required command '$program' is missing. Install uv and Node.js 22 or newer, then restart Orca."
        }
    }
    $nodeVersion = & node -p 'process.versions.node'
    if ($LASTEXITCODE -ne 0 -or [int]($nodeVersion.Split('.')[0]) -lt 22) {
        throw 'Node.js 22 or newer is required.'
    }
    $projectRoot = Split-Path -Parent $PSScriptRoot
    Push-Location -LiteralPath $projectRoot
    try {
        if (-not (Test-Path -LiteralPath 'web/package-lock.json')) {
            throw 'web/package-lock.json is missing. Restore the lockfile before running setup.'
        }
        $venvPython = Join-Path $projectRoot '.venv/Scripts/python.exe'
        if (-not (Test-Path -LiteralPath $venvPython)) {
            if (Test-Path -LiteralPath '.venv') {
                throw '.venv exists without a Windows Python executable. Move it aside before rerunning setup.'
            }
            Invoke-SetupCommand 'uv' @('venv', '--python', '>=3.11,<3.15', '.venv')
        }
        Invoke-SetupCommand 'uv' @('pip', 'install', '--python', $venvPython, '--editable', '.[dev]')
        Push-Location -LiteralPath 'web'
        try {
            Invoke-SetupCommand 'npm.cmd' @('ci', '--legacy-peer-deps', '--include=dev')
        } finally { Pop-Location }
        if ($DryRun) {
            Write-Host 'Dry run complete. No dependencies were installed.'
        } else {
            Write-Host 'Setup complete. Start DeepTutor with: .\.venv\Scripts\deeptutor.exe start'
        }
    } finally { Pop-Location }
} catch {
    Write-Error -Message $_.Exception.Message -ErrorAction Continue
    exit 1
}
