# Controller error handling and recovery

Source: PDF pages 16–38. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 16

```text
You said:


                                               im writing a software for robot controller. what else could be
                                               important for the design of the error mode/recovery


     ChatGPT said:

     When designing the error handling and recovery architecture of a robot controller, I would go
     beyond the individual stop and recovery commands we discussed.

     The fundamental challenge is that a robot can be technically operational, but not safe to
     move, or safe to move, but not ready to continue its task.

     A robust controller should distinguish between:

            Robot hardware and drive state
            Safety system state
            Motion execution state
            Program execution state
            Error and fault state
            Communication state
            Physical process state
            Recovery state
            Control authority and operating mode

     These states should not be unnecessarily coupled into one large state machine.


     1. Error classification
     Not every error should lead to the same reaction. Introduce a structured error classification.

     Severity             Description                       Example                        Reaction

     INFO                 Informational event               Calibration completed          Log only

     WARNING              Operation remains                 Motor temperature              Notify
                          possible                          approaching limit




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  16/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 16, relevant subject portion](assets/05-page-016.png)

</details>

## PDF page 17

```text
12/9/26, 9:55 AM                                                          Robot Stop Methods




     DEGRADED            Restricted functionality           Non-critical sensor unavailable    Restrict operation

     RECOVERABLE         Operation interrupted              Motion planning failed             Hold or stop affected
                                                                                               operation

     FAULT               Normal operation                   Drive fault                        Stop and inhibit operation
                         unavailable

     CRITICAL            System integrity                   Invalid position feedback          Inhibit motion
                         compromised

     SAFETY              Safety function activated          E-Stop, protective stop            Safety system determines
                                                                                               reaction


     I would treat safety events as a separate classification dimension rather than simply the highest
     software error severity. An E-Stop activation is not necessarily a malfunction.

     Each error should have additional attributes:

     Attribute                                Possible values

     Source                                   Drive, motion, application, safety, communication

     Scope                                    Axis, robot, tool, cell, system

     Persistence                              Transient, persistent, intermittent

     Latching                                 Latched, non-latched

     Recoverability                           Automatic, manual, service required

     Motion impact                            None, restricted, stopped, inhibited

     Program impact                           Continue, pause, abort

     Position validity                        Valid, uncertain, invalid

     Recovery strategy                        Retry, reset, replan, reinitialize, etc.

     Restart authorization                    Required or not required

     Root cause                               Primary or consequential error


     This allows you to define an error-response policy instead of implementing a different error-
     handling mechanism for every component.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                              17/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 17, relevant subject portion](assets/05-page-017.png)

</details>

## PDF page 18

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



     2. Separate state machines
     Avoid implementing a single enum that contains everything, such as IDLE , RUNNING , ERROR ,
      ESTOP , PAUSED , RECOVERING .

     This becomes difficult to maintain because multiple conditions can exist simultaneously.

     Instead, I would use several parallel state machines.


        Safety state

                   Normal                          P-Stop                       E-Stop           Safety fault


        Drive state

                   Disabled                       Enabling                      Enabled               Fault


        Motion state

                   Standstill                      Moving                      Stopping          Unknown


        Program state

                      Idle                        Running                       Paused            Aborted


        Health state

                   Healthy                        Warning                      Degraded               Fault


        Recovery state

                    None                          Required                    Recovering              Failed


        Operating mode

                         Manual                                  Automatic                  Maintenance


        Control authority

                             Local                                Remote                       None


        Communication state

                       Connected                                 Degraded                      Lost


        Example snapshot of a controller after an E-Stop. Highlighted values represent the currently active states.


     This allows you to represent situations such as a healthy robot with disabled drives, a paused
     program and an active emergency stop.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                        18/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 18, relevant subject portion](assets/05-page-018.png)

</details>

