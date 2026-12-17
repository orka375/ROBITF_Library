# SCADA / PLC / robot middleware

Source: PDF pages 38–65. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 38

```text
You said:


                                               the software im writing focuses more on the connection between
                                               SCADA/PLC Programm and the robot controller. its not the robot
                                               controller. it takes commands from the SCADA level and sends it to
                                               the robot controller. what could be important here?




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                      38/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 38, relevant subject portion](assets/06-page-038.png)

</details>

## PDF page 39

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods




     ChatGPT said:

     That changes the architectural focus significantly. You are developing a robot middleware /
     supervisory control layer between SCADA, PLCs and the actual robot controller.

     Your software is not responsible for servo control, trajectory execution or implementing safety-
     rated stops. Instead, its primary responsibilities are:

           Translating and forwarding commands.
           Coordinating robot operations.
           Monitoring robot states.
           Managing command execution lifecycles.
           Handling communication failures.
           Propagating errors between systems.
           Coordinating recovery procedures.
           Maintaining synchronization between SCADA, PLC and robot controller.
           Preventing unintended, duplicated or outdated command execution.

     The biggest challenge is maintaining a consistent understanding of the robot and process
     state across multiple independently operating systems.


     1. System architecture and responsibility boundaries




                             SCADA / HMI                                                      PLC
           Supervision, visualization, operator commands               Process sequencing, machine coordination




                                             Your software — Robot middleware

                            Command Manager                                              State Manager


                               Error Manager                                        Recovery Manager


                         Communication Manager                                      Authority Manager


                               Robot Adapter                                     Diagnostics & Logging




                                                           Robot controller

https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                    39/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 39, relevant subject portion](assets/06-page-039.png)

</details>

## PDF page 40

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods



                                Native commands · Program execution · Motion control · Drives




                                                    Physical robot and tooling



                                                Independent safety architecture
                                  Safety PLC · E-Stop · Protective Stop · Robot safety controller

        Your middleware can monitor safety status and coordinate recovery, but ordinary middleware must not
        replace safety-rated control paths.


     Responsibility                                                 Responsible system

     Production planning                                            SCADA / MES

     Process sequencing                                             PLC or designated orchestrator

     Command translation                                            Middleware

     Command lifecycle                                              Middleware

     Robot state aggregation                                        Middleware

     Recovery coordination                                          Middleware

     Trajectory execution                                           Robot controller

     Servo control                                                  Robot controller

     Physical stopping behavior                                     Robot controller / safety system

     Safety-rated motion authorization                              Safety system


     One of the first design decisions should be determining which system owns each state and
     decision. Avoid having both the PLC and middleware independently manage the same process
     sequence.


     2. Command handshake and lifecycle
     This is probably the most important part of your software.

     You should distinguish between a command being:

           Received from the PLC.
           Accepted by your middleware.
           Sent to the robot.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                40/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 40, relevant subject portion](assets/06-page-040.png)

</details>

## PDF page 41

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



             Accepted by the robot.
             Executed by the robot.
             Successfully completed.

     These are six different events.



                   PLC / SCADA                              Middleware                   Robot controller


                                        Start (ID: 42)


                                          Accepted


                                                                         Execute command


                                                                          Robot accepted


                                                                                Running


                                        Busy (ID: 42)


                                                                              Completed


                                       Done (ID: 42)




     I would define the following command states:

     State                                   Meaning

      RECEIVED                               Middleware received the request

      REJECTED                               Request failed validation




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                              41/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 41, relevant subject portion](assets/06-page-041.png)

</details>

## PDF page 42

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




      ACCEPTED                               Middleware accepted responsibility

      QUEUED                                 Waiting for execution

      DISPATCHED                             Sent to robot controller

      ROBOT_ACCEPTED                         Robot confirmed acceptance

      EXECUTING                              Robot is executing the command

      COMPLETED                              Successful execution confirmed

      FAILED                                 Execution failed

      INTERRUPTED                            Execution interrupted by an external event

      CANCELED                               Cancellation confirmed

      TIMED_OUT                              Expected response did not arrive

      OUTCOME_UNKNOWN                        Actual execution result cannot be determined


      OUTCOME_UNKNOWN is particularly important for middleware. You cannot always determine
     what happened at the robot controller.


     3. Communication loss and uncertain command execution
     Consider this scenario:




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                42/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 42, relevant subject portion](assets/06-page-042.png)

</details>

## PDF page 43

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




                        Middleware                                                Robot controller

                                                 Execute pick command


                                                                                Robot starts moving




                                                        Connection lost


                   Command timeout                                                   Still moving?
                   Outcome unknown                                               Already completed?




     Should your software send the command again?

     Not blindly. The robot might already have executed it.

     You need to distinguish between these situations:

     Situation                                                   Middleware reaction

     Command definitely not sent                                 Retry if permitted

     Command sent but acknowledgment missing                     Determine actual robot state

     Robot accepted but execution status unknown                 Reconcile with robot

     Robot completed but result was lost                         Recover execution result

     Robot disconnected during execution                         Mark outcome unknown

     Robot disconnected during stopping                          Do not report confirmed standstill

     PLC disconnected during robot execution                     Apply predefined communication-loss policy


     A timeout does not necessarily mean a command failed, and a lost connection does not
     necessarily mean the robot stopped.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                43/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 43, relevant subject portion](assets/06-page-043.png)

</details>

## PDF page 44

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     4. State synchronization
     You have at least three independent systems, each with its own understanding of the current
     situation.

     Property                          PLC                                 Middleware     Robot

     Current command                   Pick                                Pick           Pick

     Execution state                   Busy                                Interrupted    Completed

     Error state                       Communication fault                 Disconnected   No error

     Workpiece                         Unknown                             Unknown        Possibly grasped


     This situation can easily occur after a network interruption.

     I would introduce an explicit synchronization state machine:



                                                           DISCONNECTED
                                                          Robot state unknown



                                                             CONNECTING
                                                          Establish connection



                                                          SYNCHRONIZING
                                                 Read robot state and active
                                                 command



                                                            RECONCILING
                                                 Resolve inconsistent execution
                                                 states



                                                                 READY
                                                     Accept permitted commands



     During synchronization, retrieve whatever the controller supports, including current program,
     active command, program pointer, robot operating mode, safety status, drive status, active
     errors, position, gripper state and remote control availability.



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                               44/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 44, relevant subject portion](assets/06-page-044.png)

</details>

## PDF page 45

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     Connected does not mean synchronized. Synchronized does not mean ready.


     5. Command IDs, sequence numbers and sessions
     Every request from SCADA or PLC should have a unique identity.

     For example:


     {
         "command_id": 1042,
         "session_id": "plc-session-17",
         "execution_epoch": 8,
         "robot_id": "robot_01",
         "command": "MOVE_TO",
         "parameters": {
              "target": "PickPosition"
         },
         "timeout_ms": 30000
     }


     And the response:


     {
         "command_id": 1042,
         "state": "EXECUTING",
         "robot_command_id": 7812,
         "error_code": null
     }



     Mechanism                                Purpose

     Command ID                               Match requests with responses

     Sequence number                          Detect repeated or out-of-order commands

     Session ID                               Detect PLC or client restarts

     Execution epoch                          Invalidate old execution authorization

     Robot command ID                         Correlate native robot commands

     Timeout                                  Detect missing responses

     Payload fingerprint                      Detect reuse of an ID with different parameters




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                  45/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 45, relevant subject portion](assets/06-page-045.png)

</details>

## PDF page 46

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     This also helps prevent a PLC from accidentally executing the same command multiple times
     because a START bit remains high.


     6. PLC interface design
     If your software communicates with a cyclic PLC program, consider designing a standardized
     function block interface.


     PLC → Middleware

     Signal                                Type                  Purpose

      Execute                              BOOL                  New command request

      CommandID                            UDINT                 Unique command identifier

      CommandType                          ENUM                  Requested operation

      Parameters                           STRUCT                Command parameters

      Stop                                 BOOL                  Ordinary stop request

      Pause                                BOOL                  Pause request

      Resume                               BOOL                  Resume request

      Abort                                BOOL                  Abort request

      Reset                                BOOL                  Ordinary fault reset request

      Heartbeat                            UDINT                 Communication monitoring

      SessionID                            UDINT                 PLC session identification



     Middleware → PLC

     Signal                                        Type          Purpose

      Ready                                        BOOL          Ready for a new permitted command

      Accepted                                     BOOL          Request accepted

      Busy                                         BOOL          Command active

      Done                                         BOOL          Command successfully completed

      Error                                        BOOL          Command or system error




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                       46/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 46, relevant subject portion](assets/06-page-046.png)

</details>

## PDF page 47

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




      ErrorID                                      UDINT         Error identifier

      CommandAborted                               BOOL          Command execution aborted

      OutcomeUnknown                               BOOL          Execution result uncertain

      AcknowledgedID                               UDINT         Accepted command ID

      CompletedID                                  UDINT         Completed command ID

      RobotConnected                               BOOL          Connection available

      RobotSynchronized                            BOOL          Robot state synchronized

      RecoveryRequired                             BOOL          Recovery necessary

      RemoteControlActive                          BOOL          External control available

      Heartbeat                                    UDINT         Communication monitoring


     These signals are ordinary control signals, not safety-rated signals.

     I would also ensure that Done and Error are retained until acknowledged, rather than
     sending a short pulse that the PLC might miss during its scan cycle.

     A sequence-based handshake is generally more robust than relying exclusively on rising edges.


     7. Separate the middleware state from the robot state
     Do not simply forward the robot controller's state to the PLC as your own software state.

     For example, the robot can be idle while your middleware is still busy validating or transmitting
     a command.

     State machine                            Possible states

     PLC connection                           Connected, disconnected, timeout

     Robot connection                         Connected, disconnected, degraded

     Synchronization                          Unknown, synchronizing, synchronized, inconsistent

     Robot execution                          Idle, running, paused, stopping, unknown

     Robot safety                             Normal, P-Stop, E-Stop, safety fault, unknown

     Middleware execution                     Idle, accepting, dispatching, waiting, completed

     Control authority                        PLC, SCADA, local pendant, none


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                       47/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 47, relevant subject portion](assets/06-page-047.png)

</details>

## PDF page 48

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




     Recovery                                 Not required, required, recovering, failed

     Process state                            Valid, interrupted, uncertain, inconsistent


     You can derive a simplified state for SCADA visualization, but preserve the individual states
     internally.


     8. Error ownership and error propagation
     Errors can originate at any of the three levels.

     Error source                Example                                    Who resolves it?

     SCADA                       Invalid job configuration                  SCADA / operator

     PLC                         Process interlock missing                  PLC / operator

     Middleware                  Invalid command parameters                 Middleware / command issuer

     Middleware                  Internal software exception                Middleware / service

     Communication               Robot connection lost                      Communication manager

     Robot controller            Program execution error                    Robot controller

     Robot hardware              Encoder fault                              Robot controller / service

     Safety system               Emergency stop                             Authorized operator / safety system

     Process                     Workpiece missing                          PLC / operator


     Your middleware should preserve the original error information while providing standardized
     error codes to the PLC.

     For example:


     {
         "error_id": "MW-2026-0042",
         "source": "ROBOT_CONTROLLER",
         "category": "DRIVE_FAULT",
         "normalized_code": 3004,
         "native_code": "VENDOR_ERROR_50431",
         "native_message": "Axis drive fault",
         "robot_id": "robot_01",
         "command_id": 1042,
         "severity": "FAULT",
         "recoverable": true,


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                    48/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 48, relevant subject portion](assets/06-page-048.png)

</details>

## PDF page 49

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



         "requires_operator": true,
         "recovery_required": true
     }


     Avoid converting all robot errors into a generic ROBOT_ERROR .

     Also distinguish between an error originating in your software and an error your software
     merely reports.


     9. Stop propagation and confirmation
     Your middleware should support different stop semantics, rather than one generic stop
     command.

     Request                                Intended behavior

     Pause                                  Temporarily interrupt program execution

     Hold                                   Interrupt motion or execution while retaining context

     Stop                                   Stop the current operation

     Abort                                  Terminate execution and invalidate remaining commands

     Cancel                                 Cancel a particular command

     Cancel queue                           Remove pending commands

     Protective stop status                 Report protective stop and inhibit incompatible commands

     Emergency stop status                  Report E-Stop and inhibit motion requests


     The actual behavior must be mapped to each robot controller's supported native functions.

     A stop request also has a lifecycle:


                                                           STOP_REQUESTED



                                                       STOP_COMMAND_SENT



                                                            STOP_ACCEPTED



                                                           ROBOT_STOPPING



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                         49/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 49, relevant subject portion](assets/06-page-049.png)

</details>

## PDF page 50

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




                                                      STANDSTILL_CONFIRMED

        Each transition requires the appropriate confirmation. If communication is lost, the actual stop outcome
        may be unknown.


     Never report the robot as stopped simply because the stop command was successfully
     transmitted.

     Also distinguish ordinary reported standstill from safety-rated standstill.


     10. Recovery coordination between PLC and robot
     After an E-Stop or another fault, your middleware needs to coordinate the recovery of the
     overall system.

     The robot might be ready again, but the PLC might still be waiting for the completion of the
     interrupted command.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                     50/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 50, relevant subject portion](assets/06-page-050.png)

</details>

## PDF page 51

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods




                   PLC / SCADA                               Middleware                          Robot


                                                                            E-Stop active


                                         Interrupted


                                                                                E-Stop reset


                                   Recovery required


                                      Select recovery


                                                                           Validate / query


                                                                                Robot ready


                                     Ready to restart


                                   New start request


       Illustrative recovery handshake following manual E-Stop release and any required safety reset. Actual
       recovery motion requires separate authorization.


     Potential recovery options exposed to the PLC:

     Recovery option                             Behavior

      RESUME                                     Continue interrupted operation if supported and valid

      RETRY_COMMAND                              Repeat the last command after validation

      RESTART_TASK                               Restart current process task




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                 51/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 51, relevant subject portion](assets/06-page-051.png)

</details>

## PDF page 52

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




      RESTART_PROGRAM                            Restart robot program

      RECOVER_TO_CHECKPOINT                      Return to a defined process checkpoint

      GO_HOME                                    Execute an approved recovery path

      REINITIALIZE                               Reinitialize robot interface or controller as appropriate

      RESYNCHRONIZE                              Restore agreement between systems

      MANUAL_RECOVERY                            Transfer to authorized manual operation

      ABORT_JOB                                  Terminate current job

      SERVICE_REQUIRED                           Block further operation pending maintenance


     The middleware should offer available recovery options, but the designated process owner
     should decide which option is appropriate.


     11. Command retry and idempotency
     Some commands can safely be repeated, while others cannot.

     Command                                                     Generally repeatable?

     Read robot status                                           Yes

     Read joint positions                                        Yes

     Read active errors                                          Yes

     Read configuration                                          Yes

     Set speed override to 50%                                   Often, subject to authorization

     Set output to ON                                            Depends on process effects

     Start program                                               No blind retry

     Execute relative movement                                   No blind retry

     Increment position                                          No blind retry

     Close gripper                                               Application-dependent

     Dispense material                                           No blind retry

     Execute pick-and-place                                      No blind retry

     Reset fault                                                 Conditional



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                               52/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 52, relevant subject portion](assets/06-page-052.png)

</details>

## PDF page 53

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




     An especially dangerous example is a relative movement:


     MOVE_RELATIVE X +100 mm


     If the first command was executed but the response was lost, retrying it could move the robot
     200 mm in total.

     Even absolute movement commands are not automatically safe to retry because the
     environment or process state might have changed.

     Your command policies should define whether an operation supports retries, requires
     reconciliation, is idempotent, can be canceled or supports resuming.

     Exactly-once physical execution cannot generally be guaranteed by middleware alone unless
     the robot-side interface provides suitable command identification and deduplication
     guarantees.


     12. Communication timeout policies
     Avoid one global communication timeout.

     Timeout                                                Purpose

     Connection timeout                                     Establishing connection

     Heartbeat timeout                                      Detecting communication loss

     Acceptance timeout                                     Waiting for robot acknowledgment

     Start timeout                                          Waiting for execution to begin

     Execution timeout                                      Waiting for operation to complete

     Stop timeout                                           Waiting for stop confirmation

     Recovery timeout                                       Waiting for recovery completion

     Synchronization timeout                                Reading and reconciling robot state

     Command expiration                                     Preventing stale commands

     Control lease timeout                                  Detecting loss of control authority


     Different timeouts should produce different errors and recovery actions.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                       53/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 53, relevant subject portion](assets/06-page-053.png)

</details>

## PDF page 54

```text
12/9/26, 9:55 AM                                                         Robot Stop Methods



     For example, an execution timeout might indicate that the robot is moving more slowly than
     expected, waiting for an input, or stuck in a program. It does not necessarily indicate a
     communication failure.

     Use a monotonic clock for measuring elapsed time.


     13. Heartbeats and watchdogs
     There are two separate communication channels to monitor.


                                                                 PLC / SCADA

                                                                   Heartbeat A


                                                                 Middleware

                                                                   Heartbeat B


                                                           Robot controller



     PLC connection             Robot connection                 Possible interpretation

     OK                         OK                               Normal operation

     Lost                       OK                               Robot reachable, upstream controller unavailable

     OK                         Lost                             PLC reachable, robot unavailable

     Lost                       Lost                             Isolated middleware

     OK                         Degraded                         Robot status may be delayed or stale


     You need to define what the robot should do if the middleware crashes entirely. This requires
     appropriate robot-side behavior; the middleware cannot send a stop command after it has
     crashed.

     Ordinary network watchdogs must not be assumed to provide a safety-rated stop function.


     14. Control authority
     What happens if SCADA sends a start command while an operator is using the teach pendant?

     Or the PLC wants to move the robot while a maintenance engineer is recovering it manually?




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                      54/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 54, relevant subject portion](assets/06-page-054.png)

