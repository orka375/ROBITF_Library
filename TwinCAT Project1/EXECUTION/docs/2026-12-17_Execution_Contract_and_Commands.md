- **ROBITF V2 — Execution contract and commands**
  - Date: 2026-12-17.
  - Status: historical design decisions and proposed interfaces; see 2026-12-17_Execution_User_Guide.md for the implemented source contract and its limitations.
  - Scope: commands first; the shared execution contract is intended to support skills, procedures and processes.
  - Objective: retain V1's straightforward device command usage while adding consistent asynchronous execution control, without mandatory runtime or standard-operation layers.

- **Architecture**
  - A command is a single action performed by a device or feature.
  - The device owns execution, device-specific implementation, parameter validation and completion confirmation.
  - The caller determines which action to request and when.
  - A command does not require a dedicated function block instance.
  - Commands, skills, procedures and processes share the same execution-control contract.
  - Higher layers may compose lower-level executions without requiring every intermediate layer.
  - Concrete skills retain their own application logic; generic flow control is shared through the proposed FB_E2_Sequence base for Skills, Procedures and Processes. See 2026-12-17_Sequences_Skills_Procedures_and_Failure_Handling.md for the subsequent design additions.
  - Typical composition:
    ```mermaid
    flowchart TD
        P[Process] --> PR[Procedure]
        PR --> S[Skill]
        S --> C[Command]
        C --> D[Device or feature]
        I[I_ExecutionControl] -. common control .-> P
        I -. common control .-> PR
        I -. common control .-> S
        I -. common control .-> C
    ```

- **Execution states — E_ExecutionState**
  - IDLE = 0: no execution.
  - ACCEPTED = 10: a new execution request has been accepted.
  - EXECUTING = 20: the action is in progress.
  - PAUSING = 30: immediate interruption requested; confirmation pending.
  - PAUSED = 40: interruption confirmed; resumable context retained.
  - RESUMING = 50: continuation requested; validation and confirmation pending.
  - ABORTING = 60: permanent termination requested; confirmation pending.
  - FAILING = 70: failure-triggered termination and subordinate execution cleanup pending.
  - RECOVERING = 80: individual recovery logic is being executed within a retained execution context.
  - COMPLETED = 100: successful terminal outcome.
  - ABORTED = 110: deliberately terminated terminal outcome.
  - FAILED = 120: an accepted execution failed.
  - REJECTED = 130: an execution attempt was not accepted; it has a request ID but no newly assigned execution ID.
  - REJECTED is associated with the request outcome, not the already running execution; a rejected control request must never alter the execution state.
  - A terminal result is immutable; a new execution requires a new execution ID.
  - Simplified lifecycle:
    ```mermaid
    stateDiagram-v2
        [*] --> IDLE
        IDLE --> ACCEPTED: Request accepted
        IDLE --> REJECTED: Request rejected
        ACCEPTED --> EXECUTING
        EXECUTING --> PAUSING: Pause
        PAUSING --> PAUSED: Confirmed
        PAUSED --> RESUMING: Resume
        RESUMING --> EXECUTING: Confirmed
        EXECUTING --> COMPLETED: Success
        ACCEPTED --> ABORTING: Abort
        EXECUTING --> ABORTING: Abort
        PAUSING --> ABORTING: Abort
        PAUSED --> ABORTING: Abort
        RESUMING --> ABORTING: Abort
        ABORTING --> ABORTED: Confirmed
        EXECUTING --> FAILING: Unhandled failure
        PAUSING --> FAILING: Unhandled failure
        RESUMING --> FAILING: Unhandled failure
        ABORTING --> FAILING: Termination fault
        FAILING --> FAILED: Cleanup confirmed
        EXECUTING --> RECOVERING: Recovery selected
        PAUSED --> RECOVERING: Recovery selected
        RECOVERING --> EXECUTING: Valid continuation
        RECOVERING --> FAILING: Recovery failed
        COMPLETED --> [*]
        ABORTED --> [*]
        FAILED --> [*]
        REJECTED --> [*]
    ```
  - The diagram illustrates one attempted execution; other rejected requests can occur while an execution remains active.

- **Execution controls — E_ExecutionControl**
  - NONE, PAUSE, RESUME, ABORT.
  - Execute is an action submission, not a control request against an existing execution.
  - Pause, resume and abort are distinct requests addressed to the original execution ID; they are not competing action commands with new execution IDs.
  - A control request can be accepted or rejected independently of its target execution.
  - Do not introduce E_PauseMode, checkpoint strategies or deferred pause modes yet.
  - Pause means request immediate interruption; the physical action may need time to reach a confirmed paused condition.
  - Pause retains the original parameters and resumable context.
  - Resume validates that continuation remains possible; it does not initiate a new command.
  - Abort permanently invalidates resumable context, and only reports ABORTED after termination is confirmed.
  - Unsupported controls or invalid transitions must be explicitly rejected.
  - Acceptance of a request is not confirmation that the action has completed.
  - Functional execution controls are separate from safety-rated stopping.

