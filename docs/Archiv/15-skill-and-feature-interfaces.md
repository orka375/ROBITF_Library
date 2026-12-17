# Skill, inheritance and composition interfaces

This is a proposed interface contract for the TwinCAT library structure in [14-project-structure.md](14-project-structure.md). It develops the current project discussion; it is additional documentation and does not modify the PDF transcriptions. Signatures below are design notation, not compilable Structured Text declarations.

## 1. Common contract and specific capabilities

Every composed feature exposes a controllable lifecycle through `I_Feature`, plus a feature-specific interface. Inherited layers and composed features also contribute guards and hooks through the lifecycle participant contract. A composed feature has its own state; an inherited layer contributes to its instance's state engine.

| Contract | Responsibility |
| --- | --- |
| `I_Setup` | Bind dependencies and verify references, structural ownership and scheduling. |
| `I_Configurable` | Stage, validate and apply configuration. |
| `I_Checkable` | Report current readiness and execution prerequisites without changing anything. |
| `I_StateParticipant` | Combine those three contracts with transition guards, cyclic updates and state hooks. |
| `I_Feature` | Public feature control: setup, configuration, start, stop, reset, checks and state. Extends `I_Component`. |
| `I_ComponentFeature` | A controllable feature registered with a host. Extends `I_Feature` and `I_StateParticipant`. |
| `I_Component` | Public component identity, lifecycle status and control requests. Extends `I_Setup`, `I_Configurable` and `I_Checkable`. |
| `I_Executable` | Execution requests, execution status and results. Extends `I_Component`. |
| `I_Skill` | Skill specialization of `I_Executable`; has the same execution controls. |
| Specific capability | The feature's typed functionality, for example `I_Connection`, `I_Tool`, `I_Payload` or `I_Pick`. |

For example, `I_ToolFeature` extends `I_ComponentFeature` and `I_Tool`. `FB_ToolFeature` implements `I_ToolFeature`, so that interface exposes both common controls and tool-specific behavior. Consumers can receive the narrower `I_Tool` capability when feature lifecycle control is unnecessary.

Keep the neutral `I_Executable` contract for operations, skills, procedures and processes. A skill is an executable with a reusable application purpose. It can be owned and exposed by a station through composition without inheriting from that station.

```mermaid
classDiagram
    I_StateParticipant <|-- I_ComponentFeature
    I_Component <|-- I_Feature
    I_Feature <|-- I_ComponentFeature
    I_Component <|-- I_Executable
    I_Executable <|-- I_Skill
    FB_Component <|-- FB_Executable
    FB_Executable <|-- FB_Skill
    FB_Skill <|-- FB_Pick
    FB_Component *-- I_StateParticipant : registered contributions
    FB_Station *-- FB_Pick : owns
    FB_Pick ..> I_Manipulator : requires
    FB_Pick ..> I_Gripper : requires
```

### Every feature has a control interface

```text
I_Feature extends I_Component
    Setup(context)                  -> SetupReport             // inherited
    CheckSetup()                    -> SetupReport             // inherited
    Config(request)                 -> RequestReceipt
    CheckConfig(candidateRevision)  -> ConfigReport            // inherited
    ApplyConfig(candidateRevision)  -> ConfigApplyResult       // inherited
    Check(context)                  -> CheckReport             // inherited

    Start(request)                  -> RequestReceipt
    Stop(request)                   -> RequestReceipt
    Reset(request)                  -> RequestReceipt

    GetState()                      -> ComponentState
    GetStatus()                     -> FeatureStatus

I_ComponentFeature extends I_Feature, I_StateParticipant

I_ConnectionFeature extends I_ComponentFeature, I_Connection
I_ToolFeature       extends I_ComponentFeature, I_Tool
I_PayloadFeature    extends I_ComponentFeature, I_Payload
```

`GetStatus` has the common component-status shape with a feature-specific payload. It includes current/previous state, setup/config validity and revisions, pending request and outcome, blockers, and diagnostics. Separate read-only `GetState` access is convenient for state checks. These are design-level interface relationships; their concrete declarations must use the target platform's supported type conventions.

`Config(request)` is the convenient public operation that stages, validates and applies a candidate through the existing configuration coordinator. It accepts an immutable configuration handle with schema/type and revision identity; the specific feature interface can provide a typed configuration entry point, such as `ConfigConnection(ST_ConnectionConfig)`. Both entry points use the same pipeline. Host-wide changes retain the coordinated validation/publication rules below. Accepted configuration requests remain pending until application completes, with their outcome exposed in feature status.

