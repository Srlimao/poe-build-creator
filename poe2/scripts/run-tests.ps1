param(
    [string[]]$Path = @(),
    [switch]$Strict,
    [switch]$TreeReport,
    [switch]$AllPytest,
    [switch]$Json
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

Push-Location $RepoRoot
try {
    $overallCode = 0

    $buildArgs = @("run", "--project", "poe2/tools", "python", "poe2/scripts/test_build_files.py")
    foreach ($p in $Path) {
        if ($p) { $buildArgs += $p }
    }
    if ($Strict) { $buildArgs += "--strict" }
    if ($Json) { $buildArgs += "--json" }

    Write-Host "=== Running .build format, budget & RePoE checks ===" -ForegroundColor Cyan
    & uv @buildArgs
    if ($LASTEXITCODE -ne 0) { $overallCode = $LASTEXITCODE }

    if ($TreeReport) {
        $treeArgs = @("run", "--project", "poe2/tools", "python", "poe2/scripts/test_tree_connectivity.py")
        foreach ($p in $Path) {
            if ($p) { $treeArgs += $p }
        }
        Write-Host "`n=== Running passive tree connectivity report ===" -ForegroundColor Cyan
        & uv @treeArgs
        if ($LASTEXITCODE -ne 0) { $overallCode = $LASTEXITCODE }
    }

    if (-not $Json) {
        $pytestTarget = if ($AllPytest) { "poe2/tools/tests" } else { "poe2/tools/tests/test_build_planner.py" }
        Write-Host "`n=== Running pytest ($pytestTarget) ===" -ForegroundColor Cyan
        & uv run --project poe2/tools pytest $pytestTarget -v
        if ($LASTEXITCODE -ne 0) { $overallCode = $LASTEXITCODE }
    }

    exit $overallCode
}
finally {
    Pop-Location
}
