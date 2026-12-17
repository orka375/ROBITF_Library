- **ROBITF V2 — Execution user guide**
  - Date: 2026-12-17.
  - Scope: implemented source contract for commands, skills, procedures, processes, resource ownership, execution control and failure handling.
  - Status: source implementation; no TwinCAT build, PLC download, hardware test or commissioning verification has been performed.
  - Use the new V2 API described here for new code. Existing operation, standard skill and legacy executable classes are retained for compatibility and are not yet migrated.
  - Standalone teaching examples (not registered in the PLC project, not intended to compile as supplied):
    - [PickAt skill](2026-12-17_Example_Skill_PickAt.st).
    - [LoadMachine procedure](2026-12-17_Example_Procedure_LoadMachine.st).
  - The conceptual documents in this folder provide design history. Where those documents differ, this guide records the current implemented contract.

- **1. Architecture — the minimum the user needs**
  - A command belongs to its device. Do not instantiate a separate operation FB merely to call a motion, gripper, IO or camera command.
  - A skill, procedure or process is a user-written FB inheriting the appropriate sequence base class.
  - All three sequence classes inherit the same runtime and do not add mandatory patterns or extra state machines.
  - The component lifecycle (configuration, ready, executing, stopping, faulted) is distinct from the individual execution state (accepted, executing, paused, failed, etc.).
  - A component must already be commissioned, configured, enabled and in the required component state before it can accept execution work.
  - Each physical device and each executable FB must have a unique, configured component identity and be serviced cyclically by its normal host. Do not call a child cyclic method twice or manually call its protected execution hook.
  - The application provides real dependencies, parameters, interlocks, device evidence and recovery decisions. The framework manages request identities, timing, state, registered children and resource ownership.
  - The application decides the content of a skill. A sequence child may be a command, skill, procedure or another process when appropriate; no mandatory intermediate layer.
  - Diagram:
    ```mermaid
    flowchart TD
      C[FB_0_Component] --> X[FB_E1_Executable]
      X --> S[FB_E2_Sequence]
      S --> SK[FB_E3_Skill]
      S --> PR[FB_E3_Procedure]
      S --> P[FB_E3_Process]
      SK --> A[Application skill]
      PR --> B[Application procedure]
      P --> D[Application process]
      A --> M[Device command]
      B --> A
      D --> B
      M -. implements .-> I[I_ExecutionControl]
      X -. implements .-> I
    ```

- **2. Setting up the FB in the application**
  - Declare a concrete FB instance, its settings instance (e.g. `ST_Settings_Executable`), and the device or child dependencies that the concrete FB exposes.
  - Set `SET_E := ADR(settings)` on the executable; the base distributes inherited settings internally.
  - Configure and register the component using the existing component lifecycle and its unique component ID; assign the dependencies before requesting execution.
  - Configure the execution timeouts through `settings.EXECUTION`: `tAcceptanceTimeout`, `tExecutionTimeout`, `tPauseTimeout`, `tResumeTimeout`, `tAbortTimeout`. Zero disables the corresponding configured timeout where checked.
  - Device command timeouts are device-specific: motion uses `SET_MD^.COMMAND`; gripper uses applied tool actuation timeout; camera uses its response timeout and communication handler's native timeouts.
  - Fill application-specific parameters before starting. The concrete executable should snapshot them in `OnAcceptParameters()`; do not change active application values or dependency bindings during a run.
  - Do not call StartExecution or any command repeatedly in every scan. Call once on a new request event; poll status using its accepted execution ID.