</details>

## PDF page 55

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



     Define ownership of robot control explicitly.

     Control source                                          Potential role

     PLC                                                     Automatic production

     SCADA                                                   Supervisory commands

     Teach pendant                                           Local manual operation

     Maintenance software                                    Service operation

     Middleware                                              Delegated command execution

     Recovery manager                                        Authorized recovery operations


     Important mechanisms include control acquisition, release, transfer, session expiration, role-
     based permissions and detection of local versus remote operation.

     Control ownership must not override the robot's actual operating mode or safety restrictions.

     For instance:


     {
         "requested_action": "START_PROGRAM",
         "allowed": false,
         "blocking_reasons": [
             "LOCAL_CONTROL_ACTIVE",
             "REMOTE_CONTROL_NOT_AVAILABLE"
         ]
     }



     15. Multi-vendor robot support
     If you plan to support ABB, KUKA, FANUC, Universal Robots, Stäubli or other manufacturers,
     avoid exposing manufacturer-specific behavior directly through your main interface.



                                                             SCADA / PLC




                                                      Generic Robot Interface
                                            Move · Start · Stop · Reset · Status · Recovery




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                        55/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 55, relevant subject portion](assets/06-page-055.png)

</details>

## PDF page 56

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




                         ABB                                     KUKA                        FANUC
                       Adapter                                   Adapter                     Adapter


                          UR                                     Stäubli                     Other
                       Adapter                                   Adapter                     Adapter



     Each robot adapter translates commands, normalizes states, maps error codes, handles
     protocol-specific communication and reports supported capabilities.

     For example:


     struct RobotCapabilities {
           bool supportsProgramPause;
           bool supportsProgramResume;
           bool supportsMotionCancel;
           bool supportsCommandTracking;
           bool supportsRemoteFaultReset;
           bool supportsTrajectoryResume;
           bool supportsProgramPointerRead;
           bool supportsExecutionHistory;
           bool supportsHeartbeat;
           bool supportsRemoteOperation;
     };


     Do not simulate a feature with different semantics just because a robot does not support it
     natively. Return NOT_SUPPORTED where appropriate.


     16. Normalize position and motion parameters
     If your middleware forwards motion commands, you also need a precise contract for motion
     parameters.

     Parameter                                   Potential ambiguity

     Position                                    Millimeters or meters

     Joint angles                                Degrees or radians

     Orientation                                 Euler angles, quaternion, rotation vector

     Coordinate system                           World, base, tool, workpiece



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                         56/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 56, relevant subject portion](assets/06-page-056.png)