`Start` activates the feature's behavior: for a connection feature this can establish/monitor communication; for a timeout feature it enables supervision. `Execute` on an executable starts a particular workload. Start success requires the feature-specific activation conditions to be confirmed. A feature with no physical startup work can complete activation immediately once checks pass.

Use the common lifecycle vocabulary for feature state:

```text
UNAVAILABLE -> INITIALIZING -> NOT_READY -> READY
READY or STOPPED -> STARTING -> EXECUTING
STARTING or EXECUTING -> STOPPING -> STOPPED
blocking failure -> FAULTED
```

Setup establishes structure, and configuration establishes valid parameters; neither implicitly starts feature behavior. Setup/configuration validity are status fields rather than additional lifecycle states. `EXECUTING` means that feature behavior is active, including continuous monitoring. `STOPPED -> STARTING` requires current setup/configuration/start checks to pass. Reset is accepted only after affected activity is quiescent or explicitly reconciled; it clears acknowledged recoverable errors, retains valid bindings/configuration, and returns through readiness evaluation. Unresolved activity or process inconsistency requires recovery. Reset does not implicitly start the feature.

The host's composition policy declares which features start with it, start dependencies before their dependents, and remain active during pause/stop/fault handling. Stopping a required feature while the host depends on it must be rejected or coordinated with host interruption; it cannot silently remove required checks. Inactive features remain registered and report their inactive state as a blocker where required. In particular, communication/feedback features can remain active until equipment termination has been confirmed.

The feature owns its local lifecycle engine and contributes votes/hooks to its host's separate engine. `HostId` in callback contexts identifies whose transition is being observed. Host callbacks must not overwrite the feature's local state; activation/termination occurs through its request processor. The feature's single cyclic owner advances its local engine once, and inherited layer contributions remain internal helpers without independent lifecycle requests.

## 2. Setup, config and check have different meanings

| Method | Inputs | Returns | Required behavior |
| --- | --- | --- | --- |
| `Setup(context)` | `ST_SetupContext` | `ST_SetupReport` | Resolve and bind dependencies; register contributions; validate structure. Never start equipment or reserve execution resources. |
| `CheckSetup()` | None | `ST_SetupReport` | Verify required references, dependency compatibility, ownership and registration. Read only. |
| `StageConfig(config)` | Feature-specific typed configuration | `ST_ConfigStageResult` | Copy a candidate configuration into bounded staging storage and return its candidate revision. |
| `CheckConfig(candidateRevision)` | Staged revision | `ST_ConfigReport` | Validate required values, ranges, units, cross-field constraints and compatibility across participants. Read only. |
| `ApplyConfig(candidateRevision)` | Validated staged revision | `ST_ConfigApplyResult` | Apply the exact validated candidate at an allowed lifecycle boundary. |
| `Check(context)` | `ST_CheckContext` | `ST_CheckReport` | Evaluate current readiness, interlocks, data quality and execution prerequisites. Read only; does not acquire resources. |

`I_Setup` declares `Setup` and `CheckSetup`. `I_Configurable` declares `CheckConfig` and `ApplyConfig`; each capability supplies its typed `StageConfig`, such as `I_Pick.StageConfig(ST_PickConfig)`. This keeps parameter types explicit without introducing untyped pointers. The host configuration coordinator stages all affected participants as one candidate revision. Public component calls coordinate the complete participant set; participant calls only handle that participant's contribution.

`I_Checkable` declares `Check`. Its context contains `Purpose` (`Readiness`, `Execute`, `Resume` or `Retry`), the caller and execution identity, a proposed immutable parameter snapshot when relevant, and the current snapshot revision. Setup and configuration diagnostics may be included in its report, but the three checks remain separately callable.

Every report contains `ParticipantId`, `Status`, bounded diagnostic entries and an overflow indicator. Each diagnostic identifies its code, dependency or parameter, and explanation. Setup/configuration reports include the checked revision. A check report includes the snapshot revision and blockers. An overflow must never turn a failed check into success.

### Setup context and ownership

`ST_SetupContext` contains `HostId`, `ParticipantId`, `OwnerId`, `CycleOwnerId` and a dependency resolver. Required dependencies are declared by role and capability, for example `Manipulator : I_Manipulator` and `Gripper : I_Gripper`.

