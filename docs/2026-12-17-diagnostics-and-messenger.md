# ROBITF V2 – Diagnostics and Messenger (2026-12-17)

- This guide describes the current library implementation, not the old V1 Messenger.
- There are two different types of information:
  - **Runtime messages:** immediate TwinCAT EventLogger entries, e.g. traces, successful commands or non-blocking observations.
  - **Diagnostics:** retained, identifiable component conditions with an active/resolved state, acknowledgement and optional native error information.
- The current source of truth is `CORE/POUs/Diagnostics/FB_U_Messenger.TcPOU` and `CORE/POUs/Component/FB_0_Component.TcPOU`.

## 1. Architecture

- Every `FB_0_Component` owns exactly one `MESSENGER : FB_U_Messenger`.
- Devices, features, communication adapters and executable FBs inheriting that base reuse its messenger; do not declare a second messenger in derived components.
- An application or non-component program may independently instantiate `CORE.FB_U_Messenger` for its own runtime messages.
- The two reporting paths converge at the EventLogger, but only the diagnostic path updates the retained diagnostic registry.
- Data flow:

  ```mermaid
  flowchart TD
      C["Component / feature / executable / adapter"] --> M["MESSENGER: FB_U_Messenger"]
      C --> D["ReportDiagnostic / ReportDetailedDiagnostic / ReportFault"]
      D --> M
      M --> R["Runtime message API"]
      M --> S["Retained diagnostic registry (16 entries)"]
      R --> W["WriteLog"]
      S --> W
      W --> E["TwinCAT EventLogger"]
      S --> H["HMI_MESSENGER_S"]
      H --> U["HMI diagnostic list"]
      U --> A["HMI_MESSENGER_C acknowledgement"]
      A --> S
      D --> L["Component lifecycle / recovery policy"]
  ```

- File locations relative to `TwinCAT Project1/`:
  - `CORE/POUs/Diagnostics/FB_U_Messenger.TcPOU`: message publishing, registry, timestamps, acknowledgement and snapshot.
  - `CORE/POUs/Component/FB_0_Component.TcPOU`: component reporting, lifecycle decisions and HMI mailbox.
  - `COMMON/POUs/Diagnostics/F_FormatMessageTags.TcPOU`: common tag formatter.
  - `COMMON/GVLs/GVL_Messaging.TcGVL`: common trace enable.
  - `COMMON/DUTs/Error/`: `E_Severity`, `E_MessageCategories`, `ST_DiagnosticEntry`, `ST_NativeError`.
  - `COMMON/DUTs/HMI/Diagnostics/`: `ST_HMI_MESSENGER_S` and `ST_HMI_MESSENGER_C`.
  - `Events.tmc`: V1-derived event catalog, registered in the TwinCAT System Type System.

## 2. Configure the source and group

- Component setup establishes the default native EventLogger source and first text tag.
- Use the base fields of the settings structure assigned to the most-derived component's settings pointer; inheritance distributes the base pointer internally.
- The source is selected in this order:
  - `ST_Settings_Base.sLogSource` (when provided through the settings).
  - Component input `sLogSource`.
  - Automatic fallback: `<component name>#<component ID>`.
- The group is selected in this order:
  - `ST_Settings_Base.sLogGroup`.
  - Component input `sLogGroup`.
  - `stContext.stIdentity.sName`.
- Set these values before the first successful `Setup()`; the default identity is initialized at setup, not automatically refreshed on every scan.
- Example for a base component demonstrating the source configuration (the same fields are inherited by derived settings):

  ```iecst
  VAR
      COMPONENT : CORE.FB_0_Component;
      SET_COMPONENT : COMMON.ST_Settings_Base;
      ctx : COMMON.ST_SetupContext;
      check : COMMON.ST_CheckReport;
  END_VAR

  // One-time configuration before startup; use actual unique application IDs.
  SET_COMPONENT.sLogSource := 'MAIN.ALPHA';
  SET_COMPONENT.sLogGroup := 'ALPHA';
  COMPONENT.SET_B := ADR(SET_COMPONENT);

  ctx.stIdentity.nComponentId := 100;
  ctx.stIdentity.sName := 'ALPHA';
  ctx.nOwnerId := 0;
  ctx.nCycleOwnerId := 100;
  check := COMPONENT.Setup(stContext := ctx);
  ```

