# Robot middleware state machine

Source: PDF pages 65–82. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 65

```text
You said:


                                               what statemachine would you recommend for the robot
                                               middleware. the different states the robot can be in in the
                                               middleware


     ChatGPT said:

     For your robot middleware, I would recommend a hierarchical state machine with one primary
     operational state and several independent supporting state machines.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                               65/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 65, relevant subject portion](assets/07-page-065.png)

</details>

## PDF page 66

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     Since your software sits between SCADA/PLC and the robot controller, the primary state should
     represent the availability and execution status of the robot from the middleware's
     perspective, rather than simply mirroring the robot controller's internal state.

     For example, the robot controller might report IDLE , but your middleware should report
      RECOVERY_REQUIRED because the PLC and robot are no longer synchronized after an E-Stop.


     1. Recommended primary state machine




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                   66/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 66, relevant subject portion](assets/07-page-066.png)

</details>

## PDF page 67

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




                                                        DISCONNECTED

                                                                      Connect


                                                          CONNECTING

                                                                      Connected


                                                       SYNCHRONIZING

                                                                      Synchronized


                                                            NOT_READY

                                                                      Prerequisites met


                                                                 READY
                               Done




                                                                      Execute


                                                            EXECUTING
           Resume




                       Pause                                         Stop                  Fault


                    PAUSING                                  STOPPING                     FAULTED

                       Confirmed                                     Confirmed


                    PAUSED                                       STOPPED



                                                                      Recovery needed



                                                   RECOVERY_REQUIRED


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                      67/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 67, relevant subject portion](assets/07-page-067.png)

</details>

## PDF page 68

```text
12/9/26, 9:55 AM                                                  Robot Stop Methods




                                                                   Authorize recovery



                                                           RECOVERING


                                                                                          Revalidate

                               E-Stop / P-Stop / connection loss: global interrupts

       Recommended operational lifecycle. Global interrupts can occur from any relevant state. Safety status is
       tracked separately and takes precedence over ordinary command execution.



     2. Definition of the individual states

     State                        Description

      DISCONNECTED                No valid connection to the robot controller. Actual robot state may be unknown.

      CONNECTING                  Establishing communication with the robot controller.

      SYNCHRONIZING               Reading robot status and reconciling previous commands.

      NOT_READY                   Connected and synchronized, but prerequisites for operation are missing.

      READY                       Available to accept a permitted execution command.

      EXECUTING                   An accepted operation is currently active.

      PAUSING                     Pause requested but not yet confirmed.

      PAUSED                      Execution suspended with potentially resumable context.

      STOPPING                    Stop requested; waiting for confirmation.

      STOPPED                     Stop confirmed, with no ordinary execution continuing.

      FAULTED                     One or more blocking faults are active.

      RECOVERY_REQUIRED           Normal execution cannot continue until recovery is performed.

      RECOVERING                  An authorized recovery procedure is in progress.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                      68/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 68, relevant subject portion](assets/07-page-068.png)

</details>

## PDF page 69