| Relationship | Meaning | Validation |
| --- | --- | --- |
| Structural owner | Owns the instance and its lifecycle. | Exactly one owner; no ownership cycles or conflicting hosts. |
| Cycle owner | Calls the instance's cyclic entry point. | Exactly one scheduler; a dependency reference does not create a second cycle call. |
| Dependency | Uses an existing instance through an interface. | Required reference is present, of the expected capability and valid for its registered binding generation. |
| Execution owner | Holds the current authority to command a resource. | Checked during execution using the run's resource token; never assumed from structural ownership. |

Bind all instances before running final `CheckSetup` across the graph. A dependency may be structurally valid before it is operationally ready. Calling `Setup` again with the same context is idempotent. Rebinding requires quiescent execution and invalidates affected configuration validation, prepared requests and retry checkpoints. Raw pointers, if an adapter requires them, stay behind its capability interface and are validated before use.

### Configuration lifecycle

Configuration is accepted only when execution and all dependent command activity are quiescent. The coordinator first validates every participant against the complete candidate, then publishes one active configuration revision. Publication and participant application must complete before readiness is restored. If application fails, retain a configuration fault and block execution until a consistent revision is restored; do not advertise a partially applied configuration as valid.

Execution parameters are separate from persistent configuration. `Execute` validates and copies typed parameters into an immutable run snapshot. Mutating the caller's original parameter structure cannot alter the running skill.

## 3. Participation in state transitions

`I_StateParticipant` provides the following methods in addition to setup, configuration and checks:

```text
Update(context : ST_CycleContext) -> ST_UpdateResult
EvaluateTransition(context : ST_TransitionContext) -> ST_TransitionVote
On_StateExit(context : ST_TransitionContext) -> ST_HookResult
On_StateEnter(context : ST_TransitionContext) -> ST_HookResult
On_StateExecute(context : ST_StateContext) -> ST_HookResult
```

`Update` refreshes local feedback and feature state once per PLC cycle. The engine freezes the resulting observation snapshot before evaluating checks and transitions. `On_StateExecute` performs the current state's bounded cyclic work; guards and checks only read the snapshot.

`ST_TransitionContext` contains:

| Field | Purpose |
| --- | --- |
| `HostId`, `TransitionId`, `CycleId` | Identify one proposed transition. |
| `Domain` | `Lifecycle` or `Sequence`. |
| `FromState`, `ToState` | Lifecycle states or sequence state IDs appropriate to the domain. |
| `Cause` | Request, completion, interruption, retry, fault or recovery. |
| `RequestId`, `ExecutionId`, `AttemptId` | Correlate external requests and command attempts when applicable. |
| `SnapshotRevision`, `ConfigRevision`, `BindingGeneration` | Define the data and dependencies being evaluated. |

`ST_TransitionVote` contains `Decision` (`Allow`, `Wait`, `Deny`), `ParticipantId` and bounded reason entries. Votes are returned independently; participants cannot overwrite each other's decisions.

```text
aggregate = Deny  if any applicable participant returns Deny
aggregate = Wait  otherwise if any applicable participant returns Wait
aggregate = Allow otherwise
```

`Allow` means this participant has no objection, including when the transition is irrelevant to it. `Wait` means an accepted request remains pending while a condition can become true. `Deny` rejects the proposed transition with reasons. A pending request has a deadline; it must complete, be cancelled, be superseded by stop/fault or finish with a reported failure.

Every inherited layer and composed feature may restrict ordinary transitions. Only the host's transition engine selects and commits the next state. Participants never write the host state or silently replace its target.

### On_XX hooks

The three generic hooks cover every lifecycle state and every sequence state. A layer or feature can internally dispatch to named handlers such as:

```text
On_ReadyEnter()
On_StartingEnter()
On_ExecutingCycle()
On_PausingEnter()
On_PausedEnter()
On_ResumingEnter()       // STARTING with Cause = Resume
On_StoppingEnter()
On_FaultedEnter()
On_RecoveringEnter()
On_CommandEnter(commandContext)
On_CheckCycle(checkContext)
```

These are convenience handlers behind the generic hooks, not a second independent callback path. One event must not invoke the same behavior twice.

Entry and exit hooks run once per committed transition; execute hooks run once per active cycle. Hooks are bounded and nonblocking. They may enqueue correlated actions or events. They cannot veto an already committed transition or recursively change state. A hook failure is reported to the engine, which inhibits further forward execution and applies fault/termination handling. Already issued external actions cannot be rolled back by changing the software state.

## 4. Inheritance and composition use one dispatcher

Use the existing inheritance structure for fundamental types:

```text
FB_Component
  FB_Device
    FB_Robot
      FB_Manipulator
  FB_Executable
    FB_Operation
    FB_Skill
      FB_Pick
    FB_Procedure
    FB_Process
```

Each layer registers a separate contribution object implementing `I_StateParticipant`, with an explicit applicable domain or domains. Each composed feature registers through `I_ComponentFeature`, which uses the same participant contract. Registering the most-derived FB several times through the same virtual interface does not create separate layer contributions and is prohibited.

For example:

```text
FB_Pick participant list:
  1. Component contribution          inherited layer
  2. Executable contribution         inherited layer
  3. Skill contribution              inherited layer
  4. Pick contribution               concrete layer
  5. Resource feature                composition
  6. Timeout feature                 composition
  7. Recovery feature                composition
```

The host owns a bounded, ordered registry. Setup verifies required contributions against the concrete type's declared layer manifest, rejects duplicates/capacity overflow, and freezes the registry. Layer contributions are owned helpers, not independently scheduled components. The dispatcher always calls them directly, once each. Mandatory inherited checks therefore do not depend on remembering an overridden parent call.

| Phase | Invocation order |
| --- | --- |
| Setup binding | Base layer to concrete layer, then features in declared dependency order. |
| Final setup/config checks | All participants after graph binding/staging is complete. |
| Update, check and guard evaluation | Registry order, collecting every applicable diagnostic. |
| State exit | Reverse registry order. |
| State entry and cyclic execution | Registry order. |

The public `Cyclic`, request validation and transition aggregation entry points are non-overridable engine operations. Keep lifecycle and sequence state storage private to their engines. Customization occurs through registered participants and capability implementations.

For ordinary transitions the engine evaluates legality and core conditions, gathers all votes against one snapshot, and then calls exit hooks, commits the state and calls entry hooks. Stop/fault events received during evaluation supersede a forward transition before commit. A cycle processes bounded work; callbacks enqueue new events for subsequent processing instead of starting nested transitions.

### Interruption rules

Ordinary readiness guards must not block entry into `STOPPING`, `FAULTED` or `RECOVERY_REQUIRED`. The engine enforces this by transition class; a missing connection or invalid configuration cannot prevent termination handling. Control authority is still checked for user requests, while internally detected faults always enter the fault path.

Completion of interruption is different: `STOPPING -> STOPPED` requires confirmed termination of affected commands. An unresolved command prevents a successful stop result. If the stop deadline expires, enter `FAULTED`, retain the unresolved command record and execution resource restrictions, and continue termination/reconciliation handling. A software fault state does not itself prove equipment has stopped.

## 5. Skill control interface

`I_Skill` inherits the following controls from `I_Executable`. Setup/configuration methods are available through the associated component contracts. Parameters and results remain typed through the skill's specific capability, for example `I_Pick`.

| Method | Input | Effect |
| --- | --- | --- |
| `Check(context)` | Proposed purpose, parameters and caller context | Report whether execution/control prerequisites currently hold. |
| `Execute(request)` | Request ID, caller authority, typed parameter snapshot | Accept a new run and assign an execution ID; start through `STARTING`. |
| `Pause(request)` | Request ID, execution ID, caller authority | Suspend active work through `PAUSING`; retain context. |
| `SetSafeState(request)` | Request ID, execution ID if present, interruption mode, caller authority | Request and confirm the configured application interruption condition through the same coordinator used by pause, stop and fault handling. |
| `Resume(request)` | Request ID, execution ID, caller authority | Continue suspended work through `STARTING` with cause `Resume`; preserve the active command attempt. |
| `Stop(request)` | Request ID, execution ID, caller authority | Terminate the run through `STOPPING`. |
| `RetryLastCommand(request)` | Request ID, execution ID, checkpoint ID, caller authority | Validate replay and restart the command referenced by the retained checkpoint. |
| `Recover(request)` | Request ID, execution ID if present, recovery plan, caller authority | Restore consistency through `RECOVERING`; never silently replay a command. |
| `Reset(request)` | Request ID, caller authority | Acknowledge a terminal outcome; re-evaluate readiness or require recovery. |
| `GetStatus()` | None | Return lifecycle state, sequence state, pending control, active IDs, progress and blockers. |
| `GetResult(executionId)` | Execution ID | Return a retained running or terminal result, or `NotFound` if outside bounded retention. |

Typed `Execute` and `GetResult` are declared on the skill-specific capability. The generic `I_Executable.Execute` uses an immutable parameter-set handle validated against the executable's declared schema; generic results use a corresponding result handle. Both routes reach the same request processor and run context. Handles carry type/schema and revision identifiers and have defined ownership and retention, so the generic interface does not require arbitrary memory pointers.