- This snippet illustrates logging setup only, not a complete device lifecycle configuration.
- Use unique component identities and source paths. A group can deliberately be shared by a robot and its features.
- An explicit source passed to a runtime message method remains the EventLogger source. The configured default group applies when that source matches `sDefaultSource`.

## 3. Create runtime messages

- Use the inherited `MESSENGER` inside component methods.
- All four convenience methods have identical inputs and return `BOOL`:
  - `sSource : STRING(255)` (required).
  - `Category : STRING(32) := ''` (optional).
  - `sMessage : STRING(255)` (required).
- Example calls inside a component with group `ALPHA`:

  ```iecst
  MESSENGER.Trace(
      sSource := MESSENGER.sDefaultSource,
      Category := 'MOTION',
      sMessage := 'Movement started');

  MESSENGER.Info(
      sSource := MESSENGER.sDefaultSource,
      Category := 'MOTION',
      sMessage := 'Movement completed');

  MESSENGER.Warning(
      sSource := MESSENGER.sDefaultSource,
      Category := 'COMM',
      sMessage := 'Communication delayed');

  MESSENGER.Error(
      sSource := MESSENGER.sDefaultSource,
      Category := 'COMM',
      sMessage := 'Command rejected');
  ```

- Generated text:
  - `[ALPHA] [MOTION] Movement started` (Verbose).
  - `[ALPHA] [MOTION] Movement completed` (Info).
  - `[ALPHA] [COMM] Communication delayed` (Warning).
  - `[ALPHA] [COMM] Command rejected` (Error).
- Standard formatting generates `[Group] [Category] message`.
  - An empty category or category `UNIT` is omitted.
  - When the source does not match the configured default, the formatter strips the prefix through `MAIN.` if present and uses the first dot-separated segment as the group.
  - Already formatted text beginning with `[` is passed through unchanged.
  - Message and source lengths are bounded to 255 characters; the group is bounded to 80 characters and category to 32.
- Call messages on changes, accepted requests or completed actions, not unconditionally in the PLC cyclic body.
- Rising-edge example inside a method or cyclic FB (declare `bPreviousDone : BOOL` as persistent FB memory and `bDone` as the monitored signal):

  ```iecst
  IF bDone AND NOT bPreviousDone THEN
      MESSENGER.Info(
          sSource := MESSENGER.sDefaultSource,
          Category := 'PROCESS',
          sMessage := 'Sequence completed');
  END_IF
  bPreviousDone := bDone;
  ```

- API result:
  - `TRUE`: successful publication or a Verbose message intentionally suppressed by the trace switch.
  - `FALSE`: invalid source, unsupported severity or publication failure.
  - Never interpret this result as a device command result or recovery permission.
- The trace switch controls Verbose only (default `TRUE`):

  ```iecst
  COMMON.GVL_Messaging.COMMAND_TRACE := FALSE; // suppress Trace
  COMMON.GVL_Messaging.COMMAND_TRACE := TRUE;  // enable Trace
  ```

- Calling `Error()` or `Warning()` does **not** create an active PLC diagnostic, change the component state or initiate stopping/recovery.

## 4. Explicit tags – WriteTagged and FormatTags

- `WriteTagged()` allows up to three explicit tags. Use it for process, execution and scheduler messages that need a defined hierarchy.
- Exact method declaration:

  ```iecst
  METHOD PUBLIC WriteTagged : BOOL
  VAR_INPUT
      sSource   : STRING(255);
      sGroup    : STRING(80);
      Component : STRING(32) := '';
      Detail    : STRING(32) := '';
      Message   : STRING(255);
      Severity  : TcEventSeverity := TcEventSeverity.Info;
  END_VAR
  ```

- Standalone application example (call on an event, not every scan):

  ```iecst
  VAR
      LOG : CORE.FB_U_Messenger;
      bPublished : BOOL;
  END_VAR

  bPublished := LOG.WriteTagged(
      sSource := 'MAIN.PALLETIZE',
      sGroup := 'TASK',
      Component := 'PALLETIZE',
      Detail := 'ALPHA',
      Message := 'Completed',
      Severity := TcEventSeverity.Info);
  ```

- Output: `[TASK] [PALLETIZE] [ALPHA] Completed`.
- Empty optional `Component` and `Detail` tags are omitted.
- `FormatTags(sGroup, Component, Detail, Message) : STRING(255)` uses the same formatter without publishing.
- Example: format once and reuse the text:

  ```iecst
  sLine := LOG.FormatTags(
      sGroup := 'PROCESS',
      Component := 'DEMO',
      Message := 'Started');

  LOG.Info(sSource := 'MAIN.DEMO', sMessage := sLine);
  ```

