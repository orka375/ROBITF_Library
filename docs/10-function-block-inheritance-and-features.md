# Function block inheritance, guards and features

Source: PDF pages 105–135. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 105

```text
You said:


                                               how would you do it, because i inherit different function blocks like
                                               i start with the base and main state machine, extend to fb_robot


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                         105/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 105, relevant subject portion](assets/10-page-105.png)

</details>

## PDF page 106

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



                                               with the side state machines and then extend again into
                                               manipulator, which also has a tool.
                                               how to connect conditions for transitions, how to include new
                                               features


     ChatGPT said:

     For your inheritance structure, I would use a combination of Template Method pattern,
     composable transition conditions, and component-specific state machines.

     The main principle is:

     The base function block owns the state machine and its transitions. Every inheritance level
     contributes additional conditions, behavior and capabilities without duplicating the main
     state machine.

     You should be able to extend FB_Component into FB_Robot , and then into FB_Manipulator ,
     without having to rewrite the logic for transitioning from NOT_READY to READY , or from
      EXECUTING to STOPPING .


     1. Recommended inheritance and composition structure


          FB_Component
          Common functionality for all executable components

            Main state machine                                       Command lifecycle

            Transition guards                                        Error management

            Recovery lifecycle                                       Capabilities and events




                                                                 EXTENDS


          FB_Robot
          Additional robot-specific behavior

            Connection state machine                                 Safety status

            Motion state machine                                     Drive state

            Robot communication                                      Robot-specific conditions




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                 106/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 106, relevant subject portion](assets/10-page-106.png)

</details>

## PDF page 107

```text
12/9/26, 9:55 AM                                                        Robot Stop Methods




                                                                 EXTENDS


          FB_Manipulator
          Additional manipulator-specific functionality

            Tool management                                             TCP configuration

            Payload management                                          Tool-specific conditions




                                                          HAS A / REFERENCES

          I_Tool / FB_Tool

          Own component state machine, capabilities, errors and recovery

                          Gripper                                Vacuum tool                       Welding tool




     The important distinction is that inheritance and composition serve different purposes.

     Relationship                                                      Implementation

     A robot is a component                                            Inheritance

     A manipulator is a robot                                          Inheritance

     A manipulator has a tool                                          Composition / interface reference

     A robot has a communication FB                                    Composition

     A skill uses a manipulator                                        Dependency

     A camera is a component                                           Inheritance


     Do not extend the manipulator into a gripper-equipped robot, then a vacuum-equipped robot,
     and then a camera-equipped vacuum robot. That would lead to an explosion of specialized
     classes. Instead, attach these features through interfaces and composition.


     2. Inheriting and extending transition conditions
     Let's take the transition from NOT_READY to READY .

     Each inheritance level has different requirements.



          FB_Component — Generic conditions


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                    107/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 107, relevant subject portion](assets/10-page-107.png)

</details>

## PDF page 108

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



          ✓ Component initialized
          ✓ Component enabled
          ✓ No blocking errors
          ✓ No unresolved recovery


                                                                 AND

          FB_Robot — Additional conditions
          ✓ Communication established
          ✓ Robot synchronized
          ✓ Drives ready
          ✓ Remote control available
          ✓ Reported safety status permits operation


                                                                 AND

          FB_Manipulator — Additional conditions
          ✓ Required tool available
          ✓ Tool attachment verified
          ✓ TCP configuration valid
          ✓ Payload configuration valid




                                                                 READY
                                             All applicable inherited conditions fulfilled



     You can implement this using method overriding and SUPER^ .

     Both TwinCAT and CODESYS support function block inheritance, method overriding and access
     to parent implementations through SUPER .                    content.help… +2




     I will use Structured Text in the following examples, assuming a TwinCAT/CODESYS-style
     environment. The snippets represent separate FB methods and are architectural examples
     rather than a complete compiled library.


     FB_Component

     Define a protected method responsible for evaluating the transition condition.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                108/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 108, relevant subject portion](assets/10-page-108.png)

</details>