</details>

## PDF page 57

```text
12/9/26, 9:55 AM                                                           Robot Stop Methods




     Velocity                                    Percentage, mm/s, m/s

     Acceleration                                Absolute or percentage

     Motion type                                 Joint, linear, circular

     Blending                                    Radius, zone, approximation

     Tool                                        Tool ID or TCP definition

     Payload                                     Mass, center of gravity, inertia

     Configuration                               Elbow, wrist and shoulder configuration

     Relative motion                             Relative to base, tool or current pose


     Validate units, coordinate systems, parameter ranges, configuration versions and supported
     motion types before forwarding commands.

     An incorrectly interpreted coordinate frame or unit can cause a serious physical problem even
     when every communication handshake works perfectly.


     17. Process-level commands versus motion-level commands
     Another major architectural decision is the abstraction level of your interface.

     Level                                           Example command

     Low level                                       MOVE_JOINT(q1, q2, ...)

     Motion level                                    MOVE_LINEAR(target)

     Operation level                                 OPEN_GRIPPER()

     Task level                                      PICK_PART(part_id)

     Process level                                   LOAD_MACHINE(machine_id)

     Job level                                       EXECUTE_JOB(job_id)


     The higher the abstraction level, the more responsibility your software or the robot program
     has for tracking partial completion and recovery.

     For example, if SCADA sends PICK_PART , where does the sequence of approach, grasp,
     verification and retreat live?




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                       57/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 57, relevant subject portion](assets/06-page-057.png)

</details>

## PDF page 58

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



     It could reside in the PLC, middleware or robot program. Choose an explicit owner rather than
     distributing the sequence across all three without a clear coordination mechanism.


     18. Command queue management
     Define the behavior of your command queue for every interruption.

     Event                                             Potential queue policy

     Program pause                                     Preserve queue but suspend dispatch

     Normal stop                                       Hold pending commands

     Abort                                             Cancel pending commands

     E-Stop                                            Invalidate previous execution authorization

     Protective stop                                   Suspend and revalidate

     Robot disconnect                                  Freeze queue and reconcile

     PLC disconnect                                    Apply configured policy

     PLC restart                                       Reject previous session commands

     Middleware restart                                Recover records as inactive context

     Robot restart                                     Invalidate outdated execution context

     Operating mode change                             Revalidate pending commands

     Job cancellation                                  Cancel associated commands


     Also decide whether multiple commands may be queued, whether parallel execution is allowed,
     how commands are prioritized, and whether cancellation affects one command or the whole
     job.

     A normal stop request should not be stuck behind ten queued movement commands.


     19. Startup and restart behavior
     Consider every system independently restarting.

     Restarted component                             Required action

     SCADA                                           Refresh current state

     PLC                                             Establish new session and synchronize




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                       58/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 58, relevant subject portion](assets/06-page-058.png)

</details>

## PDF page 59

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




     Middleware                                      Reconnect and recover command records

     Robot controller                                Reinitialize adapter and query actual state

     All components                                  Perform full initialization

     Network infrastructure                          Reestablish communication and reconcile


     Your middleware should persist enough information to reconstruct what was happening before
     the restart, but not automatically resume physical operations based on persisted command
     authorization.

     Useful persistent data includes active command IDs, command parameters, last confirmed
     execution state, session IDs, timestamps, errors, recovery context, process checkpoints and
     configuration versions.


     20. State freshness and data quality
     Every robot status value should have a quality indicator.


     {
         "robot_position": {
             "value": [100, 200, 300],
             "unit": "mm",
             "quality": "STALE",
             "source_timestamp": "2026-12-09T08:40:00Z",
             "age_ms": 2450
         }
     }


     Possible quality states:

     Quality                                 Meaning

      GOOD                                   Current, trustworthy data

      STALE                                  Last known value, no longer current

      UNCERTAIN                              Value exists but cannot be fully trusted

      BAD                                    Invalid value

      UNKNOWN                                No reliable information available

      NOT_SUPPORTED                          Robot does not provide this information



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                     59/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 59, relevant subject portion](assets/06-page-059.png)

</details>

## PDF page 60

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



     For example, if the robot disconnects while reporting IDLE , the middleware must not continue
     exposing IDLE as a confirmed current state.

     This matters particularly for RobotReady , RobotStopped , AtHome , SafetyStatus and
      GripperClosed .


     21. Security and access control
     Your software provides an interface through which physical machinery can be moved.
     Cybersecurity is therefore especially important.

     Topic                                          Design consideration

     Authentication                                 Identify command issuers

     Authorization                                  Restrict commands by role

     Network segmentation                           Separate production and external networks

     Encryption                                     Protect communication where supported

     Replay protection                              Reject outdated commands

     Audit trail                                    Record who requested which operation

     Configuration integrity                        Prevent unauthorized parameter changes

     Credential management                          Secure robot login credentials

     Software updates                               Prevent unauthorized modifications

     Rate limiting                                  Prevent command flooding

     Input validation                               Reject malformed or unsupported commands


     IEC 62443 is a relevant family of standards for industrial automation cybersecurity.


     22. Testing the middleware
     Your testing focus should be somewhat different from the robot controller's testing focus.

     I would concentrate heavily on distributed-system failures and communication edge cases.

     Test case                                                          Expected result

     PLC sends same command twice                                       No unintended duplicate execution

     PLC Start bit remains high                                         No repeated start



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                              60/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 60, relevant subject portion](assets/06-page-060.png)

</details>

## PDF page 61

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods




     Robot acknowledgment lost                                        Outcome reconciled

     Robot completes while disconnected                               Completion recovered if possible

     PLC misses Done signal                                           Result remains available

     Robot disconnects during Stop                                    Standstill not falsely confirmed

     Middleware crashes after dispatch                                No blind redispatch

     PLC restarts while robot moves                                   Session and process reconciled

     Robot restarts during execution                                  Recovery required

     E-Stop during command dispatch                                   No stale execution after reset

     E-Stop released while Start is high                              No unintended restart

     Local operator takes control                                     Remote commands rejected appropriately

     Commands arrive out of order                                     Detected and handled

     Command parameters change during handshake                       Consistent snapshot used or rejected

     Recovery command interrupted                                     Recovery state retained

     Invalid coordinate system                                        Command rejected

     Robot status becomes stale                                       Quality indicator updated

     Unsupported resume command                                       Explicit rejection

     Second fault occurs during reset                                 Independent fault retained

     Two clients send conflicting commands                            Deterministic arbitration


     A simulated robot adapter that allows you to inject communication loss, delayed responses,
     duplicate messages and arbitrary robot states would be extremely valuable.


     23. Relevant standards and existing interfaces
     There are several existing industrial specifications that are particularly relevant to your software.
     I would investigate these before defining your interface from scratch.

     Standard / specification                  Relevance

     OPC UA Robotics                           Standardized robot states, information models and remote operation

     SRCI                                      Standard Robot Command Interface for PLC-to-robot control




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                      61/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 61, relevant subject portion](assets/06-page-061.png)

</details>

## PDF page 62

```text
12/9/26, 9:55 AM                                                             Robot Stop Methods




     PLCopen Motion Control                    Function block design and execution semantics

     PackML                                    Standardized machine states and transitions

     OPC UA Alarms & Conditions                Alarm acknowledgment and lifecycle

     IEC 61131-3                               PLC programming and function blocks

     IEC 62541                                 OPC UA communication

     IEC 62443                                 Industrial cybersecurity

     ISO 10218-1/-2                            Robot and cell safety responsibilities

     ISO 14118                                 Prevention of unexpected startup

     ISO 13850                                 Emergency stop principles


     In particular:

     OPC UA Robotics – OPC 40010-1

     Defines information models and state machines for higher-level systems to monitor and
     operate robot controllers. It includes controller-level and task-level remote operations, making
     it directly relevant to your architecture.                  Part 1: Vertic… +2



     Read the full OPC UA Robotics specification

     SRCI – Standard Robot Command Interface

     This is particularly relevant for standardized, manufacturer-independent PLC-to-robot
     command interfaces. Even if you do not implement SRCI directly, its design is worth
     investigating.

     PLCopen Motion Control

     Useful as a reference for designing function block semantics such as Execute , Busy , Done ,
      Error , ErrorID and CommandAborted .

     PackML

     Useful for standardizing the supervisory machine state exposed to SCADA and PLC.


     24. Recommended software modules
     For your specific use case, I would structure the software approximately like this:



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                          62/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 62, relevant subject portion](assets/06-page-062.png)