- `WriteLog(sSource, Category, sMessage, Severity) : BOOL` is the central routine; Severity defaults to `TcEventSeverity.Info`.
- Runtime severity and event mapping:
  - `Trace` → `TcEventSeverity.Verbose` → `RuntimeTrace` (ID 1).
  - `Info` → `TcEventSeverity.Info` → `RuntimeInfo` (ID 2).
  - `Warning` → `TcEventSeverity.Warning` → `RuntimeWarning` (ID 3).
  - `Error` → `TcEventSeverity.Error` → `RuntimeError` (ID 4).
  - `WriteLog` / `WriteTagged` with `TcEventSeverity.Critical` → `RuntimeCritical` (ID 5).
  - These events belong to `TC_EVENTS.EventClass_RuntimeLog`; the publisher sends them using `FB_TcMessage` and `FB_TcSourceInfo`.

## 5. Report actual diagnostics

- Use component-level methods for conditions that need a retained diagnostic:
  - `ReportDiagnostic(nDiagnosticId, eSeverity, eCategory, nNativeErrorCode, sMessage)`.
  - `ReportDetailedDiagnostic(nDiagnosticId, eSeverity, eCategory, stNativeError, sMessage, nCauseSourceId, nCauseDiagnosticId)`.
  - `ReportFault(nDiagnosticId, sMessage)` for an explicit component lifecycle fault.
  - `ResolveDiagnostic(nDiagnosticId)` when the corresponding condition is no longer active.
  - `ResolveDetailedDiagnostic(nDiagnosticId, stNativeError)` when resolving a specific native error identity.
- Severity is the ROBITF enum `E_Severity`, not `TcEventSeverity`:
  - `Info` and `Warning`: active diagnostic without automatically requesting component fault processing.
  - `Error`: requests component fault processing unless the component's `OnRecoverableDiagnostic(nDiagnosticId)` override explicitly handles the case.
  - `Critical`: always sets the component fault flag.
- `ReportFault()` explicitly sets the fault flag, clears the lifecycle recovery acknowledgement and registers an Error with category `StateMachine`.
- The component lifecycle evaluates the fault and its current state; a diagnostic does not itself prove physical stopping. Native error reactions, motion authority, stop confirmation and recovery policies retain their existing responsibilities.
- Choose a stable diagnostic ID for the condition. Avoid collisions with IDs already used in that component.
- Categories defined by `E_MessageCategories`: `None`, `TimeoutFailure`, `MissingData`, `LostConnection`, `Undefined`, `NotImplemented`, `NotAllowed`, `ParentFailed`, `EXTERNAL`, `Positiv`, `StateMachine`, `HardwareFailure`, `ChildFailed`, `Safety`.
- Example: a non-blocking maintenance warning; use an observed condition to resolve it:

  ```iecst
  // Within a derived component, with bMaintenanceDue from real feedback.
  IF bMaintenanceDue THEN
      ReportDiagnostic(
          nDiagnosticId := 9101,
          eSeverity := E_Severity.Warning,
          eCategory := E_MessageCategories.HardwareFailure,
          nNativeErrorCode := 0,
          sMessage := 'Maintenance due');
  ELSE
      ResolveDiagnostic(nDiagnosticId := 9101);
  END_IF
  ```

- Repeated reporting of the same active diagnostic is deduplicated in the registry. The first activation and later resolution are logged, not every scan.
- Example: a newly detected internal failure requiring lifecycle fault processing:

  ```iecst
  IF bNewInternalFailure THEN
      ReportFault(
          nDiagnosticId := 9102,
          sMessage := 'Internal component processing failed');
  END_IF
  ```

- Do not manually clear the fault flag or bypass established recovery/stop checks.
- Example: retain the actual native controller code; the code here is illustrative, not a vendor error-code mapping:

  ```iecst
  VAR
      native : ST_NativeError;
  END_VAR

  native.bActive := TRUE;
  native.eSource := E_ErrorSource.Controller;
  native.nCode := nObservedControllerCode;
  native.nSubCode := 0;
  native.nChannel := 1;
  native.sDescription := 'Controller reported a fault';

  // Use for an already classified fault in a component.
  ReportDetailedDiagnostic(
      nDiagnosticId := 9103,
      eSeverity := E_Severity.Error,
      eCategory := E_MessageCategories.HardwareFailure,
      stNativeError := native,
      sMessage := native.sDescription,
      nCauseSourceId := 0,
      nCauseDiagnosticId := 0);
  ```

