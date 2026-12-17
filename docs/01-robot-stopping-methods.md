# Robot stopping methods

Source: PDF pages 1–5. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 1

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




     You said:


                                               what are possibilities to stop the motion of a robot. like pause
                                               program, send stop command, PStop, E Stop... what else


     ChatGPT said:

     There are several ways to stop the motion of an industrial robot, ranging from normal software
     commands to safety-rated stops and physical power interruption.

     It is useful to distinguish between stopping program execution, stopping physical motion,
     and stopping the robot for safety reasons. These do not necessarily have the same effect.


     1. Overview of robot stopping methods

     Stop method                      Description                                             Typically safety-rated

     Program Pause                    Pauses program execution, usually allowing              No
                                      continuation

     Program Stop                     Stops execution of the robot program                    No

     Motion Stop command              Commands the motion controller to decelerate and        No
                                      stop

     Hold command                     Interrupts motion while retaining execution context     No

     Motion Cancel / Abort            Cancels the active motion or trajectory                 No

     Speed override = 0%              Reduces commanded motion speed to zero, if              No
                                      supported

     Controlled deceleration          Commands velocity to ramp down to zero                  No

     Servo Off                        Disables motor drive control                            Depends

     Drive Disable                    Disables motor drives                                   Depends

     Protective Stop (P-Stop)         Stops the robot following a protective safety event     Yes

     Emergency Stop (E-Stop)          Stops hazardous motion in an emergency                  Yes

     Safeguard Stop                   Triggered by a protective device, such as a safety      Yes
                                      door

     Safety-rated Monitored           Maintains and safely monitors standstill                Yes
     Stop




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                         1/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 1, relevant subject portion](assets/01-page-001.png)

</details>

## PDF page 2

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods




     Safe Torque Off (STO)            Prevents motors from generating torque                    Yes

     Safe Stop 1 (SS1)                Decelerates the robot before activating STO               Yes

     Safe Stop 2 (SS2)                Decelerates the robot before entering safely              Yes
                                      monitored standstill

     Power Off                        Interrupts the robot's power supply                       Depends on
                                                                                                implementation

     Mechanical Brake                 Mechanically holds or, if designed for it, stops an       Depends
                                      axis



     2. Standardized stop categories
     According to IEC 60204-1, there are three fundamental stop categories. These describe how
     the robot stops, rather than what triggers the stop.                 Rainbow Rob… +1




           Category 0 — Uncontrolled stop
       Speed




                                               Stop
                                                                                            Power OFF

                                                                                                          Time

           Category 1 — Controlled stop, power removed
       Speed




                                               Stop
                                                                                            Power OFF

                                                                                                          Time

           Category 2 — Controlled stop, power retained
       Speed




                                               Stop
                                                                                            Power ON

                                                                                                          Time

                                                   Robot velocity    Actuator power

        Illustrative stopping profiles. Actual stopping times and trajectories depend on the robot and load.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                   2/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 2, relevant subject portion](assets/01-page-002.png)

</details>

## PDF page 3

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     Property                                                Category 0            Category 1         Category 2

     Controlled deceleration                                 No                    Yes                Yes

     Actuator power after stop                               Off                   Off                On

     Typical drive safety function                           STO                   SS1                SS2

     E-Stop applicable                                       Yes                   Yes                No

     Protective Stop applicable                              Yes                   Yes                Yes


     Category 0 does not necessarily mean the robot stops faster than Category 1.


     3. Other events that can trigger a robot stop
     Besides explicitly commanding a stop, there are numerous events that can initiate one
     automatically.

     Trigger                                       Example

     Collision detection                           Unexpected contact with an object

     Force/torque limit                            Excessive external force

     Position limit                                Joint or Cartesian boundary exceeded

     Speed limit                                   Maximum permitted velocity exceeded

     Workspace violation                           Robot enters a forbidden zone

     Following error                               Actual position deviates from commanded position

     Communication loss                            PLC or external controller disconnects

     Watchdog timeout                              Missing heartbeat signal

     Motion command timeout                        No new velocity or trajectory command

     Controller fault                              Internal software or hardware failure

     Drive fault                                   Motor or servo amplifier failure

     Encoder fault                                 Invalid position feedback

     Thermal fault                                 Motor overheating

     Safety scanner                                Person enters a protective zone

     Light curtain                                 Protective field interrupted




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                     3/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 3, relevant subject portion](assets/01-page-003.png)

</details>

## PDF page 4

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




     Safety door                                   Cell door opened

     Enabling device                               Deadman switch released or fully pressed

     Mode change                                   Switching between automatic and manual operation

     Jog release                                   Operator releases the jog button

     Target reached                                Normal completion of a trajectory

     Trajectory buffer underrun                    No further trajectory points available


     These triggers can result in different stop categories depending on the robot's configuration.


     4. Classification from a system architecture perspective
     If you are designing a robot control system, API or state machine, I would separate the
     stopping mechanisms into these layers:


         Application layer
         Program Pause · Program Stop · Program Abort




         Motion control layer
         Motion Hold · Motion Cancel · Velocity Zero · Trajectory Stop




         Robot controller layer
         Servo Off · Controller Fault · Watchdog Stop




         Safety control layer
         Protective Stop · Emergency Stop · Safeguard Stop · Safety Limit Violation




         Drive and hardware layer
         STO · SS1 · SS2 · SOS · Mechanical Brake · Power Isolation

        Conceptual architecture; safety functions operate independently of ordinary application control.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                             4/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 4, relevant subject portion](assets/01-page-004.png)

</details>

## PDF page 5

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     5. Properties to consider for each stop type
     For a comprehensive specification of robot stopping behavior, I would define the following
     attributes for every stop mechanism:

           Does it stop motion?
           Does it stop program execution?
           Is the active trajectory preserved or discarded?
           Is the stop controlled or uncontrolled?
           Are the motors still energized?
           Are the mechanical brakes engaged?
           Is it safety-rated?
           Is the stop latched?
           Is a reset or acknowledgment required?
           Can motion resume from the interrupted position?
           Is automatic resumption permitted?
           Does it affect one axis, one robot or the entire cell?
           What are the stopping time and stopping distance?

     The most important distinction is between the stop trigger, the stopping mechanism, the
     resulting robot state and the recovery procedure. For example, an E-Stop is a safety function,
     SS1 is a drive-level stopping function, and standstill is a resulting state.

     The terminology above is manufacturer-independent. The exact behavior of P-Stop, Hold,
     Pause, Servo Off and other commands varies between robot manufacturers. For safety-critical
     implementations, the applicable standards include ISO 10218-1/-2:2025, IEC 60204-1, IEC
     61800-5-2 and ISO 13850. Ordinary software stop commands must not be treated as
     substitutes for validated safety functions.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 5, relevant subject portion](assets/01-page-005.png)

</details>

