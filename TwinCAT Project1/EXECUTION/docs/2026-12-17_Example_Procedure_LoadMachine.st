(*
ROBITF V2 | 2026-12-17 | Standalone teaching example — LoadMachine
---------------------------------------------------------------------------
Purpose: show a procedure composing skills, sequential AND parallel.
This is an illustrative ST listing, NOT a compilable .TcPOU export.
It is not registered in EXECUTION.plcproj and has not been tested.

Three already configured dedicated child instances are supplied:
  PICK       -- pick a workpiece (e.g. Example_PickAt)
  PREPARE    -- prepare a machine in an independent permitted work area
  PLACE      -- put the workpiece in its intended location

The user must ensure PICK and PREPARE are genuinely independent (including
resources, interlocks, clearances and physical coordination). Parallel
registration is NOT a safety system or an automatic concurrency planner.
Each child is configured with its own parameters before the procedure,
and snapshots them when it accepts its own execution request. The parent
must prevent external input mutations between its admission and these
later child submissions; use dedicated instances or pass typed params
through the application-defined child interface in real code.
*)

FUNCTION_BLOCK FB_Example_LoadMachine EXTENDS FB_E3_Procedure
VAR_INPUT
    PICK    : I_ExecutableV2;
    PREPARE : I_ExecutableV2;
    PLACE   : I_ExecutableV2;

    // Live process evidence, not just a bit that says the request was sent.
    bMachineEvidenceValid : BOOL;
    bMachineReady         : BOOL;
    bLoadEvidenceValid    : BOOL;
    bLoadConfirmed        : BOOL;
END_VAR
VAR
    _pickChild    : I_ExecutableV2;
    _prepareChild : I_ExecutableV2;
    _placeChild   : I_ExecutableV2;
    _pickId       : ULINT;
    _prepareId    : ULINT;
    _placeId      : ULINT;
END_VAR

METHOD PROTECTED OnValidateExecution : BOOL
// Child interfaces are required, and each must be a distinct instance.
// Add domain-specific parameter and dependency validation here.
OnValidateExecution := (PICK <> 0) AND (PREPARE <> 0) AND (PLACE <> 0)
    AND (PICK <> PREPARE) AND (PICK <> PLACE) AND (PREPARE <> PLACE);
END_METHOD

METHOD PROTECTED OnAcceptParameters : BOOL
// Retain dependency bindings for the lifetime of this execution.
_pickChild    := PICK;
_prepareChild := PREPARE;
_placeChild   := PLACE;
OnAcceptParameters := TRUE;
END_METHOD

// OnDefineResources intentionally omitted: each skill acquires its own
// resources. Do not unnecessarily reserve the entire cell in a procedure.

METHOD PROTECTED OnStart : BOOL
_pickId    := 0;
_prepareId := 0;
_placeId   := 0;
OnStart    := SetStep(10, 'Pick and prepare');
END_METHOD

METHOD PRIVATE StartChild : BOOL
VAR_INPUT
    CHILD : I_ExecutableV2;
END_VAR
VAR_OUTPUT
    nChildId : ULINT;
END_VAR
VAR
    request : ST_ExecutionRequest;
    receipt : ST_ExecutionReceipt;
END_VAR

// Called once for each child, only while the sequence may submit work.
// NewRequest inserts THIS procedure's identity, execution ID and context.
IF NOT CanSubmitChild() THEN
    Fail('Cannot submit child at this step');
    RETURN;
END_IF
request := NewRequest();
IF request.nRequestId = 0 THEN
    Fail('Unable to allocate child request');
    RETURN;
END_IF

receipt := CHILD.StartExecution(request);
nChildId := receipt.nExecutionId;

// IMPORTANT: register even a rejected receipt. The failure policy runs
// in the sequence lifecycle; do not bypass it by silently retrying.
StartChild := RegisterExecution(CHILD, receipt);
END_METHOD

