# Component / skill composition and SCADA access

Source: PDF pages 152–180. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 152

```text
You said:


                                               how to use then the components and their skills. does a component
                                               have a skill like pick, or does a skill require a robot like robot1




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                       152/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 152, relevant subject portion](assets/12-page-152.png)

</details>

## PDF page 153

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



                                               how to composite them.
                                               and how to call/use skill from a SCADA Point of view.


     ChatGPT said:

     I would design this around skills as independent executable components that require other
     components to perform their functionality.

     However, a component should also be able to advertise which skills it provides. These are two
     different relationships, and I would support both.

     For example:

            Robot1 provides native skills such as Move, Home and Jog.
            Gripper1 provides Grip and Release.
            Camera1 provides Capture and Inspect.
            PickSkill1 requires a robot, a gripper and optionally a camera.
            Station1 provides a Pick skill that coordinates these devices.
           SCADA calls the Pick skill of Station1 without needing to know how the individual devices
           are controlled.

     The important architectural distinction is between providing a skill, implementing a skill and
     providing resources for a skill.


     1. Recommended overall architecture




                                              SCADA / PLC production program
                                                     Execute Station1.Pick(Target)




          Station1 — FB_Composite
          Public skills exposed to production control

                           Pick                                    Place                      Inspect

                          Home                                   ChangeTool                    Reset




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                          153/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 153, relevant subject portion](assets/12-page-153.png)

</details>

## PDF page 154

```text
12/9/26, 9:55 AM                                                          Robot Stop Methods



                                                     PickSkill1 — FB_PickSkill
                                       Own execution sequence, state machine and recovery




                         Robot1                                   Gripper1                                Camera1
                      Move · Home                                Grip · Release                        Capture · Locate

        SCADA requests a production-level operation. The skill coordinates the individual components through
        their interfaces.


     SCADA should primarily work with what needs to be done, while the middleware handles
     which components are involved and how the operation is performed.


     2. Three categories of skills
     I would differentiate between device skills, composite skills and production skills.

     Skill type              Examples                                                       Dependencies

     Device skill            Move, Home, Grip, Capture, OpenDoor                            Usually one device

     Composite skill         Pick, Place, Inspect, ChangeTool, DockAndLoad                  One or more devices or other skills

     Production skill        AssembleProduct, LoadMachine, ProcessOrder                     Multiple skills, stations or cells


     These categories can all inherit from the same FB_Skill base class.

     A skill can therefore call another skill, allowing you to build increasingly complex functionality
     from reusable building blocks.



                                                           Production skill

                                                             LoadMachine




                     Composite skill                           Composite skill                         Composite skill
                           Pick                                  OpenDoor                                   Place




                   Device skill                 Device skill                      Device skill                 Device skill



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                                    154/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 154, relevant subject portion](assets/12-page-154.png)

</details>

## PDF page 155

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



                   Move                             Grip                      Release              Actuate




                         Robot                                   Gripper                         Door




     3. Should a component own a skill or should a skill reference a component?
     I would allow both patterns, but use them for different purposes.


     Option A — Component owns its native skills


     FB_Manipulator
     ├── FB_MoveLinearSkill
     ├── FB_MoveJointSkill
     ├── FB_HomeSkill
     ├── FB_JogSkill
     └── FB_SetPayloadSkill


     These skills are closely related to the functionality of the manipulator.

     It is reasonable for the manipulator to instantiate them internally and expose them through its
     public interface.


     Option B — Independent skill requires components


     FB_PickSkill
     ├── Reference to I_Manipulator
     ├── Reference to I_Gripper
     └── Reference to I_ObjectLocalization


     The Pick skill should not instantiate its own robot, gripper or camera. It receives references to
     existing component instances.

     This allows you to reuse the same Pick skill with different hardware.


         PickSkill_Station1                                           PickSkill_Station2
         Instance of FB_PickSkill                                     Instance of FB_PickSkill




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                               155/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 155, relevant subject portion](assets/12-page-155.png)

</details>