- **3. How the external caller starts and controls work**
  - To initiate a skill, procedure or process, use `I_ExecutableV2.StartExecution(stRequest)`.
  - For a command, use a device's command-family interface. It returns the same `ST_ExecutionReceipt`.
  - The root application creates `ST_ExecutionRequest` with these values:
    - `nCallerId`: non-zero configured caller identity.
    - `nRequestId`: non-zero fresh, increasing request ID for that caller. Use one allocator for start and control requests; do not reset it for each step or each new run.
    - `nCallerExecutionId := 0` and `nContextId := 0` for a root start. For a nested call, the framework's `NewRequest()` fills the actual parent execution and context IDs.
  - Read the receipt immediately: `bAccepted = TRUE` and non-zero `nExecutionId` means the execution has been accepted, not that it has successfully completed. Save the ID. Rejection returns an error and no newly assigned execution ID.
  - On every scan where status is needed, call `GetExecutionControlStatus(nExecutionId)`; always check `bValid` and the returned ID. Unknown or expired IDs are not successful executions.
  - To pause, resume or abort, send `Control(stRequest)` once with a new request ID, the original caller identity, original caller execution/context (root uses zero), the original target `nExecutionId`, and `eControl := E_ExecutionControl.PAUSE / RESUME / ABORT`.
  - Check `bCanPause`, `bCanResume` and `bCanAbort` before requesting, but a capability indication is not a guarantee that a later request will be accepted.
  - The control receipt confirms acceptance of the control request, not actual physical pause, resume or abort. Continue polling the same execution ID.
  - On terminal status, obtain the immutable retained outcome with `GetExecutionResultById(nExecutionId)`. Use `eFinalState` and `stError`; do not treat ABORTED or FAILED as success.
  - Duplicate request IDs can replay retained receipts; they must not launch a second physical action. The live request history is bounded (typically 64 receipts, 32 caller slots, 16 terminal results); old IDs are rejected rather than replayed. These are not persistent IDs across PLC restart.
  - Example root invocation (illustrative, executed only on request edges):
    ```iecst
    nNextRequest := nNextRequest + 1;
    req.nRequestId := nNextRequest;
    req.nCallerId := nApplicationId;
    req.nCallerExecutionId := 0;
    req.nContextId := 0;
    receipt := PICK.StartExecution(req);
    IF receipt.bAccepted THEN nPickId := receipt.nExecutionId; END_IF

    // Later scans:
    status := PICK.GetExecutionControlStatus(nPickId);

    // On a pause event, if permitted:
    nNextRequest := nNextRequest + 1;
    ctrl.nRequestId := nNextRequest;
    ctrl.nCallerId := nApplicationId;
    ctrl.nCallerExecutionId := 0;
    ctrl.nContextId := 0;
    ctrl.nExecutionId := nPickId;
    ctrl.eControl := E_ExecutionControl.PAUSE;
    receipt := PICK.Control(ctrl);
    ```
  - Normal state flow:
    ```mermaid
    stateDiagram-v2
      [*] --> ACCEPTED
      ACCEPTED --> EXECUTING
      EXECUTING --> PAUSING
      PAUSING --> PAUSED
      PAUSED --> RESUMING
      RESUMING --> EXECUTING
      EXECUTING --> COMPLETED
      EXECUTING --> RECOVERING
      PAUSED --> RECOVERING
      RECOVERING --> EXECUTING
      EXECUTING --> ABORTING
      PAUSED --> ABORTING
      ABORTING --> ABORTED
      EXECUTING --> FAILING
      PAUSING --> FAILING
      RECOVERING --> FAILING
      FAILING --> FAILED
    ```
  - REJECTED describes a start attempt that was not accepted; it is not the state of an already active execution. A rejected control request does not itself create a new execution.
  - A terminal execution cannot be restarted or resumed by its old ID. Submit a new start request; a restart within a still-active parent gets a fresh child execution ID.

- **4. Which command methods to use**
  - Motion: use `I_MotionCommands.MoveL(stRequest, Param, nMotionToken)`, `MoveJ(...)`, or `SubmitExecutionCommand(eCommand, stRequest, Param, nMotionToken)`.
    - Generic submission supports MoveL, MoveJ, MoveLRelativ, MoveJRelativ, MoveJJoints, Homing, MoveToHomePosition and MoveToSafePosition, subject to adapter support.
    - Use `nMotionToken := 0` for V2 managed resource ownership. A matching pre-existing legacy motion lease can be supplied explicitly when needed.
    - `ST_CommandParam`: `stTarget` for absolute Cartesian motion, `stPose` and `stTarget.ref_frame` for relative motion, `stJoints` and optional joint-relative `bValue` for MoveJJoints; velocity/acceleration/deceleration/jerk fields where relevant. Zero velocity/acceleration can select configured device defaults where supported. Unused fields are ignored.
    - `bUseJoints` reference hints for Cartesian motion are not supported by the current adapter contract.
    - `ValidateExecutionCommand(eCommand, stRequest, Param, nMotionToken)` is a concrete motion-device method for read-only preflight. It does not consume a request ID, reserve the device, or ensure later acceptance. Full native authorization happens at dispatch.
  - Gripper: use `I_GripperCommands.GripCommand(stRequest)` and `ReleaseCommand(stRequest)`. Successful completion uses the device's valid grip/release, stopped and adapter completion evidence; independent object-presence verification, if needed, is the user's responsibility.
  - IO: use `I_IOCommands.SetDOCommand(stRequest, Param, nMotionToken)` and `ReadDICommand(...)`. Set `Param.nPin`, and `Param.bValue` for writes. The command uses the motion device's shared command channel and resource; the adapter determines supported pins. Read the retained `ST_CommandResult.bValue` through `GetIOExecutionResult(nExecutionId)` only after successful completion and a valid result. Output-command acknowledgement is not independent physical readback.
  - Camera: use `I_CameraCommands.MeasureCommand(stRequest, Param)`, `SwitchSceneCommand(stRequest, Param)`, or `TakePictureCommand(stRequest)`. Set `Param.nValue` to the scene number for SwitchScene (Baumer adapter currently accepts 1–255). Query `GetCameraExecutionResponse(nExecutionId)` after successful Measure; validate the response. Picture capture requires a concrete implementation of `HW_TakePicture()` and `HW_CaptureComplete()`; the default device does not implement capture.
  - Each command accepts a request once; internally it snapshots resolved settings, calls the device adapter, tracks acceptance and completion, and stores status plus result. No additional command FB is required.
  - A device can reject unsupported commands, invalid settings, unavailable or inhibited resources, invalid caller/context or missing device evidence. Do not force a new command after rejection.

