param(
    [string]$HardwareProjectRoot = "",
    [string]$AutomatonProjectRoot = "C:\Users\ASUS\Downloads\automaton-main\automaton-main",
    [ValidateSet("build", "test", "help")]
    [string]$AutomatonMode = "build",
    [switch]$StartHardwareApi,
    [switch]$StartAutomatonRuntime,
    [string]$HardwareApiHost = "127.0.0.1",
    [int]$HardwareApiPort = 8765,
    [string]$HardwareDbPath = "hwdiscover.sqlite3",
    [string]$HardwareOutputDir = "automation-output"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "[run-all] $Message"
}

function Invoke-ChildScript {
    param(
        [string]$ScriptPath,
        [string[]]$ExtraArguments
    )

    & powershell -ExecutionPolicy Bypass -File $ScriptPath @ExtraArguments
    if ($LASTEXITCODE -ne 0) {
        throw "Script failed: $ScriptPath"
    }
}

if ([string]::IsNullOrWhiteSpace($HardwareProjectRoot)) {
    $HardwareProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
}

$hardwareScript = Join-Path $HardwareProjectRoot "scripts\start-once.ps1"
$automatonScript = Join-Path $HardwareProjectRoot "scripts\automaton-main.ps1"
if (-not (Test-Path $hardwareScript)) { throw "Missing hardware automation script: $hardwareScript" }
if (-not (Test-Path $automatonScript)) { throw "Missing automaton launcher: $automatonScript" }
if (-not (Test-Path $AutomatonProjectRoot)) { throw "Missing attached Automaton project: $AutomatonProjectRoot" }

$runStamp = Get-Date -Format "yyyyMMdd-HHmmss"
$combinedRoot = Join-Path $HardwareProjectRoot "automation-output\combined\$runStamp"
New-Item -ItemType Directory -Force -Path $combinedRoot | Out-Null

Write-Step "Running Hardware Discovery automation"
$hardwareArgs = @(
    "-ProjectRoot", $HardwareProjectRoot,
    "-DbPath", $HardwareDbPath,
    "-OutputDir", $HardwareOutputDir
)
if ($StartHardwareApi) {
    $hardwareArgs += "-StartApi"
    $hardwareArgs += @("-ApiHost", $HardwareApiHost, "-ApiPort", "$HardwareApiPort")
}
Invoke-ChildScript -ScriptPath $hardwareScript -ExtraArguments $hardwareArgs

Write-Step "Running attached Automaton automation"
$automatonArgs = @(
    "-ProjectRoot", $AutomatonProjectRoot,
    "-Mode", $AutomatonMode
)
if ($StartAutomatonRuntime) {
    $automatonArgs += "-StartRuntime"
}
Invoke-ChildScript -ScriptPath $automatonScript -ExtraArguments $automatonArgs

$summary = @{ 
    timestamp_utc = (Get-Date).ToUniversalTime().ToString("o")
    hardware_project_root = $HardwareProjectRoot
    automaton_project_root = $AutomatonProjectRoot
    hardware_output_dir = Join-Path $HardwareProjectRoot $HardwareOutputDir
    combined_output_dir = $combinedRoot
    automaton_mode = $AutomatonMode
    start_hardware_api = [bool]$StartHardwareApi
    start_automaton_runtime = [bool]$StartAutomatonRuntime
}
$summary | ConvertTo-Json | Out-File -FilePath (Join-Path $combinedRoot "summary.json") -Encoding utf8

Write-Step "Combined automation complete"
Write-Step "Artifacts: $combinedRoot"