## PDF page 156

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



         Robot → Robot1                                               Robot → Robot2

         Gripper → Gripper1                                           Gripper → VacuumTool2
         Camera → Camera1                                             Camera → Camera2

        Same skill implementation, different hardware dependencies.


     My recommendation: Device-specific operations belong to the device. Application-specific
     operations belong to independent skills.

     A generic robot should not need to know what a Pick, Place or Assembly process is.


     4. Define skills by required capabilities, not concrete hardware
     Avoid implementing your Pick skill like this:


     VAR
           fbRobot         : FB_URRobot;
           fbGripper : FB_SchunkGripper;
           fbCamera        : FB_CognexCamera;
     END_VAR


     This would create new hardware representations inside the skill and tightly couple it to specific
     manufacturers.

     Instead:


     FUNCTION_BLOCK FB_PickSkill
     EXTENDS FB_Skill


     VAR
           ipRobot            : I_Manipulator;
           ipGripper          : I_Gripping;
           ipVision           : I_ObjectLocalization;
     END_VAR


     Even better, require only the capabilities that the skill actually needs.

     Required interface                                     Why Pick needs it

      I_CartesianMotion                                     Move to approach and pick position

      I_Gripping                                            Grasp the workpiece




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                       156/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 156, relevant subject portion](assets/12-page-156.png)

</details>

## PDF page 157

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




      I_GripFeedback                                        Verify successful grasp

      I_ObjectLocalization                                  Determine object position

      I_Resource                                            Reserve required equipment


     This is dependency injection.

     The Pick skill does not care whether the Cartesian motion is performed by an articulated robot,
     SCARA, delta robot or Cartesian gantry, provided that the required behavior is supported.


     5. Composition at station level
     I would introduce a station FB as the place where hardware and skills are assembled.


     FUNCTION_BLOCK FB_PickPlaceStation
     EXTENDS FB_Composite


     VAR
           // Hardware instances
           fbRobot               : FB_Manipulator;
           fbGripper             : FB_ElectricGripper;
           fbCamera              : FB_Camera2D;
           fbFeeder              : FB_Asycube;
           fbDoor                : FB_Door;
           fbLight               : FB_Light;


           // Skill instances
           fbPick                : FB_PickSkill;
           fbPlace               : FB_PlaceSkill;
           fbInspect             : FB_InspectSkill;
           fbPreparePart : FB_PreparePartSkill;
           fbHome                : FB_StationHomeSkill;


           bConfigured           : BOOL;
     END_VAR


     In an initialization or configuration method, connect the individual instances.


     IF NOT bConfigured THEN


           fbRobot.BindTool(
                   ipTool := fbGripper



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                     157/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 157, relevant subject portion](assets/12-page-157.png)

</details>

## PDF page 158

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



           );


           fbPick.Bind(
                   ipRobot       := fbRobot,
                   ipGripper := fbGripper,
                   ipVision      := fbCamera
           );


           fbPlace.Bind(
                   ipRobot       := fbRobot,
                   ipGripper := fbGripper
           );


           fbInspect.Bind(
                   ipVision := fbCamera,
                   ipLight      := fbLight
           );


           fbPreparePart.Bind(
                   ipFeeder := fbFeeder,
                   ipVision := fbCamera
           );


           // Only set after successful validation.
           bConfigured := TRUE;


     END_IF


     These are illustrative Structured Text methods that you would implement in your framework.

     Now your station owns the actual hardware instances, while its skills reference those instances.


        FB_PickPlaceStation




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                      158/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 158, relevant subject portion](assets/12-page-158.png)

</details>

## PDF page 159

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




             PreparePart                           Pick                       Place               Inspect




             Asycube                          Robot                      Camera                Gripper



                          Shared component instances, not duplicated hardware


        Illustration of skills referencing shared station resources. Actual dependencies are defined by each skill's
        requirements.


     The same robot instance can be used by Pick, Place, Home, Inspect and ChangeTool.


     6. Ownership versus dependency versus exposure
     I would formally introduce these three relationships in your component framework.

     Relationship         Meaning                                                             Example

      Owns                Responsible for instance lifetime and lifecycle scheduling          Station owns Robot1

      Requires            Uses another component to provide functionality                     Pick requires Robot1

      Provides            Exposes functionality to external callers                           Station provides Pick


     Additional relationships may also be useful:

     Relationship                   Example

      HasTool                       Robot1 has Gripper1



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                         159/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 159, relevant subject portion](assets/12-page-159.png)