- **5. Resource management — automatic or reserved across commands**
  - Basic option: use commands with managed ownership (`nMotionToken := 0`). If the resource is free, the device acquires a temporary grant associated with this caller/context, then releases it only after confirmed termination.
  - For a skill requiring exclusive use across multiple commands, override `OnDefineResources()` and call `RequireResource(RESOURCE)` with each `I_Resource` dependency.
  - The framework acquires required resources as a group before `OnStart()`, in deterministic resource-ID order, and fails the execution when the group cannot be obtained. No automatic waiting queue is implemented. Up to 16 declared resources per executable.
  - Pass the same configured device as its command interface and resource interface, e.g. ROBOT and ROBOT_RESOURCE; identity must match.
  - When the skill calls device commands with `NewRequest()`, the inherited caller execution/context identifies the held grant. The device does not release the caller's longer-lived reservation on each command completion.
  - The parent retains ownership during pause and recovery. Resource release occurs only after child execution termination and actual native release confirmation; unknown outcomes intentionally retain ownership.
  - For a procedure or process that needs to hold a resource across child skills, declare the resource at the parent, then delegate it to a registered child before that child's next cyclic acceptance.
    - Submit child using `NewRequest()`, then `RegisterExecution(child, receipt, childComponentId)`; on acceptance, call `DelegateExecutionResource(resource, child, receipt.nExecutionId)`.
    - If delegation fails, call `Fail('...')` and allow the framework to terminate the already registered child. Do not let it acquire or actuate unowned resources.
    - The child uses `RequireResource()` normally. The resource can only grant one leaf authority at a time; do not delegate the same exclusive resource to parallel children.
    - Tracked grants are reconciled after child termination; lower-level `GetResourceGrant`, `DelegateResourceTo` and `RevokeResourceFrom` exist for advanced manually managed cases. Do not revoke a grant while child work is active.
  - The simpler default procedure example reserves no device at procedure level; each child acquires the resources it actually needs. This avoids unnecessary parent-level exclusivity.
  - Robot-output gripper adapters still require their commissioned robot binding, existing motion token and fresh native command-ID source. The V2 gripper interface does not yet allocate that separate robot-adapter lease for them.
  - Never manually release a device reservation merely because a timeout expired. Confirm native termination and resource release first.

