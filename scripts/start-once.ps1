param(
    [string]$ProjectRoot = "",
    [string]$DbPath = "hwdiscover.sqlite3",
    [string]$OutputDir = "automation-output",
    [switch]$StartApi,
    [string]$ApiHost = "127.0.0.1",
    [int]$ApiPort = 8765
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "[hwdiscover-automate] $Message"
}

function Load-EnvFile {
    param([string]$Path)

    if (-not (Test-Path $Path)) {
        return
    }

    Get-Content $Path | ForEach-Object {
        if ($_ -match '^\s*#' -or $_ -match '^\s*$') {
            return
        }
        $parts = $_ -split '=', 2
        if ($parts.Count -eq 2) {
            Set-Item -Path "Env:$($parts[0])" -Value $parts[1]
        }
    }
}

function Invoke-Hw {
    param(
        [string]$Binary,
        [string[]]$CommandArgs,
        [string]$OutputFile
    )

    $output = & $Binary @CommandArgs 2>&1
    $output | Out-File -FilePath $OutputFile -Encoding utf8
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: $Binary $($CommandArgs -join ' ')"
    }
    return $output
}

if ([string]::IsNullOrWhiteSpace($ProjectRoot)) {
    $ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
}

Set-Location $ProjectRoot
Load-EnvFile (Join-Path $ProjectRoot ".env.local")

$cCorePath = Join-Path $ProjectRoot "c-core"
$buildPath = Join-Path $cCorePath "build"
$binaryPath = Join-Path $buildPath "hwdiscover-c.exe"

if (-not (Test-Path $buildPath)) {
    New-Item -ItemType Directory -Path $buildPath | Out-Null
}

Write-Step "Building C core"
Set-Location $cCorePath
& gcc -std=c11 -Wall -Wextra -Wpedantic -Iinclude src/main.c src/collectors.c src/database.c src/snapshot.c src/policies.c src/api_server.c -lsqlite3 -lws2_32 -o build/hwdiscover-c.exe
if ($LASTEXITCODE -ne 0) {
    throw "Build failed"
}

$runId = Get-Date -Format "yyyyMMdd-HHmmss"
$automationRoot = Join-Path $ProjectRoot $OutputDir
$runPath = Join-Path $automationRoot $runId
if (-not (Test-Path $runPath)) {
    New-Item -ItemType Directory -Path $runPath -Force | Out-Null
}

if ([System.IO.Path]::IsPathRooted($DbPath)) {
    $resolvedDbPath = $DbPath
} else {
    $resolvedDbPath = Join-Path $ProjectRoot $DbPath
}

Write-Step "Running one-time automation workflow"
$commands = @(
    @{ Name = "scan"; CommandArgs = @("scan", "--db", $resolvedDbPath); Out = "01-scan.json" },
    @{ Name = "export"; CommandArgs = @("export", "--db", $resolvedDbPath); Out = "02-export.json" },
    @{ Name = "platform-profile"; CommandArgs = @("platform-profile", "--db", $resolvedDbPath, "--format", "json"); Out = "03-platform-profile.json" },
    @{ Name = "optimize"; CommandArgs = @("optimize", "--db", $resolvedDbPath, "--goal", "productivity", "--mode", "balanced", "--format", "json"); Out = "04-optimize.json" },
    @{ Name = "cpuopt"; CommandArgs = @("cpuopt", "--db", $resolvedDbPath, "--mode", "performance", "--format", "json"); Out = "05-cpuopt.json" },
    @{ Name = "memoryopt"; CommandArgs = @("memoryopt", "--db", $resolvedDbPath, "--mode", "balanced", "--format", "json"); Out = "06-memoryopt.json" },
    @{ Name = "networkstack"; CommandArgs = @("networkstack", "--db", $resolvedDbPath, "--mode", "balanced", "--format", "json"); Out = "07-networkstack.json" },
    @{ Name = "security"; CommandArgs = @("security", "--db", $resolvedDbPath, "--goal", "productivity", "--mode", "balanced", "--format", "json"); Out = "08-security.json" },
    @{ Name = "unified-resource"; CommandArgs = @("unified-resource", "--db", $resolvedDbPath, "--goal", "productivity", "--mode", "balanced", "--format", "json"); Out = "09-unified-resource.json" },
    @{ Name = "ai-check"; CommandArgs = @("ai-check", "--format", "json"); Out = "10-ai-check.json" }
)

foreach ($cmd in $commands) {
    Write-Step "Executing $($cmd.Name)"
    Invoke-Hw -Binary $binaryPath -CommandArgs $cmd.CommandArgs -OutputFile (Join-Path $runPath $cmd.Out) | Out-Null
}

$summary = @{
    run_id = $runId
    project_root = $ProjectRoot
    db_path = $resolvedDbPath
    output_path = $runPath
    api_started = [bool]$StartApi
    timestamp_utc = (Get-Date).ToUniversalTime().ToString("o")
}
$summary | ConvertTo-Json | Out-File -FilePath (Join-Path $runPath "summary.json") -Encoding utf8

Write-Step "Automation run complete. Output: $runPath"

if ($StartApi) {
    Write-Step "Starting API server on $ApiHost`:$ApiPort"
    & $binaryPath "serve" "--host" $ApiHost "--port" "$ApiPort" "--db" $resolvedDbPath
}