</details>

## PDF page 160

```text
12/9/26, 9:55 AM                                                         Robot Stop Methods




      Reserves                       Pick currently reserves Robot1

      Executes                       Pick executes MoveLinear

      Monitors                       Station monitors SafetyZone1

      DependsOn                      Robot1 depends on communication availability


     This means the same skill can be provided by a station while depending on several
     components that it does not own.

     For cyclic execution, every FB instance should have one clearly defined execution owner.
     Referencing a component from a skill does not mean the skill should also cyclically execute that
     FB.


     7. A generic skill base class
     I would extend your existing component architecture as follows.


                                                            FB_Component
                                              Main FSM · Errors · Recovery · Commands

                                                                   EXTENDS

           FB_Skill

            Input parameters                                             Output results

            Dependencies                                                 Resource reservations

            Execution context                                            Progress

            Checkpoints                                                  Skill recovery




                      FB_PickSkill                               FB_PlaceSkill                   FB_InspectSkill




     Every skill should provide the following information.

     Property                                      Description

      SkillID                                      Unique instance identifier




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                     160/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 160, relevant subject portion](assets/12-page-160.png)

</details>

## PDF page 161

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




      SkillType                                    Pick, Place, Move, Inspect, etc.

      ProviderID                                   Component or station exposing the skill

      State                                        Common main state machine

      ExecutionStep                                Skill-specific internal step

      Parameters                                   Input parameters

      Result                                       Output parameters and execution result

      Dependencies                                 Required components or capabilities

      Resources                                    Required and reserved resources

      Progress                                     Execution progress, where measurable

      ActiveCommandID                              Current execution request

      AvailableActions                             Start, Stop, Pause, Resume, Recover

      BlockingReasons                              Reasons execution is unavailable



     8. Example: Internal execution of a Pick skill
     The Pick skill has the same main state machine as every other component, but its internal
     execution sequence is different.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                   161/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 161, relevant subject portion](assets/12-page-161.png)

</details>

## PDF page 162

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     The common main state remains EXECUTING during most of these internal steps.

     An abbreviated implementation could look like this:


     CASE eExecutionStep OF


           E_PickStep.LocateObject:


                   // Submit once and monitor the correlated result.
                   IF bStepEntry THEN
                        nChildCommandID := RequestLocalization();
                   END_IF


                   IF LocalizationCompleted(nChildCommandID) THEN
                        stPickPose := GetLocalizationResult();
                        SetStep(E_PickStep.MoveToApproach);
                   END_IF



           E_PickStep.MoveToApproach:


                   IF bStepEntry THEN
                        nChildCommandID := RequestRobotMove(
                              stTarget := stApproachPose
                        );
                   END_IF


                   IF RobotMoveCompleted(nChildCommandID) THEN
                        SetStep(E_PickStep.MoveToPick);
                   END_IF



           E_PickStep.Grip:


                   IF bStepEntry THEN
                        nChildCommandID := RequestGrip();
                   END_IF


                   IF GripCompleted(nChildCommandID) THEN
                        SetStep(E_PickStep.VerifyGrip);
                   END_IF



           E_PickStep.Finalize:



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        162/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 162, relevant subject portion](assets/12-page-162.png)

</details>

## PDF page 163

```text
12/9/26, 9:55 AM                                                        Robot Stop Methods




                   ReportEvent(
                        E_ComponentEvent.ExecutionCompleted
                   );


     END_CASE


     These helper methods use the corresponding injected component interfaces. A complete
     implementation must also handle rejected requests, timeouts, interrupted operations and
     unknown outcomes at each step.

     The skill should not directly access the communication function block of the robot. It should go
     through the public robot interface.


     9. Resource management when multiple skills use the same hardware
     This becomes essential as soon as you have multiple skills.

     Imagine the following configuration.

     Skill                         Robot1                    Gripper1                Camera1    Asycube1

     Pick                          Required                  Required                Required   —

     Place                         Required                  Required                —          —

     Inspect                       —                         —                       Required   —

     PreparePart                   —                         —                       Required   Required

     Home                          Required                  —                       —          —


     If SCADA starts Pick and Place simultaneously, both would try to control the same robot.

     I would introduce a common FB_ResourceManager responsible for reserving component
     resources before execution.



        Resource reservation simulator
        Start different skills to see how resource conflicts prevent simultaneous execution.

        Pick
        Robot1, Gripper1, Camera1                                                                          Start




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                     163/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 163, relevant subject portion](assets/12-page-163.png)

