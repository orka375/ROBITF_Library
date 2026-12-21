<#
.SYNOPSIS
Exports and installs the selected PLC projects in dependency order, or all projects if none are specified.
.EXAMPLE
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File ./Update-ROBLIB-v3.ps1
.EXAMPLE
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File ./Update-ROBLIB-v3.ps1 -BumpVersion
#>
[CmdletBinding(PositionalBinding = $false)]
param(
    [Parameter(Position = 0, ValueFromRemainingArguments = $true)]
    [string[]]$Libraries = @(),
    [string]$RepoRoot,
    [switch]$InstallOnly,
    [switch]$BumpVersion,
    [string]$OutputDir,
    [string]$Solution = 'TwinCAT Project1.sln',
    [string]$DteProgId = 'TcXaeShell.DTE.17.0',
    [switch]$PlanOnly
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2
if ($InstallOnly -and $BumpVersion) { throw 'Choose either -InstallOnly or -BumpVersion.' }
if (-not $RepoRoot) { $RepoRoot = $PSScriptRoot }
$root = (Resolve-Path -LiteralPath $RepoRoot).Path
if (-not $OutputDir) { $OutputDir = $root }
$OutputDir = [IO.Path]::GetFullPath($OutputDir)
$sln = if ([IO.Path]::IsPathRooted($Solution)) { $Solution } else { Join-Path $root $Solution }
if (-not (Test-Path -LiteralPath $sln -PathType Leaf)) { throw "Solution not found: $sln" }

# Use the selected solution's TwinCAT configuration as the source of truth.
# Explicit paths also work when Windows marks project directories as hidden.
$solutionText = [IO.File]::ReadAllText($sln)
$tsprojMatches = [regex]::Matches($solutionText, '(?im)^\s*Project\("[^"]+"\)\s*=\s*"[^"]+",\s*"([^"]+\.tsproj)"')
if ($tsprojMatches.Count -ne 1) {
    throw "Expected exactly one TwinCAT .tsproj in $sln; found $($tsprojMatches.Count)."
}
$tsproj = [IO.Path]::GetFullPath((Join-Path (Split-Path -Parent $sln) $tsprojMatches[0].Groups[1].Value))
if (-not (Test-Path -LiteralPath $tsproj -PathType Leaf)) {
    throw "TwinCAT project file not found: $tsproj"
}
[xml]$configuration = [IO.File]::ReadAllText($tsproj)
$plcEntries = @($configuration.SelectNodes('/TcSmProject/Project/Plc/Project[@PrjFilePath]'))
if ($plcEntries.Count -eq 0) { throw "No PLC project references found in $tsproj" }

$projects = @{}
foreach ($entry in $plcEntries) {
    $plcPath = [IO.Path]::GetFullPath((Join-Path (Split-Path -Parent $tsproj) $entry.GetAttribute('PrjFilePath')))
    if (-not (Test-Path -LiteralPath $plcPath -PathType Leaf)) {
        throw "PLC source file missing: $plcPath. Check that the Git checkout contains the PLC project sources."
    }
    $file = Get-Item -LiteralPath $plcPath -Force
    $source = [IO.File]::ReadAllText($file.FullName)
    [xml]$xml = $source
    $ns = New-Object Xml.XmlNamespaceManager($xml.NameTable)
    $ns.AddNamespace('p', $xml.DocumentElement.NamespaceURI)
    $name = $xml.SelectSingleNode('/p:Project/p:PropertyGroup/p:Name', $ns).InnerText
    if ($projects.ContainsKey($name)) { throw "Duplicate PLC project name: $name" }
    $version = [version]$xml.SelectSingleNode('/p:Project/p:PropertyGroup/p:ProjectVersion', $ns).InnerText
    if ($version.Revision -lt 0) { throw "Expected four-part ProjectVersion: $($file.FullName)" }
    $next = $version.ToString()
    $deps = @($xml.SelectNodes('//p:PlaceholderReference | //p:LibraryReference | //p:ProjectReference', $ns) | ForEach-Object {
        if ($_.LocalName -eq 'ProjectReference') {
            $refPath = Join-Path $file.DirectoryName $_.GetAttribute('Include')
            if (-not (Test-Path -LiteralPath $refPath -PathType Leaf)) { throw "Missing project reference: $refPath" }
            [xml]$refXml = [IO.File]::ReadAllText($refPath)
            $refXml.Project.PropertyGroup.Name | Where-Object { $_ }
        } else {
            ($_.GetAttribute('Include') -split ',')[0].Trim(' ', '[', ']')
        }
    })
    $projects[$name] = [pscustomobject]@{
        Name = $name; Path = $file.FullName; Old = $version.ToString(); New = $next
        Source = $source; Dependencies = $deps
    }
}
if ($projects.Count -eq 0) { throw "No PLC projects found in $root" }

# Reject unknown names before starting XAE or changing any versions.
$selected = @{}
foreach ($libraryName in $Libraries) {
    if ([string]::IsNullOrWhiteSpace($libraryName) -or -not $projects.ContainsKey($libraryName)) {
        throw "Unknown PLC library: '$libraryName'. Available libraries: $((@($projects.Keys | Sort-Object)) -join ', ')"
    }
    $selected[$libraryName] = $true
}

$ordered = New-Object 'Collections.Generic.List[object]'
$remaining = @{} + $projects
while ($remaining.Count -gt 0) {
    $ready = @($remaining.Keys | Sort-Object | Where-Object {
        $blocked = @($remaining[$_].Dependencies | Where-Object { $remaining.ContainsKey($_) })
        $blocked.Count -eq 0
    })
    if ($ready.Count -eq 0) { throw "Cyclic PLC dependencies: $($remaining.Keys -join ', ')" }
    foreach ($name in $ready) { $ordered.Add($remaining[$name]); $remaining.Remove($name) }
}
if ($selected.Count -gt 0) {
    # Keep the original dependency order, without exporting unrequested dependencies.
    $ordered = @($ordered | Where-Object { $selected.ContainsKey($_.Name) })
}
if ($BumpVersion) {
    foreach ($project in $ordered) {
        $version = [version]$project.Old
        if ($version.Revision -ge 65535) { throw "Revision limit reached: $($project.Name)" }
        $project.New = '{0}.{1}.{2}.{3}' -f $version.Major, $version.Minor, $version.Build, ($version.Revision + 1)
    }
}
Write-Host "Solution: $sln"
Write-Host "TwinCAT project: $tsproj"
Write-Host "Order: $($ordered.Name -join ' -> ')"
foreach ($project in $ordered) { Write-Host "$($project.Name): $($project.Old) -> $($project.New)" }
if ($PlanOnly) { return }
if ($PSVersionTable.PSEdition -ne 'Desktop' -or [Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') {
    throw 'Run with Windows PowerShell 5.1: powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File ./Update-ROBLIB-v3.ps1'
}

# PowerShell's default IDispatch wrapper does not expose SaveAsLibrary on this
# installation. Query the documented IEC interface through a small typed bridge.
$interop = @(Get-ChildItem -Path "$env:windir\Microsoft.NET\assembly\GAC_MSIL\TCatSysManagerLib\*\TCatSysManagerLib.dll" -File | Sort-Object FullName -Descending)
if ($interop.Count -eq 0) { throw 'TwinCAT Automation Interface interop assembly is not installed.' }
if (-not ('RoblibAutomation.Iec' -as [type])) {
    Add-Type -ReferencedAssemblies $interop[0].FullName -TypeDefinition @'
namespace RoblibAutomation {
    public static class Iec {
        public static void Save(object node, string path) {
            ((TCatSysManagerLib.ITcPlcIECProject)node).SaveAsLibrary(path, true);
        }
    }
}
'@
}

# XAE rejects COM calls while starting/loading; retry only its two transient HRESULTs.
function Invoke-Xae([scriptblock]$Action) {
    $deadline = [DateTime]::UtcNow.AddMinutes(3)
    while ($true) {
        try { return (& $Action) } catch {
            $e = $_.Exception
            while ($null -ne $e.InnerException) { $e = $e.InnerException }
            if ($e.HResult -notin @(-2147418111, -2147417846) -or [DateTime]::UtcNow -ge $deadline) { throw }
            Start-Sleep -Milliseconds 500
        }
    }
}

$dte = $null
$stage = Join-Path $env:TEMP ('ROBLIB-' + [guid]::NewGuid().ToString('N'))
$versionEdits = New-Object 'Collections.Generic.List[object]'
$success = $false
try {
    # Unlike TcSysManagerRM, the XAE DTE loads the actual IEC editor.
    Write-Host "Starting $DteProgId..."
    $dte = New-Object -ComObject $DteProgId
    Invoke-Xae { $dte.SuppressUI = $true }
    if ($BumpVersion) {
        foreach ($project in $ordered) {
            $pattern = [regex]'<ProjectVersion>[^<]+</ProjectVersion>'
            if ($pattern.Matches($project.Source).Count -ne 1) { throw "Ambiguous ProjectVersion: $($project.Path)" }
            $versionEdits.Add($project)
            [IO.File]::WriteAllText($project.Path, $pattern.Replace($project.Source, "<ProjectVersion>$($project.New)</ProjectVersion>"), (New-Object Text.UTF8Encoding($false)))
        }
    }
    Write-Host 'Opening solution (first XAE startup can take several minutes)...'
    Invoke-Xae { $dte.Solution.Open($sln) }
    # Assign COM objects inside the action: passing them through PowerShell's
    # pipeline enumerates their children and loses the original interface.
    # Solution.Open can return before the TwinCAT project package has loaded.
    $manager = $null
    $loadDeadline = [DateTime]::UtcNow.AddMinutes(3)
    $loadError = 'TwinCAT project is not loaded yet.'
    while ($true) {
        try {
            $projectCount = Invoke-Xae { $dte.Solution.Projects.Count }
            if ($projectCount -ne 1) { throw "Expected one TwinCAT project; found $projectCount." }
            Invoke-Xae { $script:manager = $dte.Solution.Projects.Item(1).Object }
            if ($null -eq $manager) { throw 'Waiting for the TwinCAT project automation object.' }
            Invoke-Xae { $script:plcRoot = $manager.LookupTreeItem('TIPC') }
            if ($null -eq $plcRoot) { throw 'Waiting for the PLC configuration.' }
            break
        } catch { $loadError = $_.Exception.Message }
        if ([DateTime]::UtcNow -ge $loadDeadline) { throw "TwinCAT project failed to load: $loadError" }
        Start-Sleep -Milliseconds 500
    }
    $null = New-Item -ItemType Directory -Path $stage -Force
    foreach ($project in $ordered) {
        $name = $project.Name
        Write-Host "Exporting and installing $name $($project.New)..."
        $plc = $null
        try { Invoke-Xae { $script:plc = $manager.LookupTreeItem("TIPC^$name") } } catch {
            Write-Host "Adding PLC project to the temporary XAE session: $name"
            Invoke-Xae { $script:plcRoot = $manager.LookupTreeItem('TIPC') }
            Invoke-Xae { $script:plc = $plcRoot.CreateChild($name, 1, '', $project.Path) }
        }
        # NestedProject is not exposed by every PowerShell COM wrapper. The IEC
        # editor is a separate tree node (subtype 56), not the runtime instance.
        $iec = $null
        foreach ($suffix in @('Project', 'Projekt')) {
            try { Invoke-Xae { $script:iec = $manager.LookupTreeItem("TIPC^$name^$name $suffix") }; break } catch {}
        }
        if ($null -eq $iec) { Invoke-Xae { $script:iec = $plc.NestedProject } }
        if ($null -eq $iec) { throw "IEC editor unavailable: $name" }
        $library = Join-Path $stage "$name.library"
        Invoke-Xae { [RoblibAutomation.Iec]::Save($iec, $library) }
        if (-not (Test-Path -LiteralPath $library -PathType Leaf) -or (Get-Item -LiteralPath $library).Length -eq 0) {
            throw "Library export missing or empty: $library"
        }
        Write-Host "Saved and installed: $name $($project.New)" -ForegroundColor Green
    }
    # Publish repository exports only after every project has exported successfully.
    $null = New-Item -ItemType Directory -Path $OutputDir -Force
    foreach ($project in $ordered) {
        Copy-Item -LiteralPath (Join-Path $stage "$($project.Name).library") -Destination (Join-Path $OutputDir "$($project.Name).library") -Force
    }
    $success = $true
    Write-Host "Done: $($ordered.Count) libraries exported and installed. Files: $OutputDir"
} catch {
    Write-Warning "Update failed. Successful installations and staged exports remain in $stage."
    throw
} finally {
    if ($null -ne $dte) {
        try {
            # Discard session-only configuration changes; never activate or download.
            Invoke-Xae { $dte.Solution.Close($false) }
            Invoke-Xae { $dte.Quit() }
        } catch { Write-Warning "Could not close the automation XAE instance: $_" }
    }
    if (-not $success) {
        foreach ($project in $versionEdits) {
            [IO.File]::WriteAllText($project.Path, $project.Source, (New-Object Text.UTF8Encoding($false)))
        }
    }
}