## PDF page 109

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




     METHOD PROTECTED IsReady : BOOL


     IsReady :=
           bInitialized
           AND bEnabled
           AND NOT bBlockingError
           AND NOT bRecoveryRequired;



     FB_Robot

     Override the same method, but include the result of the base class.


     METHOD PROTECTED IsReady : BOOL


     IsReady :=
           SUPER^.IsReady()
           AND bConnected
           AND bSynchronized
           AND bDrivesReady
           AND bRemoteControl
           AND bReportedSafetyPermissive;



     FB_Manipulator

     Override it again and include the inherited conditions.


     METHOD PROTECTED IsReady : BOOL


     IsReady :=
           SUPER^.IsReady()
           AND bToolConfigurationValid
           AND bToolAttachmentValid
           AND bTCPValid
           AND bPayloadValid;


     The base state machine only needs to call IsReady() .


     CASE eState OF


           E_ComponentState.NotReady:




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        109/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 109, relevant subject portion](assets/10-page-109.png)

</details>

## PDF page 110

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



                    IF IsReady() THEN
                         eState := E_ComponentState.Ready;
                    END_IF


           E_ComponentState.Ready:


                    IF NOT IsReady() THEN
                         eState := E_ComponentState.NotReady;
                    END_IF


     END_CASE


     Through polymorphism, the implementation belonging to the actual FB instance is called.

     The base class does not need to know whether it is currently controlling a robot, manipulator,
     camera or skill.


     3. Interactive example of inherited conditions


        Select instantiated function block

              FB_Component

              FB_Robot

              FB_Manipulator


        Result of IsReady()

        TRUE — READY
          FB_Component

                   Initialized

                   Enabled

                   No blocking errors

                   No recovery required


          FB_Robot

                   Connected

                   Synchronized


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                        110/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 110, relevant subject portion](assets/10-page-110.png)

</details>

## PDF page 111

```text
12/9/26, 9:55 AM                                                           Robot Stop Methods



                   Drives ready

                   Remote control available

                   Reported safety permissive


                                                            Reset conditions

        Illustrative readiness evaluation through the inheritance hierarchy.



     4. Create dedicated guards for different transitions
     I would not use one IsReady() method for every transition.

     Starting an operation requires different conditions from continuing, pausing or recovering an
     operation.

     Define protected transition guards in your base class.

     Guard method                                                Purpose

      CanInitialize()                                            Initialization can begin

      IsInitializationComplete()                                 Initialization successfully finished

      IsReady()                                                  Component generally ready for production

      CanStart()                                                 A specific new operation can start

      CanContinue()                                              Current execution may continue

      CanPause()                                                 Pause request is supported and permitted

      CanResume()                                                Interrupted execution can resume

      CanStop()                                                  Ordinary stop request can be processed

      IsStopComplete()                                           Stop has been confirmed

      CanAbort()                                                 Abort can be initiated

      CanReset()                                                 Fault reset is permitted

      CanRecover()                                               Selected recovery can begin

      IsRecoveryComplete()                                       Recovery successfully finished

      HasBlockingFault()                                         A blocking fault exists




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                              111/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 111, relevant subject portion](assets/10-page-111.png)

</details>

## PDF page 112

```text
12/9/26, 9:55 AM                                                         Robot Stop Methods




      IsAvailable()                                              Component is accessible


     This allows every derived class to extend exactly the conditions it needs.

     For example:


     // FB_Robot
     METHOD PROTECTED CanResume : BOOL


     CanResume :=
           SUPER^.CanResume()
           AND bConnected
           AND bRemoteControl
           AND bRobotProgramResumable
           AND bReportedSafetyPermissive;



     // FB_Manipulator
     METHOD PROTECTED CanResume : BOOL


     CanResume :=
           SUPER^.CanResume()
           AND bToolConfigurationValid
           AND bProcessContextValid;


     The distinction between IsReady() and CanContinue() is particularly important.

     A robot might not be ready to accept a new command because it is already executing one.
     That does not mean its current command needs to be interrupted.

     Similarly, a manipulator might not need a tool for a particular positioning operation.
     Command-specific guards should take that into account.


     5. Better approach: return conditions instead of only BOOL
     For a small application, the Boolean approach works well.

     For your architecture, however, I would go one step further. Instead of returning only TRUE or
      FALSE , collect all blocking reasons.

     Otherwise, SCADA receives NOT_READY without knowing why.

     Define a common transition evaluation structure.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                        112/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 112, relevant subject portion](assets/10-page-112.png)