- To resolve that native diagnostic, pass the same native identity, after the real condition has cleared:

  ```iecst
  ResolveDetailedDiagnostic(
      nDiagnosticId := 9103,
      stNativeError := native);
  ```

- In communication adapters, use the existing native error observation/classification and recovery machinery (e.g. `ObserveNativeError` / `RegisterError` in the communication base) instead of replacing it with a bare `ReportFault` or runtime `Error()`.
- The `nCauseSourceId` and `nCauseDiagnosticId` fields can link a parent diagnostic to an originating child condition; use zero if there is no cause reference.

## 6. Diagnostic registry and lifetime

- Each messenger retains up to 16 `ST_DiagnosticEntry` records.
- A diagnostic key includes source ID, diagnostic ID, native source/code/subcode/channel and cause source/diagnostic IDs.
- The same active key is not registered twice. Reactivation creates a new `nDiagnosticInstanceId` and clears acknowledgement and resolution timestamps.
- `nOccurrences` increments for a new activation of a retained key; it is not a count of PLC scans and not permanent history.
- The messenger reuses inactive entries if capacity is full; active entries are not overwritten.
- If all slots are active or the activation ID range is exhausted, overflow latches and `HasActiveErrors()` reports true. Treat overflow as a diagnostic integrity problem.
- `ResolveDiagnostic` resolves matching source/diagnostic IDs; `ResolveDetailedDiagnostic` additionally matches native source/code/subcode/channel.
- Activation, resolution and acknowledgement have separate UTC Unix millisecond timestamps; zero denotes an unset timestamp.
- `GetDiagnostic(nIndex)` on a component returns an entry (one-based); invalid/out-of-range indices return an invalid entry.
- Read-only PLC example:

  ```iecst
  VAR
      diag : COMMON.ST_DiagnosticEntry;
      status : COMMON.ST_ComponentStatus;
      i : UINT;
  END_VAR

  status := COMPONENT.GetStatus();
  FOR i := 1 TO status.nDiagnosticCount DO
      diag := COMPONENT.GetDiagnostic(nIndex := i);
      IF diag.bValid AND diag.bActive THEN
          // Inspect diag.eSeverity, diag.sMessage, diag.nDiagnosticId.
      END_IF
  END_FOR
  ```

- `Clear()` on the messenger resolves retained entries and clears overflow; the component calls it after verified recovery.
- The registry is a bounded current/history snapshot, not a persistent event archive. Use the EventLogger for its configured logged-event history.
- An example lifecycle of one diagnostic:

  ```mermaid
  stateDiagram-v2
      [*] --> ActiveUnacknowledged: raise
      ActiveUnacknowledged --> ActiveAcknowledged: acknowledge
      ActiveUnacknowledged --> ResolvedUnacknowledged: condition clears
      ActiveAcknowledged --> ResolvedAcknowledged: condition clears
      ResolvedUnacknowledged --> ResolvedAcknowledged: acknowledge
      ResolvedAcknowledged --> ActiveUnacknowledged: condition recurs / new instance
      ResolvedUnacknowledged --> ActiveUnacknowledged: condition recurs / new instance
  ```

- Acknowledgement means the entry has been seen, not that the underlying cause is resolved or equipment can be restarted.
- Reset/Recover requests remain separate lifecycle operations; recovery must satisfy the existing component and physical feedback checks.

## 7. HMI diagnostics and acknowledgement

- Read `HMI_MESSENGER_S : ST_HMI_MESSENGER_S` from each component:
  - `aDiagnostics[1..16]`, `nDiagnosticCount`, `nActiveErrors`, `nActiveWarnings`, `nUnacknowledged`.
  - `bErrorActive`, `bWarningActive`, `bOverflow`.
  - `nRevision`, `nSessionHi`, `nSessionLo`.
  - `bLogPublicationFailed`, `bEventSourceInvalid`, `nLastLogFailure`.
  - `nLastAckRequestId`, `bLastAckAccepted`, for acknowledgement feedback.
  - `nMessageCount` is the legacy retained-entry count, not the number of ordinary EventLogger messages.
