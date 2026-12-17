- **ROBITF V2 — Sequences, Skills, Procedures and bottom-up failure handling**
  - Date: 2026-12-17.
  - Status: historical conceptual direction; see 2026-12-17_Execution_User_Guide.md for the implemented source contract and its limitations.
  - Companion: 2026-12-17_Execution_Contract_and_Commands.md.
  - Scope: common sequence infrastructure, subordinate execution control, continuation, checkpoints, procedures, parallel execution and failure handling.
  - Resource management, component lifecycle integration, process-specific functionality, detailed HMI and interface migration remain open.

- **Architecture**
  - FB_0_Component owns the common component lifecycle, configuration, diagnostics and messenger.
  - FB_E1_Executable owns the common execution lifecycle, request/control handling and execution result.
  - New proposed FB_E2_Sequence owns generic steps, timers, subordinate execution tracking, continuation, checkpoints and common failure reactions.
  - FB_E3_Skill, FB_E3_Procedure and FB_E3_Process specialize the common sequence without imposing a fixed application structure.
  - Concrete skill/procedure/process implementations define their own domain parameters, devices, logic and recovery decisions.
  - The FB names reflect the proposed inheritance levels; existing files are not renamed in this document step.
  - Do not require an intermediate operation, standard skill or manipulation runtime for every sequence.
  - A command may be executed directly by a skill, procedure or process if appropriate.
  - Typical responsibilities: command = device action; skill = reusable application functionality; procedure = coordinated workflow; process = production workflow.
  - Proposed inheritance:
    ```mermaid
    flowchart TD
        C[FB_0_Component] --> E[FB_E1_Executable]
        E --> S[FB_E2_Sequence]
        S --> SK[FB_E3_Skill]
        S --> PR[FB_E3_Procedure]
        S --> P[FB_E3_Process]
        SK --> PK[FB_E4_PickAt]
        PR --> L[FB_E4_LoadMachine]
    ```

- **Execution state and sequence state**
  - Execution state is managed by the framework; the sequence step is defined by the user.
  - The framework does not need to understand the application meaning of an arbitrary step number.
  - The developer remains free to use CASE statements, methods, parallel commands, sub-skills and other PLC patterns.
  - Framework-aware transitions use SetStep to enable consistent timing, diagnostics, debugging and recovery.
  - ST_SequenceContext (proposed):
    - nStep : DINT.
    - nPreviousStep : DINT.
    - nCheckpoint : DINT.
    - sStepName : STRING(80).
    - bFirstScan : BOOL.
    - nAttempt : UINT.
    - tStepElapsed : TIME.
  - A new step entry or deliberate step restart sets bFirstScan; an ordinary resume of the same step does not.
  - Step entry resets step elapsed time; an ordinary pause retains the step context.
  - Attempt counting distinguishes initial entry from a bounded retry; exact counter reset rules remain to be specified.
  - Time accounting during interruption and recovery must follow the execution timing contract.

- **Proposed hooks and helper methods**
  - OnStart : BOOL: initialize one newly accepted execution; validate dependencies and parameters, snapshot inputs, initialize local context; resource acquisition behavior to be defined.
  - OnExecute: cyclic application sequence while the execution is permitted to advance.
  - GetStep() : DINT: current step.
  - SetStep(nStep, sStepName): enter a user-defined step and update sequence context.
  - IsFirstScan() : BOOL: first permitted scan since entering or restarting that specific step.
  - GetStepTime() : TIME: step duration.
  - GetAttempt() : UINT: current step attempt.
  - SaveCheckpoint(nStep): record a developer-defined recovery entry point.
  - Complete(): request successful completion; completion must not leave unresolved subordinate executions or owned resources.
  - Fail(sReason): request unsuccessful termination and applicable failure cleanup.
  - NewRequest() : ST_ExecutionRequest: generate a fresh request ID and populate the caller identity.
  - RegisterExecution(Execution, stReceipt): handle submission receipt, retain the execution interface and accepted ID; a rejection is a failure-handling input, never a valid child ID.
  - WaitForExecution(Execution, nExecutionId) : BOOL: return TRUE only on confirmed successful completion; report unsuccessful terminal outcomes to common failure handling once.
  - GetActiveExecutionCount(), AllExecutionsCompleted(), AnyExecutionFailed(): optional generic helpers for parallel execution; active-set and result-scoping semantics remain open.
  - These are proposed methods, not existing implemented signatures.
  - Helpers must be optional where practical; the developer may inspect GetStatus and control subordinate executions manually.
  - A manually managed child must still have explicit interruption confirmation, cleanup and continuation behavior.

