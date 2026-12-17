(*
ROBITF V2 | 2026-12-17 | Standalone teaching example — PickAt
---------------------------------------------------------------------------
Purpose: demonstrate actual V2 methods and the division of responsibility.
This is a readable ST listing, NOT a TwinCAT .TcPOU import and intentionally
not registered in EXECUTION.plcproj. It has not been compiled or commissioned.

To use in an application:
  1. Create a concrete FUNCTION_BLOCK extending FB_E3_Skill.
  2. Create the protected methods below as individual TwinCAT method objects.
  3. Bind ROBOT and ROBOT_RESOURCE to the same configured robot instance;
     bind GRIPPER and GRIPPER_RESOURCE to the same configured gripper.
  4. Configure inherited SET_E, component identity, device dependencies,
     cyclic servicing, real motion parameters and physical object evidence.
  5. Set all parameters and call StartExecution with a fresh root or
     parent request; retain the receipt ID and poll GetExecutionControlStatus.
  6. Use Control to request pause/resume/abort for THAT ID. Do not call
     OnExecute or a device command cyclically from outside this FB.

Physical sequence and coordinates are illustrative only. The application
must validate process conditions, motion path, tooling, speeds, distances
and interlocks before using the pattern on actual equipment.
*)

FUNCTION_BLOCK FB_Example_PickAt EXTENDS FB_E3_Skill
VAR_INPUT
    // Interfaces separate command submission from long-lived ownership.
    ROBOT            : I_MotionCommands;
    ROBOT_RESOURCE   : I_Resource;
    GRIPPER          : I_GripperCommands;
    GRIPPER_RESOURCE : I_Resource;

    // User-defined command parameters; the generic command DUT is reusable.
    ParamApproach : ST_CommandParam;
    ParamPick     : ST_CommandParam;
    ParamRetract  : ST_CommandParam;

    // LIVE evidence, supplied by a commissioned sensor/process evaluation.
    // Do not snapshot this bit: its current value is what matters.
    bObjectEvidenceValid : BOOL;
    bObjectConfirmed     : BOOL;
END_VAR
VAR
    // Retain the references and parameter snapshots of this execution.
    _robot         : I_MotionCommands;
    _robotResource : I_Resource;
    _gripper       : I_GripperCommands;
    _gripResource  : I_Resource;
    _approach      : ST_CommandParam;
    _pick          : ST_CommandParam;
    _retract       : ST_CommandParam;

    // IDs belong to registered child executions, not to the step number.
    _motionId : ULINT;
    _gripId   : ULINT;
END_VAR

// FB body: no extra cyclic application logic here.
// FB_E1_Executable invokes the appropriate protected hooks from its lifecycle.

METHOD PROTECTED OnValidateExecution : BOOL
// Runs BEFORE acceptance. Never actuate or reserve resources here.
// This is deliberately a minimal dependency check; real applications also
// validate target data, expected workpiece, initialization and interlocks.
OnValidateExecution :=
    (ROBOT <> 0) AND (ROBOT_RESOURCE <> 0)
    AND (GRIPPER <> 0) AND (GRIPPER_RESOURCE <> 0);
END_METHOD

METHOD PROTECTED OnAcceptParameters : BOOL
// Snapshot the execution inputs exactly once. No physical action here.
_robot         := ROBOT;
_robotResource := ROBOT_RESOURCE;
_gripper       := GRIPPER;
_gripResource  := GRIPPER_RESOURCE;
_approach      := ParamApproach;
_pick          := ParamPick;
_retract       := ParamRetract;
OnAcceptParameters := TRUE;
END_METHOD

METHOD PROTECTED OnDefineResources
// OPTIONAL. Holding both resources for the entire pick prevents another
// caller from using the same robot/gripper between individual commands.
// The framework acquires the group before OnStart; failed declarations or
// acquisition fail the execution. No child command submission here.
RequireResource(_robotResource);
RequireResource(_gripResource);
END_METHOD

METHOD PROTECTED OnStart : BOOL
// Runs after group acquisition, while state is ACCEPTED.
// Initialize private state only; NewRequest is not permitted yet.
_motionId := 0;
_gripId   := 0;
OnStart   := SetStep(10, 'Approach');
END_METHOD

METHOD PRIVATE SubmitMove : BOOL
VAR_INPUT
    Param : ST_CommandParam;
    bJointMove : BOOL;
END_VAR
VAR
    request : ST_ExecutionRequest;
    receipt : ST_ExecutionReceipt;
END_VAR

// This helper is called only from a first-scan branch in OnExecute.
// Use the sequence's allocator, not a homemade ID or the previous receipt.
IF NOT CanSubmitChild() THEN
    Fail('Cannot submit motion at step entry');
    RETURN;
END_IF
request := NewRequest();
IF request.nRequestId = 0 THEN
    Fail('Unable to allocate motion request');
    RETURN;
END_IF

// Token zero means V2 ownership: the held resource grant is identified by
// caller component, execution and context in the request.
IF bJointMove THEN
    receipt := _robot.MoveJ(request, Param, 0);
ELSE
    receipt := _robot.MoveL(request, Param, 0);
END_IF

// Register EVERY submission, including rejection, in this SAME scan.
// RegisterExecution arranges polling, pause/abort propagation and failure
// notification. A rejection is not a successful child ID.
_motionId := receipt.nExecutionId;
SubmitMove := RegisterExecution(_robot, receipt);
END_METHOD

METHOD PRIVATE SubmitGrip : BOOL
VAR
    request : ST_ExecutionRequest;
    receipt : ST_ExecutionReceipt;
END_VAR
IF NOT CanSubmitChild() THEN
    Fail('Cannot submit gripper at step entry');
    RETURN;