- **Control propagation**
  - Higher levels prevent new subordinate executions once pause or abort is accepted.
  - Active subordinate executions receive the corresponding control request.
  - The parent remains in its transitional state until all relevant children confirm an appropriate outcome.
  - Resume requires a valid continuation context at the appropriate subordinate levels.
  - The concrete execution is responsible for defining supported control behavior.
  - Parallel commands must all reach an appropriate condition before their parent confirms pause or abort.
  - Example:
    ```mermaid
    sequenceDiagram
        participant P as Process
        participant R as Procedure
        participant S as Skill
        participant C as Command
        P->>R: Pause
        R->>S: Pause
        S->>C: Pause
        Note over P,C: PAUSING; no new actions
        C-->>S: PAUSED confirmed
        S-->>R: PAUSED confirmed
        R-->>P: PAUSED confirmed
    ```

- **Identity and request semantics**
  - Each receiver assigns a unique execution ID within its execution scope to each accepted start request.
  - Every start or control request has its own request ID and caller ID.
  - Control requests refer to an existing execution ID.
  - Duplicate submissions must not launch new executions; repeat requests return the retained acceptance or rejection outcome for the original request.
  - Requests are submitted once; status queries are read-only and may be called cyclically.
  - Request identity, execution identity and command type must remain distinguishable.
  - Exact ID lifetime, restart behavior, duplicate-cache lifetime and retention capacity remain open.

- **Generic DUTs — proposed schemas**
  - ST_ExecutionRequest:
    - nRequestId : ULINT.
    - nCallerId : UDINT.
  - ST_ExecutionError:
    - eCode : E_ExecutionError.
    - nDeviceCode : UDINT.
    - sMessage : STRING(255).
  - E_ExecutionError:
    - NONE, INVALID_REQUEST, INVALID_PARAMETERS, INVALID_STATE, UNKNOWN_EXECUTION.
    - NOT_READY, NOT_ENABLED, NOT_SUPPORTED, NOT_AUTHORIZED.
    - BUSY, RESOURCE_CONFLICT, INTERLOCK_ACTIVE.
    - TIMEOUT, COMMUNICATION_ERROR, DEVICE_ERROR, EXECUTION_ERROR.
    - Device-specific codes and messages provide further diagnostic detail.
  - ST_ExecutionReceipt:
    - nRequestId : ULINT.
    - nExecutionId : ULINT.
    - bAccepted : BOOL.
    - stError : ST_ExecutionError.
    - A rejected start returns nExecutionId = 0; a control receipt identifies its target execution.
    - REJECTED is the outcome represented by bAccepted = FALSE for a start attempt; a separate receipt-state field is not required in the minimal schema.
  - ST_ExecutionControlRequest:
    - nRequestId : ULINT.
    - nCallerId : UDINT.
    - nExecutionId : ULINT.
    - eControl : E_ExecutionControl.
    - No pause-mode field.
  - ST_ExecutionStatus:
    - bValid : BOOL.
    - nExecutionId : ULINT.
    - nCallerId : UDINT.
    - eState : E_ExecutionState.
    - bCanPause, bCanResume, bCanAbort : BOOL.
    - tElapsed, tExecuting, tPaused, tState : TIME.
    - stError : ST_ExecutionError.
    - bValid distinguishes a retained or active execution from an unknown ID.
    - Busy, Done, Paused and Error convenience flags should be derived from the state rather than maintained independently.
    - Control capability flags describe current availability, not a guarantee that a later request will be accepted.
  - ST_ExecutionResult:
    - bValid : BOOL.
    - nExecutionId : ULINT.
    - eFinalState : E_ExecutionState.
    - tElapsed, tExecuting, tPaused : TIME.
    - stError : ST_ExecutionError.
    - A valid retained result is produced for an accepted execution after COMPLETED, ABORTED or FAILED; rejection is reported through its request receipt.
    - Command-specific result data can compose ST_ExecutionResult when useful.
  - ST_Settings_Execution:
    - tAcceptanceTimeout, tExecutionTimeout, tPauseTimeout, tResumeTimeout, tAbortTimeout : TIME.
    - No pause-mode setting.
    - Persistent settings may be included in each device or skill's settings structure using the existing inherited and composed settings concept.
    - Applicable settings are retained for the execution.
    - By default, active execution time excludes paused time; total elapsed time includes pauses.
    - Exact timeout defaults, transitional timer accounting and timeout recovery policy remain to be defined.

- **Common interface — I_ExecutionControl**
  - Control(stRequest : ST_ExecutionControlRequest) : ST_ExecutionReceipt.
  - GetStatus(nExecutionId : ULINT) : ST_ExecutionStatus.
  - GetResult(nExecutionId : ULINT) : ST_ExecutionResult.
  - Optional convenience methods Pause(), Resume() and Abort() may delegate to Control().
  - No generic Execute method with untyped application parameters; concrete command-family or executable interfaces provide typed initiation.
  - A caller can use the common interface to control a command, skill, procedure or process without knowing its implementation.

