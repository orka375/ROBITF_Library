# Industrial component categories

Source: PDF pages 135–152. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 135

```text
You said:


                                               in what categories could the base class be extended. we have
                                               hardware in a typical industrial environment. like robots, amr,
                                               asycube, doors, safety features, linear axis, multiple axis, cameras,
                                               lights etc


     ChatGPT said:

     For your industrial automation middleware, I would categorize the function blocks primarily by
     their functional behavior and shared capabilities, rather than by the physical hardware they
     represent.

     For example, a linear axis and a six-axis robot have many things in common: positioning,
     motion execution, velocity, homing and stopping. A door and a pneumatic cylinder, on the
     other hand, typically operate between discrete positions.

     The goal should be to introduce meaningful intermediate base classes that implement reusable
     functionality without creating an unnecessarily deep inheritance hierarchy.


     1. Proposed component inheritance hierarchy



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                         135/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 135, relevant subject portion](assets/11-page-135.png)

</details>

## PDF page 136

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




                                                          FB_Component

                                 Main FSM · Errors · Recovery · Events · Commands · Diagnostics




                       FB_Device                                 FB_Skill                          FB_Composite
                   Physical equipment                   Executable functionality                  Equipment groups



        Proposed FB_Device specializations

              Motion                                                        Actuation
         Robots, AMRs, axes                                            Doors, cylinders, valves


              Sensing                                                       Material handling
         Sensors, cameras, scanners                                    Asycube, feeders, conveyors


              Tooling                                                       Process control
         Grippers, welding, vacuum                                     Heating, dosing, pressure


              Safety monitoring                                             Signaling
         E-Stop, light curtain, safety PLC                             Lights, horns, displays


              Utilities                                                     Infrastructure
         Power supplies, pumps, compressors                            Remote I/O, gateways

        These are functional families. Individual devices can implement capabilities from multiple families
        through composition and interfaces.


     I would distinguish between three fundamental categories directly below FB_Component :

     Base class                    Responsibility

      FB_Device                    Represents physical equipment and its interface

      FB_Skill                     Represents executable functionality or a process sequence

      FB_Composite                 Represents a coordinated group of components


     All three inherit the same main state machine, error handling, recovery architecture and
     command interface.



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                       136/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 136, relevant subject portion](assets/11-page-136.png)

</details>

## PDF page 137

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     2. Complete proposed inheritance tree
     This is how I would structure a library for a typical industrial automation environment.


     FB_Component
     │
     ├── FB_Device
     │     │
     │     ├── FB_Motion
     │     │       ├── FB_Axis
     │     │       │    ├── FB_LinearAxis
     │     │       │    └── FB_RotaryAxis
     │     │       ├── FB_MultiAxis
     │     │       │    ├── FB_Gantry
     │     │       │    └── FB_Positioner
     │     │       └── FB_Robot
     │     │            ├── FB_Manipulator
     │     │            │     ├── FB_ArticulatedRobot
     │     │            │     ├── FB_ScaraRobot
     │     │            │     ├── FB_DeltaRobot
     │     │            │     └── FB_CartesianRobot
     │     │            └── FB_MobileRobot
     │     │                  ├── FB_AMR
     │     │                  └── FB_AGV
     │     │
     │     ├── FB_Actuator
     │     │       ├── FB_BinaryActuator
     │     │       │    ├── FB_Cylinder
     │     │       │    ├── FB_Door
     │     │       │    ├── FB_Clamp
     │     │       │    └── FB_Valve
     │     │       └── FB_ProportionalActuator
     │     │
     │     ├── FB_Sensing
     │     │       ├── FB_Sensor
     │     │       │    ├── FB_DigitalSensor
     │     │       │    └── FB_AnalogSensor
     │     │       ├── FB_Vision
     │     │       │    ├── FB_Camera2D
     │     │       │    ├── FB_Camera3D
     │     │       │    └── FB_SmartCamera
     │     │       ├── FB_CodeReader
     │     │       ├── FB_RFIDReader
     │     │       └── FB_MeasurementDevice
     │     │


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                  137/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 137, relevant subject portion](assets/11-page-137.png)

</details>

## PDF page 138

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     │     ├── FB_MaterialHandling
     │     │       ├── FB_Feeder
     │     │       │    ├── FB_Asycube
     │     │       │    ├── FB_BowlFeeder
     │     │       │    └── FB_Hopper
     │     │       ├── FB_Conveyor
     │     │       ├── FB_Buffer
     │     │       └── FB_Sorter
     │     │
     │     ├── FB_Tool
     │     │       ├── FB_Gripper
     │     │       │    ├── FB_PneumaticGripper
     │     │       │    ├── FB_ElectricGripper
     │     │       │    └── FB_VacuumGripper
     │     │       ├── FB_Screwdriver
     │     │       ├── FB_WeldingTool
     │     │       ├── FB_DispensingTool
     │     │       └── FB_ToolChanger
     │     │
     │     ├── FB_ProcessDevice
     │     │       ├── FB_Heater
     │     │       ├── FB_Cooler
     │     │       ├── FB_Dispenser
     │     │       ├── FB_Press
     │     │       ├── FB_Spindle
     │     │       └── FB_Laser
     │     │
     │     ├── FB_SafetyMonitor
     │     │       ├── FB_EmergencyStopMonitor
     │     │       ├── FB_SafetyDoorMonitor
     │     │       ├── FB_LightCurtainMonitor
     │     │       ├── FB_SafetyScannerMonitor
     │     │       └── FB_SafetyControllerMonitor
     │     │
     │     ├── FB_Signaling
     │     │       ├── FB_Light
     │     │       ├── FB_StackLight
     │     │       ├── FB_Buzzer
     │     │       └── FB_Display
     │     │
     │     ├── FB_Utility
     │     │       ├── FB_Pump
     │     │       ├── FB_Compressor
     │     │       ├── FB_VacuumGenerator
     │     │       └── FB_PowerSupply


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        138/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 138, relevant subject portion](assets/11-page-138.png)

</details>

## PDF page 139

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     │     │
     │     └── FB_Infrastructure
     │             ├── FB_RemoteIO
     │             ├── FB_Gateway
     │             └── FB_NetworkDevice
     │
     ├── FB_Skill
     │     ├── FB_Pick
     │     ├── FB_Place
     │     ├── FB_Move
     │     ├── FB_Inspect
     │     ├── FB_Dock
     │     ├── FB_ChangeTool
     │     ├── FB_Calibrate
     │     └── FB_Assembly
     │
     └── FB_Composite
           ├── FB_FeedingSystem
           ├── FB_InspectionSystem
           ├── FB_MobileManipulator
           ├── FB_Machine
           ├── FB_Station
           ├── FB_Cell
           └── FB_ProductionLine


     This is a proposed catalogue of possible classes, not a recommendation to implement every
     intermediate FB immediately.


     3. What should each intermediate base class implement?
     An intermediate base class should exist because it provides reusable implementation, not
     simply because it provides a convenient name for a group of devices.

     Base class                  Common functionality                                     Typical commands

      FB_Device                  Device availability, identification, diagnostics,        Initialize, Reset
                                 configuration

      FB_Motion                  Motion status, stopping, motion command                  Move, Stop
                                 tracking

      FB_Axis                    Position, velocity, referencing, limits                  MoveAbsolute, MoveRelative,
                                                                                          Home, Jog

      FB_MultiAxis               Coordinated axes, group status, synchronization          MoveGroup, StopGroup




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                          139/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 139, relevant subject portion](assets/11-page-139.png)

</details>

## PDF page 140

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods




      FB_Robot                   Robot program management, remote control,               StartProgram, Pause, Resume
                                 robot feedback

      FB_Manipulator             TCP, payload, tool management, Cartesian                MoveLinear, MoveJoint, SetTool
                                 positioning

      FB_MobileRobot             Navigation, localization, battery, mission              Navigate, Dock, CancelMission
                                 management

      FB_Actuator                Requested state, actual state, actuation timeout        Actuate, Stop if supported

      FB_BinaryActuator          Two-position command and feedback                       Extend, Retract
                                 verification

      FB_Sensing                 Measurement validity, freshness, acquisition            Read, Trigger
                                 errors

      FB_Vision                  Image acquisition, calibration, recipes, results        Capture, Inspect, Calibrate

      FB_Feeder                  Feeding cycles, recipes, material availability          Feed, Stop, Purge

      FB_Tool                    Tool identification, availability, operating            Activate, Deactivate
                                 configuration

      FB_Gripper                 Grip state, workpiece detection, gripping               Grip, Release
                                 parameters

      FB_ProcessDevice           Process parameters, monitoring, process results         StartProcess, StopProcess

      FB_SafetyMonitor           Reported safety status, data quality, diagnostics       ReadStatus

      FB_Signaling               Output state, intensity, color, pattern                 Set, On, Off

      FB_Utility                 Resource availability, supply monitoring                Enable, Disable

      FB_Skill                   Execution steps, dependencies, progress,                Start, Pause, Abort
                                 checkpoints

      FB_Composite               Child coordination, aggregated health,                  Initialize, Start, Stop
                                 dependencies



     4. Specialized side state machines for each category
     Every category inherits your common main state machine, but introduces its own supporting
     states.


        FB_Motion                                                                                              MotionState

         UNKNOWN         STANDSTILL      MOVING       STOPPING




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                               140/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 140, relevant subject portion](assets/11-page-140.png)

</details>

## PDF page 141

```text
12/9/26, 9:55 AM                                                          Robot Stop Methods



        FB_Axis                                                                                 ReferenceState

         UNKNOWN         NOT_REFERENCED         REFERENCING         REFERENCED


        FB_MobileRobot                                                                         NavigationState

         IDLE      NAVIGATING      WAITING      DOCKING          DOCKED


        FB_BinaryActuator                                                                         PositionState

         UNKNOWN         POSITION_A       TRANSITIONING          POSITION_B


        FB_Vision                                                                              AcquisitionState

         IDLE      TRIGGERED      ACQUIRING      PROCESSING


        FB_Feeder                                                                                 FeedingState

         IDLE      FEEDING     SETTLING      PURGING


        FB_Gripper                                                                                   GripState

         UNKNOWN         OPEN      CLOSING      GRIPPED      EMPTY_CLOSED


        FB_SafetyMonitor                                                                          SafetyStatus

         UNKNOWN         PERMISSIVE       DEMAND_ACTIVE          FAULT


        FB_Signaling                                                                              OutputState

         UNKNOWN         OFF      ON    FLASHING


        FB_Skill                                                                                 ExecutionStep

         PREPARING       STEP_1     STEP_N     FINALIZING



     These are illustrative states rather than complete state machines.

     For example, a door can have the following state combination:


     MainState                 = READY
     DoorState                 = CLOSED
     LockState                 = LOCKED
     HealthState               = HEALTHY
     Availability              = AVAILABLE


     The door being closed is not a main operational state. It is its current physical condition.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                    141/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 141, relevant subject portion](assets/11-page-141.png)