METHOD PROTECTED OnExecute
CASE GetStep() OF
    10: // PARALLEL execution within one step.
        IF IsFirstScan() THEN
            // These are two separate requests, IDs and receipt registrations.
            IF NOT StartChild(_pickChild, nChildId => _pickId) THEN
                RETURN; // Do not launch PREPARE after a rejected first start.
            END_IF
            IF NOT StartChild(_prepareChild, nChildId => _prepareId) THEN
                RETURN; // PICK stays registered; framework handles its cleanup.
            END_IF
            RETURN;
        END_IF

        // WaitForAll means all registered children COMPLETED successfully.
        // It does not mean one is finished or that a failure is acceptable.
        // OnPause, OnAbort and failure propagation see both registered children.
        IF WaitForAll() THEN
            SetStep(20, 'Verify machine readiness');
        END_IF

    20: // A purely application-specific step without child commands.
        IF bMachineEvidenceValid AND bMachineReady THEN
            SetStep(30, 'Place workpiece');
        ELSIF GetStepTime() >= T#5S THEN
            Fail('Machine readiness unavailable');
        END_IF

    30: // SEQUENTIAL execution after the two earlier children are resolved.
        IF NOT bMachineEvidenceValid OR NOT bMachineReady THEN
            Fail('Machine permission lost');
            RETURN;
        END_IF
        IF IsFirstScan() THEN
            IF NOT StartChild(_placeChild, nChildId => _placeId) THEN RETURN; END_IF
            RETURN;
        END_IF
        IF WaitForExecution(_placeChild, _placeId) THEN
            SetStep(40, 'Verify loading');
        END_IF

    40:
        IF bLoadEvidenceValid AND bLoadConfirmed THEN
            SetStep(50, 'Loading finished');
        ELSIF GetStepTime() >= T#5S THEN
            Fail('Load confirmation unavailable');
        END_IF

    50:
        IF bLoadEvidenceValid AND bLoadConfirmed THEN
            Complete();
        ELSE
            Fail('Load confirmation lost');
        END_IF

    ELSE
        Fail('Unknown LoadMachine step');
END_CASE
END_METHOD

METHOD PROTECTED OnExecutionFailure : E_FailureReaction
VAR_INPUT
    stFailure : ST_ExecutionFailure;
END_VAR
// The procedure makes an INDEPENDENT decision when its direct child fails.
// In this example either failed parallel branch invalidates the workflow;
// outstanding siblings must therefore be terminated/settled before FAILED.
// Do not infer a safe restart from a child failure or elapsed timeout.
OnExecutionFailure := E_FailureReaction.FAIL;
END_METHOD

(*
Optional design patterns (not enabled here):

A. Pause and manual continuation:
   - Override OnExecutionFailure to return PAUSE only for a process-specific
     documented failure case. The other active child receives pause where
     supported. A failed child stays failed.
   - Override OnCheckContinuation to select only a valid continuation.
     Use CONTINUE_EXECUTION for a genuinely handled result; never pretend
     the failed skill succeeded. WaitForAll is still FALSE; branch using
     AllExecutionsResolved and confirmed application evidence.

B. Parent-held resource:
   - Add a resource interface to the procedure and RequireResource from
     OnDefineResources.
   - After CHILD.StartExecution and RegisterExecution(CHILD, receipt,
     childComponentId), delegate by calling:
       DelegateExecutionResource(RESOURCE, CHILD, receipt.nExecutionId)
     before the child has its next cyclic acceptance. Check the return;
     on failure Fail(...) so already registered children are cleaned up.
   - The child declares the same resource through RequireResource.
   - Do not delegate a single exclusive resource to two parallel children.

C. Recovery:
   - SaveCheckpoint only at an application-designed recovery entry.
   - Explicitly implement CanRestartStep / CanRestartCheckpoint or
     CanRecoverSequence, plus any required user recovery step.
   - Do not use a previous terminal child execution ID to retry. NewRequest
     supplies a new ID on replay.

The process base FB_E3_Process works exactly the same way: it can coordinate
procedures or skills with these helpers. The process adds only its own
production/application logic; there is no automatic scheduler.
*)
END_FUNCTION_BLOCK