- **6. How to write a Skill / Procedure / Process**
  - Declare a function block `EXTENDS FB_E3_Skill`, `FB_E3_Procedure` or `FB_E3_Process`.
  - Define your own `VAR_INPUT` (parameters, interfaces) and `VAR` (snapshots, execution IDs, application state). No fixed parameter layout or step enum is required.
  - Override these protected methods as needed:
    - `OnValidateExecution() : BOOL`: reject invalid dependencies or parameter values before acceptance. Must not start activity.
    - `OnAcceptParameters() : BOOL`: copy all active inputs and interfaces into private variables. Return FALSE to reject. Must not actuate.
    - `OnDefineResources()`: optional, declare resource interfaces using `RequireResource()`. Do not submit children here.
    - `OnStart() : BOOL`: initialize local variables and select the initial step using `SetStep()`; runs after resources are acquired. No child submission from this hook, since the state is still ACCEPTED.
    - `OnExecute()`: required application logic; the base invokes it only while execution is permitted to advance. A CASE on `GetStep()` is a convenient pattern, not mandatory.
    - `OnExecutionFinished(stResult)`: optional result bookkeeping; do not start a new execution from this callback.
  - Common step helpers:
    - `GetStep()`: current DINT step. `SetStep(nStep, sStepName)`: request transition; returns FALSE if previous work is unresolved. A normal transition resets attempt to 1 and step timer.
    - `IsFirstScan()`: TRUE once on entry or deliberate restart; not reasserted by ordinary resume. Use it to submit work once. A new step executes its first scan on a subsequent lifecycle scan.
    - `GetStepTime()`: active step elapsed time; ordinary pause retains it. Use explicit application timeouts for checks, not as evidence of hardware completion.
    - `GetAttempt()`: attempt count for the current step. `SaveCheckpoint(nStep)`: mark a developer-approved restart entry, not a snapshot of physical state.
    - `GetSequenceContext()`: public diagnostic step/name/previous step/checkpoint/first-scan/attempt/time information.
    - `Complete()`: request successful completion only after all registered executions are resolved and resource delegation returned. `Fail(sReason)`: initiate failure cleanup.
  - Submit each subordinate exactly once:
    - Call `CanSubmitChild()` before obtaining an ID if your logic can be conditional.
    - Call `NewRequest()` and use the returned request immediately to submit the actual command or child `StartExecution()`. Do not call it twice without registering the first receipt. A zero request ID means no submission permitted.
    - Call `RegisterExecution(Execution, stReceipt, nComponentId := 0)` in the same scan even if the receipt is rejected; false means the request was not accepted/registered successfully. The component ID is optional except where delegated grants are tracked.
    - A rejection is passed to the failure handler; return from the current application scan rather than send additional work after a rejected receipt.
    - Preserve receipt execution IDs in private variables for the current step.
    - `WaitForExecution(Execution, nExecutionId)` returns TRUE only on confirmed COMPLETED, not on failed/aborted/rejected outcomes.
    - `GetRegisteredExecutionStatus` reads the cached state for that child, including unsuccessful outcomes. The framework polls registered work cyclically.
    - `GetActiveExecutionCount()`, `AnyExecutionFailed()`, `AllExecutionsCompleted()` and `WaitForAll()` are optional helpers. The last two require a non-empty successful set; `AllExecutionsResolved()` also allows explicitly handled unsuccessful children and an empty set.
    - Unregistered submissions are not safe: an allocated request without a receipt registered in its submission scan causes failure and retains unresolved ownership until a safe resolution is established.
  - Two supported patterns:
    - Sequential: one command or child per step, wait for success, then transition.
    - Parallel: submit and register multiple independent children in one step, use `WaitForAll()` or individual wait methods. Each child has independent IDs and result, and must own independent resources. Do not proceed merely because one child succeeds.
    - No background jobs, wait-any groups or scheduler in the initial implementation. Maximum 16 registered child entries per step.
  - Diagram:
    ```mermaid
    flowchart TD
      E[Enter step] --> F{First scan?}
      F -->|Yes| N[NewRequest]
      N --> C[Submit child]
      C --> R[Register receipt]
      R --> W[Poll registered child]
      F -->|No| W
      W -->|Executing or paused| W
      W -->|Completed| T[SetStep or Complete]
      W -->|Unsuccessful| H[Failure reaction]
    ```

