# Robot safety standards

Source: PDF pages 9–15. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 9

```text
You said:


                                                                                                       1 selection




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                       9/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 9, relevant subject portion](assets/03-page-009.png)

</details>

## PDF page 10

```text
12/9/26, 9:55 AM                                                  Robot Stop Methods




                                                                                       explain a bit these norms


     ChatGPT said:

     Both ISO 10218-1:2025 and ISO 13850:2015 are machinery safety standards, but they address
     different aspects of robot safety.

             ISO 10218-1:2025 defines safety requirements specifically for industrial robots.
             ISO 13850:2015 defines the design principles and functional requirements for emergency
             stop functions across machinery in general, including robots.

     Together, they establish requirements for how an industrial robot should react to an E-Stop and
     under what conditions operation can be restored.


     1. ISO 10218-1:2025 – Safety requirements for industrial robots
     This standard is primarily addressed to robot manufacturers. It defines how a robot must be
     designed to provide safe operation.

     It covers topics such as robot stopping functions, operating modes, motion limits, functional
     safety, and control interfaces.

     The following sections are particularly relevant to your E-Stop recovery question:

     Section                  Topic

     5.2.9                    Means of initiating automatic operation

     5.3                      Safety functions

     5.4.1                    General stopping requirements

     5.4.2                    Emergency stop

     5.4.3                    Protective stop

     5.4.4                    Normal stop

     5.5.2                    Start/restart interlock and reset



     Section 5.4.2 – Emergency stop

     The emergency stop function must:

             Have priority over other robot controls.
             Stop hazardous robot movements and functions.
             Remove actuator drive power using stop category 0 or 1.

https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                     10/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 10, relevant subject portion](assets/03-page-010.png)

</details>

## PDF page 11

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



           Remain active until deliberately reset.
           Require a manual reset that does not initiate a restart.

     The important point is that resetting the emergency stop only permits a subsequent restart.
         StudyLib +1




     Section 5.5.2 – Start/restart interlock and reset

     This section addresses the prevention of unintended robot starts and restarts.

     For example, if an external PLC continuously sends a START signal while the robot is in E-Stop,
     releasing the E-Stop must not simply cause the robot to execute that existing command.

     ISO 10218-1:2025 – Standard preview


     2. ISO 13850:2015 – Emergency stop function
     Full name: Safety of machinery — Emergency stop function — Principles for design.

     This is a general machinery safety standard, not specifically a robotics standard.

     It describes how an emergency stop function must behave regardless of whether the machine
     is electrically, hydraulically or pneumatically driven.              Principles for de…



     Its main principles are:

     Requirement                          Meaning

     Availability                         E-Stop must be available in all operating modes.

     Priority                             E-Stop overrides ordinary control functions.

     Single action                        One human action must be sufficient to initiate an E-Stop.

     Latching                             The stop condition is maintained until intentionally reset.

     Manual disengagement                 The actuated E-Stop device must be deliberately released at that device.

     No automatic restart                 Resetting the E-Stop must not restart the machine.

     No additional hazards                Stopping must not create additional hazards, such as dropping a payload.

     Complementary protection             E-Stop is not a replacement for other safeguards.


         IDEC EMEA +2




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                       11/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 11, relevant subject portion](assets/03-page-011.png)

</details>

## PDF page 12

```text
12/9/26, 9:55 AM                                                         Robot Stop Methods



     The most relevant sections for recovery are 4.1.1 — General requirements and 4.1.4 —
     Disengagement of the emergency stop device.

     Official ISO 13850:2015 standard


     3. ISO 10218-2:2025 – Robot applications and robot cells
     This is a third standard that is particularly relevant if you are developing software that controls
     a robot within a larger system.

     While Part 1 focuses on the robot itself, Part 2 focuses on the complete robot application and
     its integration.



          ISO 10218-2 — Robot application and cell




                                  Cell PLC                                               HMI / Software


            ISO 10218-1 — Robot




                                                Robot controller, manipulator, drives



                     Safety devices                              Safety scanner                  Safety gates


                   ISO 13850 — Emergency stop principles
                   Applies across the machinery and its emergency stop functions.


     Relevant sections of ISO 10218-2:2025 include:

           5.3.3 – Span of control of emergency stop function.
           5.5.7 – Start/restart interlock and reset.
           5.6.2 – Emergency stop.

         ISO +2




     Official ISO 10218-2:2025 standard



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  12/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 12, relevant subject portion](assets/03-page-012.png)

</details>

## PDF page 13

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




     4. What does this mean for your robot recovery strategy?
     The standards do not generally prescribe whether you must restart the entire program, resume
     the interrupted trajectory or move back to a home position.

     They primarily prescribe the safety conditions under which recovery and restart can happen.

     Recovery behavior after E-Stop                                                       Generally permitted

     Release E-Stop and immediately resume motion                                         No

     Resume motion automatically after a timeout                                          No

     Restart based on a previously queued command                                         No

     Reset E-Stop and wait for a new start command                                        Yes

     Resume the interrupted trajectory after deliberate restart                           Conditionally

     Automatically replan after deliberate restart                                        Conditionally

     Return to home after deliberate restart                                              Conditionally

     Restart the program after deliberate restart                                         Conditionally

     Manual jogging in an appropriate operating mode                                      Conditionally


     All conditional cases depend on the risk assessment, safety conditions, robot capabilities and
     validated integration.


     5. Recommended state machine implementation
     For your robot control software, I would implement something like this:



                                                                 RUNNING


                                                             E-Stop pressed

                                                      EMERGENCY_STOPPED
                                                           Motion prohibited


                                              Manual release and required safety reset

                                                       RECOVERY_REQUIRED
                                                       No automatic movement




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  13/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 13, relevant subject portion](assets/03-page-013.png)

</details>

## PDF page 14

```text
12/9/26, 9:55 AM                                                         Robot Stop Methods




                                                 Safety checks and recovery selection

                                                        READY_TO_RESTART
                                                      Waiting for intentional start


                                                    New deliberate start command

                                                             RECOVERING



                   Resume trajectory                             Replan motion                Return to home



                                                                  RUNNING



     These state names are my proposed software architecture, not state names mandated by ISO.


     6. Other relevant safety standards

     Standard                    Purpose

     ISO 12100                   Risk assessment and risk reduction

     ISO 14118                   Prevention of unexpected startup

     ISO 13849-1                 Safety-related control systems and Performance Levels (PL)

     ISO 13849-2                 Validation of safety-related control systems

     IEC 62061                   Functional safety and Safety Integrity Levels (SIL)

     IEC 60204-1                 Electrical equipment and stop categories 0, 1 and 2

     IEC 61800-5-2               Drive safety functions such as STO, SS1, SS2 and SOS


     In particular, ISO 14118 — Prevention of unexpected startup is also worth investigating for
     your recovery use case.

     The fundamental design principle I would take from these standards is:

     Reset ≠ Restart ≠ Recovery

     Reset restores the possibility of operation. Restart intentionally authorizes operation. Recovery
     defines what the robot should actually do next.



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                 14/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 14, relevant subject portion](assets/03-page-014.png)

</details>

## PDF page 15

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     This is an engineering interpretation of the relevant requirements, not a complete compliance
     assessment. For a production robot system, the full standards, manufacturer documentation
     and application-specific risk assessment should be used to validate the recovery behavior.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 15, relevant subject portion](assets/03-page-015.png)

</details>

