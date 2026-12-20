[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
if ([Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') { throw 'Use Windows PowerShell -STA.' }
$libraryRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$sourceRoot = [IO.Path]::GetFullPath((Join-Path $libraryRoot '../ROBITF_Application'))
$projectName = 'Application Project1'
if (Test-Path -LiteralPath (Join-Path $sourceRoot 'ROBITF_APP/ROBITF_APP.sln')) {
    $sourceRoot = Join-Path $sourceRoot 'ROBITF_APP'
    $projectName = 'ROBITF_APP'
}
$sourceProject = Join-Path $sourceRoot $projectName
$validation = Join-Path $libraryRoot ('.component-call-validation/run-' + [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss-fff'))
$validationProject = Join-Path $validation $projectName
# Compile the existing application unchanged, in a Library-owned copy. Never insert MAIN calls.
foreach ($file in (Get-ChildItem -LiteralPath $sourceProject -File -Recurse)) {
    $relative = $file.FullName.Substring($sourceProject.Length + 1)
    if ($relative -match '^(_Boot|RUNTIME\\_Libraries)\\') { continue }
    if ($file.Extension -notmatch '^\.(TcPOU|TcDUT|TcGVL|TcTTO|plcproj|tsproj|tmc)$') { continue }
    $destination = Join-Path $validationProject $relative
    $null = New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($destination)) -Force
    Copy-Item -LiteralPath $file.FullName -Destination $destination -Force
}
$tsproj = Join-Path $validationProject ($projectName + '.tsproj')
$xml = [IO.File]::ReadAllText($tsproj)
# Keep the event type dependency inside the isolated project. XAE regenerates
# Tc3_GlobalTypes_Global from project/solution-local TMC references.
Copy-Item -LiteralPath (Join-Path $libraryRoot 'Events.tmc') -Destination (Join-Path $validation 'Events.tmc') -Force
Copy-Item -LiteralPath (Join-Path $libraryRoot 'Events.tmc') -Destination (Join-Path $validationProject 'Events.tmc') -Force
$xml = $xml.Replace('..\..\ROBITF_Library\Events.tmc', 'Events.tmc')
$xml = $xml.Replace('TargetNetId="192.168.250.30.1.1"', 'TargetNetId="127.0.0.1.1.1"')
[IO.File]::WriteAllText($tsproj, $xml)
$sln = [IO.File]::ReadAllText((Join-Path $sourceRoot ($projectName + '.sln')))
$sln = [regex]::Replace($sln, '(?ms)^Project\([^\r\n]+ = "ROBHMI"[^\r\n]*\r?\n.*?^EndProject\r?\n', '')
$solution = Join-Path $validation 'ComponentCalls.sln'
[IO.File]::WriteAllText($solution, $sln)
function Invoke-Xae([scriptblock]$Action) {
    $deadline = [DateTime]::UtcNow.AddSeconds(60)
    while ($true) {
        try { return & $Action } catch {
            $e = $_.Exception
            while ($e.InnerException) { $e = $e.InnerException }
            if ($e.HResult -notin @(-2147418111,-2147417846) -or [DateTime]::UtcNow -ge $deadline) { throw }
            Start-Sleep -Milliseconds 250
        }
    }
}
$dte = $null
try {
    $interop = Get-ChildItem "$env:windir/Microsoft.NET/assembly/GAC_MSIL/TCatSysManagerLib/*/TCatSysManagerLib.dll" | Select-Object -First 1
    $publicAssemblies = 'C:/Program Files/Beckhoff/TcXaeShell/Common7/IDE/PublicAssemblies'
    $null = [Reflection.Assembly]::LoadFrom("$publicAssemblies/Microsoft.VisualStudio.Interop.dll")
    Add-Type -ReferencedAssemblies @($interop.FullName, "$publicAssemblies/envdte.dll", "$publicAssemblies/envdte80.dll", "$publicAssemblies/Microsoft.VisualStudio.Interop.dll") -TypeDefinition @'
namespace ComponentCallsBuild {
    public static class Iec {
        public static bool Check(object node) { return ((TCatSysManagerLib.ITcPlcIECProject2)node).CheckAllObjects(); }
        public static string Diagnostics(object automation) {
            var dte = (EnvDTE80.DTE2)automation;
            var text = new System.Text.StringBuilder();
            foreach (EnvDTE.OutputWindowPane pane in dte.ToolWindows.OutputWindow.OutputWindowPanes)
                try { text.AppendLine(pane.TextDocument.StartPoint.CreateEditPoint().GetText(pane.TextDocument.EndPoint)); } catch (System.Exception) {}
            var errors = dte.ToolWindows.ErrorList.ErrorItems;
            for (int i = 1; i <= errors.Count; i++) {
                var error = errors.Item(i);
                text.AppendLine(error.ErrorLevel + ": " + error.Description + " [" + error.FileName + ":" + error.Line + "]");
            }
            return text.ToString();
        }
    }
}
'@
    $dte = New-Object -ComObject 'TcXaeShell.DTE.17.0'
    Invoke-Xae { $dte.SuppressUI = $true; $dte.MainWindow.Visible = $false }
    Write-Output 'Opening unchanged Application source in Library-owned validation copy...'
    Invoke-Xae { $dte.Solution.Open($solution) }
    $deadline = [DateTime]::UtcNow.AddMinutes(3)
    while ($true) {
        try {
            Invoke-Xae { $script:manager = $dte.Solution.Projects.Item(1).Object }
            Invoke-Xae { $script:iec = $manager.LookupTreeItem('TIPC^RUNTIME^RUNTIME Project') }
            if ($iec) { break }
        } catch { if ([DateTime]::UtcNow -ge $deadline) { throw } }
        if ([DateTime]::UtcNow -ge $deadline) { throw 'Timed out loading validation project' }
        Start-Sleep -Milliseconds 500
    }
    Invoke-Xae { $manager.ConfigurationManager.ActiveTargetPlatform = 'TwinCAT RT (x64)' }
    Invoke-Xae { $dte.ExecuteCommand('View.Output'); $dte.ExecuteCommand('View.ErrorList') }
    # A full system-project build regenerates TC_EVENTS before the final IEC check.
    # An isolated IEC-only check can precede that generated dependency and reject it.
    Invoke-Xae { $dte.Solution.SolutionBuild.Clean($true) }
    Invoke-Xae { $dte.Solution.SolutionBuild.BuildProject('Debug|TwinCAT RT (x64)', $dte.Solution.Projects.Item(1).UniqueName, $true) }
    $result = Invoke-Xae { $dte.Solution.SolutionBuild.LastBuildInfo }
    $checked = Invoke-Xae { [ComponentCallsBuild.Iec]::Check($iec) }
    Write-Output "IEC check: $checked"
    $diagnostics = Invoke-Xae { [ComponentCallsBuild.Iec]::Diagnostics($dte) }
    $log = Join-Path $libraryRoot 'component-call-build.log'
    [IO.File]::WriteAllText($log, "Solution: $solution`r`nIEC check: $checked`r`nLastBuildInfo: $result`r`n$diagnostics")
    Write-Output "Build result: $result; diagnostics: $log"
    if (!$checked -or $result -ne 0) { Write-Output $diagnostics; throw 'Component-call compilation failed' }
} finally {
    if ($dte) { try { Invoke-Xae { $dte.Solution.Close($false); $dte.Quit() } } catch { Write-Warning $_ } }
}