</details>

## PDF page 113

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




     TYPE ST_TransitionEvaluation :
     STRUCT
           bAllowed                : BOOL;
           nBlockingCount : UINT;
           aBlockingReasons : ARRAY[0..31]
                   OF ST_BlockingReason;
     END_STRUCT
     END_TYPE



     TYPE ST_BlockingReason :
     STRUCT
           nCode                : UDINT;
           sSource              : STRING(80);
           sDescription : STRING(160);
     END_STRUCT
     END_TYPE


     Then introduce a method that every inheritance level can extend.


     FB_Component


     METHOD PROTECTED EvaluateTransition
     VAR_INPUT
           eTransition : E_Transition;
     END_VAR
     VAR_IN_OUT
           evaluation : ST_TransitionEvaluation;
     END_VAR


     Implementation:


     CASE eTransition OF


           E_Transition.BecomeReady,
           E_Transition.Start:


                   IF NOT bEnabled THEN
                        AddBlocker(
                              evaluation := evaluation,
                              nCode := 1001,
                              sSource := 'Component',


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        113/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 113, relevant subject portion](assets/10-page-113.png)

</details>

## PDF page 114

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



                              sDescription := 'Component disabled'
                        );
                   END_IF


                   IF bBlockingError THEN
                        AddBlocker(
                              evaluation := evaluation,
                              nCode := 1002,
                              sSource := 'Component',
                              sDescription := 'Blocking error active'
                        );
                   END_IF


     END_CASE



     FB_Robot

     Use the same method signature and extend the evaluation.


     SUPER^.EvaluateTransition(
           eTransition := eTransition,
           evaluation := evaluation
     );


     CASE eTransition OF


           E_Transition.BecomeReady,
           E_Transition.Start,
           E_Transition.Resume:


                   IF NOT bConnected THEN
                        AddBlocker(
                              evaluation := evaluation,
                              nCode := 2001,
                              sSource := 'Robot',
                              sDescription := 'Robot disconnected'
                        );
                   END_IF


                   IF NOT bDrivesReady THEN
                        AddBlocker(
                              evaluation := evaluation,
                              nCode := 2002,
                              sSource := 'Robot',


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        114/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 114, relevant subject portion](assets/10-page-114.png)

</details>

## PDF page 115

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



                              sDescription := 'Drives not ready'
                        );
                   END_IF


     END_CASE



     FB_Manipulator


     SUPER^.EvaluateTransition(
           eTransition := eTransition,
           evaluation := evaluation
     );


     CASE eTransition OF


           E_Transition.BecomeReady,
           E_Transition.Start,
           E_Transition.Resume:


                   IF NOT bToolConfigurationValid THEN
                        AddBlocker(
                              evaluation := evaluation,
                              nCode := 3001,
                              sSource := 'Manipulator',
                              sDescription := 'Invalid tool configuration'
                        );
                   END_IF


                   IF NOT bTCPValid THEN
                        AddBlocker(
                              evaluation := evaluation,
                              nCode := 3002,
                              sSource := 'Manipulator',
                              sDescription := 'Invalid TCP'
                        );
                   END_IF


     END_CASE


     These are abbreviated examples. The base class must initialize the evaluation once before
     calling the override chain, and AddBlocker() must mark the evaluation as denied, handle
     array overflow and never remove a previously added blocker.



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                   115/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 115, relevant subject portion](assets/10-page-115.png)

</details>

## PDF page 116

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     The resulting evaluation could look like this:


     {
         "transition": "START",
         "allowed": false,
         "blocking_reasons": [
             {
                  "source": "Component",
                  "code": 1002,
                  "description": "Blocking error active"
             },
             {
                  "source": "Robot",
                  "code": 2002,
                  "description": "Drives not ready"
             },
             {
                  "source": "Manipulator",
                  "code": 3002,
                  "description": "Invalid TCP"
             }
         ]
     }


     This is the approach I would prefer for your middleware, because the same evaluation can
     serve the state machine, SCADA, diagnostics, recovery manager and command validation.


     6. The base class should control the execution order
     The next important question is when all these conditions and side state machines are
     evaluated.

     I would implement one common cyclic execution method in FB_Component , which cannot be
     overridden.



         1. Acquire feedback
         Read communication FB and dependency snapshots




         2. Update specialized states
         Connection, drives, safety, tool state




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                  116/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 116, relevant subject portion](assets/10-page-116.png)