</details>

## PDF page 142

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



     Likewise, a gripper can be READY while gripping a workpiece, and a light can be READY while
     switched on.


     5. Not every component belongs to exactly one category
     This is where a pure inheritance architecture becomes problematic.

     Consider an Asycube. It is a material feeder, but it also provides vibration operations, recipe
     management and, depending on the model and configuration, integrated backlighting.
         Asyril +1



     You could categorize it in several ways:

            Motion device
            Material handling device
            Lighting device
            Network-connected device
            Recipe-controlled device

     However, it should not inherit from five different base classes.

     I would give it one primary inheritance chain and several composable capabilities.


                                                            FB_Component




                                                                 FB_Device




                                                                 FB_Feeder




                                                             FB_Asycube
                                                   Implements additional interfaces

                               I_Communicating                                               I_Vibrating


                              I_RecipeControlled                                            I_Illuminating


                                 I_Configurable                                        I_DiagnosticProvider




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                142/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 142, relevant subject portion](assets/11-page-142.png)

</details>

## PDF page 143

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



     The same principle applies to your other hardware.

     Hardware                         Primary base class                    Additional capabilities

     Manipulator                       FB_Robot                             Motion, ToolHolder, Payload, Homing

     AMR                               FB_MobileRobot                       Navigation, Battery, Docking

     Linear axis                       FB_Axis                              Motion, Homing, Positioning

     Asycube                           FB_Feeder                            Vibration, Illumination, Recipes

     Door                              FB_BinaryActuator                    Lockable, PositionFeedback

     Electric gripper                  FB_Gripper                           Positioning, ForceControl

     Pneumatic gripper                 FB_Gripper                           BinaryActuation, PressureMonitoring

     Smart camera                      FB_Vision                            Inspection, Recipes, Calibration

     Conveyor                          FB_MaterialHandling                  SpeedControl, MaterialDetection

     Light                             FB_Signaling                         Dimming, ColorControl

     Safety scanner                    FB_SafetyMonitor                     FieldStatus, Diagnostics

     Mobile manipulator                FB_Composite                         MobileRobot, Manipulator, ToolHolder


     Inheritance provides shared implementation. Interfaces provide shared functionality.
     Composition provides reusable features.


     6. Recommended capability interfaces
     I would build a library of interfaces that can be implemented by different component
     categories.

     Interface                                              Functionality

      I_Component                                           Common component interface

      I_Executable                                          Execute an operation

      I_Stoppable                                           Stop an active operation

      I_Pausable                                            Pause and resume

      I_Communicating                                       Communication and connection status

      I_Connectable                                         Explicit connection management



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                     143/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 143, relevant subject portion](assets/11-page-143.png)

