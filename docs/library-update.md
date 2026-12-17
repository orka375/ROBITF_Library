# Updating PLC libraries

Run from Git Bash / UCRT64 in the repository root:

```bash
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File ./Update-ROBLIB-v3.ps1
```

The script discovers every `.plcproj` below its own repository directory, orders
them using project and library references, and exports and installs them through
TwinCAT XAE. Windows PowerShell 5.1 and the installed TwinCAT XAE / Automation
Interface are required. XAE starts in a separate automation instance; loading
the solution can take several minutes.

By default, existing versions are retained and `<project>.library` files in the
repository root are replaced after every export has succeeded. Installation in
the active TwinCAT library repository happens after each individual export so
dependent libraries can use it. There is no PLC activation or download.

```bash
# Inspect project discovery, dependency order and versions without starting XAE:
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ./Update-ROBLIB-v3.ps1 -PlanOnly

# Increment the final version component before exporting:
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File ./Update-ROBLIB-v3.ps1 -BumpVersion

# Write exports elsewhere:
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File ./Update-ROBLIB-v3.ps1 -OutputDir 'C:\Temp\ROBLIB'
```

`-InstallOnly` explicitly selects the default behavior (retain versions).
`-RepoRoot`, `-Solution`, and `-DteProgId` override the source repository, solution
and XAE COM registration. The default solution is `TwinCAT Project1.sln`, which
contains CELL as well as the six other PLC projects. A newly discovered project
missing from the solution is added only to the automation session.

On failure, previously installed libraries and temporary exports are retained
and their location is printed. Version edits from `-BumpVersion` are rolled back;
partially installed versions cannot be rolled back automatically. Close other
editors of these projects before using `-BumpVersion`.

The implementation uses XAE DTE as in `Update-RobitfLibraries.ps1`. A typed C#
bridge accesses `ITcPlcIECProject.SaveAsLibrary`, because PowerShell's default COM
wrapper does not expose this method on this installation. The standalone
`TcSysManagerRM` approach loads runtime instances without the required IEC editor.

API reference: [Beckhoff: ITcPlcIECProject](https://infosys.beckhoff.com/content/1033/tc3_automationinterface/242870539.html).
