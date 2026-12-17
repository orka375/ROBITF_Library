# Executable terminology and abstraction levels

Source: PDF pages 180–188. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 180

```text
You said:


                                               i dont want to call everything skill: device peration, applicaktion
                                               skill, production operation... find other names


     ChatGPT said:

     I agree that calling everything a Skill makes it difficult to distinguish between simple device
     functionality, coordinated actions and complete production processes.

     I would establish a terminology that reflects the level of abstraction, execution responsibility
     and complexity.


     1. Recommended terminology

     Level     Name           Responsibility                                             Examples

     L0        Command        Request a specific action or state change                  Start, Stop, Reset, Enable




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                        180/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 180, relevant subject portion](assets/13-page-180.png)

</details>

## PDF page 181

```text
12/9/26, 9:55 AM                                                  Robot Stop Methods




     L1        Operation      Execute a native functionality of a device                MoveLinear, Grip, Capture,
                                                                                        Vibrate

     L2        Skill          Perform a reusable application-specific task              Pick, Place, Inspect, ChangeTool

     L3        Procedure      Coordinate multiple skills to achieve a process           LoadMachine, AssemblePart
                              objective

     L4        Process        Execute a complete production workflow                    ManufactureProduct, FulfillOrder

     L5        Job            Represent a concrete production assignment                Produce 500 units of Product A


     The distinction between a Job and a Process is that a Process defines how something is
     produced, while a Job defines what needs to be produced.



          L5 Job                                                                              Production assignment

          Produce 500 assemblies




          L4 Process                                                                              Complete workflow

          Manufacture assembly




          L3 Procedure                                                                          Coordination of skills

          Load and unload machine




          L2 Skill                                                                Reusable application functionality

          Pick · Place · Inspect




          L1 Operation                                                                           Device functionality

          Move · Grip · Capture




          L0 Command                                                                   Execution and lifecycle control



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                             181/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 181, relevant subject portion](assets/13-page-181.png)

</details>

## PDF page 182

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods



          Start · Stop · Reset



     A Command is slightly different from the other levels: it is a control mechanism that can also be
     applied to a Skill, Procedure or Process.


     2. Examples across your industrial hardware

     Component                     Operations                                       Skills

     Manipulator                   MoveLinear, MoveJoint, Home                      Pick, Place, Palletize

     AMR                           Navigate, Dock, Undock                           TransportMaterial, DeliverPart

     Linear axis                   MoveAbsolute, MoveRelative, Home                 PositionWorkpiece

     Multi-axis system             MoveGroup, Synchronize                           FollowContour

     Gripper                       Open, Close, SetForce                            GraspPart, ReleasePart

     Asycube                       Vibrate, SetBacklight, SelectRecipe              PrepareParts, SeparateParts

     Camera                        Capture, SetExposure                             LocatePart, InspectQuality

     Door                          Open, Close, RequestUnlock                       PrepareMachineAccess

     Light                         SwitchOn, SwitchOff, SetIntensity                ConfigureInspectionLighting

     Conveyor                      Run, Stop, SetSpeed                              TransferPart

     Tool changer                  Attach, Detach                                   ChangeTool

     Safety monitor                ReadStatus                                       —


     Not every device needs to provide Skills. Many devices only provide Operations, which are then
     used by higher-level Skills.

     Also, the same functionality can be classified differently depending on its implementation. For
     example, Inspect could be a native camera Operation or a Skill coordinating a robot, camera
     and lighting system.


     3. Other possible naming conventions
     Depending on how you want your framework to sound, there are several reasonable
     alternatives.

     Level         My preference       Industrial terminology      Software terminology            Robotics terminology



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                            182/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 182, relevant subject portion](assets/13-page-182.png)

</details>

## PDF page 183

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




     L0            Command             Command                   Request              Command

     L1            Operation           Function                  Action               Primitive

     L2            Skill               Equipment task            Task                 Skill

     L3            Procedure           Sequence                  Workflow             Behavior

     L4            Process             Process                   Orchestration        Mission

     L5            Job                 Production order          Job                  Assignment


     Some particularly useful names are:

           Primitive — an elementary, reusable action.
           Action — an executable unit of functionality.
           Operation — a native equipment functionality.
           Task — a defined objective.
           Skill — reusable functionality with a specific purpose.
           Behavior — a coordinated execution pattern.
           Sequence — an ordered set of executions.
           Procedure — a defined method of accomplishing an objective.
           Workflow — coordination of multiple activities.
           Mission — an objective, particularly suitable for mobile robotics.
           Process — a complete transformation or production activity.
           Job — a concrete execution assignment.


     4. Recommended inheritance structure
     I would introduce a neutral base class called FB_Executable , rather than making everything
     inherit from FB_Skill .


     FB_Component
     │
     ├── FB_Device
     │     ├── FB_Robot
     │     ├── FB_Manipulator
     │     ├── FB_AMR
     │     ├── FB_Camera
     │     ├── FB_Asycube
     │     └── FB_Gripper
     │
     ├── FB_Executable
     │     │


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                     183/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 183, relevant subject portion](assets/13-page-183.png)

</details>