</details>

## PDF page 144

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




      I_Referencable                                        Homing and referencing

      I_Positionable                                        Absolute and relative positioning

      I_VelocityControlled                                  Velocity control

      I_ForceControlled                                     Force control

      I_Navigable                                           Navigation to destinations

      I_Dockable                                            Docking and undocking

      I_Gripping                                            Grip and release

      I_ToolHolder                                          Tool attachment and selection

      I_Lockable                                            Lock and unlock

      I_Switchable                                          On and off

      I_Dimmable                                            Intensity control

      I_Triggerable                                         Trigger an operation

      I_Measuring                                           Provide measurements

      I_Illuminating                                        Illumination control

      I_RecipeControlled                                    Select and manage recipes

      I_Calibratable                                        Calibration

      I_Configurable                                        Device configuration

      I_ResourceProvider                                    Provide reservable resources

      I_SafetyStatusProvider                                Report safety status

      I_DiagnosticProvider                                  Detailed diagnostic information

      I_Maintainable                                        Maintenance information


     These capabilities should only be introduced when a shared contract is actually useful.

     For example, a skill that needs to switch on a light should not care whether it is using an
     independent light, a camera backlight or an Asycube backlight.

     It only needs an I_Illuminating interface.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                     144/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 144, relevant subject portion](assets/11-page-144.png)

