- **ROBITF V2 — Cell Management**
  - Last edited: 2026-12-17
  - Scope: CELL PLC library, its application integration and HMI interface.
  - Implementation status: initial CELL source files exist locally; project metadata, library references, application integration and HMI UserControls remain to be added.
  - This document distinguishes the implemented cell-level behavior from pending cross-library integration.

- **1. Purpose and architecture**
  - CELL is the highest-level coordinator for the devices and processes of a cell.
  - Replaces reusable coordination logic previously spread across V1 MAIN, SETUP and PRG_BACKGROUND_ROBOTINTERFACE.
  - Instantiate the concrete `FB_1_Cell EXTENDS FB_0_Component` directly in the APPLICATION; no application-specific derived cell is required.
  - Devices and processes are declared, configured and cyclically executed externally by the application.
  - CELL uses their existing interfaces; it does not instantiate or execute their function blocks.
  - Each device remains responsible for its internal features; each process remains responsible for its procedures, skills, commands and resources.
  - Keep the implementation minimal: one cell FB with logically grouped methods, no separate operator manager, no process scheduler and no additional execution hierarchy.
  - Architecture:

    ```mermaid
    flowchart TD
        A[APPLICATION] --> C[FB_1_Cell]
        A --> D[Device instances]
        A --> P[Process instances]
        B[FB_0_Component] -. inheritance .-> C
        C <-->|I_Component| D
        C <-->|I_Process| P
        P --> E[Procedures / Skills / Commands]
        E --> D
        H[HMI] <-->|Status and requests| C
    ```

- **2. Source structure**
  - `CELL/DUT/`
    - `E_CellMode.TcDUT`: global operating modes.
    - `E_CellState.TcDUT`: aggregated cell states.
    - `ST_Settings_Cell.TcDUT`: inherited and cell-specific settings.
    - `ST_CellDeviceRegistration.TcDUT`: device interface, identity and participation settings.
    - `ST_CellProcessRegistration.TcDUT`: process interface and identity.
    - `ST_HMI_CELL_S.TcDUT`, `ST_HMI_CELL_C.TcDUT`, `ST_HMI_CELL_ENTRY.TcDUT`: HMI structures.
  - `CELL/GVL/GVL_CELL.TcGVL`
    - Qualified constants: `cMaxDevices = 32`, `cMaxProcesses = 16`.
    - `cRequestIdBase = 16#C0000000`: reserved range for cell-generated request IDs; application integration must coordinate this range with other callers.
  - `CELL/POU/FB_1_Cell.TcPOU`
    - 01_Configuration: inherited settings binding.
    - 02_Registration: device and process registration.
    - 03_Control: mode, speed, selection and global requests.
    - 04_Execution: request generation and forwarding.
    - 05_Status: polling and aggregated cell status.
    - 06_HMI: mailbox and inherited HMI integration.
    - 07_Lifecycle: cyclic coordination.
  - COMMON and EXECUTION are not modified by the initial CELL implementation.

- **3. Settings and application setup**
  - `ST_Settings_Cell EXTENDS ST_Settings_Base`.
  - Cell-specific settings:
    - `bEnabled := TRUE`.
    - `eDefaultMode := E_CellMode.None`.
    - `lrDefaultSpeedOverride := 100.0`.
  - Configure inherited settings, including `bAutoConfigure` and HMI control permissions, using the existing base settings concept.
  - Assign only `SET_CELL`; `BindSettings()` derives `SET_B` internally and invokes the inherited binding.
  - Default mode and speed initialize when the cell first processes a valid cycle; subsequent runtime changes do not overwrite those configured defaults.
  - Example initialization excerpt (not a complete APPLICATION):

    ```iecst
    VAR
        CELL     : FB_1_Cell;
        SET_CELL : ST_Settings_Cell;
    END_VAR

    SET_CELL.bAutoConfigure := TRUE;
    SET_CELL.bEnabled := TRUE;
    SET_CELL.eDefaultMode := E_CellMode.None;
    SET_CELL.lrDefaultSpeedOverride := 100.0;
    CELL.SET_CELL := ADR(SET_CELL);
    ```

  - Set up the cell, devices and processes using their existing `Setup(ST_SetupContext)` methods and unique nonzero component identities.
  - Register already identified devices and processes before the first valid cell cycle.
  - Supply current application motion feedback via `CELL.bMotionFeedbackValid` and `CELL.bMotionActive`; unknown or stale feedback must not be represented as valid stationary feedback.
  - Invoke `CELL.Cyclic(stContext := stCellCycle)` once per valid application cycle.
    - The context must contain a nonzero, new cycle ID, the cell component ID as host ID and a positive cycle time.
    - The inherited component lifecycle is invoked first.
    - Registered components remain cyclically executed by their own application cycle owners.
    - Registration is sealed on the first valid cycle.