</details>

## PDF page 63

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




     RobotMiddleware/
     │
     ├── Interfaces/
     │     ├── PLCInterface
     │     ├── SCADAInterface
     │     ├── OPCUAInterface
     │     └── RESTInterface
     │
     ├── Core/
     │     ├── CommandManager
     │     ├── CommandQueue
     │     ├── CommandValidator
     │     ├── StateManager
     │     ├── ErrorManager
     │     ├── RecoveryManager
     │     ├── AuthorityManager
     │     └── SynchronizationManager
     │
     ├── Communication/
     │     ├── ConnectionManager
     │     ├── HeartbeatManager
     │     ├── TimeoutManager
     │     └── SessionManager
     │
     ├── RobotAdapters/
     │     ├── IRobotAdapter
     │     ├── ABBAdapter
     │     ├── KUKAAdapter
     │     ├── FANUCAdapter
     │     ├── URAdapter
     │     └── SimulationAdapter
     │
     ├── Models/
     │     ├── RobotState
     │     ├── RobotCapabilities
     │     ├── RobotCommand
     │     ├── CommandResult
     │     ├── RobotError
     │     ├── RecoveryOption
     │     └── DataQuality
     │
     ├── Services/
     │     ├── Persistence
     │     ├── EventBus



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        63/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 63, relevant subject portion](assets/06-page-063.png)