</details>

## PDF page 117

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




         3. Evaluate health
         Collect faults and operational prerequisites




         4. Process events and requests
         Start, Stop, Pause, Reset, Recovery




         5. Evaluate transition guards
         Base + robot + manipulator conditions




         6. Execute main state machine
         Determine and commit next state




         7. Execute state-specific actions
         Dispatch authorized commands




         8. Publish status
         State, errors, results, available actions

        Recommended deterministic processing order per PLC cycle.



     Base function block


     METHOD PUBLIC FINAL Cyclic


     UpdateFeedback();


     UpdateSubStateMachines();


     UpdateHealth();


     ProcessRequests();


     EvaluateMainStateMachine();


     ExecuteStateActions();



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        117/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 117, relevant subject portion](assets/10-page-117.png)

</details>

## PDF page 118

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




     PublishStatus();


     The individual methods are extension points.

     For example:


     METHOD PROTECTED UpdateSubStateMachines


     // Base implementation
     // Update common supporting state machines.


     In FB_Robot :


     METHOD PROTECTED UpdateSubStateMachines


     SUPER^.UpdateSubStateMachines();


     UpdateConnectionState();
     UpdateDriveState();
     UpdateSafetyState();
     UpdateMotionState();
     UpdateRobotProgramState();


     In FB_Manipulator :


     METHOD PROTECTED UpdateSubStateMachines


     SUPER^.UpdateSubStateMachines();


     UpdateToolState();
     UpdateTCPState();
     UpdatePayloadState();


     The advantage is that your main cycle always follows the same execution order, regardless of
     the derived FB.

     Avoid overriding the entire Cyclic() method in every class. Eventually, someone will change
     the execution order or forget an essential part of the base implementation.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                      118/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 118, relevant subject portion](assets/10-page-118.png)

</details>

## PDF page 119

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



     7. Connect side state machines to the main state machine through events and
     guards
     The side state machines should never directly change the main state.

     For example, avoid this inside your connection state machine:


     // Avoid this
     IF NOT bConnected THEN
           eMainState := E_ComponentState.Faulted;
     END_IF


     Instead, the connection state machine should publish its state or generate an event.


     IF bConnectionLost THEN
           ReportEvent(E_ComponentEvent.AvailabilityLost);
     END_IF


     The main state machine decides how to respond.


                           Connection FSM                                                    Drive FSM
                             Connection lost                                                  Drive fault


                              Safety status                                                   Tool FSM
                               E-Stop active                                               Tool state invalid




                                           Common event and condition interface
                                            Events · Blocking reasons · Status snapshots




                                                        Main State Machine
                                               One owner of all main state transitions



     I would distinguish between conditions and events.

     Conditions                                              Events




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  119/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 119, relevant subject portion](assets/10-page-119.png)

</details>

## PDF page 120

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




     Robot connected                                         Connection established

     Drives enabled                                          Drive state changed

     Tool attached                                           Tool attached successfully

     Recovery required                                       Recovery requested

     Component ready                                         Execution completed

     Error active                                            Error detected


     Conditions describe what is currently true. Events describe what has happened.

     The state machine uses events to initiate transitions and conditions to determine whether
     those transitions are permitted.


     8. Extend behavior using state entry, execution and exit methods
     Every state can have three associated types of behavior.


                                                                  OnEnter
                                                  Called once when entering a state




                                                                 OnExecute
                                               Called cyclically while the state is active




                                                                  OnExit
                                                  Called once when leaving the state



     For example, the STOPPING state:

     Lifecycle       FB_Component                                   FB_Robot                 FB_Manipulator

     OnEnter         Invalidate pending execution                   Request robot stop       Apply tool interruption
                     authorization                                                           policy

     OnExecute       Monitor timeout                                Monitor robot stop       Monitor relevant tool state
                                                                    feedback




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                         120/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 120, relevant subject portion](assets/10-page-120.png)

