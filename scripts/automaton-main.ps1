param(
    [string]$ProjectRoot = "C:\Users\ASUS\Downloads\automaton-main\automaton-main",
    [ValidateSet("build", "test", "help")]
    [string]$Mode = "build",
    [switch]$StartRuntime
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host "[automaton-main] $Message"
}

function Invoke-Pnpm {
    param(
        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$Arguments
    )

    if (Get-Command pnpm -ErrorAction SilentlyContinue) {
        & pnpm @Arguments
    } else {
        if (-not (Get-Command npx -ErrorAction SilentlyContinue)) {
            throw "pnpm is not installed and npx is unavailable"
        }
        & npx -y pnpm@10.28.1 @Arguments
    }

    if ($LASTEXITCODE -ne 0) {
        throw "pnpm command failed: $($Arguments -join ' ')"
    }
}

if (-not (Test-Path $ProjectRoot)) {
    throw "Automaton project folder not found: $ProjectRoot"
}

Set-Location $ProjectRoot

Write-Step "Installing dependencies"
try {
    Invoke-Pnpm install --frozen-lockfile
} catch {
    Write-Step "Native install failed, retrying without postinstall scripts"
    Invoke-Pnpm install --frozen-lockfile --ignore-scripts
}

switch ($Mode) {
    "build" {
        Write-Step "Building project"
        Invoke-Pnpm run build
    }
    "test" {
        Write-Step "Running test suite"
        Invoke-Pnpm test
    }
    "help" {
        Write-Step "Showing runtime help"
        Invoke-Pnpm exec tsx src/index.ts --help
    }
}

if ($StartRuntime) {
    Write-Step "Starting runtime loop"
    Invoke-Pnpm exec tsx src/index.ts --run
}