## PDF page 19

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     The OPC UA Robotics specification also distinguishes between safety states, operational modes
     and system operation state machines. It is a useful reference for designing your controller
     interface.       Part 1: Vertic… +1




     3. Error lifecycle
     An error should be an object with its own lifecycle, not just an error code or Boolean flag.




                                                             DETECTED



                                                                 ACTIVE



                                                      ACKNOWLEDGED



                                                      CAUSE RESOLVED



                                                                 CLEARED



                                                             ARCHIVED


        Illustrative error lifecycle. Acknowledgment and cause resolution may occur in either order and should
        be tracked independently.


     The following actions must have different meanings:

     Action                        Meaning

     Acknowledge                   Operator has seen the error

     Resolve                       Physical or logical cause has disappeared




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                   19/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 19, relevant subject portion](assets/05-page-019.png)

</details>

## PDF page 20

```text
12/9/26, 9:55 AM                                                         Robot Stop Methods




     Clear                        Remove the error from the active error list when allowed

     Reset                        Reset a latched subsystem or fault

     Recover                      Restore a valid operational condition

     Retry                        Repeat a failed operation

     Restart                      Intentionally initiate execution again

     Dismiss                      Hide a notification without resolving its cause


     For example, acknowledging an overheating error does not mean that the motor has cooled
     down.


     4. Centralized error manager
     I would introduce a central error manager that receives errors from all subsystems and
     determines the appropriate software response.


                         Drives                                     Sensors                          Motion planner


                   Program executor                              Communication                        End effector




                                                       Central Error Manager
                                      Classification · Correlation · Prioritization · Error policy




                            Motion Manager                                                Recovery Manager


                            Program Manager                                              Event Logger / HMI




                                                   Independent safety system
                                       Safety PLC · Safety controller · Drive safety functions

        The ordinary error manager observes safety status but must not override safety functions or become a
        dependency for their execution.


     Responsibilities of the error manager include error registration, deduplication, timestamping,
     escalation, recovery policy selection, root-cause correlation and operator notification.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                        20/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 20, relevant subject portion](assets/05-page-020.png)

</details>

## PDF page 21

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     5. Multiple simultaneous errors
     This is particularly important in robotics because one error often causes several additional
     errors.

     For example:


         Primary error
         EtherCAT communication lost



         Drive communication unavailable



         Joint position feedback unavailable



         Trajectory execution aborted



         Program execution interrupted


     The operator should see the communication failure as the likely primary cause, not five
     unrelated errors.

     Consider implementing:

           First-fault detection
           Root-cause correlation
           Parent/child error relationships
           Consequential error suppression in the HMI, without losing diagnostic records
           Stop-reason arbitration
           Error occurrence counters
           Escalation of recurring errors

     Clearing one fault must not clear other independent active faults.


     6. Error reaction matrix
     Define a reaction policy for every known error type.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                      21/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 21, relevant subject portion](assets/05-page-021.png)

</details>

## PDF page 22

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



     The following is an illustrative matrix, not a validated safety specification.

     Error                              Motion reaction                      Program             Recovery
                                                                             reaction

     Unreachable target                 Do not initiate motion               Pause               Replan

     IK solver failure                  Reject motion command                Pause               Change target

     Planning timeout                   Reject or hold affected              Pause               Retry planning
                                        operation

     Collision detected                 Configured stop reaction             Interrupt           Inspect / replan

     Joint limit violation              Configured stop reaction             Interrupt           Authorized recovery

     Encoder fault                      Inhibit motion                       Abort               Diagnose / re-reference

     Drive overheating                  Configured stop reaction             Pause               Cool down / reset

     Network loss                       Watchdog stop                        Interrupt           Reconnect /
                                                                                                 synchronize

     Gripper failure                    Application-dependent stop           Pause               Restore process state

     Invalid payload                    Reject or stop affected motion       Pause               Verify configuration

     E-Stop                             Safety-rated stop                    Interrupt           Manual reset / recovery

     Power failure                      Hardware-defined response            Interrupt           Startup recovery

     Internal software                  Defined fault response               Abort               Diagnose / reinitialize
     exception

     Real-time deadline missed          Watchdog / defined stop              Interrupt           Diagnose timing issue


     The policy should be determined by the subsystem, fault type and risk assessment—not solely
     by the error severity.


     7. Motion permissions instead of a single error mode
     A global ERROR state is often too restrictive. Sometimes automatic motion must be prohibited,
     but an authorized manual recovery movement is possible.

     I would explicitly model which actions are currently permitted.

     Condition                               Auto motion          Manual jog             Reset              Diagnostics

     Normal operation                        Yes                  Mode-dependent         —                  Yes



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                             22/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 22, relevant subject portion](assets/05-page-022.png)

</details>

## PDF page 23

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




     E-Stop active                           No                     No                     Manual release   Yes

     Position invalid                        No                     Restricted*            Conditional      Yes

     Planning error                          No, affected task      Conditional            Yes              Yes

     Process error                           No, affected task      Conditional            Yes              Yes

     Recovery required                       No                     Conditional            Yes              Yes

     Maintenance lockout                     No                     No                     No               As permitted

     Safety controller unavailable           No                     No                     Conditional      Yes


     *Only manufacturer-defined and validated procedures for the specific fault and operating
     mode.

     Conceptually, you could expose a capability interface:


     struct RobotCapabilities {
           bool canEnableDrives;
           bool canStartProgram;
           bool canResumeProgram;
           bool canExecuteMotion;
           bool canJog;
           bool canHome;
           bool canRecover;
           bool canResetFaults;
           bool canChangeMode;
     };


     These should be derived from the current controller state, rather than independently mutable
     flags.

     They are ordinary software permissions, not substitutes for safety-rated motion authorization.


     8. State validity and uncertainty
     This is one of the most important and frequently overlooked topics.

     After an error, you may no longer trust certain information.

     Information                                           Possible validity states

     Joint position                                        Valid / Uncertain / Invalid



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                             23/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 23, relevant subject portion](assets/05-page-023.png)

</details>

## PDF page 24

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




     Joint velocity                                        Valid / Uncertain / Invalid

     TCP position                                          Valid / Uncertain / Invalid

     Calibration                                           Valid / Invalid

     Payload                                               Known / Unknown

     Gripper state                                         Open / Closed / Unknown

     Workpiece position                                    Known / Unknown

     Program pointer                                       Valid / Invalid

     Trajectory                                            Valid / Interrupted / Invalid

     Environment model                                     Current / Stale / Unknown

     External axis position                                Synchronized / Unsynchronized


     A general representation could be:


     enum class Validity {
           Valid,
           Stale,
           Uncertain,
           Invalid,
           Unknown
     };


     template<typename T>
     struct StateValue {
           T value;
           Validity validity;
           Timestamp timestamp;
     };


     For instance, after losing encoder communication, the last joint position may still be stored in
     memory, but it must not be treated as the actual current position.

     Unknown must be a first-class state.


     9. Command lifecycle and stale commands
     Every motion command should have a well-defined lifecycle.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                          24/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 24, relevant subject portion](assets/05-page-024.png)

</details>

## PDF page 25

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




                                                                 RECEIVED


                                                            VALIDATED


                                                                 QUEUED


                                                            EXECUTING




              Completed                           Failed                    Canceled        Interrupted




     Additional command properties should include:

     Property                                  Purpose

     Command ID                                Uniquely identify a request

     Sequence number                           Detect out-of-order commands

     Session ID                                Identify the controlling client

     Timestamp                                 Detect stale requests

     Expiration time                           Prevent outdated execution

     Execution epoch                           Invalidate commands after stop or restart

     Cancellation token                        Support interruption

     Result code                               Explain the outcome

     Progress                                  Track partial completion

     Resume token                              Reference a recoverable execution context




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                            25/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 25, relevant subject portion](assets/05-page-025.png)

</details>

## PDF page 26

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     Example: stale command after E-Stop

     Imagine that your controller has five motion commands queued.

     An E-Stop occurs during command 2.

     After resetting the E-Stop, what should happen to commands 2–5?

     Possible policies are:

           Discard all remaining commands.
           Preserve commands but mark them invalid pending revalidation.
           Preserve execution context for an explicitly authorized resume.
           Replan all remaining commands.

     I would use an execution epoch or generation counter. On an interrupting event, invalidate the
     previous execution authorization so that old commands cannot unintentionally execute after
     recovery.


     10. Recovery manager
     Recovery should be a dedicated subsystem rather than a sequence of unrelated reset
     commands.

     It should determine available recovery strategies dynamically from active faults, state validity,
     program context, process state, operating mode and current permissions.

     An example interface:


     class RecoveryManager {
     public:
           RecoveryStatus getStatus();


           std::vector<RecoveryOption>
                   getAvailableRecoveries();


           ValidationResult
                   validateRecovery(RecoveryPlan plan);


           RecoveryResult
                   executeRecovery(
                        RecoveryPlan plan,
                        Authorization authorization
                   );



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                           26/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 26, relevant subject portion](assets/05-page-026.png)

</details>

## PDF page 27

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



             void cancelRecovery();
     };


     Potential recovery types:

     Recovery type                            Purpose

     Retry                                    Repeat a failed operation

     Resume                                   Continue an interrupted operation

     Rollback                                 Restore a previous logical state

     Replan                                   Generate a new motion trajectory

     Retreat                                  Move away from an obstacle via a validated path

     Checkpoint recovery                      Restore a known process state

     Reinitialize                             Reinitialize a subsystem

     Resynchronize                            Synchronize robot, PLC and application

     Re-reference                             Restore position validity

     Manual intervention                      Require operator action

     Service intervention                     Require maintenance personnel

     Abort                                    Discard the operation


     A recovery operation can itself fail, be canceled, encounter a new E-Stop or require further
     recovery. Design for these cases from the beginning.


     11. Automatic recovery and retry policies
     Automatic recovery can improve availability, but uncontrolled retry loops can create hazardous
     or unpredictable behavior.

     Error                                                 Potential automatic action

     Temporary planning failure                            Retry planning

     Temporary database failure                            Reconnect

     Non-critical sensor timeout                           Retry reading

     Temporary network interruption                        Reconnect without restarting motion




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                        27/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 27, relevant subject portion](assets/05-page-027.png)

</details>

## PDF page 28

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




     Drive fault                                           Only according to an explicitly validated policy

     Collision detection                                   No blind motion retry

     E-Stop                                                No automatic restart

     Unknown position                                      No ordinary motion until appropriately resolved


     Define retry limits, delays, total timeout, escalation criteria and cancellation behavior.

     For example:


     recovery_policy:
        error: PLANNING_TIMEOUT
        automatic_retry: true
        max_attempts: 3
        retry_delay_ms: 500
        total_timeout_ms: 5000
        on_exhaustion: REQUIRE_OPERATOR
        allow_motion_restart: false


     Automatic software recovery and automatic authorization of physical motion should be treated
     separately.


     12. Concurrency and race conditions
     A robot controller receives asynchronous events from multiple sources.

     What happens when:

           An E-Stop arrives during fault reset?
           A new motion command arrives while stopping?
           The user presses Start and Stop simultaneously?
           Communication is lost during recovery?
           A second error appears while clearing the first?
           The drives are enabled while the operating mode changes?
           The safety state changes between trajectory validation and execution?
           A recovery command is received twice?

     You need deterministic event prioritization, atomic state transitions, command serialization
     where appropriate, and revalidation when execution conditions change.


        Example ordinary controller event arbitration



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                28/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 28, relevant subject portion](assets/05-page-028.png)

</details>

## PDF page 29

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods



        1   Safety status changes / motion inhibition

        2   Critical system faults

        3   Stop and cancel requests

        4   Recovery requests

        5   Operating mode changes

        6   Start and resume requests

        7   Normal motion commands

        Illustrative priority order. Actual safety reactions must not depend on this ordinary software event queue.


     A serialized event-driven state machine can simplify many of these problems.


     13. Real-time error handling
     If your controller includes low-level trajectory execution or servo loops, separate real-time and
     non-real-time error handling.

     Real-time layer                                             Non-real-time layer

     Detect control loop failure                                 Generate diagnostic messages

     Detect deadline violations                                  Persist error history

     Apply defined stop behavior                                 Communicate with HMI

     Monitor feedback freshness                                  Select recovery strategy

     Inhibit invalid commands                                    Generate recovery instructions

     Report compact fault events                                 Analyze error correlations


     Avoid blocking network calls, filesystem writes, dynamic memory allocation where
     nondeterminism matters, and expensive diagnostic processing inside real-time control loops.

     The ROS 2 Control architecture is a useful reference: it defines error-driven controller
     deactivation, hardware lifecycle handling and configurable fallback controllers.                ROS2_Contro… +1




     14. Communication and control authority
     Consider all possible control sources:

            Teach pendant


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                         29/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 29, relevant subject portion](assets/05-page-029.png)

</details>

## PDF page 30

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



           Local HMI
           Remote HMI
           PLC
           External API
           ROS interface
           Program interpreter
           Recovery manager
           Maintenance interface

     Only the authorized control source should be able to initiate motion under the current
     operating mode.

     Define what happens when a client disconnects, another client takes control, a heartbeat
     expires, a remote client reconnects, commands are duplicated or a network partition occurs.

     A useful principle is that reconnecting a client must not implicitly restore previous motion
     authorization.

     Also, a controlling client should not be able to prevent applicable stop requests from other
     authorized sources or safety functions.


     15. Persistent state and power failure recovery
     What happens if your entire controller crashes or loses power during a movement?

     You should consider persisting:

     Information                                                 Persist

     Error history                                               Yes

     Robot configuration                                         Yes

     Calibration data                                            Yes

     Active job ID                                               Yes

     Last completed checkpoint                                   Yes

     Interrupted program context                                 If supported

     Last known joint position                                   Diagnostic purposes

     Pending motion commands                                     Only as inactive context if needed

     Previous motion authorization                               Never restore automatically



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                        30/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 30, relevant subject portion](assets/05-page-030.png)

</details>

## PDF page 31

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods




     Previous safety status                                      Diagnostic only


     After startup, the controller must acquire current hardware and safety status again.

     A saved state of RUNNING does not mean that the controller should return to running after
     reboot.


     16. Process recovery and transactional operations
     Robot movement is often only one part of a larger process.

     Consider a pick-and-place operation:


               1. Move to pick position

               2. Close gripper

               3. Verify object grasped

               4. Lift object
               E-Stop occurs here


               5. Move to place position

               6. Open gripper

               7. Verify object released



     Restarting the entire sequence may be incorrect because the robot could already be holding
     the workpiece.

     The application should distinguish between:

           Operations that have not started
           Operations that have partially completed
           Operations that have completed successfully
           Operations whose outcome is unknown
           Reversible operations
           Irreversible operations

     Consider transaction-like patterns, checkpoints, idempotent commands and compensating
     operations.

     Unlike a database transaction, physical robot operations cannot always be rolled back.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                    31/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 31, relevant subject portion](assets/05-page-031.png)

</details>

## PDF page 32

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




     17. Error logging and black-box recording
     For industrial robots, post-mortem diagnostics are extremely valuable.

     Every error event could contain information such as:


     {
         "event_id": "unique-event-id",
         "error_code": "MOTION_0042",
         "source": "trajectory_controller",
         "severity": "FAULT",
         "timestamp": "2026-12-09T08:40:00Z",
         "axis": 3,
         "message": "Following error exceeded",
         "command_id": "motion-4711",
         "program_id": "pick_and_place",
         "instruction_index": 24,
         "acknowledged": false,
         "latched": true,
         "recovery_required": true,
         "position_validity": "UNCERTAIN"
     }


     In addition, implement a bounded ring buffer that records relevant controller data before and
     after a fault.




                              Pre-fault recording                                     Post-fault

           −10 s                                                              Fault                +5 s

     Example black-box recording window. Timing and signal values are illustrative.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                            32/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 32, relevant subject portion](assets/05-page-032.png)

</details>

## PDF page 33

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



     Record commanded and actual positions, velocity, acceleration, torque, following error, safety
     status, communication status, control loop timing, program state and active command IDs.

     Use both monotonic time for reliable event ordering and wall-clock timestamps for operator
     diagnostics.


     18. Error handling API
     Besides the recovery API discussed previously, I would consider these functions.

     API command                                                 Purpose

      get_active_errors()                                        Retrieve all active errors

      get_error_history()                                        Retrieve historical errors

      get_error_details(id)                                      Retrieve diagnostic information

      acknowledge_error(id)                                      Acknowledge an error

      clear_error(id)                                            Clear a resolved error if permitted

      reset_subsystem(id)                                        Reset a particular subsystem

      get_root_causes()                                          Retrieve likely primary errors

      get_stop_reasons()                                         Retrieve all active stop reasons

      get_capabilities()                                         Retrieve currently permitted actions

      get_blocking_reasons(action)                               Explain why an action is unavailable

      get_recovery_options()                                     Retrieve available recovery strategies

      validate_recovery(plan)                                    Check recovery prerequisites

      execute_recovery(plan)                                     Execute authorized recovery

      cancel_recovery()                                          Cancel ongoing recovery

      get_state_validity()                                       Retrieve validity of robot state

      get_interrupted_context()                                  Retrieve interrupted execution state

      invalidate_command_queue()                                 Invalidate pending commands

      get_diagnostic_snapshot()                                  Retrieve system diagnostic data

      subscribe_events()                                         Subscribe to state and error changes




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                            33/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 33, relevant subject portion](assets/05-page-033.png)

</details>

## PDF page 34

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     Especially useful is get_blocking_reasons(action) .

     Instead of returning only START_FAILED , your controller could return:


     {
         "action": "START_PROGRAM",
         "allowed": false,
         "blocking_reasons": [
             "DRIVES_DISABLED",
             "RECOVERY_REQUIRED",
             "PAYLOAD_STATE_UNKNOWN"
         ]
     }


     This makes HMI implementation, debugging and integration considerably easier.


     19. HMI and operator guidance
     The operator should always understand four things:


          Motion inhibited                                                            ERR-2041

         Drive communication lost
         Primary fault · Axis 3



         What happened?

         Communication with the drive was interrupted.

         What is the impact?

         Program interrupted. Automatic motion unavailable.

         Why can I not restart?

         Joint position validity is uncertain.

         What do I need to do?

              Communication restored

              Complete approved position verification procedure

              Resolve remaining drive faults



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                   34/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 34, relevant subject portion](assets/05-page-034.png)

</details>

## PDF page 35

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



             Select and authorize recovery



        Example diagnostic HMI design



     Avoid presenting the operator with only a generic error number and a Reset button.


     20. Testing and fault injection
     The error handling system should be tested at least as rigorously as normal robot motion.

     Important test scenarios include:

     Test scenario                                               Expected behavior

     E-Stop during acceleration                                  Validated stop response

     E-Stop during deceleration                                  Validated stop response

     E-Stop during recovery                                      Recovery interrupted

     E-Stop released while Start is held                         No unintended restart

     Multiple simultaneous faults                                All independent faults retained

     Communication loss                                          Defined watchdog response

     Encoder feedback becomes stale                              Appropriate motion inhibition

     Controller crashes during movement                          Defined hardware/watchdog response

     Power failure while carrying payload                        Application-specific safe behavior

     Old command replayed                                        Command rejected

     Duplicate recovery request                                  No duplicate physical execution

     Fault reset while cause remains active                      Fault remains active or reasserts

     Safety status unknown                                       Motion inhibited

     Unauthorized client sends Start                             Request rejected

     Recovery fails halfway through                              Defined stopped/recovery-required state

     Repeated transient error                                    Escalation after configured limits


     Consider unit tests, integration tests, simulation, software-in-the-loop, hardware-in-the-loop,
     fault injection, state-machine transition coverage and timing validation.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                             35/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 35, relevant subject portion](assets/05-page-035.png)

</details>

## PDF page 36

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



     For safety-related functionality, ordinary software testing is not a substitute for formal safety
     validation.


     21. Additional standards and architectural references
     Beyond the ISO standards we discussed previously, I would investigate these references.

     Reference                                        Relevance

     ISO 10218-1:2025                                 Industrial robot design requirements

     ISO 10218-2:2025                                 Robot application and cell integration

     ISO 13850                                        Emergency stop principles

     ISO 14118                                        Prevention of unexpected startup

     ISO 12100                                        Risk assessment

     ISO 13849-1/-2                                   Safety-related control systems and validation

     IEC 61508                                        Functional safety lifecycle

     IEC 62061                                        Machinery functional safety

     IEC 61800-5-2                                    Drive safety functions

     IEC 60204-1                                      Electrical machinery and stopping functions

     IEC 62443                                        Industrial control system cybersecurity

     IEC 61131-3                                      PLC programming languages

     OPC UA Robotics                                  Standardized robot information and control models

     OPC UA Alarms & Conditions                       Error and alarm lifecycle

     PackML                                           Machine state architecture

     FMEA / FMECA                                     Systematic failure mode analysis

     Fault Tree Analysis                              Analysis of combinations of failures


     Useful publicly accessible technical references:

           OPC UA for Robotics – Full specification
           ROS 2 Control – Controller Manager
           ISO 10218-1:2025 – Preview
           ISO 10218-2:2025 – Preview



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                            36/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 36, relevant subject portion](assets/05-page-036.png)

</details>

## PDF page 37

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     22. Recommended overall architecture
     If I were designing your robot controller from scratch, I would aim for the following modular
     architecture.


                                                         External interfaces
                                                    HMI · PLC · API · Teach pendant




                                                Command & Authority Manager
                                           Ownership · Validation · Sessions · Permissions




                            State Manager                                                 Error Manager
                         Parallel state machines                                   Fault lifecycle and policy


                          Program Manager                                             Recovery Manager
                       Execution and checkpoints                              Recovery planning and execution




                                                          Motion Manager
                                           Planning · Trajectory execution · Stop handling




                                                        Real-Time Controller
                                           Feedback · Control loops · Hardware interfaces




                                                           Robot hardware
                                               Drives · Motors · Encoders · Brakes · I/O




                                                Independent Safety Architecture
                                           E-Stop · P-Stop · STO · SS1 · Safety monitoring
                               Independent safety path to the applicable actuators and hardware


                                                       Cross-cutting services




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  37/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 37, relevant subject portion](assets/05-page-037.png)

</details>

## PDF page 38

```text
12/9/26, 9:55 AM                                                  Robot Stop Methods



                          Logging · Watchdogs · Diagnostics · Configuration · Persistence · Event bus




     23. The most important design principles
     If you are still in the architecture phase, I would prioritize these requirements.

           Separate safety, motion, program and error states.
           Support multiple simultaneous errors.
           Separate acknowledgment, reset, recovery and restart.
           Define a deterministic error reaction matrix.
           Explicitly track state validity and uncertainty.
           Prevent stale motion commands from executing.
           Design recovery as a cancellable operation that can itself fail.
           Preserve diagnostic context before clearing faults.
           Separate automatic recovery from motion authorization.
           Implement command ownership and control authority.
           Design for controller crashes, communication loss and power failure.
           Make every rejected operation explainable.
           Validate recovery against the current physical state, not only the saved software state.
           Keep safety-rated functionality independent from ordinary application error handling.

     My strongest architectural recommendation is to avoid treating recovery as simply a transition
     from ERROR to IDLE .

     Instead, treat recovery as a controlled process of restoring the validity, consistency and
     operational readiness of the entire robot system.

     The architecture above assumes a generic industrial robot controller. The exact error reactions,
     safety boundaries and recovery permissions will depend on whether you are developing the
     actual low-level robot controller, a high-level controller above an existing robot, or a safety-
     rated controller. Those distinctions will significantly influence the final implementation.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 38, relevant subject portion](assets/05-page-038.png)

</details>