</details>

## PDF page 121

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods




     OnExit          Finalize stop outcome                       Record robot result    Update process context


     In the base class:


     METHOD PROTECTED OnStateEnter
     VAR_INPUT
           eNewState : E_ComponentState;
     END_VAR


     CASE eNewState OF


           E_ComponentState.Stopping:
                   InvalidateExecutionAuthorization();


           E_ComponentState.Recovering:
                   InitializeRecoveryContext();


     END_CASE


     In FB_Robot :


     SUPER^.OnStateEnter(eNewState := eNewState);


     CASE eNewState OF


           E_ComponentState.Stopping:
                   RequestRobotStop();


           E_ComponentState.Recovering:
                   InitializeRobotRecovery();


     END_CASE


     In FB_Manipulator :


     SUPER^.OnStateEnter(eNewState := eNewState);


     CASE eNewState OF


           E_ComponentState.Stopping:
                   ApplyToolInterruptionPolicy();



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                   121/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 121, relevant subject portion](assets/10-page-121.png)

</details>

## PDF page 122

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



           E_ComponentState.Recovering:
                   InitializeToolRecovery();


     END_CASE


     The tool interruption policy must be application-specific. Stopping a manipulator should not
     automatically open its gripper or remove vacuum, because that could drop the workpiece.

     State entry actions should also issue correlated requests only once, rather than repeatedly
     sending a command during every PLC cycle.


     9. How to include new features without extending the inheritance hierarchy
     Inheritance works well for the essential differences between components.

     However, for optional features, I would introduce feature function blocks.

     For example:


     FB_Manipulator
     │
     ├── FB_RobotCommunication
     ├── FB_ToolManager
     ├── FB_TCPManager
     ├── FB_PayloadManager
     ├── FB_CollisionMonitoring
     ├── FB_CameraIntegration
     ├── FB_ResourceManagement
     └── FB_MaintenanceMonitoring


     Each feature should be able to contribute:

           Transition conditions.
           Events.
           Errors.
           Capabilities.
           Commands.
           State-specific actions.
           Diagnostic information.

     This is essentially a modular feature architecture.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                      122/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 122, relevant subject portion](assets/10-page-122.png)

</details>

## PDF page 123

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     Feature interface


     INTERFACE I_ComponentFeature


           METHOD Update


           METHOD EvaluateTransition
           VAR_INPUT
                   eTransition : E_Transition;
           END_VAR
           VAR_IN_OUT
                   evaluation : ST_TransitionEvaluation;
           END_VAR


           METHOD OnStateEnter
           VAR_INPUT
                   eState : E_ComponentState;
           END_VAR


           METHOD OnStateExit
           VAR_INPUT
                   eState : E_ComponentState;
           END_VAR


     END_INTERFACE


     You could then implement features such as:


     FUNCTION_BLOCK FB_ToolFeature
     IMPLEMENTS I_ComponentFeature



     FUNCTION_BLOCK FB_PayloadFeature
     IMPLEMENTS I_ComponentFeature



     FUNCTION_BLOCK FB_ResourceFeature
     IMPLEMENTS I_ComponentFeature


     The base class can maintain a bounded collection of registered features.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        123/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 123, relevant subject portion](assets/10-page-123.png)

</details>

## PDF page 124

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




     VAR
           aFeatures : ARRAY[0..15]
                   OF I_ComponentFeature;


           nFeatureCount : UINT;
     END_VAR


     During cyclic execution:


     FOR i := 0 TO 15 DO


           IF i < nFeatureCount THEN
                   aFeatures[i].Update();
           END_IF


     END_FOR


     During transition evaluation:


     FOR i := 0 TO 15 DO


           IF i < nFeatureCount THEN


                   aFeatures[i].EvaluateTransition(
                        eTransition := eTransition,
                        evaluation := evaluation
                   );


           END_IF


     END_FOR


     Registered interface references must be valid, have suitable lifetimes and be called in a
     deterministic order.

     Now, adding a new feature does not require modifying the main state machine.


     10. Combine inheritance and feature composition
     This is how I would ultimately structure the transition evaluation.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                   124/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 124, relevant subject portion](assets/10-page-124.png)