```text
12/9/26, 9:55 AM                                                        Robot Stop Methods



     3. Supporting state machines
     I would not put every possible condition into the primary state machine. Otherwise, you will
     eventually end up with dozens of combinations such as PAUSED_WITH_ERROR ,
      DISCONNECTED_WHILE_MOVING or ESTOP_DURING_RECOVERY .

     Instead, maintain the following independent states for each robot.


        OperationalState
           Disconnected             Ready               Executing            Paused               Faulted        Recovering


        SafetyState

                   Normal                   P-Stop                  E-Stop                Safety fault          Unknown


        ConnectionState
                   Disconnected                  Connecting                    Connected                     Degraded


        SynchronizationState
                    Unknown                     Synchronizing                 Synchronized                  Inconsistent


        MotionState
                    Standstill                       Moving                     Stopping                     Unknown


        DriveState
                     Disabled                        Enabled                      Fault                      Unknown


        ProgramState
                    Idle                 Running                    Paused                 Aborted              Unknown


        OperatingMode

                    Automatic                        Manual                   Maintenance                    Unknown


        ControlAuthority

                     Remote                           Local                       None                       Unknown


        HealthState

                     Healthy                         Warning                    Degraded                       Fault


        Example state snapshot of a robot executing a command in automatic remote mode.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                                69/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 69, relevant subject portion](assets/07-page-069.png)

</details>

## PDF page 70

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods



     This allows your middleware to represent combinations of states without losing information.

     For example, if the connection is lost during an E-Stop, you can retain the last reported E-Stop
     event while marking the current safety and motion status as unknown.


     4. State transitions
     I would explicitly define the allowed transitions and their triggers.

     Current state                 Event                                           Next state

      DISCONNECTED                 Connect requested                                CONNECTING

      CONNECTING                   Connection established                           SYNCHRONIZING

      CONNECTING                   Connection failed                                DISCONNECTED

      SYNCHRONIZING                Synchronization successful                       NOT_READY

      SYNCHRONIZING                Unresolved previous execution                    RECOVERY_REQUIRED

      NOT_READY                    All prerequisites fulfilled                      READY

      READY                        Prerequisite lost                                NOT_READY

      READY                        Execution command accepted                       EXECUTING

      EXECUTING                    Command completed                                READY or NOT_READY

      EXECUTING                    Pause requested                                  PAUSING

      PAUSING                      Pause confirmed                                  PAUSED

      PAUSED                       Resume accepted                                  EXECUTING

      EXECUTING                    Stop requested                                   STOPPING

      PAUSED                       Stop requested                                   STOPPING

      STOPPING                     Stop confirmed                                   STOPPED

      STOPPED                      No recovery necessary, prerequisites met         READY

      STOPPED                      Recovery necessary                               RECOVERY_REQUIRED

      FAULTED                      Blocking faults resolved                         RECOVERY_REQUIRED or NOT_READY

      RECOVERY_REQUIRED            Recovery authorized                              RECOVERING

      RECOVERING                   Recovery successful                              SYNCHRONIZING



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                       70/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 70, relevant subject portion](assets/07-page-070.png)

</details>

## PDF page 71

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




      RECOVERING                   Recovery failed                                    RECOVERY_REQUIRED or FAULTED


     Every transition should have explicit events, guard conditions, actions and timeout handling.


     Global transitions

     Some events must be handled independently of the current operational state.

     Event                                   Reaction

     Robot connection lost                   Transition to DISCONNECTED ; mark remote status unknown

     Blocking robot fault                    Transition to FAULTED

     Blocking middleware fault               Transition to FAULTED

     E-Stop activated                        Inhibit execution, invalidate previous start authorization, require recovery

     P-Stop activated                        Inhibit execution; apply configured recovery policy

     Robot controller restarted              Transition to SYNCHRONIZING

     Local control activated                 Revoke incompatible remote execution permissions

     PLC communication lost                  Apply configured upstream communication-loss policy

     Command outcome uncertain               Require reconciliation or recovery


     An interrupted command must retain its own execution record even when the primary state
     changes.


     5. How to handle E-Stop and P-Stop
     There are two possible designs.


        Option A — Dedicated operational states                      Option B — Separate safety state

                             EXECUTING                                 Operational state
                                                                       RECOVERY_REQUIRED

                                                                       Safety state
                      EMERGENCY_STOPPED                                EMERGENCY_STOP

                                                                       Motion state
                                                                       STANDSTILL / UNKNOWN
                      RECOVERY_REQUIRED



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                              71/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 71, relevant subject portion](assets/07-page-071.png)

</details>

## PDF page 72

```text
12/9/26, 9:55 AM                                                  Robot Stop Methods



        Simple visualization, but more state combinations          More flexible and preserves independent
        and transitions.                                           information.


     I recommend Option B for your internal architecture.

     However, you can still expose a derived EMERGENCY_STOPPED or PROTECTIVE_STOPPED status
     to SCADA for easier visualization.

     This is particularly useful when several events happen simultaneously.


     6. Example: E-Stop during robot execution
     The following interactive example demonstrates how the individual states change during an E-
     Stop and subsequent recovery.



        Step 1 of 8                                                                                          Reset

        Normal execution

        Operational state                                                                              EXECUTING

        Safety state                                                                                    NORMAL

        Motion state                                                                                     MOVING

        Program state                                                                                   RUNNING

        Connection                                                                                    CONNECTED

        Recovery state                                                                              NOT_REQUIRED

        Command state                                                                                  EXECUTING



        Accept new production command                                                                           NO

                                    Previous                                           Next event

        Illustrative scenario assuming an abort-and-recover policy and an authorized recovery movement.
        Actual controller behavior may differ.



     7. What is the difference between READY, STOPPED, PAUSED and NOT_READY?
     These states are particularly important to define precisely.

     Property                                             READY   STOPPED         PAUSED             NOT_READY




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                       72/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 72, relevant subject portion](assets/07-page-072.png)

</details>