- Display entries with `bValid = TRUE`, then independently filter by active state, acknowledgement and severity.
- The component's HMI error flag also reflects the FAULTED lifecycle state, even if the retained active-error count is zero.
- For acknowledgement, write `HMI_MESSENGER_C : ST_HMI_MESSENGER_C` using a fresh status snapshot. Do not use the old index-based `HMI_COMPONENT_C` acknowledgement.
- Example mailbox write sequence (PLC-style pseudocode for the HMI/OPC UA client, not code to add to the component cyclic method):

  ```iecst
  // snapshot: latest HMI_MESSENGER_S
  // selected: a valid selected diagnostic entry in that snapshot
  // request ID: fresh, strictly greater than snapshot.nLastAckRequestId
  COMPONENT.HMI_MESSENGER_C.nRequestId := nNewAckRequestId;
  COMPONENT.HMI_MESSENGER_C.nComponentId := 100; // actual target component ID
  COMPONENT.HMI_MESSENGER_C.nDiagnosticInstanceId := selected.nDiagnosticInstanceId;
  COMPONENT.HMI_MESSENGER_C.nDiagnosticRevision := snapshot.nRevision;
  COMPONENT.HMI_MESSENGER_C.nSessionHi := snapshot.nSessionHi;
  COMPONENT.HMI_MESSENGER_C.nSessionLo := snapshot.nSessionLo;
  COMPONENT.HMI_MESSENGER_C.bAcknowledge := TRUE; // write trigger last
  ```

- The PLC consumes the trigger and accepts only a new request number with matching component ID, instance ID, revision and session, and permitted HMI control.
- HMI control requires a valid setup/settings, `bHmiControlEnabled = TRUE`, a nonzero `nHmiCallerId`, and compatible executable ownership where applicable.
- Wait until the returned `nLastAckRequestId` equals the request ID, then read `bLastAckAccepted`. For a rejected request, obtain a fresh snapshot and reselect the intended diagnostic. Do not replay a stale snapshot.
- Direct PLC code can use `AcknowledgeDiagnostic(nIndex)`; index-based acknowledgement is unsuitable for a remote HMI because registry slots can be reused.
- Ordinary logs appear in the TwinCAT EventLogger rather than in the 16-entry HMI diagnostic array.

## 8. Integration and deployment

- Existing automatic logging is centralized in the base component and concrete relevant methods:
  - Lifecycle transitions, execution acceptance, sequence advance and execution outcome.
  - Communication connection changes.
  - Motion ownership acquisition/release and accepted motion commands.
  - Native adapter request publication.
  - Diagnostic activation, resolution, acknowledgement and registry overflow.
- The Library Creator project references `Events.tmc` in SYSTEM → Type System. Keep the matching event catalog in the consuming TwinCAT application system configuration as well.
- The projects use `Tc3_EventLogger` and relevant TwinCAT libraries; the application must resolve the library dependencies and event types.
- Regenerate the event definitions in TwinCAT as required, build the updated PLC projects and export the updated library files before consuming them in another application. Older exported library binaries may not include the latest source implementation.
- In TwinCAT Logged Events, select the relevant severities (including Verbose to see Trace).
- Inspect `bLogPublicationFailed`, `hrLastLogPublicationFailure`, `hrLastEventLogger` and `bEventSourceInvalid` when log messages are missing.
  - EventLogger publication failure is sticky diagnostic information about the logging channel, not itself a component fault or motion interlock.
  - Do not use EventLogger availability, acknowledgement or a log severity alone as proof of controller readiness or physical safety.

## 9. Quick selection guide

- Successful action or state change → `Info()`.
- Development/command trace → `Trace()`.
- One-time non-blocking observation → `Warning()`.
- One-time failure record without changing lifecycle → `Error()`.
- Explicit textual hierarchy → `WriteTagged()`.
- Persistent condition with severity and category → `ReportDiagnostic()`.
- Persistent native controller/drive/communication condition → existing native error handling and `ReportDetailedDiagnostic()`.
- Internal failure that must enter component fault processing → `ReportFault()`.
- Condition cleared with valid evidence → `ResolveDiagnostic()` or `ResolveDetailedDiagnostic()`.
- Operator has seen an entry → HMI acknowledgement mailbox.
- Reset, recovery and restart → dedicated component lifecycle request methods, never a logging or acknowledgement call.