</details>

## PDF page 125

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



                                                        Main State Machine
                                             Evaluate transition: NOT_READY → READY




          Inherited conditions

            FB_Component


            FB_Robot


            FB_Manipulator


                                                                 AND

          Registered feature conditions

            Tool feature                                            Payload feature

            Resource feature                                        Calibration feature

            Camera feature                                          Maintenance feature




                                                        Transition Evaluation
                                        Allowed · Blocking reasons · Diagnostic information




                           Transition allowed                                       Transition blocked


     The base class should evaluate inherited conditions and registered features separately, once
     each, to avoid duplicate evaluations through SUPER^ .

     This gives you two different extension mechanisms:

     Mechanism                                    Use it for

     Inheritance                                  Fundamental component type differences

     Feature composition                          Optional or reusable functionality




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                           125/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 125, relevant subject portion](assets/10-page-125.png)

</details>

## PDF page 126

```text
12/9/26, 9:55 AM                                                          Robot Stop Methods



     For example, a maintenance monitoring feature could be reused by a robot, gripper, camera
     and conveyor without requiring any new inheritance level.


     11. New features should support different transition policies
     Not every feature should block every operation.

     Consider a manipulator with a camera.

     Condition                      Move robot               Pick skill                  Capture image      Recover robot

     Camera disconnected            Possibly allowed         Blocked if required         Blocked            Possibly allowed

     Tool missing                   Possibly allowed         Blocked                     Possibly allowed   Conditional

     Payload invalid                Conditional              Blocked                     Possibly allowed   Conditional

     Robot disconnected             Blocked                  Blocked                     Possibly allowed   Blocked

     Maintenance warning            Allowed                  Allowed                     Allowed            Allowed


     Therefore, transition evaluations should ideally also receive a command context.


     TYPE ST_TransitionContext :
     STRUCT
           eTransition             : E_Transition;
           eCurrentState           : E_ComponentState;
           eTargetState            : E_ComponentState;


           nCommandID              : UDINT;
           eCommandType            : E_CommandType;


           bRequiresRobot : BOOL;
           bRequiresTool           : BOOL;
           bRequiresCamera : BOOL;
     END_STRUCT
     END_TYPE


     Then the tool feature could evaluate:


     IF context.bRequiresTool THEN


           IF NOT bToolAvailable THEN


                   AddBlocker(


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                                 126/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 126, relevant subject portion](assets/10-page-126.png)

</details>

## PDF page 127

```text
12/9/26, 9:55 AM                                                  Robot Stop Methods



                        evaluation := evaluation,
                        nCode := 3005,
                        sSource := 'ToolFeature',
                        sDescription := 'Required tool unavailable'
                   );


           END_IF


     END_IF


     These requirements must be determined by your trusted command definitions, not by an
     external SCADA client arbitrarily declaring that a required tool or prerequisite is unnecessary.

     This prevents your components from becoming unnecessarily blocked because of unrelated
     optional features.


     12. A feature can have its own state machine
     A feature does not have to be a simple Boolean condition provider.

     For example, your tool manager could have its own specialized state machine.



                                                      Manipulator main state

                                                             NOT_READY


        Independent supporting states
        Connection                                                                                CONNECTED

        Robot drives                                                                                 ENABLED

        Robot motion                                                                               STANDSTILL

        Tool manager                                                                         IDENTIFYING_TOOL

        TCP manager                                                                         WAITING_FOR_TOOL

        Payload manager                                                                CONFIGURATION_PENDING



        Main transition blocked by
        Tool identification incomplete
        TCP configuration missing

        Payload configuration pending




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  127/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 127, relevant subject portion](assets/10-page-127.png)

</details>

## PDF page 128

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     Once the tool manager identifies the tool, the TCP manager can load the required TCP
     configuration, and the payload manager can load the appropriate payload.

     The main state machine doesn't need to know this sequence. It only observes whether its
     transition conditions are fulfilled.

     For the tool manager itself, possible states might be:




     This tool state machine can evolve independently of the common component state machine.


     13. How to extend the main state machine with completely new states
     I would generally avoid introducing new main states in derived function blocks.

     For example, avoid adding these to the common component enum:


     TOOL_CHANGING
     CAMERA_CALIBRATING
     ROBOT_HOMING
     PAYLOAD_IDENTIFYING
     GRIPPER_CLOSING


     Instead, represent these as operation types or specialized substates.

     Main state                         Active operation                     Internal state




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                 128/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 128, relevant subject portion](assets/10-page-128.png)