## PDF page 73

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




     Robot connected                                       Yes     Yes               Yes                    Yes

     Ordinary motion inactive                              Yes     Yes               Yes                    Not necessarily

     Active execution context                              No      Possibly          Yes                    Possibly

     Resume possible                                       No      Conditional       Conditional            No

     New production command accepted                       Yes     No                No                     No

     Recovery required                                     No      Possibly          Not necessarily        Possibly

     Missing operational prerequisites                     No      Possibly          Possibly               Yes


     For example:

               READY: Robot is waiting for the next production command.
               STOPPED: A deliberate stop has been completed, but the continuation policy has not yet
               been resolved.
               PAUSED: The current operation is suspended and may be resumed.
               NOT_READY: Robot is connected, but drives are disabled, remote mode is unavailable, or
               another prerequisite is missing.
               FAULTED: A blocking error exists.
               RECOVERY_REQUIRED: A valid operational context must be restored, even if no active
               error remains.


     8. Command permission matrix
     I would define a matrix that determines which commands are allowed in each operational state.


          Allowed C Conditional              Unavailable

       State                        Start          Pause         Resume            Stop         Reset            Recover

       Disconnected


       Synchronizing                                                                      C


       Not ready                                                                          C             C


       Ready                                                                                            C


       Executing                                           C


       Pausing


       Paused                                                             C                                                C


       Stopping


       Stopped                                                                                          C                  C




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                                 73/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 73, relevant subject portion](assets/07-page-073.png)

</details>

## PDF page 74

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



       Faulted                                                                        C   C


       Recovery req.                                                                  C   C           C


       Recovering


       Example ordinary command policy. All commands remain subject to safety status, control authority,
       communication quality and manufacturer capabilities. A disconnected robot cannot receive a middleware
       stop command; independent safety functions remain applicable.


     Rather than hardcoding this matrix into the PLC, your middleware should expose the currently
     available actions.


     struct AvailableActions {
           bool canStart;
           bool canPause;
           bool canResume;
           bool canStop;
           bool canAbort;
           bool canReset;
           bool canRecover;
           bool canEnableDrives;
           bool canDisableDrives;
           bool canAcquireControl;
     };


     Ideally, also expose the reason why an action is currently unavailable.


     9. Recommended implementation
     Assuming C++, your core state model could look like this:


     enum class OperationalState {
           Disconnected,
           Connecting,
           Synchronizing,
           NotReady,
           Ready,
           Executing,
           Pausing,
           Paused,
           Stopping,
           Stopped,
           Faulted,
           RecoveryRequired,


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                 74/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 74, relevant subject portion](assets/07-page-074.png)

</details>

## PDF page 75

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



           Recovering
     };


     enum class SafetyState {
           Unknown,
           Normal,
           ProtectiveStop,
           EmergencyStop,
           SafetyFault
     };


     enum class MotionState {
           Unknown,
           Standstill,
           Moving,
           Stopping
     };


     enum class ConnectionState {
           Disconnected,
           Connecting,
           Connected,
           Degraded
     };


     enum class SynchronizationState {
           Unknown,
           Synchronizing,
           Synchronized,
           Inconsistent
     };


     enum class ProgramState {
           Unknown,
           Idle,
           Running,
           Paused,
           Interrupted,
           Aborted
     };


     enum class DriveState {
           Unknown,
           Disabled,
           Enabled,


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        75/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 75, relevant subject portion](assets/07-page-075.png)

</details>

## PDF page 76

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



           Fault
     };


     enum class OperatingMode {
           Unknown,
           Automatic,
           Manual,
           Maintenance
     };


     enum class ControlAuthority {
           Unknown,
           None,
           Local,
           Remote
     };


     enum class RecoveryState {
           NotRequired,
           Required,
           Blocked,
           InProgress,
           Completed,
           Failed
     };


     Combine these into a robot state snapshot.


     struct RobotState {
           OperationalState operational;
           SafetyState safety;
           MotionState motion;
           ConnectionState connection;
           SynchronizationState synchronization;
           ProgramState program;
           DriveState drives;
           OperatingMode mode;
           ControlAuthority authority;
           RecoveryState recovery;


           std::optional<CommandID> activeCommand;


           std::vector<RobotError> activeErrors;




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        76/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 76, relevant subject portion](assets/07-page-076.png)

</details>

## PDF page 77

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



            uint64_t executionEpoch;
            uint64_t stateRevision;


            Timestamp lastRobotUpdate;


            AvailableActions availableActions;
     };


     In production, individual remote state values should also have timestamps and quality
     indicators, not just a global lastRobotUpdate .


     10. READY should be derived from prerequisites
     Do not simply set READY because the robot controller reports ready.

     I would evaluate readiness based on several conditions.


          Derived operational availability
                                                                                           11/11
          READY

               Robot communication healthy

               PLC session valid

               Robot state synchronized

               Remote control authority available

               Correct operating mode

               Required drives enabled

               Safety status permits operation

               No blocking faults

               No unresolved command outcome

               No recovery required

               No active production command

                                                           Reset prerequisites




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                     77/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 77, relevant subject portion](assets/07-page-077.png)

</details>