</details>

## PDF page 145

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     7. Features versus inheritance versus interfaces
     For your Structured Text architecture, I would distinguish between all three.


        Inheritance — EXTENDS
        Reuses implementation and fundamental component behavior.

        FUNCTION_BLOCK FB_Manipulator
        EXTENDS FB_Robot




        Interfaces — IMPLEMENTS
        Defines additional functionality available to other components.

        FUNCTION_BLOCK FB_Manipulator
        EXTENDS FB_Robot
        IMPLEMENTS I_ToolHolder,
                         I_Positionable




        Composition — VAR
        Reuses independent feature implementations and state machines.

        VAR
              fbToolManager             : FB_ToolManager;
              fbPayloadManager : FB_PayloadManager;
              fbTCPManager              : FB_TCPManager;
              fbCommunication           : FB_RobotComm;
        END_VAR



     For example, a communication feature might be reused by robots, cameras, Asycubes and
     AMRs. There is no need to implement the same connection state machine separately in each of
     those inheritance branches.


     8. Reusable feature function blocks
     These would form a parallel library independent of your component inheritance tree.

     Feature FB                                           Responsibility

      FB_CommunicationFeature                             Connection, heartbeat, reconnection




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                  145/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 145, relevant subject portion](assets/11-page-145.png)

</details>