- **7. Pause, resume, abort and recovery**
  - The application sends the control to the parent. It does not need to issue separate control requests to every registered child; the sequence layer propagates control to eligible active children and waits for confirmed outcomes.
  - A paused sequence retains its active step, child identities, variables, time and resource ownership. A completed child is not resubmitted on resume.
  - Pause requests are immediate, but the actual PAUSED state is only reached after remaining active children are paused or settled. Atomic commands that cannot pause may finish first. Parent may time out and enter FAILING if confirmation remains unavailable.
  - Motion supports pause for absolute MoveL/MoveJ. The native implementation requests a correlated functional stop and confirms standstill; resume may require explicit replan approval using `I_MotionCommands.AuthorizeCommandResume(nExecutionId, nCallerId, nNativeCommandId)`. Only authorize after user-validated path, part and process conditions. Public execution ID remains unchanged; an approved native replan may use a new native ID. Relative motion is not automatically resumable.
  - Gripper pause/resume not supported during actuation; abort only before device actuation begins. In-flight gripper, IO and camera commands have no confirmed command-level cancellation path in the current interfaces. The sequence waits for terminal evidence rather than reports fictional interruption. Device or communication faults may still trigger their existing stop/recovery machinery.
  - Functional execution controls are not safety-rated stopping or a safety reset.
  - `OnCheckContinuation() : E_ContinuationMode` is an optional decision hook. The default continues the same interrupted step if no unhandled unsuccessful child exists and child continuation is permitted. The application can choose:
    - CONTINUE_EXECUTION: retain step and child IDs.
    - RESTART_STEP: replay the same step after terminating outstanding work.
    - RESTART_CHECKPOINT: replay an explicitly saved checkpoint after application validation.
    - RECOVERY_REQUIRED: select a dedicated application recovery step.
    - NOT_POSSIBLE: reject resume.
  - Do not assume repeating physical work is safe. For restart or recovery, explicitly override one of `CanRestartStep()`, `CanRestartCheckpoint()`, `CanRecoverSequence()` and return TRUE only with the required application evidence. Defaults deny these actions. Maximum three restart/recovery attempts per execution; same-step restart increments attempt and reasserts first scan.
  - `OnRecoverSequence() : BOOL` is the recovery hook; after outstanding work is confirmed stopped, call `SetRecoveryStep(nStep, sStepName)` and return TRUE to reenter execution at that dedicated step. Return FALSE while validation is pending. Actual new recovery commands should be submitted in the selected normal execution step, where they can be registered and controlled.
  - A checkpoint number alone does not prove workpiece, coordinate, tool or machine conditions; the user must validate those conditions. No persistent restart after PLC power loss is implemented.
  - User-managed child execution is possible but the user must extend pause/resume/completion/stop confirmation methods, call `SUPER^`, explicitly confirm all their manual work, and manage its ownership and fault handling. Prefer the registration helpers for ordinary work.

- **8. Bottom-up failure handling**
  - A child terminal failure, unexpected abort or rejected start supplies an `ST_ExecutionFailure` with component ID (if supplied), execution ID (zero on rejection), request ID, step, state and error.
  - The parent framework calls `OnExecutionFailure(stFailure) : E_FailureReaction` once per unsuccessful registered child outcome. Default reaction is FAIL.
  - Override this method only if the application has a defined alternative:
    - FAIL: terminate outstanding children, confirm cleanup, then report FAILED.
    - PAUSE: stop admitting work; request pause of relevant active siblings. A failed child stays terminal and continuation requires an explicit valid decision.
    - RESTART_STEP: bounded retry of current step, with explicit CanRestartStep approval and confirmed cleanup.
    - RESTART_CHECKPOINT: bounded retry from a validated checkpoint.
    - RECOVER: enter retained parent recovery, choose a validated recovery step.
    - CONTINUE_EXECUTION: explicitly handle the failure; it never changes that child's result to successful. Use `AllExecutionsResolved()` and explicit application logic to advance after such a decision, not `WaitForAll()` which requires actual success.
  - `GetLastExecutionFailure()` provides the last unsuccessful child context for diagnostics.
  - Expected aborts during parent termination are cleanup, not a new independent failure reaction. The framework must not report FAILED/ABORTED while a registered child or delegated resource is unresolved.
  - Each parent independently chooses its own reaction. A skill failure can therefore be handled by a procedure rather than forcing the whole process to fail.
  - Diagram:
    ```mermaid
    flowchart TD
      A[Child failure or rejection] --> B{Parent OnExecutionFailure}
      B -->|Fail| F[FAILING]
      B -->|Pause| P[PAUSING]
      B -->|Restart or recover| R[RECOVERING]
      B -->|Explicit continue| C[Resolve failed outcome]
      F -->|Cleanup confirmed| D[FAILED]
      P -->|Pause confirmed| E[PAUSED]
      R -->|Cleanup and approval| X[EXECUTING new step entry]
      C --> Y[Application decides next step]
    ```

- **9. Checklist for a new implementation**
  - Define FB inheritance and domain interfaces/parameters.
  - Configure identity, settings, component host and dependency cyclic servicing.
  - Snapshot active parameters, declare exclusive resources if needed.
  - Implement OnExecute with clearly named steps and explicit success conditions.
  - Generate one request and register one receipt per child submission.
  - Use waits and actual device/process evidence before advancing; never assume time alone confirms completion.
  - Handle each result and let the base control and clean up registered children.
  - Explicitly decide whether application retry, checkpoint or recovery is valid; keep default failure when uncertain.
  - Expose only relevant state and controls to HMI; prohibit unrestricted writes to step or execution state.
  - Commission and verify every actual device, transport, interlock, parameter envelope and stop/restart path before using in production.
  - Current exclusions: migration of existing concrete skills to the V2 bases, generalized persistent recovery, automatic queueing/scheduling, general command cancellation for atomic devices, final HMI integration and generated runtime artifacts.