</details>

## PDF page 64

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



     │     ├── Diagnostics
     │     ├── AuditLogger
     │     ├── Configuration
     │     └── Security
     │
     └── Tests/
           ├── UnitTests
           ├── IntegrationTests
           ├── ProtocolTests
           ├── FaultInjectionTests
           └── SimulationTests


     This is a proposed logical structure, independent of the programming language and
     communication protocol.


     25. What I would prioritize during development


          1        Foundation
                   Command handshake, unique command IDs, state machines, robot adapter interface, command
                   validation.




          2        Reliability
                   Heartbeats, timeouts, session management, duplicate detection, state synchronization, unknown
                   execution outcomes.



          3        Error and recovery
                   Error normalization, stop semantics, recovery coordination, restart authorization, command queue
                   invalidation.




          4        Operational robustness
                   Persistence, diagnostics, control ownership, cybersecurity, simulation and fault injection.




          5        Scalability
                   Multiple robot adapters, multiple robots, process checkpoints, standardized interfaces and
                   advanced recovery.



     26. Fundamental design rules
     For your middleware specifically, I would establish these as architectural invariants:



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                        64/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 64, relevant subject portion](assets/06-page-064.png)

</details>

## PDF page 65

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods




     Command sent                  ≠ Command accepted
     Command accepted              ≠ Command executed
     Command executed              ≠ Command completed


     Timeout                       ≠ Command failed
     Disconnected                  ≠ Robot stopped
     Connected                     ≠ Synchronized
     Synchronized                  ≠ Ready to execute


     Error acknowledged ≠ Error resolved
     Error cleared                 ≠ Recovery completed
     E-Stop reset                  ≠ Restart authorized


     Robot ready                   ≠ Process ready
     Last known state              ≠ Current state
     Retry                         ≠ Resume
     Stop requested                ≠ Standstill confirmed


     The most important change in perspective is that your software is not primarily a robot
     controller. It is a distributed command execution and state coordination system that
     happens to control physical robots.

     I would therefore put command consistency, communication failure handling, state
     reconciliation and recovery coordination at the center of the architecture.

     I have assumed that your middleware is non-safety-rated, communicates with existing robot
     controllers, and may eventually support multiple robot manufacturers. The actual PLC protocol,
     robot interfaces and supported command semantics will determine which of these mechanisms
     can be implemented directly and which require additional robot-side functionality.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 65, relevant subject portion](assets/06-page-065.png)

</details>