</details>

## PDF page 129

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




      EXECUTING                         ChangeTool                           Detaching

      EXECUTING                         ChangeTool                           Attaching

      EXECUTING                         CalibrateCamera                      AcquiringImages

      EXECUTING                         HomeRobot                            MovingToHome

      EXECUTING                         Pick                                 ClosingGripper

      RECOVERING                        RestoreTool                          VerifyingAttachment


     Your common state machine remains stable, while each component can introduce new
     operations.

     A generic operation context could be:


     TYPE ST_OperationContext :
     STRUCT
           nOperationID : UDINT;
           eOperationType : E_OperationType;
           nInternalStep : UDINT;
           sInternalStep : STRING(80);
           fProgress : REAL;
     END_STRUCT
     END_TYPE


     This also makes SCADA visualization easier, because it can display:


     Component: Manipulator_01
     State: EXECUTING
     Operation: CHANGE_TOOL
     Step: VERIFY_ATTACHMENT
     Progress: 75%


     You don't need to update the SCADA state enumeration every time you introduce a new
     feature.


     14. How to avoid forgetting SUPER^
     There is one disadvantage to the inheritance approach.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                     129/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 129, relevant subject portion](assets/10-page-129.png)

</details>

## PDF page 130

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     Someone implementing a new derived FB might forget to call SUPER^.EvaluateTransition() .
     In that case, all parent conditions could accidentally be skipped.

     For this reason, I would protect the essential base class checks using a non-overridable
     evaluation method.


     METHOD PUBLIC FINAL CheckTransition
           : ST_TransitionEvaluation
     VAR_INPUT
           context : ST_TransitionContext;
     END_VAR
     VAR
           evaluation : ST_TransitionEvaluation;
     END_VAR


     Implementation:


     InitializeEvaluation(
           evaluation := evaluation
     );


     // Mandatory, non-overridable base conditions
     EvaluateCoreConditions(
           context := context,
           evaluation := evaluation
     );


     // Extension point for derived classes
     EvaluateTypeConditions(
           context := context,
           evaluation := evaluation
     );


     // Independently registered features
     EvaluateFeatures(
           context := context,
           evaluation := evaluation
     );


     CheckTransition := evaluation;


     The essential common conditions are now always evaluated.



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                  130/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 130, relevant subject portion](assets/10-page-130.png)

</details>

## PDF page 131

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     The derived classes can extend EvaluateTypeConditions() , but they cannot bypass the final
     public evaluation method.

     For particularly important robot-specific prerequisites, you could also register dedicated robot
     condition providers rather than relying entirely on a chain of overridden methods.

     Approach                                    Advantage                                Disadvantage

     Overridden methods with                     Simple and readable                      Parent call can be forgotten
      SUPER^

     Registered condition providers              Modular and independently                More infrastructure
                                                 testable

     Final method with extension                 Protects core behavior                   Requires carefully designed
     hooks                                                                                hooks

     Hybrid approach                             Flexibility and controlled extension     Slightly more complexity


     I would use the hybrid approach.


     15. Centralize transitions in one function
     Your base class should have exactly one method responsible for committing main state
     changes.

     For example:


     METHOD PRIVATE ChangeState
     VAR_INPUT
           eNextState : E_ComponentState;
     END_VAR


     IF eNextState = eCurrentState THEN
           RETURN;
     END_IF


     OnStateExit(eState := eCurrentState);


     ePreviousState := eCurrentState;
     eCurrentState := eNextState;


     nStateRevision := nStateRevision + 1;


     OnStateEnter(eNewState := eCurrentState);



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                           131/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 131, relevant subject portion](assets/10-page-131.png)

</details>