- **Generic command parameters — V1 reference and V2 decision**
  - V1 reference: Masterproject2, ROBITF project, RUNTIME/DUTs/Commander/ST_Command_Settings.TcDUT; MoveLinear and MoveJoint in FB_2_UNIT_MANIP delegate through CommandHandler with a shared ST_Command_Settings.
  - V2 uses a common typed parameter structure for related command families, not a separate parameter DUT per individual command.
  - Name the execution inputs Param rather than Settings to distinguish per-command data from persistent configuration.
  - Proposed ST_CommandParam:
    - sName : STRING.
    - fVelocity, fAcceleration, fDeceleration, fJerk : LREAL.
    - stTarget : ST_Target.
    - stJoints : ST_Joint6.
    - stPose : ST_Pose.
    - nPin, nId : UINT.
    - bValue : BOOL.
    - fValue : LREAL.
    - nValue : DINT.
    - bUseJoints : BOOL.
  - E_Command identifies the command and determines which fields are relevant.
  - MoveL and MoveJ use target, velocity, acceleration and optional valid joint reference; MoveJJoints uses joint targets; SetTCP uses pose; SetDO uses pin and boolean value.
  - Validate relevant parameters and ignore unused fields; do not allow unused fields to influence execution.
  - Snapshot requested parameters at acceptance; active parameters remain independent of subsequent HMI or caller edits.
  - Device defaults can be applied by the public wrapper or handler according to the device's parameter rules.
  - Only introduce specialized family structures, such as ST_CommandParam_Gripper or ST_CommandParam_Camera, if additional fields genuinely require them.
  - Do not require arbitrary pointers or a universal catch-all structure for unrelated device data.

- **Command submission interfaces**
  - Public convenience methods (e.g. MoveL, MoveJ, SetTCP, SetDO) expose understandable device-specific parameters.
  - Internal common submission: SubmitCommand(eCommand : E_Command, stRequest : ST_ExecutionRequest, Param : ST_CommandParam) : ST_ExecutionReceipt.
  - A device may additionally expose generic submission where the caller needs it.
  - Validation is available without executing the command, using the same applicable parameter and acceptance rules; validation alone does not reserve resources or guarantee subsequent acceptance.
  - The command handler centrally validates, accepts, snapshots and dispatches the command.
  - Command-specific results may be retrieved through typed result methods only when required.
  - Submission flow:
    ```mermaid
    flowchart TD
        A[MoveL] --> H[SubmitCommand]
        B[MoveJ] --> H
        C[SetTCP] --> H
        D[SetDO] --> H
        H --> V{Validate and arbitrate}
        V -->|Reject| R[Receipt rejected]
        V -->|Accept| E[Assign execution ID and snapshot Param]
        E --> F[Device implementation]
        F --> G[Execution status and retained result]
        I[I_ExecutionControl] --> F
    ```

- **Completion and error handling**
  - Command submission and device acknowledgement are not successful command completion.
  - Successful action-specific evidence is required; e.g. final motion confirmation, grip confirmation or acquired camera image.
  - Reject requests for invalid parameters, unsupported actions, invalid device state, conflicting ownership or unmet interlocks.
  - Distinguish rejection, failure, abortion and successful completion.
  - Communication loss, device fault or timed-out transitions must not falsely report successful completion, a confirmed pause or a confirmed abort.
  - Do not automatically resume after a communication interruption or fault.
  - Maintain necessary ownership until the actual device conditions permit resource release.
  - A failed control confirmation requires a defined device-specific failure/recovery path; final escalation policy remains open.

- **Ownership, reservation and concurrency**
  - Distinguish command ownership from longer-lived device or resource reservation.
  - A skill may reserve a robot across multiple commands.
  - Commands from HMI, application and skills must be arbitrated centrally by the device.
  - Initial concurrency rule: one active command per exclusive execution resource; independent resources may operate concurrently.
  - Caller identity is used for ownership checks; it is not by itself proof of authorization.
  - Reservation tokens, authorization rules, resource boundaries and override priorities remain to be designed.
  - No mandatory general-purpose command queue, scheduler, implicit automatic retry or nested command mechanism. Explicit, bounded retry by a sequence is permitted only after validated recovery or re-entry. 

- **Diagnostics and HMI**
  - Report request validation outcomes and meaningful execution-state transitions through the existing ROBITF messenger.
  - Avoid writing repeated execution log messages every PLC cycle.
  - Keep active status, current control capabilities, terminal results, rejection reasons and execution timing accessible.
  - HMI and application use the same validated execution contract.
  - Result history capacity and HMI structure integration remain open.

- **Implementation scope and dependencies**
  - This document records the agreed direction and proposed names/interfaces; no PLC implementation changes are made in this step.
  - The supplied EXECUTION project contains existing executable, standard skill, standard operation and concrete operation/skill FBs.
  - COMMON and CORE are external project dependencies; common DUT/interface placement and device-side changes must be coordinated during later implementation.
  - The exact existing FB migration, removal or retention decisions are deferred until the implementation step.
  - No tests, compilation, repository commits or archive delivery are part of this documentation step.