Every control method returns immediately with `ST_RequestReceipt`: `Accepted` or `Rejected`, a reason, `RequestId` and the associated `ExecutionId` if applicable. Accepting `Execute` reserves the run ID and parameter snapshot before any cyclic work starts. Acceptance is not completion. `GetStatus` exposes the pending control result; the final execution result includes `Completed`, `Stopped` or `Failed` and diagnostics. Resetting lifecycle state does not erase a retained execution result.

Repeated submission of the same caller/request ID with the same payload returns the original receipt within the declared request-retention window. Reusing that ID with different content is rejected. The component serializes conflicting controls; stop supersedes pending execute/resume/retry. Faults take precedence over forward progress. A successful preflight `Check` is advisory: the engine rechecks when processing the request and immediately before dispatching a command.

### SetSafeState and interruption coordination

`I_Executable.SetSafeState(request)` returns a request receipt, not a Boolean indicating that the requested condition has already been reached. Here, safe state means the application-defined interruption condition for this executable and its current work. It is not an additional lifecycle state or a claim about a safety-rated control function.

```text
ST_SafeStateRequest
    RequestId
    ExecutionId          // optional for an idle executable
    Mode                 // Pause or Stop for external callers; Fault for the engine
    CallerAuthority

ST_SafeStateContext
    SafeStateRequestId
    ExecutionId
    Mode
    PolicyId             // resolved from validated configuration and current work
    InterruptionSnapshot // retained sequence/command context
    Deadline

ST_SafeStateStatus
    SafeStateRequestId
    Mode
    Status               // Pending, Reached, Failed, Unknown
    ResumeDisposition    // ContinueAttempt, RequiresRecovery, NotResumable
    ParticipantResults[]
```

`GetStatus()` includes `ST_SafeStateStatus`. `Reached` requires current, correlated confirmation from all required participants and affected children. Accepted requests or issued output commands alone are insufficient. Missing/stale feedback is `Unknown`; a deadline expiry is `Failed`. Unsupported policies are explicit configuration errors or request rejections.

`Pause` enters `PAUSING`, freezes ordinary sequence advancement and starts the configured pause policy through the shared safe-state coordinator. The engine reaches `PAUSED` only after suspension and the requested application condition are confirmed. `Stop` similarly starts a stop policy on entering `STOPPING`; `STOPPED` requires command termination and the requested condition. Fault handling starts its configured policy immediately on entry to `FAULTED` and continues monitoring it without waiting to enter that lifecycle state.

An external `SetSafeState` request with mode `Pause` follows the pause path, including pause capability validation. Mode `Stop` follows the stop path and can also establish the configured idle interruption condition when no run exists; it must not invent an execution result for an idle instance. The engine's internal fault mode is not externally selectable. Public controls and automatic lifecycle entry use one internal coordinator; they do not recursively call each other's public request methods or create duplicate interruption actions.

Every layer or feature that contributes interruption actions implements this additional facet:

```text
I_SafeStateParticipant
    On_SetSafeState(context : ST_SafeStateContext) -> ST_ActionReceipt
    CheckSafeState(context : ST_SafeStateContext) -> ST_SafeStateContribution
```

The coordinator invokes `On_SetSafeState` once per participant per interruption request. It starts bounded, correlated actions. `CheckSafeState` observes their completion without issuing commands. Existing cyclic updates maintain any required hold behavior and monitor the reached condition while the policy remains active. Setup/configuration declares required participants, applicable modes, dependency ordering, output authority and any explicit no-action cases; absence of a required handler must not count as success. Generic state-entry hooks do not issue the same interruption actions again.

The policy belongs to the executable and current process context. For example, an interruption policy can require a gripping condition to be retained while motion is suspended; it must not equate safe state with resetting every output. Any configured interruption movement or other command follows a separate correlated interruption sequence, with command/check states and declared prerequisites. It cannot advance the suspended production sequence. Parent policies coordinate child requests under delegated authority rather than competing to write the same device outputs.

Interruption requests are idempotent. Stop/fault handling supersedes a pending pause policy without allowing a lower-priority request to weaken the active interruption requirements. The coordinator retains outstanding actions, reconciles incompatible actions, and reports when the new condition cannot be established. Configuration must explicitly define compatible policy changes; policy names alone do not establish that one physical condition is stronger than another.