## PDF page 146

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




      FB_SynchronizationFeature                           State synchronization

      FB_MotionFeature                                    Motion tracking and command lifecycle

      FB_HomingFeature                                    Referencing management

      FB_ToolFeature                                      Tool attachment and identification

      FB_PayloadFeature                                   Payload configuration

      FB_TCPFeature                                       Tool center point management

      FB_RecipeFeature                                    Recipe selection and validation

      FB_CalibrationFeature                               Calibration lifecycle

      FB_ResourceFeature                                  Resource reservations

      FB_MaintenanceFeature                               Operating hours and maintenance intervals

      FB_BatteryFeature                                   Battery monitoring and charge status

      FB_InterlockFeature                                 Ordinary process interlocks

      FB_SafetyStatusFeature                              Read-only monitoring of reported safety status

      FB_TimeoutFeature                                   Operation timeout handling

      FB_StatisticsFeature                                Cycle counts and operating statistics

      FB_ConfigurationFeature                             Configuration validity and versions

      FB_SimulationFeature                                Simulation behavior


     Following our previous architecture, each feature can contribute transition blockers, events,
     errors, capabilities and state entry/exit actions.


     9. Example: AMR versus manipulator versus Asycube

       AMR                                         Manipulator                              Asycube
       Inheritance                                 Inheritance                              Inheritance

        Component                                   Component                                Component
        ↓ Device                                    ↓ Device                                 ↓ Device
        ↓ Motion                                    ↓ Motion                                 ↓ MaterialHandling
        ↓ Robot                                     ↓ Robot                                  ↓ Feeder
        ↓ MobileRobot                               Manipulator                              Asycube
        AMR
                                                   Features                                 Features
       Features


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                    146/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 146, relevant subject portion](assets/11-page-146.png)

</details>

## PDF page 147

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



       Communication                               Communication                          Communication
       Navigation                                  Tool management                        Recipes

       Battery                                     Payload                                Vibration
       Docking                                     TCP                                    Backlight

       Safety status                               Safety status                          Maintenance
       Resources                                   Resources                              Resources


     All three use the same main state machine, but they contribute different transition conditions.

     For example:

     Transition                 AMR conditions                     Manipulator conditions           Asycube conditions

      BecomeReady               Localization valid                 Robot synchronized               Device initialized

      Start                     Mission accepted locally,          Tool and payload valid if        Valid vibration recipe
                                sufficient battery                 required

      Continue                  Mission prerequisites fulfilled    Required process                 Feeding operation valid
                                                                   conditions fulfilled

      StopComplete              Navigation stopped, required       Robot stop confirmed             Vibration stopped
                                feedback confirmed

      RecoveryComplete          Position and mission               Robot and process                Configuration and
                                reconciled                         context restored                 operation reconciled


     These conditions are examples of middleware guards, not safety functions.


     10. Handle passive components differently
     There is one important exception to your generic main state machine: not everything executes
     commands.

     For example, an emergency stop button, a proximity sensor or a temperature sensor primarily
     reports information.

     Forcing these through STARTING , EXECUTING , PAUSING and STOPPING would make the
     abstraction unnecessarily complicated.

     I would distinguish between three execution profiles.


        Active component
        Robot, axis, gripper, feeder, skill



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                                147/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 147, relevant subject portion](assets/11-page-147.png)

</details>

## PDF page 148

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



          READY          STARTING       EXECUTING          READY




         Passive component
         Sensor, E-Stop monitor, diagnostic monitor

          INITIALIZING       READY         FAULTED




         Continuous component
         Conveyor, pump, image streaming, spindle

          READY          STARTING       EXECUTING          STOPPING        STOPPED


         Different execution profiles use subsets of the same main state machine.


     You can support all three using the same FB_Component and a capability or execution-profile
     configuration.


     TYPE E_ExecutionProfile :
     (
            Passive,
            SingleOperation,
            ContinuousOperation,
            CompositeOperation
     );
     END_TYPE


     For example, an E-Stop monitor can remain operationally READY while reporting that an E-Stop
     demand is active. Its monitoring functionality is working correctly. The safety demand inhibits
     affected machinery through the applicable safety architecture.


     11. Safety devices deserve special treatment
     I would explicitly name the ordinary middleware classes FB_SafetyMonitor , rather than
      FB_SafetyController , if their purpose is only monitoring.

     For example, a safety door consists of multiple concerns:



                                                                 FB_Door
                                                 Ordinary operational representation




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                         148/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 148, relevant subject portion](assets/11-page-148.png)

</details>