- **Example: PickAt**
  - FB_E4_PickAt extends FB_E3_Skill under the revised inheritance proposal.
  - ST_Param_PickAt: stTarget : ST_Target; stApproachTarget : ST_Target; fVelocity and fSlowVelocity : LREAL; tGripTimeout : TIME.
  - Input dependencies: ROBOT : I_MotionCommands; TOOL : I_Gripper; Param : ST_Param_PickAt.
  - Local context: retained _Param, command receipts/status, nMotionId and nGripId : ULINT.
  - OnStart validates dependency references and snapshots Param for the active execution.
  - Sequence:
    - 0 Initialize.
    - 10 MoveJ to approach.
    - 20 MoveL to target.
    - 30 Grip.
    - 40 Verify object gripped using valid object evidence; fail on configured timeout.
    - 50 MoveL retract to approach.
    - 60 Complete.
  - Commands are submitted only on IsFirstScan; accepted executions are registered and completion is awaited before SetStep advances the sequence.
  - Example checkpoints at 0 and 60 are valid only if associated recovery conditions are explicitly established.
  - Object evidence, parameter validation, interlocks and reservation checks are specific to the device and concrete skill.
  - A motion or grip command is not resubmitted when the same step resumes.
  - Diagram:
    ```mermaid
    flowchart TD
        I[0 Initialize] --> A[10 Approach]
        A --> T[20 Move to target]
        T --> G[30 Grip]
        G --> V{40 Object confirmed?}
        V -->|Confirmed| R[50 Retract]
        V -->|Timeout or failure| F[Individual failure handling]
        R --> C[60 Complete]
    ```

- **Continuation and checkpoints**
  - E_ContinuationMode: CONTINUE, RESTART_STEP, RESTART_CHECKPOINT, RECOVERY_REQUIRED, NOT_POSSIBLE.
  - CONTINUE resumes the same execution and retained step context, without incrementing the attempt or resubmitting an already active command.
  - RESTART_STEP re-enters the same step with first-scan behavior, new attempt count and new subordinate execution IDs where required.
  - RESTART_CHECKPOINT re-enters an explicitly defined checkpoint after the developer verifies or restores its conditions.
  - RECOVERY_REQUIRED selects individual recovery work prior to continuation.
  - NOT_POSSIBLE rejects continuation of the interrupted execution.
  - Proposed hook OnCheckContinuation() : E_ContinuationMode allows concrete sequences to evaluate device, process and execution evidence.
  - Default continuation must not presume that repeating a physical action is appropriate.
  - A checkpoint is a known application condition from which recovery was designed; a saved step number alone is insufficient.
  - Preserve relevant execution IDs, active parameter snapshots, sequence variables and checkpoint information during pause.
  - Before restarting a step or checkpoint, outstanding child executions must have reached suitable confirmed conditions and the concrete sequence must permit repetition.
  - Commands that are already terminal cannot be resumed; retry creates a new execution ID.
  - Failed and aborted parent executions are terminal; they may be diagnosed but not directly resumed.
  - Recovery within an active parent execution can be chosen in response to a failed child; it is not reopening the child's terminal result.
  - No automatic persistent recovery after power loss or PLC restart in the initial design.
  - Sequence continuation example:
    ```mermaid
    sequenceDiagram
        participant A as Application
        participant S as PickAt
        participant R as Robot
        A->>S: Pause
        S->>R: Pause command 142
        R-->>S: Pause confirmed
        S-->>A: PAUSED
        A->>S: Resume
        S->>S: Evaluate continuation
        S->>R: Resume existing command 142
        R-->>S: EXECUTING
        Note over S: Same step, not first scan
        R-->>S: COMPLETED
        S->>S: Advance step
    ```