Reaching an interruption condition does not automatically release resource authority. `Resume` rechecks that condition, participant guards and command context, then releases hold behavior through an authorized restart transition. It continues the same attempt only when `ResumeDisposition = ContinueAttempt`. Otherwise recovery and, where permitted, an explicit retry are required. Loss of a required confirmed condition while paused inhibits resume and enters fault handling. The safe-state coordinator continues updating in paused, stopping and faulted states.

### Main lifecycle transitions

This table specifies the execution paths; the existing availability/initialization paths remain part of the common component lifecycle.

| From | Trigger/condition | To | Context behavior |
| --- | --- | --- | --- |
| `READY` | Execute accepted; all start conditions satisfied | `STARTING` | Activate the reserved run and its immutable parameters; acquire execution resources. |
| `STARTING` | Required actions acknowledged | `EXECUTING` | Begin sequence, or continue the retained sequence for resume/retry. |
| `STARTING`, `EXECUTING` | Supported pause accepted | `PAUSING` | Freeze sequence advancement; start the configured safe-state pause policy and suspend affected children. |
| `PAUSING` | All affected work suspended and requested application condition confirmed | `PAUSED` | Preserve command, sequence and resource context; maintain the interruption condition. |
| `PAUSED` | Resume accepted | `STARTING` | Continue the same command attempt; sequence check remains associated with it. |
| `PAUSED` | Retry accepted | `STARTING` | Prepare a new attempt at the checkpoint's command state. |
| Active execution state, including `PAUSED`/`RECOVERING` | Stop accepted | `STOPPING` | Cancel pending forward work; start the configured safe-state stop policy and terminate active children. |
| `STOPPING` | Termination and requested application condition confirmed | `STOPPED` | Finalize result as stopped; invalidate replay checkpoint. |
| `EXECUTING` | Sequence finished and children terminal | `READY` | Finalize completed result and release resources. |
| Any operational state | Blocking fault | `FAULTED` | Inhibit forward execution; start the configured safe-state fault policy and reconcile/terminate active work. |
| `FAULTED`, `STOPPED` | Reset; unresolved process/command state | `RECOVERY_REQUIRED` | Retain diagnostic/reconciliation context. |
| `RECOVERY_REQUIRED` | Recover accepted | `RECOVERING` | Run an explicit bounded recovery plan. |
| `RECOVERING` | Consistency restored; suspended run remains eligible | `PAUSED` | Permit a separate resume or retry request. |
| `RECOVERING` | Consistency restored; no resumable run | `NOT_READY` | Finalize any abandoned run, then recheck readiness. |
| `STOPPED`, `FAULTED` | Reset; no unresolved work or process inconsistency | `NOT_READY` | Recheck readiness before accepting another run. |
| `NOT_READY` | Setup, config and readiness checks pass | `READY` | Accept new execution requests. |

Unsupported pause/resume/retry returns an explicit rejection. Pause/resume/stop/recovery deadlines and failures are handled by the engine; they cannot leave a request pending indefinitely. `Stop` terminates a run, so a stopped run cannot be resumed or retried. A new `Execute` starts a new run. A faulted run can retain a checkpoint for recovery, but retry requires return to a consistent `PAUSED` state first.

## 6. Internal skill sequence: command states and check states

The public lifecycle answers whether the skill is ready, executing, paused or faulted. The internal sequence answers which action or completion check is active. During normal sequence progress the main lifecycle remains `EXECUTING`.

| State kind | Responsibility | Permitted external action |
| --- | --- | --- |
| `CommandState` | Dispatch one identified command attempt and handle its acceptance. | Issue the declared correlated command once for that attempt. |
| `CheckState` | Observe completion of the associated accepted command. | Read correlated status/feedback; never resend the command. |

```text
CMD_MoveApproach -> CHECK_MoveApproach
                -> CMD_CloseGripper -> CHECK_CloseGripper
                                    -> CMD_MoveRetract -> CHECK_MoveRetract
                                                      -> sequence complete
```

Each arrow is requested from the sequence engine and evaluated through the same participant mechanism with `Domain = Sequence`. A guard can hold or reject internal advancement just as it can influence the main lifecycle. Sequence entry hooks and command dispatch only run when the lifecycle permits execution; no ordinary command is sent while paused, stopping or faulted. Feedback updates and termination/recovery work continue in those states.

### State contracts

