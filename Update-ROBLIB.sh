#!/usr/bin/env bash
# Run from the ROBITF_Library repository root in Git Bash.
# Optional: repository path, TwinCAT DTE ProgID.
set -euo pipefail

if ! command -v powershell.exe >/dev/null || ! command -v cygpath >/dev/null; then
    echo "Run this script in Git Bash on Windows with TwinCAT XAE installed." >&2
    exit 1
fi

repo_root="$(cygpath -wa "${1:-$PWD}")"
dte_prog_id="${2:-TcXaeShell.DTE.17.0}"
temp_dir="$(mktemp -d)"
trap 'rm -rf "$temp_dir"' EXIT
ps_file="$temp_dir/Update-RobitfLibraries.ps1"

cat > "$ps_file" <<'POWERSHELL'
param(
    [string]$RepoRoot = (Get-Location).Path,
    [string]$DteProgId = 'TcXaeShell.DTE.17.0',
    [string]$OutputDir = (Join-Path $env:TEMP ('ROBITF-Libraries-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')))
)

$ErrorActionPreference = 'Stop'
if ([Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') {
    throw 'Run this script with Windows PowerShell 5.1 using -STA.'
}

$root = (Resolve-Path -LiteralPath $RepoRoot).Path
$sln = Join-Path $root 'ROBLIB.sln'
if (-not (Test-Path -LiteralPath $sln -PathType Leaf)) {
    throw "Solution not found: $sln"
}

# Dependencies first; each new library is installed before the next is saved.
$order = 'COMMON','CORE','FEATURES','DEVICES','ADAPTER','EXECUTION','CELL'
$versionPattern = [regex]'<ProjectVersion>(\d+)\.(\d+)\.(\d+)\.(\d+)</ProjectVersion>'
$updates = foreach ($name in $order) {
    $path = Join-Path $root "TwinCAT Project1\$name\$name.plcproj"
    $xml = [IO.File]::ReadAllText($path)
    $m = $versionPattern.Matches($xml)
    if ($m.Count -ne 1) { throw "Expected one ProjectVersion in $path" }
    $v = [version]($m[0].Value -replace '</?ProjectVersion>', '')
    if ($v.Revision -ge 65535) { throw "Revision limit reached: $name" }
    $new = '{0}.{1}.{2}.{3}' -f $v.Major, $v.Minor, $v.Build, ($v.Revision + 1)
    [pscustomobject]@{
        Name = $name; Path = $path; Old = $v.ToString(); New = $new
        Xml = $versionPattern.Replace($xml, "<ProjectVersion>$new</ProjectVersion>", 1)
    }
}

# Use a fresh XAE instance. Close the LIBRARY solution in other IDE instances first.
$dte = New-Object -ComObject $DteProgId
try {
    # No optional DTE UI properties required for library automation.
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    foreach ($u in $updates) {
        [IO.File]::WriteAllText($u.Path, $u.Xml, $utf8)
        Write-Host "$($u.Name): $($u.Old) -> $($u.New)"
    }

    $OutputDir = (New-Item -ItemType Directory -Path $OutputDir -Force).FullName
    $dte.Solution.Open($sln)
    $sysManager = $dte.Solution.Projects.Item(1).Object

    foreach ($u in $updates) {
        $plc = $sysManager.LookupTreeItem("TIPC^$($u.Name)")
        $iec = $plc.NestedProject
        $file = Join-Path $OutputDir "$($u.Name)-$($u.New).library"
        if (Test-Path -LiteralPath $file) { throw "Export already exists: $file" }

        # TRUE = save as library AND install in the active TwinCAT repository.
        $iec.SaveAsLibrary($file, $true)
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
            throw "Library export missing: $file"
        }
        Write-Host "Saved and installed: $($u.Name) $($u.New)" -ForegroundColor Green
    }

    $dte.ExecuteCommand('File.SaveAll')
    Write-Host "Done. Library files: $OutputDir"
}
catch {
    Write-Warning 'Stopped at the first error. Version edits and successful installations are retained.'
    throw
}
# Leave XAE open for inspection; no PLC download or activation is performed.
POWERSHELL

# Pass Windows paths explicitly, without MSYS argument conversion.
MSYS2_ARG_CONV_EXCL='*' powershell.exe -NoProfile -STA -ExecutionPolicy Bypass \
    -File "$(cygpath -wa "$ps_file")" -RepoRoot "$repo_root" -DteProgId "$dte_prog_id"