## PDF page 78

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



        Interactive example of a readiness predicate. In the actual implementation these values come from
        system states, not manually editable flags. This is not a safety-rated permission function.



     The actual conditions may also be command-specific. For example, a diagnostic command
     does not necessarily require enabled drives.

     Also, NOT_READY in this example means the readiness predicate failed; the full operational state
     could instead be EXECUTING , FAULTED or another more specific state.


     11. Separate command state machine
     Your robot state machine should be independent of the individual command state machine.




                                                                 RECEIVED


                                                             ACCEPTED


                                                           DISPATCHED


                                                      ROBOT_ACCEPTED


                                                            EXECUTING




              COMPLETED                          FAILED                   CANCELED         INTERRUPTED



                                                   OUTCOME_UNKNOWN

        Simplified command lifecycle. Rejection, timeout, cancellation and uncertain outcomes may occur before
        execution as well.


     For example:


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                   78/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 78, relevant subject portion](assets/07-page-078.png)

</details>

## PDF page 79

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




     Robot operational state                                     Last command state

      READY                                                      COMPLETED

      READY                                                      FAILED

      EXECUTING                                                  EXECUTING

      PAUSED                                                     EXECUTING (suspended)

      DISCONNECTED                                               OUTCOME_UNKNOWN

      RECOVERY_REQUIRED                                          INTERRUPTED


     The robot returning to READY must not erase the result of the previous command. The PLC
     might not yet have acknowledged it.


     12. What states should SCADA actually see?
     Internally, I would maintain the detailed model above. Externally, you could expose a simplified
     derived status to SCADA.


            UNKNOWN / OFFLINE
            No trustworthy current robot status
            INITIALIZING
            Connecting or synchronizing
            EMERGENCY_STOP
            Emergency stop active
            SAFETY_FAULT
            Safety system fault
            PROTECTIVE_STOP
            Protective stop active

            ERROR
            Blocking fault
            RECOVERY_REQUIRED
            Operator or process recovery needed
            RECOVERING
            Recovery in progress
            NOT_READY
            Missing operating prerequisites
            READY
            Available for production

            BUSY
            Executing operation



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                          79/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 79, relevant subject portion](assets/07-page-079.png)

</details>

## PDF page 80

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods



            PAUSED
            Operation suspended
            STOPPING
            Waiting for stop confirmation
            STOPPED
            Stop confirmed


     This status is for visualization and must not be the only information used by the PLC. The
     individual state values, blocking reasons, command results and active stop reasons should
     remain accessible.


     13. State machine design rules
     I would establish the following invariants in your middleware:

           Only one normal execution command per robot is active at a time, unless concurrency is
           explicitly supported.
           No transition from E-Stop reset directly to execution.
           No automatic replay of an unresolved motion command.
           No confirmed standstill without valid feedback.
           No transition to READY based on stale information.
           Stop commands must not wait behind normal execution commands.
           Recovery can itself be interrupted, canceled or fail.
           Clearing an error does not automatically clear the recovery requirement.
           A completed command result remains available until the upstream system acknowledges
           it.
           Every state transition is logged with its trigger, timestamp and command ID where
           applicable.
           Reconnection requires synchronization before new production commands are accepted.
           The ordinary middleware cannot override the independent safety system.


     14. My final recommended architecture


                                                       SCADA / PLC Interface
                                           Commands · Status · Errors · Available actions




          Robot State Manager

                                              Primary operational state machine


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                      80/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 80, relevant subject portion](assets/07-page-080.png)

</details>

## PDF page 81

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



                                         Ready · Executing · Paused · Faulted · Recovering


                                Connection FSM                                      Synchronization FSM


                                  Safety state                                             Motion state


                                   Drive state                                            Program state


                               Operating mode                                            Control authority


                                  Health state                                            Recovery state


                                         Derived capabilities and blocking reasons




                           Command Manager                                                Error Manager


                           Recovery Manager                                      Synchronization Manager




                                                            Robot Adapter
                                                 Manufacturer-specific implementation




                                                           Robot controller


     I would start with the 13 primary operational states, separate command lifecycle, and
     independent safety, communication and recovery states. Then add more detailed substates
     only when actual robot interfaces and use cases require them.

     This architecture assumes a manufacturer-independent, non-safety-rated middleware with one
     normal active production command per robot. It is a proposed software design, not a
     normative state machine or validated safety specification.

     The key principle is that your middleware should always be able to answer these four questions
     independently:

        1. What is the robot currently doing?
        2. What is the middleware currently doing?
        3. What actions are currently permitted?
        4. What must happen before production can continue?



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                               81/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 81, relevant subject portion](assets/07-page-081.png)

</details>

## PDF page 82

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



     If your state architecture can answer all four reliably, you have a very solid foundation for error
     handling and recovery.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 82, relevant subject portion](assets/07-page-082.png)

</details>