## PDF page 184

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



     │     ├── FB_Operation
     │     │       ├── FB_MoveLinear
     │     │       ├── FB_Grip
     │     │       ├── FB_Capture
     │     │       └── FB_Vibrate
     │     │
     │     ├── FB_Skill
     │     │       ├── FB_Pick
     │     │       ├── FB_Place
     │     │       ├── FB_Inspect
     │     │       └── FB_ChangeTool
     │     │
     │     ├── FB_Procedure
     │     │       ├── FB_LoadMachine
     │     │       ├── FB_UnloadMachine
     │     │       └── FB_AssemblePart
     │     │
     │     └── FB_Process
     │             ├── FB_ManufactureProduct
     │             └── FB_PackageProduct
     │
     └── FB_Composite
           ├── FB_Station
           ├── FB_Cell
           └── FB_ProductionLine


     All of them still share your common main state machine.

      FB_Executable provides common functionality such as parameters, results, execution context,
     progress, command correlation, cancellation and recovery.

     You do not necessarily need separate intermediate base classes for Operation, Skill, Procedure
     and Process until they actually require different reusable implementations. Initially, these could
     simply be executable categories.


     5. Example of composition


                                                                 Process
                                                        ManufactureProduct




                                Procedure                                                  Procedure


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                         184/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 184, relevant subject portion](assets/13-page-184.png)

</details>

## PDF page 185

```text
12/9/26, 9:55 AM                                                        Robot Stop Methods



                             LoadMachine                                                 UnloadMachine




                          Skill                                     Skill                           Skill
                         Pick                                      Place                          Inspect




                      Operations                                 Operations                      Operations
                     MoveLinear                                    Grip                            Capture
                       Home                                       Release                        SetExposure




                        Device                                    Device                           Device
                        Robot                                    Gripper                          Camera



     Each executable has its own execution context and state machine. The hierarchy does not need
     to be strict: a Procedure can directly use a device Operation without creating an unnecessary
     intermediate Skill.


     6. Naming from a SCADA perspective
     I would replace the previously proposed SkillManager and SkillRegistry with more
     generic names.

     Previous name                                               Recommended name

      FB_SkillManager                                            FB_ExecutionManager

      FB_SkillRegistry                                           FB_ExecutableRegistry

      FB_ExecuteSkill                                            FB_Execute

      I_Skill                                                    I_Executable

      ST_SkillRequest                                            ST_ExecutionRequest

      ST_SkillResult                                             ST_ExecutionResult

      SkillID                                                    ExecutableID

      SkillType                                                  ExecutableType




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                 185/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 185, relevant subject portion](assets/13-page-185.png)

</details>

## PDF page 186

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




      SkillState                                                 ComponentState


     SCADA can then execute any level through the same interface.


     Robot1.Operations.MoveLinear
     Robot1.Operations.Home


     Gripper1.Operations.Grip
     Camera1.Operations.Capture


     Station1.Skills.Pick
     Station1.Skills.Place


     Cell1.Procedures.LoadMachine
     Cell1.Procedures.UnloadMachine


     ProductionLine1.Processes.ManufactureProduct


     For example:


     fbExecute(
            Execute             := bStart,
            ExecutableID := GVL_Executables.Station1_Pick,
            Parameters          := stPickParameters
     );


     The execution manager does not need to care whether it is executing an Operation, Skill or
     Procedure. All implement I_Executable .


     7. Common terminology for your data model
     I would keep the following concepts clearly separated.

     Term                 Definition                                                       Example

     Component            An operational entity                                            Robot1

     Device               A representation of physical equipment                           Gripper1

     Capability           Something a component is capable of doing                        CartesianMotion

     Executable           A generic unit of executable functionality                       Pick




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                               186/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 186, relevant subject portion](assets/13-page-186.png)

</details>

## PDF page 187

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




     Operation            Native device functionality                                 MoveLinear

     Skill                Reusable application functionality                          Pick

     Procedure            Coordination of executable functionalities                  LoadMachine

     Process              Complete production workflow                                ManufactureProduct

     Job                  Concrete production assignment                              Order 4711

     Command              Request to control an executable                            Start

     Execution            A particular invocation of an executable                    Pick execution #1042

     Resource             Something that can be reserved                              Robot1, Workspace1

     Composite            A grouping of components and executables                    Station1

     Feature              Reusable software functionality                             ToolManager

     Adapter              Hardware-specific communication implementation              RobotComm


     The distinction between Executable and Execution is also important.


     Executable: Station1.Pick


     Execution #1042: Pick Part A → Completed
     Execution #1043: Pick Part B → Failed
     Execution #1044: Pick Part C → Executing


     The executable is the configured functionality. The execution is a specific invocation with its
     own parameters, result, timestamps and recovery context.




     8. My preferred final vocabulary


        Device                                                                                         Robot
        What is it?



        Capability                                                                            CartesianMotion
        What can it do?



        Operation
                                                                                                   MoveLinear


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  187/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 187, relevant subject portion](assets/13-page-187.png)

</details>

## PDF page 188

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



        What native functionality can it execute?



        Skill                                                                                        Pick
        What reusable task can it accomplish?



        Procedure                                                                           LoadMachine
        What coordinated objective can it accomplish?



        Process                                                                       ManufactureProduct
        What production workflow does it perform?



        Job                                                                             Produce 500 parts
        What concrete assignment needs to be fulfilled?



        Command                                                                                     Start
        What is being requested?



        Execution                                                                                  #1042
        Which specific invocation is running?


     For your middleware, I would use Executable as the common technical abstraction and
     Operation → Skill → Procedure → Process as the functional classification.

     That gives you consistent execution semantics without calling every piece of functionality a
     Skill.



     If you want, I can:

              Explain skill usage in SCADA
              Show example code for skill composition
              Describe resource management during execution




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                              188/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 188, relevant subject portion](assets/13-page-188.png)

</details>