- **Procedures**
  - Reuse the same generic sequence/control contract as Skills; no mandatory additional execution mechanism.
  - A procedure coordinates application-specific workflows across skills, commands and potentially other procedures.
  - Example FB_E4_LoadMachine extends FB_E3_Procedure.
  - ST_Param_LoadMachine: Pick : ST_Param_PickAt; Place : ST_Param_PlaceAt; nMachineId : UINT.
  - Dependencies: PICK : I_PickAt; PLACE : I_PlaceAt; OPEN : I_OpenDoor; CLOSE : I_CloseDoor.
  - Parameters may compose child parameter structures.
  - Example sequence: 0 Initialize; 10 Pick workpiece; 20 Open machine door; 30 Place workpiece; 40 Close machine door; 50 Confirm loading; 60 Complete.
  - Each child Execute returns a receipt; RegisterExecution retains its ID; WaitForExecution permits advancing when confirmed successful.
  - Application-specific checkpoints must retain or independently verify workpiece, machine and other relevant conditions; do not repeat a previous step merely because it once completed.
  - Processes, Procedures, Skills and Commands retain distinct execution IDs and control state.
  - Procedure-specific recipe, quality, scheduling and counter functionality should preferably be composed as features if required.
  - Process-specific responsibilities are yet to be defined.
  - Example composition:
    ```mermaid
    flowchart TD
        L[LoadMachine procedure] --> P[PickAt skill]
        L --> O[OpenDoor skill]
        L --> PL[PlaceAt skill]
        L --> C[CloseDoor skill]
        P --> M[MoveL command]
        P --> G[Grip command]
    ```

- **Parallel execution**
  - Register multiple subordinate executions when they act on permitted independent resources.
  - The user may evaluate each child separately or combine completion conditions.
  - Example: PickAt and PrepareMachine can run in parallel when permitted; advance when both complete.
  - Preserve each command's own receipt, ID, execution control and result.
  - Evaluate individual wait helpers before combining booleans so each child can be monitored.
  - A paused parent confirms PAUSED only when relevant subordinate conditions are confirmed.
  - A failed child does not imply that remaining parallel children are already stopped, paused or completed.
  - The selected failure reaction must coordinate remaining active children explicitly.
  - Wait-for-all, wait-for-any, selected execution waits and background execution semantics need detailed definition.
  - No general scheduler is introduced at this stage.