- **4. Registration**
  - `RegisterDevice(ipDevice : I_Component, bRequired : BOOL := TRUE, bGlobalStop : BOOL := TRUE) : BOOL`.
    - Required devices contribute to global readiness and required-device error escalation.
    - Optional devices remain visible in the overview without automatically blocking cell readiness on their own.
    - `bGlobalStop` selects participation in device-level global operational stop requests.
  - `RegisterProcess(ipProcess : I_Process) : BOOL`.
    - Processes are registered independently of their internal execution hierarchy.
    - Both registration methods reject null references, zero component IDs, duplicate identities and capacity overflow.
  - The application checks the Boolean registration results.
  - Registration example after existing component setup and before cyclic execution:

    ```iecst
    CELL.RegisterDevice(ipDevice := ROBOT_A);
    CELL.RegisterDevice(ipDevice := CAMERA_A, bRequired := FALSE);
    CELL.RegisterProcess(ipProcess := PROCESS_A);
    CELL.RegisterProcess(ipProcess := PROCESS_B);
    ```

- **5. Global operating mode**
  - `E_CellMode.None`: initial/no operating mode; no process start.
  - `E_CellMode.Manual`: intended for manual device actions; no process start through CELL.
  - `E_CellMode.Automatic`: selected process may be started if all cell and execution prerequisites are satisfied.
  - No separate Service mode, per-device mode selection or mixed-mode management.
  - `SetMode(eMode)` changes the global mode; `eModeActive` exposes the active mode to application integration.
  - During active execution, a pending start, active stop, motion or unknown motion status, a mode change is deferred and a global operational stop requested.
  - The pending mode is applied after the stop coordination has settled and valid aggregate feedback reports no motion.
  - A mode change never automatically starts a process.
  - Device-level enforcement of manual/automatic permissions is pending integration; the current cell output alone does not enforce those device permissions.

- **6. Global speed override**
  - `SetSpeedOverride(lrValue)` accepts values from 0 to 100 percent.
  - `lrSpeedOverride` exposes the runtime cell-wide operational speed override.
  - `GetEffectiveSpeedOverride(lrDeviceOverride, lrExecutionOverride := 100.0)` returns the minimum of the cell, device and execution overrides; invalid inputs return zero.
  - Example:

    ```text
    Cell override       80%
    Device override    100%
    Execution override  60%
    Effective override  60%
    ```

  - Local device and execution settings remain independent; the cell does not overwrite them.
  - The application must propagate the effective limit to the motion devices until a shared device interface is introduced.
  - The override is not a safety-rated speed limit.

- **7. Global process selection and execution**
  - Exactly one selected process at a time; registration order defines the one-based process selection index.
  - `SelectProcess(nIndex)`: zero clears selection; indices outside the registered range are rejected.
  - No selection changes during active execution, pending start, stopping, resetting or pending mode change.
  - Selection does not start a process; on completion the process remains selected.
  - `RequestStart()` is separate from selection and is accepted only when:
    - The cell is configured, enabled and in its inherited READY state.
    - The global mode is Automatic.
    - A process is selected, ready and no process is active.
    - Required devices are ready, and no applicable errors, reset, stop latch or mode transition blocks starting.
    - Current aggregate motion feedback is valid and reports no motion.
  - CELL delegates execution to the existing `I_Process` interface:
    - First submit `Start(ST_Request)` to enable the selected process.
    - Wait for a successful, completed request result.
    - Submit `Execute(ST_Request)` with a new execution ID.
    - Retain the active process index and execution ID for correlation.
    - Reject or cancel pending launch if cell prerequisites are lost.
  - Parallel execution within a process remains possible; the existing Execution layer controls it.
  - Resource management remains in Execution.
  - No queue, scheduling or automatic process switching.
  - CELL limits starts through its own control path and detects unexpectedly active/mismatched processes, requesting a stop. Preventing direct external process execution before it occurs still requires Execution/application integration.
  - Start flow:

    ```mermaid
    flowchart TD
        A[Explicit global process selection] --> B[Explicit RequestStart]
        B --> C{Cell and process ready?}
        C -->|No| R[Reject start]
        C -->|Yes| D[Process.Start request]
        D --> E{Successful completed result?}
        E -->|No| F[Wait while pending or end launch on failure]
        E -->|Yes| G[Process.Execute request with execution ID]
        G --> H{Accepted?}
        H -->|Yes| I[Track one active process]
        H -->|No| R
        I --> J[Process completes; selection retained]
    ```

- **8. Global control requests**
  - Application code calls the CELL methods; HMI requests enter the same methods through the cell mailbox.
  - `RequestStart()`: selected process only.
  - `RequestPause()`: active executing process; delegates `Pause` with its execution ID.
  - `RequestContinue()`: active paused process; delegates `Resume` only when the process reports resume permission and global conditions permit it.
  - `RequestStop()`: cancels pending start/pause/resume requests, latches global stop, submits operational stop to active processes and devices participating in global stop.
    - Uses existing component/process interfaces, not individual skills or device-specific implementations.
    - Tracks requested targets and waits until active processes are inactive, participating device lifecycle states have settled, and valid aggregate motion feedback reports no motion.
    - A faulted or unavailable device lifecycle state alone is not evidence of standstill.
    - Stop rejection is reported; an explicit new stop request can retry rejected requests.
    - New process starts remain inhibited by the stop latch until explicit reset.
  - `RequestReset()`: evaluates all registered devices and processes; the current implementation submits Reset to components in STOPPED or FAULTED states, as permitted by their existing lifecycle API.
    - Accepted only when no process or start phase is active, no stop or mode transition is pending, and valid motion feedback reports no motion.
    - Waits for correlated reset results; clears the cell stop latch on successful completion.
    - Individual components retain responsibility for recovery, revalidation and fault clearing.
    - The existing explicit Recover phase is not automatically executed by CELL.
    - Reset never starts the selected process.
  - Method Boolean return values represent request acceptance/queuing at cell level, not completion of device or process actions.

