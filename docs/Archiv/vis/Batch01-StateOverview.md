# Batch 01 — State overview

Native VIS project is not present in the accessible master tree. This is the implementation specification, not a compiled visualization.

## Main shell
Use VIS Design Standard v1.0. VISU_Main embeds UC_Header (0,0,1920,64), UC_Navigation (0,64,224,1016), page frame (240,80,1664,952), UC_Footer (224,1048,1696,32). Default PAGE_Overview. Unimplemented pages and stop/reset actions disabled until real command routing exists. Software stop is not a safety-rated emergency stop.

## PAGE_Overview
Local coordinates x,y,w,h:
- title 0,0,1664,40
- UC_DeviceSelection 0,56,1664,64
- UC_ComponentStatus 0,136,824,256
- UC_CommunicationStatus 840,136,824,256
- UC_ControllerMotionStatus 0,408,824,256
- UC_ExecutionRecoveryStatus 840,408,824,256
- UC_DeviceTable 0,680,1664,272

## Reusable status components and exact bindings
All inputs read-only snapshots, with explicit availability per snapshot. Do not infer status from zero-initialized data. Native feedback requires fresh communication and applicable validity flags. Unsupported values show N/A; unavailable or stale values show Unknown.

UC_ComponentStatus: ST_ComponentStatus.eState, ePreviousState, bSetupValid, bConfigValid, nConfigRevision, nActiveRequestId, nDiagnosticCount, bRecoveryPending, eRecoveryMode. Display identity from stIdentity; do not invent a busy or ready field.

UC_CommunicationStatus: ST_CommunicationStatus.eConnection, eSynchronization, eRecovery, eAuthority, bFeedbackFresh, tFeedbackAge, bDispatchPermitted, bNativeFaultActive, bCommandOutcomeUnknown. Show native command state separately from ST_CommandStatus.eState only if bValid and feedback fresh; include nCommandID and nErrorId.

UC_ControllerMotionStatus: ST_ControllerStatus.bConnected, bOperational, bControllerReady; ST_MotionStatus.bMoving, bMotionStopped, bPaused, eMotionEvidence gated by bFeedbackValid and freshness; ST_StopStatus.eProgress, bStandstillVerified gated by bFeedbackValid and freshness; ST_UnitStatus.bPowered, bHomed, bError, bEmergencyStop, bProtectiveStop, bInCollision gated by freshness and availability. Never treat unknown as standstill or safety clearance.

UC_ExecutionRecoveryStatus: ST_ExecutionStatus.nExecutionId, eState, eOutcome, eResult, nDiagnosticId gated by bValid; ST_CommunicationStatus.eErrorProcessing, nRecoveryStep, nPendingErrorPlans, bErrorPlanOverflow, bRecoveryAuthorizationRequired, bContinuationAuthorized, eEffectiveContinuation. Display only; no recovery or continuation commands in this batch.

UC_DeviceTable: stable device identity, type, component state, communication state, motion evidence, diagnostic count. Selecting a row updates display context only. No implicit device creation or hard-coded robot count.

## Acceptance
Compile native objects in TwinCAT; check all three visualization runtimes. Verify no device selected, unsupported capability, stale feedback, disconnected device, active motion, pending recovery, multiple pending plans and overflow. Verify selection changes cannot issue commands. No runtime tests performed yet.