END_IF
request := NewRequest();
IF request.nRequestId = 0 THEN
    Fail('Unable to allocate gripper request');
    RETURN;
END_IF

receipt := _gripper.GripCommand(request);
_gripId := receipt.nExecutionId;
SubmitGrip := RegisterExecution(_gripper, receipt);
END_METHOD

METHOD PROTECTED OnExecute
// This is the user's sequence. The framework knows WHEN it may advance,
// but does not know WHAT a pick is. Any valid application-defined DINT
// step numbers are allowed. Normal resume preserves the same step and IDs.
CASE GetStep() OF
    10: // Approach: one joint move.
        IF IsFirstScan() THEN
            IF NOT SubmitMove(_approach, TRUE) THEN RETURN; END_IF
            RETURN; // A receipt is NOT completion; poll on later scans.
        END_IF
        IF WaitForExecution(_robot, _motionId) THEN
            SetStep(20, 'Linear pick approach');
        END_IF

    20: // Linear move to the pick target.
        IF IsFirstScan() THEN
            IF NOT SubmitMove(_pick, FALSE) THEN RETURN; END_IF
            RETURN;
        END_IF
        IF WaitForExecution(_robot, _motionId) THEN
            SetStep(30, 'Grip');
        END_IF

    30: // Device verifies gripper action, not independently that a part exists.
        IF IsFirstScan() THEN
            IF NOT SubmitGrip() THEN RETURN; END_IF
            RETURN;
        END_IF
        IF WaitForExecution(_gripper, _gripId) THEN
            SetStep(40, 'Validate object');
        END_IF

    40: // Application-specific process evidence; no child here.
        IF bObjectEvidenceValid AND bObjectConfirmed THEN
            SetStep(50, 'Retract');
        ELSIF GetStepTime() >= T#3S THEN
            // Illustrative process timeout, not a hardware stop confirmation.
            // Fail starts cleanup; it does not instantly declare FAILED.
            Fail('Object confirmation unavailable');
        END_IF

    50: // Retract with the object, retaining the robot and gripper grants.
        IF NOT bObjectEvidenceValid OR NOT bObjectConfirmed THEN
            Fail('Object evidence lost');
            RETURN;
        END_IF
        IF IsFirstScan() THEN
            IF NOT SubmitMove(_retract, FALSE) THEN RETURN; END_IF
            RETURN;
        END_IF
        IF WaitForExecution(_robot, _motionId) THEN
            SetStep(60, 'Pick finished');
        END_IF

    60:
        // Success requires application evidence and resolved child work.
        // Complete requests success; the base confirms and releases grants
        // before publishing COMPLETED. It is not a component Stop.
        IF bObjectEvidenceValid AND bObjectConfirmed THEN
            Complete();
        ELSE
            Fail('Object not confirmed at completion');
        END_IF

    ELSE
        Fail('Unknown PickAt step');
END_CASE
END_METHOD

METHOD PROTECTED OnExecutionFailure : E_FailureReaction
VAR_INPUT
    stFailure : ST_ExecutionFailure;
END_VAR
// Default FAIL is deliberate. A failure at approach, grip or retract could
// have changed physical conditions. Do not automatically replay that action.
// The framework calls this once for each unsuccessful registered outcome.
// Other possible responses: PAUSE, RESTART_STEP, RESTART_CHECKPOINT,
// RECOVER or CONTINUE_EXECUTION; see guide for mandatory approval hooks.
OnExecutionFailure := E_FailureReaction.FAIL;
END_METHOD

METHOD PUBLIC ApprovePausedMotion : BOOL
VAR_INPUT
    bApplicationContinuationValidated : BOOL;
END_VAR
VAR
    parentStatus : ST_ExecutionControlStatus;
    childStatus  : ST_ExecutionControlStatus;
    identity     : ST_ComponentIdentity;
END_VAR
// OPTIONAL application method, not called automatically.
// The caller MUST establish the actual part, path, collision, tool and
// motion conditions independently before supplying TRUE. This boolean is
// an application approval, NOT a safety signal or a proof of safe motion.
// Approval alone does not resume; the external caller still sends RESUME
// to THIS skill's execution ID and checks the resulting status.
parentStatus := GetExecutionContext();
IF NOT bApplicationContinuationValidated
    OR (parentStatus.eState <> E_ExecutionState.PAUSED)
    OR (_motionId = 0) THEN RETURN; END_IF
childStatus := GetRegisteredExecutionStatus(_robot, _motionId);
IF NOT childStatus.bValid OR (childStatus.eState <> E_ExecutionState.PAUSED) THEN RETURN; END_IF
identity := GetIdentity();
ApprovePausedMotion := _robot.AuthorizeCommandResume(
    _motionId, identity.nComponentId, childStatus.nNativeCommandId);
END_METHOD

(*
What happens during PAUSE?
- Base propagates control to the active registered command if supported.
- For an absolute interrupted MoveL/MoveJ, approval may be required.
- For in-flight gripper actuation, the sequence waits for real completion.
- On normal resume, step 20 (for example) remains step 20; IsFirstScan
  is not raised again and the same child ID is used.

What happens during ABORT?
- Base stops new submissions, controls supported active children, waits for
  all of them to settle, returns resources and reports terminal outcome.
- Gripper cannot reliably abort after actuation starts. Do not fake it.
- No user override of pause/resume/abort confirmation is needed here,
  because every child was registered with the sequence framework.

What about retries/checkpoints?
- Not enabled by this example. A new attempt is not automatically safe.
- Only override CanRestartStep/CanRestartCheckpoint/CanRecoverSequence
  after designing known recovery conditions and a bounded recovery strategy.
*)
END_FUNCTION_BLOCK