- **Bottom-up failure handling**
  - Parent controls children top-down; children report rejection, failure, abortion and other results bottom-up.
  - A child failure does not automatically terminate the entire hierarchy; each parent decides how to respond.
  - Default behavior: unhandled subordinate failure makes the parent fail after applicable termination and cleanup of its outstanding children.
  - Deliberate cancellation is represented by Abort; no separate Cancel interaction until a real demand, such as cancellation of queued requests, exists.
  - E_FailureReaction: FAIL, PAUSE, RESTART_STEP, RESTART_CHECKPOINT, RECOVER, CONTINUE.
  - FAIL: parent enters FAILING, prevents new work, terminates outstanding children, and reports FAILED with the failure context when cleanup is confirmed.
  - PAUSE: parent pauses remaining relevant executions and awaits a valid continuation decision; the failed child remains terminal.
  - RESTART_STEP: user permits a bounded retry, relevant child executions are resolved, and the step is re-entered.
  - RESTART_CHECKPOINT: validate or restore checkpoint conditions and re-enter its defined recovery step.
  - RECOVER: execute concrete recovery logic in the retained parent context; then evaluate continuation.
  - CONTINUE: explicitly handle a failed result and allow permitted sequence logic to proceed; never reinterpret failure as success.
  - ST_ExecutionFailure (proposed):
    - nExecutionId, nRequestId : ULINT.
    - nComponentId : UDINT.
    - nStep : DINT.
    - eState : E_ExecutionState.
    - stError : ST_ExecutionError.
    - A rejected start has no newly assigned execution ID.
  - Proposed hook OnExecutionFailure(stFailure : ST_ExecutionFailure) : E_FailureReaction.
    - Base implementation returns FAIL.
    - Derived implementation may select a different reaction by source, error code, current step, attempt count and actual process evidence.
    - Example PickAt: movement failure requests PAUSE; grip failure may restart only when CanRetryGrip() is true and the attempt limit has not been reached, otherwise select individual recovery.
  - Failure decisions are processed once per unsuccessful child outcome; retain the original cause and relevant later cleanup errors.
  - WaitForExecution returns FALSE for pending, paused or unsuccessful execution, and invokes the common handling for an unsuccessful outcome; it must not accidentally advance the sequence.
  - Expected child aborts (as part of parent cleanup) must not recursively trigger an unrelated failure reaction.
  - Distinguish E_FailureReaction (response to failed child) from E_ContinuationMode (how interrupted sequence may subsequently continue).
  - New state-machine additions, also recorded in the companion command document:
    - FAILING = 70: failure-triggered termination and cleanup.
    - RECOVERING = 80: individual recovery in an existing non-terminal execution.
    - ABORTING is deliberate termination; FAILING is failure-triggered termination.
    - Do not report confirmed termination or release resources when termination is unconfirmed.
  - Failure propagation diagram:
    ```mermaid
    flowchart TD
        CF[Command failed] --> SR{Skill failure reaction}
        SR -->|Recover or retry| SC[Skill handles failure]
        SR -->|Fail| SF[Skill FAILING then FAILED]
        SF --> PR{Procedure failure reaction}
        PR -->|Pause or recover| PC[Procedure handles failure]
        PR -->|Fail| PF[Procedure FAILING then FAILED]
        PF --> P{Process failure reaction}
    ```

- **HMI and debugging**
  - Use shared sequence context to display current step number/name, previous step, checkpoint, attempt count, step duration and active subordinate execution statuses.
  - Show the true execution state separately from the sequence state.
  - Expose pause/resume/abort and permitted continuation controls using existing HMI status/control conventions.
  - Single-step, breakpoints, restart and checkpoint controls remain proposed; design exact interfaces and permitted transitions separately.
  - Do not allow unrestricted HMI writes to the active step.
  - Log accepted/rejected requests, child failures, selected reactions and meaningful sequence transitions through the messenger.

- **Open questions before implementation**
  - Resource management: exclusive resource granularity, execution ownership, reservation holder, delegated permission, conflicting callers, manual override authority, multi-resource acquisition, deadlock avoidance and retention during pause/recovery.
  - Component lifecycle: relation between command/sequence failure and component error, device stop, disable, reset, communication interruption and recovery; not every command failure should become a component fault.
  - Parallel execution: synchronization, remaining-child policy, registration scope and capacity, background actions.
  - Parameters/results: snapshot lifetimes, typed application data composition, parent-child result flow and retrieval.
  - Processes: repetitions, production quantities, recipes, product tracking and boundaries between core functionality and optional features.
  - HMI/debugging: exact structures, single-step behavior, breakpoints, authorized restart and recovery requests.
  - Identity/history: ID lifespan, parent-child identity, duplicate-request retention and result history capacity.
  - Termination confirmation timeouts: escalation and retained ownership when execution outcome or device condition cannot be confirmed.
  - No PLC code, tests, repository commits or archive delivery in this documentation step.