- **9. Error handling and status escalation**
  - No separate cell error class or replacement error handler.
  - Device diagnostics, execution status, request receipts and existing `FB_U_Messenger` are reused.
  - Required-device error or lost required readiness during process execution: request global operational stop.
  - Active process recovery requirement, failure, mismatch or unexpected activation: request global operational stop.
  - Optional-device errors and warnings: visible in the device overview; the active process still handles its own dependencies and resources.
  - Cell-specific messages are emitted for cell-level events such as rejected process start and global stop request; component diagnostics remain at their sources.
  - Status and request flow:

    ```mermaid
    flowchart TD
        A[Device status and diagnostics] --> C[CELL aggregate status]
        B[Process execution status and result] --> C
        C --> D{Global reaction required?}
        D -->|No| E[Update status / inhibit start if needed]
        D -->|Yes| F[Global operational stop]
        F --> G[Active process Stop]
        F --> H[Participating device Stop]
        G --> I[Monitor lifecycle and application feedback]
        H --> I
        I --> J[Explicit reset and component recovery]
    ```

  - CELL is standard operational coordination, not a safety controller.
  - Physical emergency stop, protective stop, enabling and safety-rated interlock functions remain independent of this standard-control design.
  - Physical pendant and operator-source management are intentionally deferred.

- **10. Aggregated state and HMI**
  - `E_CellState`: `Initializing`, `NotReady`, `Ready`, `Running`, `Stopping`, `Stopped`, `Error`.
  - State is an aggregate presentation, not a second process state machine.
  - Current state priority: initialization, stopping, error, stopped latch, active/pending process, ready, not ready.
  - Separate flags preserve simultaneous conditions, including `bRunning`, `bPaused`, `bError`, `bWarning`, `bMotionActive` and `bMotionFeedbackValid`.
  - `HMI_CELL_S : ST_HMI_CELL_S`
    - Active global mode, cell state, speed and operation flags.
    - Start/reset/mode-change permission indicators and start inhibit reason.
    - Registered device/process counts and selected process index/name.
    - `aDevices`, `aProcesses` arrays of `ST_HMI_CELL_ENTRY` with identity, name, relevance, readiness, activity, warning and error.
    - Last HMI request ID, cell-level acceptance and most recent forwarded process request receipt.
  - `HMI_CELL_C : ST_HMI_CELL_C`
    - Monotonically increasing nonzero `nRequestId`.
    - One command flag per request: start, stop, reset, pause, continue, apply mode, apply speed or select process.
    - Requested mode, speed and process index are separate payload values; the respective apply/select flag is required.
    - The PLC consumes/clears command flags, checks HMI permission and rejects repeated/older IDs.
    - If multiple flags are submitted, the implementation gives priority to Stop, Reset, ApplyMode, SelectProcess, ApplySpeed, Pause, Continue, Start, in that order.
    - Inherited component lifecycle HMI controls are disabled for CELL; use the cell mailbox for the global commands.
  - Proposed HMI UserControls (not implemented in the local CELL sources):
    - `UC_CellControl`: global mode, speed, start, stop, reset, pause and continue.
    - `UC_CellDevices`: dynamic registered device overview.
    - `UC_CellProcesses`: global process selection and status.
    - Reuse existing global HMI style and the detailed HMI structures of each registered component.
  - HMI communication:

    ```mermaid
    flowchart LR
        H[Cell UserControls] -->|HMI_CELL_C| C[FB_1_Cell]
        C -->|HMI_CELL_S| H
        C <-->|I_Component| D[Devices]
        C <-->|I_Process| P[Processes]
    ```

- **11. Remaining integration**
  - Import the local CELL DUT, GVL and POU files into the TwinCAT solution with the required project metadata and library references.
  - Reconcile against the final COMMON and EXECUTION interfaces; neither project has been modified for the CELL draft.
  - Connect application motion evidence and propagate global mode/effective speed to each relevant device.
  - Enforce single-process authorization against direct execution paths outside CELL and integrate reserved request IDs with other callers.
  - Complete global operational stop/reset and explicit recovery integration for actual device and process implementations.
  - Implement and bind the three HMI UserControls.
  - No operator source management or physical pendant integration in this phase.
  - Current status: local source implementation, not compiled or tested; not ready for machine operation without the remaining integration and validation.