## PDF page 132

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




     Only the main state machine should call this method after evaluating the transition policy.

     This gives you a single place to implement transition logging, entry and exit actions, state
     duration timers, state revision counters and event publication.

     Keep the main state variable private and expose it through a read-only property.

     Derived function blocks should request transitions or report events, rather than setting the
     state themselves.


     16. Recommended final architecture


                                                          FB_Component

                                                             FINAL Cyclic()
                                                        Fixed execution lifecycle


                                  Main FSM                                                 Event queue


                            Command manager                                                Error manager


                            Transition evaluator                                      Recovery manager


                                                    Protected extension hooks
                                              Update · Conditions · Entry · Exit · Actions


                                                                 EXTENDS

          FB_Robot

                              Connection FSM                                                Drive FSM

                                 Motion FSM                                                Safety status

                                Program FSM                                            Robot Comm FB


                                                                 EXTENDS

          FB_Manipulator
          Manipulator-specific conditions and operations

                             Tool management                                        Kinematic configuration



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                132/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 132, relevant subject portion](assets/10-page-132.png)

</details>

## PDF page 133

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



                             TCP management                                            Payload management


                                                                 COMPOSITION

                        I_Tool                                    I_Camera                         I_Feature


                                               Reusable feature function blocks
                                         Conditions · Events · Actions · Errors · Capabilities



     17. Methods I would introduce in your base FB

     Method                                                                  Access                Overridable

      Cyclic()                                                               Public                No

      Request()                                                              Public                No

      GetStatus()                                                            Public                No

      GetAvailableActions()                                                  Public                No

      CheckTransition()                                                      Public                No

      ChangeState()                                                          Private               No

      EvaluateMainStateMachine()                                             Private               No

      EvaluateCoreConditions()                                               Private               No

      EvaluateTypeConditions()                                               Protected             Yes

      UpdateFeedback()                                                       Protected             Yes

      UpdateSubStateMachines()                                               Protected             Yes

      UpdateHealth()                                                         Protected             Yes

      OnStateEnter()                                                         Protected             Yes

      OnStateExit()                                                          Protected             Yes

      OnStateExecute()                                                       Protected             Yes

      OnInitialize()                                                         Protected             Yes

      OnStart()                                                              Protected             Yes




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                   133/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 133, relevant subject portion](assets/10-page-133.png)

</details>

## PDF page 134

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




      OnStop()                                                        Protected       Yes

      OnPause()                                                       Protected       Yes

      OnResume()                                                      Protected       Yes

      OnAbort()                                                       Protected       Yes

      OnRecover()                                                     Protected       Yes

      RegisterFeature()                                               Protected       Preferably no

      ReportEvent()                                                   Protected       Preferably no

      ReportError()                                                   Protected       Preferably no


     All request and transition methods should work asynchronously with the cyclic execution
     model. A request being accepted must not be interpreted as confirmation that its physical
     operation has completed.




     18. Summary of the approach


        Inheritance defines what a component is.

        Component → Robot → Manipulator



        Composition defines what a component has.

        Tool · Camera · Communication FB · Features



        Guards define when transitions are allowed.

        Core conditions + inherited conditions + feature conditions



        Hooks define what happens during transitions.

        OnEnter · OnExecute · OnExit



        Events define what has happened.

        Fault detected · Execution completed · Connection lost




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                        134/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 134, relevant subject portion](assets/10-page-134.png)

</details>

## PDF page 135

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



        Substate machines define specialized behavior.

        Tool changing · Motion · Communication · Recovery


     If I were implementing your framework, I would initially implement the following five core
     mechanisms:

        1. FB_Component with a fixed main state machine and final cyclic method.
        2. ST_TransitionEvaluation with structured blocking reasons.
        3. Protected extension hooks for inherited function blocks.
        4. I_ComponentFeature for reusable, composable functionality.
        5. A common event and command interface connecting all supporting state machines.

     This architecture gives you the ability to introduce entirely new component types and features
     without constantly modifying the fundamental state machine.

     The examples assume a non-safety-rated PLC middleware and have not been compiled against
     your specific PLC development environment. They describe operational command permissions,
     not safety-rated authorization. Your robot and safety controllers remain responsible for
     enforcing physical safety.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 135, relevant subject portion](assets/10-page-135.png)

</details>

