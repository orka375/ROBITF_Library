param(
    [string]$RepoRoot = (Get-Location).Path,
    [switch]$InstallOnly,
    [switch]$BumpVersion,
    [string]$OutputDir = (Join-Path $env:TEMP ('ROBLIB-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')))
)

$ErrorActionPreference = 'Stop'
if ($InstallOnly -and $BumpVersion) { throw 'Choose either -InstallOnly or -BumpVersion, not both.' }
if ([Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') {
    throw 'Run with Windows PowerShell 5.1 using -STA.'
}

$root = (Resolve-Path -LiteralPath $RepoRoot).Path
$sln = Join-Path $root 'ROBLIB.sln'
if (-not (Test-Path -LiteralPath $sln -PathType Leaf)) {
    throw "Solution not found: $sln"
}

# Resolve the actual TwinCAT project from ROBLIB.sln, not the display name.
$matches = [regex]::Matches([IO.File]::ReadAllText($sln), '(?im)^Project\("[^"]+"\)\s*=\s*"[^"]+",\s*"([^"]+\.tsproj)"')
if ($matches.Count -ne 1) {
    throw "Expected exactly one TwinCAT .tsproj reference in $sln; found $($matches.Count)."
}
$tsproj = (Resolve-Path -LiteralPath (Join-Path $root $matches[0].Groups[1].Value)).Path
$projectDir = Split-Path -Parent $tsproj
Write-Host "Solution: $sln"
Write-Host "TwinCAT project: $tsproj"

$order = 'COMMON','CORE','FEATURES','DEVICES','ADAPTER','EXECUTION','CELL'
$pattern = [regex]'<ProjectVersion>(\d+)\.(\d+)\.(\d+)\.(\d+)</ProjectVersion>'
$updates = foreach ($name in $order) {
    $path = Join-Path $projectDir "$name\$name.plcproj"
    $xml = [IO.File]::ReadAllText($path)
    $m = $pattern.Matches($xml)
    if ($m.Count -ne 1) { throw "Expected one ProjectVersion in $path" }
    $v = [version]($m[0].Value -replace '</?ProjectVersion>', '')
    $new = $v.ToString()
    if ($BumpVersion) {
        if ($v.Revision -ge 65535) { throw "Revision limit reached: $name" }
        $new = '{0}.{1}.{2}.{3}' -f $v.Major,$v.Minor,$v.Build,($v.Revision + 1)
    }
    [pscustomobject]@{
        Name = $name; Path = $path; Old = $v.ToString(); New = $new
        Xml = $pattern.Replace($xml, "<ProjectVersion>$new</ProjectVersion>", 1)
    }
}

# Resolve the IEC project directly. NestedProject requires a separate COM interface,
# which some PowerShell/XAE combinations do not expose on the PLC root node.
function Find-IecProject($manager, [string]$name) {
    foreach ($suffix in @('Project', 'Projekt')) {
        $treePath = "TIPC^${name}^${name} $suffix"
        try {
            $item = $manager.LookupTreeItem($treePath)
            if ($null -ne $item) {
                Write-Host "IEC project: $treePath"
                return ,$item
            }
        } catch {
            Write-Verbose "Tree path unavailable: $treePath"
        }
    }

    # Discover localized/renamed nested editor nodes by documented subtype 56.
    $plc = $manager.LookupTreeItem("TIPC^$name")
    if ($null -eq $plc) { throw "PLC root unavailable: $name" }
    for ($i = 1; $i -le $plc.ChildCount; $i++) {
        $child = $null
        try { $child = $plc.Child($i) } catch {
            try { $child = $plc.get_Child($i) } catch {
                try { $child = $plc.ChildItems.Item($i) } catch {}
            }
        }
        if ($null -ne $child) {
            Write-Host "Child: $($child.Name) (subtype $($child.ItemSubType))"
            if ($child.ItemSubType -eq 56) {
                return ,$child
            }
        }
    }
    throw "Cannot locate IEC project for $name. The standalone System Manager may not expose the PLC editor on this installation."
}

# Standalone TwinCAT System Manager: no Visual Studio DTE project collection.
$rm = New-Object -ComObject TcSysManagerRM
$sysManager = $rm.CreateSysManager15('')
if ($null -eq $sysManager) { throw 'Cannot create standalone TwinCAT System Manager.' }

try {
    if ($BumpVersion) {
        $utf8 = New-Object System.Text.UTF8Encoding($false)
        foreach ($u in $updates) {
            [IO.File]::WriteAllText($u.Path, $u.Xml, $utf8)
            Write-Host "$($u.Name): $($u.Old) -> $($u.New)"
        }
    } else {
        Write-Host 'Install-only mode: retaining existing versions.'
    }

    $sysManager.OpenConfiguration($tsproj)
    $OutputDir = (New-Item -ItemType Directory -Path $OutputDir -Force).FullName

    foreach ($u in $updates) {
        Write-Host "Exporting $($u.Name) $($u.New)..."
        $iec = Find-IecProject $sysManager $u.Name
        $file = Join-Path $OutputDir "$($u.Name)-$($u.New).library"
        if (Test-Path -LiteralPath $file) { throw "Export already exists: $file" }
        $iec.SaveAsLibrary($file, $true)
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Library export missing: $file" }
        Write-Host "Saved and installed: $($u.Name) $($u.New)" -ForegroundColor Green
    }
    Write-Host "Done. Library files: $OutputDir"
} catch {
    Write-Warning 'Stopped at the first error. Version edits and successful installations are retained; rerun without -BumpVersion to avoid another bump.'
    throw
}