| Contract | Methods | Result |
| --- | --- | --- |
| `I_SequenceState` | `Enter(context)`, `Tick(context)`, `Exit(context)` | `ST_StateResult` with `Pending`, `Advance`, `Complete` or `Failed`, and an optional declared successor. |
| `I_CommandState` extends `I_SequenceState` | `GetCommandDescriptor()`, `GetRetryPolicy()` | Declared command/check pairing, command target, timeout and replay policy. |
| `I_CheckState` extends `I_SequenceState` | `GetCommandStateId()` | Explicit command state whose current attempt is observed. |

The state callbacks implement sequence behavior; participant hooks observe/contribute host-wide behavior. The engine invokes each callback once in its defined phase. `I_CommandState.Enter` prepares the command record. `Tick` dispatches only while that attempt is `NotSent`, after transition approval and a final authority check. Once dispatch is recorded, subsequent ticks only reconcile acceptance; they never issue another logical attempt. This also handles synchronous acceptance without sending twice.

A command advances to its check state only when acceptance is confirmed. The check state waits for completion matching `ExecutionId`, `CommandInstanceId` and `AttemptId`, with fresh valid feedback. Old `Done` flags do not satisfy a new attempt. A rejected command fails explicitly; a timeout with unknown acceptance enters reconciliation/recovery rather than being treated as unsent. Timeout policies distinguish active execution time from pause duration and include a separate wall-clock reconciliation deadline.

Setup validates unique state IDs, a defined initial state, valid successors, command/check pairings, retry targets and bounded state storage. Branches and loops are allowed, but command invocations receive unique `CommandInstanceId` values within the run. Each concurrent branch, if supported later, requires its own checkpoint; a single global last-command field is sufficient only for a sequential skill.

## 7. Returning to the last command state

Expose `RetryLastCommand`, with a retained command checkpoint. `PreviousState` alone is insufficient: the previous state might be a check, and branches or loops make numeric backtracking ambiguous.

`ST_CommandCheckpoint` contains:

| Field | Meaning |
| --- | --- |
| `CheckpointId`, `ExecutionId` | Identify the checkpoint and owning run. |
| `CommandStateId`, `CheckStateId`, `CommandInstanceId` | Identify the exact logical command invocation and its completion state. |
| `AttemptId`, `ExternalCommandId` | Identify the currently dispatched attempt and its external correlation. |
| `ParameterSnapshotId`, `ConfigRevision`, `BindingGeneration` | Freeze the command inputs and dependency interpretation. |
| `DispatchStatus` | `NotSent`, `AcceptanceUnknown`, `Accepted`, `Completed`, `Rejected` or `Terminated`. |
| `RetryPolicy`, `AttemptCount`, `MaxAttempts` | Define replay eligibility and bounds. |
| `ResourceTokenId` | Identify execution authority that must be revalidated. |

The engine creates the checkpoint before a command can be dispatched, updates its acceptance/outcome, and keeps it while that command's check state is active. It replaces the checkpoint only when a new logical command invocation is entered. Completing or stopping the run invalidates retry eligibility; diagnostic history may still retain the record.

```mermaid
stateDiagram-v2
    CMD_CloseGripper --> CHECK_CloseGripper: acceptance confirmed
    CHECK_CloseGripper --> CMD_MoveRetract: completion confirmed
    CHECK_CloseGripper --> PAUSED: suspension confirmed
    PAUSED --> CHECK_CloseGripper: Resume, same attempt
    PAUSED --> CMD_CloseGripper: RetryLastCommand, new attempt
```

This diagram combines lifecycle suspension with sequence locations to show the difference. If suspension occurs while the command is still awaiting acceptance, resume returns to that acceptance/reconciliation phase instead of jumping to the check state.

### Retry contract

1. Require a matching execution/checkpoint ID and a consistent `PAUSED` run. Freeze ordinary sequence progress while preparing retry.
2. Recheck setup bindings, configuration revision, immutable parameters, caller authority, resource authority and all applicable retry guards.
3. Reconcile the previous attempt. Unknown acceptance/outcome requires the adapter's query/deduplication contract or explicit recovery. An active old attempt must be terminated or explicitly reconciled before replacement.
4. Evaluate the command's declared replay policy: `Never`, `Repeatable`, or `RequiresRecovery`. Even a completed repeatable command requires an explicit retry request and current process checks.
5. Prepare the retry target and restart the lifecycle through `STARTING`. Once execution is authorized, commit re-entry to the checkpoint's `CommandStateId` through the sequence transition engine with cause `Retry`. At that commit, retain the previous attempt in bounded history, increment `AttemptId` and clear attempt-local acceptance/completion observations. A blocked retry preparation does not modify the old checkpoint.
6. Dispatch the new attempt only after that authorized sequence re-entry. Keep the same `ExecutionId`, logical `CommandInstanceId` and immutable inputs; use a new external correlation ID for the new attempt.