## PDF page 149

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



         Actuation                                                Safety status
         Open / Close                                             Guard closed
         Position feedback                                        Guard locked
         Actuation timeout                                        Safety demand




                                                   Independent safety system
                                 Safety-rated interlocking, guard locking and motion inhibition



     The middleware should monitor and respect the safety system's status, not implement its
     safety logic through the ordinary component state machine.


     12. How to organize the complete software library
     I would organize the project into separate libraries or namespaces.


     AutomationFramework/
     │
     ├── Core/
     │     ├── FB_Component
     │     ├── FB_StateMachine
     │     ├── FB_CommandManager
     │     ├── FB_ErrorManager
     │     ├── FB_RecoveryManager
     │     └── FB_TransitionEvaluator
     │
     ├── Interfaces/
     │     ├── I_Component
     │     ├── I_ComponentFeature
     │     ├── I_Positionable
     │     ├── I_Gripping
     │     ├── I_Navigable
     │     └── ...
     │
     ├── Features/
     │     ├── Communication/
     │     ├── Motion/
     │     ├── Tooling/
     │     ├── Calibration/
     │     ├── Resources/
     │     ├── Recipes/
     │     └── Diagnostics/



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                    149/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 149, relevant subject portion](assets/11-page-149.png)

</details>

## PDF page 150

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



     │
     ├── Devices/
     │     ├── Motion/
     │     ├── Actuation/
     │     ├── Sensing/
     │     ├── MaterialHandling/
     │     ├── Tooling/
     │     ├── Process/
     │     ├── SafetyMonitoring/
     │     ├── Signaling/
     │     ├── Utilities/
     │     └── Infrastructure/
     │
     ├── Skills/
     │     ├── Manipulation/
     │     ├── Navigation/
     │     ├── Inspection/
     │     ├── Assembly/
     │     └── Maintenance/
     │
     ├── Composites/
     │     ├── FeedingSystems/
     │     ├── InspectionSystems/
     │     ├── Stations/
     │     └── Cells/
     │
     ├── Adapters/
     │     ├── TCP/
     │     ├── OPCUA/
     │     ├── Modbus/
     │     ├── Fieldbus/
     │     └── VendorSpecific/
     │
     └── Simulation/


     Notice that the folder structure can be more detailed than the actual inheritance structure. You
     do not need a base class for every folder.


     13. What I would actually implement first
     Although the full hierarchy above describes a broad industrial environment, I would initially
     keep the number of base classes relatively small.

     Priority           Base class                         Reason



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                       150/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 150, relevant subject portion](assets/11-page-150.png)

</details>

## PDF page 151

```text
12/9/26, 9:55 AM                                                         Robot Stop Methods




     1                   FB_Component                      Common state machine and lifecycle

     2                   FB_Device                         Common physical device management

     3                   FB_Motion                         Shared motion behavior

     4                   FB_Actuator                       Shared actuation behavior

     5                   FB_Sensing                        Shared data acquisition and validity

     6                   FB_Robot                          Shared robot-specific behavior

     7                   FB_Tool                           Shared tooling functionality

     8                   FB_Feeder                         Shared feeding operations

     9                   FB_Skill                          Shared executable process lifecycle

     10                  FB_Composite                      Shared component orchestration


     Introduce further intermediate classes when you discover actual duplicated behavior between
     implementations.


     14. Overall architectural concept


                                                     SCADA / PLC Application
                                                  Production logic and orchestration




                                                Common Component Interface
                                           Commands · Status · Events · Errors · Recovery




                       Devices                                      Skills                        Composites




          Reusable features and capabilities

                          Motion                                 Communication                     Tooling


                         Resources                                  Recipes                       Calibration




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  151/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 151, relevant subject portion](assets/11-page-151.png)

</details>

## PDF page 152

```text
12/9/26, 9:55 AM                                                        Robot Stop Methods



                       Configuration                             Diagnostics                      Recovery




                                                         Hardware adapters
                                              Manufacturer-specific protocols and I/O




                    Robot                           AMR                           Axis                  Camera




                    Feeder                          Door                         Gripper                 Light




     My recommendation is to build your framework around four independent architectural
     dimensions:

     Dimension                          Question it answers

     Component type                     What is it?

     Capabilities                       What can it do?

     Features                           What reusable implementation does it contain?

     State machines                     What is it currently doing, and what is allowed next?


     This gives you enough flexibility to support almost any industrial hardware without constantly
     extending the core framework.

     The proposed class names and hierarchy are architectural suggestions, assuming IEC 61131-3
     object-oriented function blocks and non-safety-rated middleware. The exact inheritance
     relationships should ultimately be determined by shared behavior and the capabilities of your
     actual devices.

     I would aim for shallow inheritance, rich composition, standardized interfaces and one
     common operational state machine.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 152, relevant subject portion](assets/11-page-152.png)

</details>