</details>

## PDF page 164

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



        Place
        Robot1, Gripper1                                                                                   Start



        Inspect
        Camera1                                                                                            Start



        PreparePart
        Camera1, Asycube1                                                                                  Start



        Home
        Robot1                                                                                             Start




        Resource ownership

          Robot1                                                     Gripper1
          FREE                                                       FREE


          Camera1                                                    Asycube1
          FREE                                                       FREE


                                                            Reset simulation

        Simplified exclusive reservation model. Real execution also requires state validation, process interlocks
        and applicable safety permissions.



     Notice that Place and Inspect can run simultaneously in this simplified example because they
     do not require the same resources.

     In reality, you may also need to reserve shared physical workspaces, fixtures and workpieces,
     not just hardware.

     Resources should be reserved atomically and associated with an execution ID. Nested skills
     should receive delegated ownership from their parent rather than attempting to reserve
     resources that the parent already owns.

     Also, if Pick is interrupted and the robot might still be moving or holding a workpiece, its
     resources must not be blindly released.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                      164/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 164, relevant subject portion](assets/12-page-164.png)

</details>

## PDF page 165

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods



     10. How SCADA should access skills
     I would support three levels of external access.

     Address                                Abstraction                      Intended usage

      Robot1.MoveLinear                     Device operation                 Engineering, manual operation

      Station1.Pick                         Application skill                Automatic production

      Cell1.LoadMachine                     Production operation             High-level orchestration


     For normal production, SCADA should predominantly call station-level or cell-level skills.

     It should not need to send the individual movement and gripping commands required to
     perform a Pick operation.



          Low-level approach

            Robot1.MoveToApproach()


            Robot1.MoveToPick()


            Gripper1.Close()


            Gripper1.VerifyGrip()


            Robot1.Retreat()

          SCADA owns sequence coordination, intermediate errors and recovery.



          Skill-based approach

             Station1.Pick(Target)

          Middleware owns the Pick sequence, component coordination and execution feedback.



     This makes SCADA independent of the exact robot type and the implementation of the skill.


     11. Skill registry
     For a larger automation framework, I would introduce a FB_SkillRegistry .

     Every station, component or composite registers the skills that it exposes externally.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                               165/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 165, relevant subject portion](assets/12-page-165.png)

</details>

## PDF page 166