Transport retransmission, if supported, reuses the same attempt/correlation identity and follows the adapter's deduplication contract. An intentional retry creates a new attempt. `Resume` creates neither a new logical command nor a new attempt. A sequence re-entry for retry is an explicit transition even when the target command state equals the current sequence state.

Checkpoints are valid only for the live runtime session by default. PLC restart or changed binding/configuration generations invalidate automatic replay until recovery explicitly reconstructs and validates the execution context. A stored checkpoint alone does not establish the physical outcome of a command.

## 8. Combining skills and other components

| Combination | Contract |
| --- | --- |
| Component + feature | Host owns and registers the feature through `I_ComponentFeature`, coordinates its setup/config/start/stop/reset, and receives guards/hooks and the specific capability. |
| Station + skill | Station owns/exposes the skill; the skill retains its own lifecycle and sequence engines. |
| Skill + device | Skill depends on device capability interfaces and issues correlated requests under execution authority. |
| Skill + child operation/skill | Parent coordinates each child's independent execution ID, result and control capabilities. |
| Component + executable feature facade | An `I_ComponentFeature` facade can reflect a separately owned executable into host guards/hooks; it does not schedule that executable again. |

A parent component does not automatically copy the state of its children. Its participants evaluate which children matter for the proposed transition. Pause completes only when all affected children confirm suspension and the configured interruption condition; stop completes only when all affected children confirm termination and that condition. Unsupported child controls require an explicitly declared alternative policy or rejection before execution is advertised as pausable.

Nested execution uses delegated resource authority from the parent. It must not acquire the same exclusive resource a second time under an unrelated owner. Resource acquisition is bounded, follows a declared ordering and has rollback on partial acquisition failure. Authority is revalidated before each command, resume and retry. Resource authority is released only after dependent work is reconciled; a terminal software error alone is insufficient.

Each instance has one cyclic owner regardless of how many parents or registries expose its interfaces. Exposure, dependency and ownership remain separate relationships.

## 9. Library placement and acceptance criteria

| Library | Additions |
| --- | --- |
| `Robitf_Common` | Public interfaces; lifecycle/sequence contexts; votes; reports; request/result types; command checkpoint contracts. |
| `Robitf_Core` | Participant registry, setup/config coordination, lifecycle engine, dispatcher and request tracking. |
| `Robitf_Features` | Resource, timeout, connection, configuration and recovery participants with their capability interfaces. |
| `Robitf_Execution` | Executable/skill bases, sequence engine, command/check states and retry coordination. |
| `Robitf_Devices` | Device capability implementations and inherited layer contributions. |
| `Robitf_Adapter_<Vendor>` | Native command correlation, transport handling and outcome reconciliation. |

Implementation is acceptable when these behaviors are demonstrated:

- Every declared inherited layer and registered composition contributes once to setup, config, checks, guards and applicable hooks; missing/duplicate contributions fail setup.
- Every composed feature exposes the common control/state contract through its specific feature interface; setup/configuration do not start it, and reset does not restart it.
- Required inactive/stopped features block applicable host transitions, and composition start/stop ordering preserves required monitoring during interruption.
- A participant's denial cannot be overwritten by a later participant, and a check has no command/resource side effects.
- An invalid binding or configuration blocks execution with an attributable diagnostic.
- Command ticks never produce duplicate logical dispatches, and a check state cannot resend its command.
- Stale completion from an earlier run, loop invocation or attempt cannot complete the current check.
- Pause/resume retains the active attempt; retry re-enters its declared command state with a new attempt and unchanged input snapshot.
- Unknown command outcome blocks replay until reconciliation/recovery resolves it.
- Stop/fault processing preempts forward work, and stop completion waits for confirmed child termination.
- Pause/stop/fault handling starts the appropriate safe-state policy once; completion requires correlated participant/child feedback, not request acceptance.
- Safe-state actions and hold behavior continue while ordinary execution is suspended; unavailable feedback, timeout and policy escalation produce explicit results.
- Resume is blocked when interruption actions have invalidated command context or the required interruption condition has been lost.
- Configuration changes, dependency rebinding and runtime restart invalidate incompatible checkpoints.
- Exposing or composing a child does not cause it to be scheduled twice.

No PLC implementation or TwinCAT compilation is included in this definition.