```text
12/9/26, 9:55 AM                                                  Robot Stop Methods



     For example:

     Skill ID                                                    Provider              Skill type

      Station1.Pick                                              Station1              Pick

      Station1.Place                                             Station1              Place

      Station1.Inspect                                           Station1              Inspect

      Station1.PreparePart                                       Station1              PreparePart

      Station2.Pick                                              Station2              Pick

      Robot1.Home                                                Robot1                Home

      AMR1.Navigate                                              AMR1                  Navigate

      Cell1.LoadMachine                                          Cell1                 LoadMachine


     The registry stores interface references, not copies of the actual skill instances.


     TYPE ST_SkillRegistration :
     STRUCT
           nSkillID             : UDINT;
           sSkillPath           : STRING(120);
           sSkillType           : STRING(80);
           sProviderID          : STRING(80);
           ipSkill              : I_Skill;
           bPublic              : BOOL;
     END_STRUCT
     END_TYPE


     An initialization could look like this:


     fbSkillRegistry.Register(
           sPath        := 'Station1.Pick',
           ipSkill := fbStation1.PickSkill
     );


     fbSkillRegistry.Register(
           sPath        := 'Station1.Place',
           ipSkill := fbStation1.PlaceSkill
     );




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                       166/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 166, relevant subject portion](assets/12-page-166.png)

</details>

## PDF page 167

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



     For cyclic PLC communication, numeric IDs may be more efficient. Human-readable paths
     remain useful for configuration, diagnostics and SCADA visualization.

     I would use stable IDs that do not change when components are reordered or the PLC restarts.


     12. A standardized SCADA skill interface
     Every skill should expose the same command and status structure, regardless of what it does.


     SCADA → Middleware

     Field                              Type                     Purpose

      SkillID                           UDINT                    Target skill

      CommandID                         UDINT                    Unique request ID

      SessionID                         UDINT                    SCADA session

      Command                           ENUM                     Start, Stop, Pause, Resume, Reset, Recover

      Execute                           BOOL                     Request handshake

      Parameters                        Typed structure          Skill-specific input

      Timeout                           TIME                     Requested operation timeout

      ParameterVersion                  UDINT                    Parameter schema version



     Middleware → SCADA

     Field                                   Type                        Purpose

      State                                  ENUM                        Generic component state

      AcceptedID                             UDINT                       Accepted request

      ActiveCommandID                        UDINT                       Active execution

      CompletedID                            UDINT                       Completed request

      Busy                                   BOOL                        Operation active

      Done                                   BOOL                        Successful completion

      Error                                  BOOL                        Relevant error exists

      ErrorID                                UDINT                       Error identifier



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                167/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 167, relevant subject portion](assets/12-page-167.png)

</details>

## PDF page 168

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




      Progress                               REAL                    Execution progress

      ExecutionStep                          STRING                  Current internal step

      RecoveryRequired                       BOOL                    Recovery necessary

      AvailableActions                       STRUCT                  Currently permitted commands

      Result                                 Typed structure         Skill-specific output

      OutcomeUnknown                         BOOL                    Execution outcome unresolved


     For Stop, Pause, Resume and similar commands, distinguish their own request IDs from the
     execution ID they target.


     13. Example of a SCADA request
     Imagine SCADA wants to pick a specific workpiece.

     The following JSON illustrates the logical message, independent of whether you use OPC UA,
     cyclic PLC structures or another transport.


     {
         "skill_id": "Station1.Pick",
         "command_id": 1042,
         "session_id": 17,
         "command": "START",
         "parameters": {
             "part_id": "Part_A",
             "source": "Feeder1",
             "target_id": "PickPosition_4",
             "grip_force_n": 30
         }
     }


     Middleware responds:


     {
         "skill_id": "Station1.Pick",
         "command_id": 1042,
         "accepted": true,
         "state": "STARTING"
     }




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                      168/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 168, relevant subject portion](assets/12-page-168.png)

</details>

## PDF page 169

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     During execution:


     {
         "skill_id": "Station1.Pick",
         "command_id": 1042,
         "state": "EXECUTING",
         "execution_step": "VERIFY_GRIP",
         "progress_percent": 75,
         "busy": true
     }


     After completion:


     {
         "skill_id": "Station1.Pick",
         "command_id": 1042,
         "state": "READY",
         "result": {
             "status": "COMPLETED",
             "part_id": "Part_A",
             "grip_verified": true
         }
     }


     The result remains available until acknowledged, even if the skill returns to READY .


     14. SCADA communication sequence




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                               169/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 169, relevant subject portion](assets/12-page-169.png)

</details>

## PDF page 170

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




                   SCADA                    Skill Manager                    Pick Skill            Robot / Tool


                             Start Pick #42


                                                                   Start


                                Accepted


                                                                                            Move


                                                                                            Done


                                                                                            Grip


                                                                                            Done


                                                                 Completed


                                Done #42


                          Acknowledge #42




         One external request can produce multiple internal child commands. Their identities and results remain
         correlated with the original skill execution.


     Your middleware should maintain a parent-child relationship between commands.


     SCADA Command #1042 — Pick
     │
     ├── Child #1042.1 — LocateObject
     ├── Child #1042.2 — MoveToApproach
     ├── Child #1042.3 — MoveToPick


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                    170/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 170, relevant subject portion](assets/12-page-170.png)

</details>

## PDF page 171

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     ├── Child #1042.4 — Grip
     ├── Child #1042.5 — VerifyGrip
     └── Child #1042.6 — Retreat


     This is especially helpful for diagnostics and recovery.


     15. How to call a skill from a PLC program
     If SCADA communicates through a PLC program, I would introduce a generic proxy function
     block.


     VAR
           fbExecutePick : FB_ExecuteSkill;


           stPickParams          : ST_PickParameters;


           bStartPick            : BOOL;
     END_VAR


     The PLC program uses it like a normal asynchronous industrial function block.


     fbExecutePick(
           Execute          := bStartPick,
           SkillID          := GVL_Skills.Station1_Pick,
           Parameters := stPickParams
     );


     IF fbExecutePick.Done THEN


           // Continue production sequence.


     ELSIF fbExecutePick.Error THEN


           // Handle failed operation.


     ELSIF fbExecutePick.OutcomeUnknown THEN


           // Reconcile execution before retrying.


     END_IF




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                 171/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 171, relevant subject portion](assets/12-page-171.png)

</details>

## PDF page 172

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     The generic proxy is responsible for generating request IDs, transmitting parameters,
     monitoring feedback and acknowledging results.

     The PLC application does not need direct references to internal robot, gripper or camera FBs.

     I would consider two variants of this proxy:

     Variant                   Advantage

      FB_ExecuteSkill          Generic, can execute any registered skill using a validated parameter envelope

      FB_ExecutePick           Strongly typed parameters and results, easier engineering and compile-time checks


     The typed FBs could internally use the same generic communication implementation.


     16. How to expose skills via OPC UA
     If OPC UA is your SCADA interface, a logical information model could look like this:


     Objects
     └── AutomationSystem
           └── Station1
                   ├── Status
                   ├── Components
                   │    ├── Robot1
                   │    ├── Gripper1
                   │    ├── Camera1
                   │    └── Feeder1
                   │
                   └── Skills
                        ├── Pick
                        │     ├── State
                        │     ├── Parameters
                        │     ├── Result
                        │     ├── Progress
                        │     ├── ExecutionStep
                        │     ├── ActiveErrors
                        │     ├── AvailableActions
                        │     ├── Start()
                        │     ├── Stop()
                        │     ├── Pause()
                        │     ├── Resume()
                        │     ├── Reset()
                        │     └── Recover()
                        │


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                     172/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 172, relevant subject portion](assets/12-page-172.png)

</details>

## PDF page 173

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



                         ├── Place
                         ├── Inspect
                         └── PreparePart


     A Start() method should return request acceptance and an execution identifier, not block
     until the complete physical operation has finished.

     SCADA can then subscribe to the skill status and result.

     This is a proposed OPC UA information model, not a claim that it conforms directly to an
     existing companion specification.


     17. How a SCADA interface could look
     You could build a generic skill visualization that works for all your skill instances.


        Production station · Simulation

        Station1

            Pick         Place      Inspect


           Skill state

           READY

        Parameters

        Part source


            Feeder 1


                                      Start                                               Stop


                                   Pause                                          Simulate recovery



        Interactive UI concept only. Start, Stop and recovery actions simulate state transitions; they do not
        communicate with real machinery.


     The visualization is generic because every skill provides the same state, available actions, error
     and execution information.

     Only the parameter editor and result visualization need to change depending on the skill type.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  173/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 173, relevant subject portion](assets/12-page-173.png)

</details>

## PDF page 174

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




     18. Static versus dynamic skill binding
     There are two possible approaches to assigning resources to skills.


        Static binding                                                  Dynamic binding

                               PickSkill1                                                    PickSkill




                                Robot1                                                   Resource selector

        Hardware dependencies are configured during
                                                                         Robot1                    Robot2
        initialization.
                                                                        Compatible equipment is selected at execution
                                                                        time.



     Property                                  Static                             Dynamic

     Configuration complexity                  Low                                High

     Flexibility                               Moderate                           High

     Debugging                                 Easier                             More complex

     Resource selection                        Predefined                         Runtime

     Recovery context                          Simpler                            Must preserve selected resources

     Determinism                               Easier to establish                Requires additional policies

     Typical application                       Fixed production cells             Flexible manufacturing


     I would initially implement static binding.

     Later, you could introduce a capability registry that allows a skill to request something like:


     Required resource:
           Capability = CartesianMotion
           Workspace        = Station1
           Payload          = at least 5 kg
           ToolType         = Gripper


     The resource manager could select an appropriate configured robot.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                          174/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 174, relevant subject portion](assets/12-page-174.png)

</details>

## PDF page 175

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods



     Dynamic selection must be constrained to validated configurations and compatible
     workspaces; interface compatibility alone is not sufficient to guarantee physical suitability.


     19. How error handling and recovery propagate through skills
     Consider an E-Stop during Pick.


         Robot1                                                                          Safety demand active

         Motion execution interrupted




         PickSkill1                                                                     RECOVERY_REQUIRED

         Interrupted Pick context retained




         Station1                                                                       RECOVERY_REQUIRED

         Production sequence cannot continue




         SCADA                                                                          Pick #1042 interrupted

         Display available recovery options



     Even if Robot1 is recovered and returns to READY , PickSkill1 might still require recovery.

     It must determine whether:

            The object was successfully grasped.
            The robot reached the pick position.
            The object has moved.
            The gripper is still holding the object.
            The original pick target remains valid.
            The operation can be resumed, restarted or must be aborted.

     Recovery belongs to the level that owns the relevant execution context.

     Recovery level                          Responsibility

     Robot                                   Restore robot readiness

     Tool                                    Restore known tool condition



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                   175/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 175, relevant subject portion](assets/12-page-175.png)

</details>

## PDF page 176

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods




     Skill                                   Restore interrupted operation context

     Station                                 Restore process consistency

     SCADA                                   Coordinate production continuation


     A skill should retain its resource reservations while unresolved physical operations or process
     conditions make reuse unsafe.


     20. Where should a skill actually execute?
     There is another important distinction in your architecture. Not every skill needs to execute its
     internal sequence inside the middleware.

     Execution location                   Example

     Robot controller                     Existing native robot Pick program

     Middleware                           Pick sequence coordinating robot, camera and gripper

     PLC program                          Machine loading sequence involving multiple stations

     Vision controller                    Complex image inspection program

     AMR fleet manager                    Transport mission


     You can support all of them through the same I_Skill interface.

     For example:


     FB_Skill
     │
     ├── FB_NativeSkill
     │       ├── FB_RobotProgramSkill
     │       ├── FB_VisionProgramSkill
     │       └── FB_AMRMissionSkill
     │
     └── FB_OrchestratedSkill
             ├── FB_PickSkill
             ├── FB_PlaceSkill
             ├── FB_InspectionSequence
             └── FB_LoadMachineSkill


      FB_RobotProgramSkill might simply instruct the robot controller to run its native Pick
     program and monitor the execution result.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                           176/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 176, relevant subject portion](assets/12-page-176.png)

</details>

## PDF page 177

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




      FB_PickSkill , on the other hand, might implement the entire Pick sequence in your
     middleware.

     SCADA can call both through the same external interface.

     This is particularly relevant to your original middleware concept because you may already have
     existing robot programs that should not be rewritten in the PLC.


     21. Recommended overall software structure


     AutomationFramework/
     │
     ├── Core/
     │     ├── FB_Component
     │     ├── FB_StateMachine
     │     ├── FB_CommandManager
     │     ├── FB_ErrorManager
     │     └── FB_RecoveryManager
     │
     ├── Devices/
     │     ├── FB_Device
     │     ├── FB_Manipulator
     │     ├── FB_Gripper
     │     ├── FB_Camera
     │     ├── FB_Asycube
     │     ├── FB_AMR
     │     └── FB_Door
     │
     ├── Skills/
     │     ├── FB_Skill
     │     │
     │     ├── Native/
     │     │       ├── FB_RobotProgramSkill
     │     │       ├── FB_MoveSkill
     │     │       ├── FB_HomeSkill
     │     │       └── FB_CaptureSkill
     │     │
     │     └── Orchestrated/
     │             ├── FB_PickSkill
     │             ├── FB_PlaceSkill
     │             ├── FB_PreparePartSkill
     │             └── FB_LoadMachineSkill
     │



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                    177/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 177, relevant subject portion](assets/12-page-177.png)

</details>

## PDF page 178

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     ├── Composition/
     │     ├── FB_Composite
     │     ├── FB_Station
     │     ├── FB_PickPlaceStation
     │     └── FB_Cell
     │
     ├── Managers/
     │     ├── FB_ComponentRegistry
     │     ├── FB_SkillRegistry
     │     ├── FB_SkillManager
     │     ├── FB_ResourceManager
     │     └── FB_DependencyManager
     │
     └── Interfaces/
           ├── I_Component
           ├── I_Skill
           ├── I_Resource
           ├── I_CartesianMotion
           ├── I_Gripping
           ├── I_ObjectLocalization
           ├── FB_SCADAInterface
           └── FB_ExecuteSkill



     22. Final recommended architecture


                                                             SCADA / PLC
                                                   Request skill by ID + parameters




                                                             Skill Manager
                                         Dispatch · Validation · Command lifecycle · Results


                             Skill Registry                                         Resource Manager
                              Available skills                                   Ownership and reservations




          Station / Cell composition
          Connects hardware instances and skill dependencies

                           Pick                                  Place                           Inspect



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                178/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 178, relevant subject portion](assets/12-page-178.png)

</details>

## PDF page 179

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



                         Prepare                                 Transport                    Assemble




                                                        Capability interfaces
                                            I_Motion · I_Gripping · I_Vision · I_Navigation




                    Robot                           Tool                        Camera               AMR




                   Feeder                           Door                         Axis                Light




                                                 Hardware communication FBs



     23. The architectural rules I would establish

     Element                          Responsibility

     Component                        Represents an operational entity

     Capability                       Describes what a component can do

     Skill                            Implements an executable operation

     Resource                         Represents something that can be reserved

     Composite                        Assembles components and skills

     Skill registry                   Makes skills discoverable

     Skill manager                    Dispatches external execution requests

     SCADA                            Requests operations and monitors production


     The most important relationships would be:


     Component PROVIDES Capabilities
     Component MAY PROVIDE Native Skills


     Skill REQUIRES Capabilities


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                               179/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 179, relevant subject portion](assets/12-page-179.png)

</details>

## PDF page 180

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



     Skill USES Components
     Skill RESERVES Resources
     Skill MAY EXECUTE Other Skills


     Composite OWNS Components
     Composite OWNS Skill Instances
     Composite EXPOSES Skills


     SCADA DISCOVERS Skills
     SCADA EXECUTES Skills
     SCADA MONITORS Results


     I would start with static skill binding, a station-level composition FB, a generic skill interface,
     and a central skill registry. Add dynamic resource selection and more complex orchestration
     only when your production requirements justify them.

     The design assumes cyclic IEC 61131-3 function blocks and non-safety-rated middleware. The
     Structured Text examples are architectural pseudocode, not a compiled library. Physical safety
     remains enforced by the appropriate independent safety systems.

     Ultimately, the component represents the equipment, the skill represents the functionality,
     and the composite defines how they work together. SCADA should primarily consume the
     functionality rather than directly controlling the equipment.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 180, relevant subject portion](assets/12-page-180.png)

</details>

