# Generic component state machine

Source: PDF pages 82–105. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 82

```text
You said:


                                               i like the main state machine idea. but now i want to be able to
                                               have the main state machine as default for all types of classes. not
                                               only robots but also tools, skills (robot programm like Pick or Place),
                                               cameras etc


     ChatGPT said:

     In that case, I would generalize the architecture from a Robot State Machine to a Component
     State Machine.

     Every controllable component in your middleware would implement the same fundamental
     lifecycle, regardless of whether it is a physical device, a software component or an executable
     skill.

     For example:

              Robots
              Grippers and tools
              Cameras and vision systems
              Skills such as Pick, Place, Inspect or Weld
              External axes
              Conveyor belts
              Machines
              Complete stations or cells

     The key is to define states based on operational availability and execution, rather than robot-
     specific properties such as joint motion, drive status or emergency stops.


     1. Common component state machine
     I would use the following as the default state machine for all components.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                           82/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 82, relevant subject portion](assets/09-page-082.png)

</details>

## PDF page 83

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        83/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 83, relevant subject portion](assets/09-page-083.png)

</details>

## PDF page 84

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




                                                          UNAVAILABLE

                                                                       Initialize

                                                           INITIALIZING

                                                                       Initialized

                                                            NOT_READY

                                                                       Prerequisites met

                                                                  READY
                            Completed




                                                                       Start

                                                                 STARTING

                                                                       Confirmed

                                                            EXECUTING



                       Pause                                          Stop                    Fault

                    PAUSING                                  STOPPING                      FAULTED

                   Confirmed                                          Confirmed


                     PAUSED                                      STOPPED
                                                                                                      Revalidate prerequisites




                                                                       Recovery needed


                                                   RECOVERY_REQUIRED


                                                                       Recover

https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                                   84/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 84, relevant subject portion](assets/09-page-084.png)

</details>

## PDF page 85

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




                                                                                                  R
                                                           RECOVERING



                                Global transitions: fault, disable, loss of availability

        Generic component lifecycle. Optional states can be bypassed when a component does not support the
        corresponding operation. The diagram shows the main paths rather than every possible transition.


     Compared with the previous robot-specific state machine, I would make these changes:

     Previous robot state                                        Generic component state

      DISCONNECTED                                               UNAVAILABLE

      CONNECTING                                                 INITIALIZING

      SYNCHRONIZING                                              Initialization substate

      NOT_READY                                                  NOT_READY

      READY                                                      READY

     —                                                           STARTING

      EXECUTING                                                  EXECUTING

      PAUSING                                                    PAUSING

      PAUSED                                                     PAUSED

      STOPPING                                                   STOPPING

      STOPPED                                                    STOPPED

      FAULTED                                                    FAULTED

      RECOVERY_REQUIRED                                          RECOVERY_REQUIRED

      RECOVERING                                                 RECOVERING


     For example, a skill does not necessarily have a connection to establish, but it does have an
     initialization phase and dependencies that must be available.


     2. Definition of the generic states
     These definitions should be identical for every component type.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                               85/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 85, relevant subject portion](assets/09-page-085.png)

</details>

## PDF page 86

```text
12/9/26, 9:55 AM                                                         Robot Stop Methods




     State                            Generic definition

      UNAVAILABLE                     Component cannot currently provide its functionality.

      INITIALIZING                    Component is establishing its internal operational context.

      NOT_READY                       Component is initialized, but operational prerequisites are missing.

      READY                           Component is available to accept a new execution request.

      STARTING                        Execution requested but not yet confirmed as active.

      EXECUTING                       Component is performing its intended operation.

      PAUSING                         Component is transitioning to a suspended execution state.

      PAUSED                          Execution is suspended with retained execution context.

      STOPPING                        Component is terminating its current execution.

      STOPPED                         Execution has been deliberately stopped and termination confirmed.

      FAULTED                         One or more blocking errors prevent normal operation.

      RECOVERY_REQUIRED               Operational consistency must be restored before normal execution.

      RECOVERING                      Component is performing an authorized recovery procedure.


     The component itself determines what execution, initialization and recovery actually mean.


     3. How different components interpret the same states
     This is where the abstraction becomes particularly useful.

     State                       Robot                     Gripper                 Camera                Pick skill

      UNAVAILABLE                Connection lost           Device                  Camera offline        Dependency
                                                           unavailable                                   unavailable

      INITIALIZING               Connect and               Initialize interface    Connect and           Load parameters
                                 synchronize                                       configure

      NOT_READY                  Drives disabled           Pressure missing        Calibration missing   Robot unavailable
                                                                                                         for execution

      READY                      Accept motion             Accept grip             Accept capture        Accept Pick request
                                                           command




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                                 86/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 86, relevant subject portion](assets/09-page-086.png)

</details>

## PDF page 87

```text
12/9/26, 9:55 AM                                                        Robot Stop Methods




      STARTING                   Await command             Initiate closing       Trigger acquisition       Acquire resources
                                 acceptance

      EXECUTING                  Execute                   Open or close          Acquire image             Execute Pick
                                 movement                                                                   sequence

      PAUSING                    Request pause             If supported           If supported              Reach supported
                                                                                                            pause point

      PAUSED                     Program                   If supported           If supported              Sequence
                                 suspended                                                                  suspended

      STOPPING                   Request robot             Stop actuation if      Cancel acquisition        Stop active
                                 stop                      supported                                        operations

      STOPPED                    Execution stopped         Operation              Acquisition               Sequence stopped
                                                           stopped                stopped

      FAULTED                    Drive fault               Actuator fault         Acquisition error         Blocking execution
                                                                                                            error

      RECOVERY_REQUIRED          Interrupted               Grip state             Configuration             Workpiece state
                                 program                   unknown                inconsistent              uncertain

      RECOVERING                 Coordinate robot          Verify grip state      Reinitialize camera       Recover interrupted
                                 recovery                                                                   sequence


     The state machine describes the lifecycle of an operation, not necessarily physical
     movement.

     A gripper can be READY while holding an object. A camera can be READY while continuously
     streaming monitoring images. A robot can be EXECUTING while waiting for a process input
     without physically moving.


     4. Common base class architecture
     I would introduce a common base class called Component or ExecutableComponent .



                                                         ComponentBase


                               State Machine                                           Error Management

                            Command Lifecycle                                        Recovery Management

                                 Capabilities                                                Dependencies




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                                    87/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 87, relevant subject portion](assets/09-page-087.png)

</details>

## PDF page 88

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



                            Event Management                                          Diagnostics




                   Robot                            Tool                 Camera                       Skill


                   Motion                           Grip                  Capture                   Sequence
                   Drives                         Pressure               Exposure                   Resources
                   Safety                         Position              Calibration                  Progress

        Common lifecycle and management functionality in the base class; component-specific behavior in
        specialized classes.


     The base class should implement the common state transition logic. Derived classes should
     implement the actual component-specific actions.

     For example, in C++-style pseudocode:


     enum class ComponentState {
           Unavailable,
           Initializing,
           NotReady,
           Ready,
           Starting,
           Executing,
           Pausing,
           Paused,
           Stopping,
           Stopped,
           Faulted,
           RecoveryRequired,
           Recovering
     };



     class ComponentBase {
     public:
           ComponentState getState();
           ComponentStatus getStatus();
           ComponentCapabilities getCapabilities();


           RequestResult initialize();
           RequestResult start(Command command);
           RequestResult pause();



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                  88/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 88, relevant subject portion](assets/09-page-088.png)

</details>

## PDF page 89

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



           RequestResult resume();
           RequestResult stop();
           RequestResult abort();
           RequestResult reset();
           RequestResult recover(RecoveryOption option);


           void update();


     protected:
           virtual void onInitialize() = 0;
           virtual void onStart(Command command) = 0;
           virtual void onStop() = 0;


           virtual void onPause();
           virtual void onResume();
           virtual void onAbort();
           virtual void onReset();
           virtual void onRecover(RecoveryOption option);


           virtual bool checkReadiness() = 0;
           virtual void onUpdate() = 0;


           void reportEvent(ComponentEvent event);
           void reportError(ComponentError error);


     private:
           ComponentStateMachine stateMachine;
           CommandManager commandManager;
           ErrorManager errorManager;
     };


     The public methods validate requests and manage transitions. The protected methods
     implement the component-specific behavior.

     I would avoid letting derived classes directly overwrite the main state.


     5. Not every component supports every operation
     This is an important aspect of a generic state machine.

     A robot may support pause and resume, but a camera might not be able to pause an ongoing
     image acquisition.

     Therefore, I would introduce static capabilities and dynamic available actions.



https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                  89/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 89, relevant subject portion](assets/09-page-089.png)

</details>

## PDF page 90

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods




       Capability                                         Robot        Gripper           Camera       Pick skill


       Initialize

       Start

       Pause                                                                                                       C


       Resume                                                                                                      C


       Stop                                                                      C                C


       Abort                                                                     C                C


       Reset

       Recover

       Communication

       Continuous operation

                                            Supported C — Conditional            Unsupported
       Illustrative component capabilities; actual support depends on the implementation and hardware.



     struct ComponentCapabilities {
            bool supportsPause;
            bool supportsResume;
            bool supportsStop;
            bool supportsAbort;
            bool supportsReset;
            bool supportsRecovery;
            bool supportsProgress;
            bool supportsContinuousExecution;
     };


     The difference between capabilities and available actions is:

     Property                            Meaning

      supportsPause                      This component generally implements pause functionality.

      canPause                           This component can currently be paused.

      supportsRecovery                   Recovery is implemented.

      canRecover                         Recovery is currently permitted.

      supportsStop                       A stop operation exists.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                         90/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 90, relevant subject portion](assets/09-page-090.png)

</details>

## PDF page 91

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods




      canStop                            A stop request can currently be processed.


     Unsupported operations should return NOT_SUPPORTED , rather than forcing a component
     through states that have no meaning for it.


     6. Generic events instead of direct state manipulation
     I would make the state machine event-driven.

     A component does not directly set itself to READY or EXECUTING . Instead, it reports an event,
     and the common state machine determines the next state.


     enum class ComponentEvent {
           AvailabilityLost,
           AvailabilityRestored,


           InitializeRequested,
           InitializationCompleted,
           InitializationFailed,


           PrerequisitesSatisfied,
           PrerequisitesLost,


           StartRequested,
           ExecutionStarted,
           ExecutionCompleted,
           ExecutionFailed,


           PauseRequested,
           PauseConfirmed,
           ResumeRequested,


           StopRequested,
           StopConfirmed,
           AbortRequested,
           AbortConfirmed,


           FaultDetected,
           FaultResolved,


           RecoveryNeeded,
           RecoveryRequested,
           RecoveryCompleted,
           RecoveryFailed,


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                        91/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 91, relevant subject portion](assets/09-page-091.png)

</details>

## PDF page 92

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




           Timeout
     };


     For example, the following three components all report the same generic event.


          Robot           Robot controller reports program completed


          Camera          Image acquisition completed


          Gripper         Gripping operation successfully verified




                                                        ExecutionCompleted




                                             Common Component State Machine
                                          Finalize command result and evaluate readiness




                                                                 READY
                                             Provided all prerequisites remain satisfied



     This ensures the same state transition logic is used by every component.


     7. Components can contain other components
     This is particularly important for your skills.

     A Pick skill is not an independent physical device. It coordinates multiple other components.



                                                            Production Cell
                                                         Composite component




          Pick Skill
          Composite executable component


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                       92/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 92, relevant subject portion](assets/09-page-092.png)

</details>

## PDF page 93

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods




                          Robot                                  Gripper                   Camera
                          READY                                   READY                     READY


         Every component has its own state machine. A skill coordinates other components through their
         standard interfaces.


     This is similar to the Composite design pattern, where individual components and groups of
     components share a common interface.

     You could therefore have the following architecture:


     ComponentBase
     │
     ├── DeviceComponent
     │      ├── Robot
     │      ├── Gripper
     │      ├── Camera
     │      ├── Conveyor
     │      └── ExternalAxis
     │
     ├── SkillComponent
     │      ├── Pick
     │      ├── Place
     │      ├── Inspect
     │      ├── Weld
     │      └── MoveTo
     │
     └── CompositeComponent
            ├── Station
            ├── RobotCell
            ├── ProductionSequence
            └── ProductionLine


     All three categories share the same main state machine, but their implementation differs.


     8. Component dependencies and readiness
     A component may depend on several other components to execute its functionality.

     For a Pick skill, readiness could be derived from:




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                           93/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 93, relevant subject portion](assets/09-page-093.png)

</details>

## PDF page 94

```text
12/9/26, 9:55 AM                                                      Robot Stop Methods



        Pick skill state
                                                                                                  7/7
        READY
               Robot available for requested operation

               Gripper available

               Camera available

               Valid pick target

               Workpiece present

               Required resources available

               No unresolved recovery

                                                        Restore all prerequisites

        Interactive example of skill readiness when no execution or recovery is active.


     However, not all dependencies have the same importance.

     Dependency type                      Meaning

     Required                             Component cannot execute without it.

     Optional                             Component can execute with reduced functionality.

     Initialization                       Required only during initialization.

     Execution                            Required during execution.

     Recovery                             Required to perform recovery.

     Exclusive                            Must be reserved before execution.

     Shared                               Can be used by multiple components.


     For example, the camera might only be required during the localization step of a Pick skill.
     Losing the camera after localization does not necessarily require interrupting the entire skill.

     Dependencies should therefore be operation-specific and, where necessary, step-specific.


     9. Parent and child states must remain independent
     I would not automatically calculate the parent component's state from the worst state of all its
     children.


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                          94/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 94, relevant subject portion](assets/09-page-094.png)

</details>

## PDF page 95

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods




     For example:

     Component                                                          State

     Pick skill                                                            EXECUTING

     Robot                                                                 READY

     Gripper                                                               EXECUTING

     Camera                                                                READY


     This is a completely valid situation. The Pick skill is executing, but the robot is waiting for the
     gripper to finish.

     Consider the entire Pick sequence:


        Step 1 of 6

        Waiting for Pick request


                                                                 Pick skill
                                                                 READY




                        Robot                                    Gripper                                Camera
                         READY                                     READY                                 READY


                                  Previous                                                  Next step

        Illustrative Pick execution. The parent remains EXECUTING even though its individual child components
        change states independently.



     This is why the skill needs its own state machine and its own execution context.


     10. Main state machine versus internal execution state machine
     The common state machine should not know the details of a Pick operation.

     Instead, each skill should have a second, internal state machine.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                   95/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 95, relevant subject portion](assets/09-page-095.png)

</details>

## PDF page 96

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



         Public component state

         EXECUTING


          Internal Pick execution state

                   Validate parameters

                   Acquire resources

                   Localize object

                   Move to approach position

                   Move to pick position

                   Close gripper

                   Verify grasp

                   Retreat

                   Release resources

                   Complete




     For example:


     class PickSkill : public ComponentBase {
     private:
           enum class ExecutionStep {
                    ValidateParameters,
                    AcquireResources,
                    LocalizeObject,
                    MoveToApproach,
                    MoveToPick,
                    CloseGripper,
                    VerifyGrasp,
                    Retreat,
                    ReleaseResources,
                    Complete
           };


           ExecutionStep currentStep;




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        96/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 96, relevant subject portion](assets/09-page-096.png)

</details>

## PDF page 97

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



            RobotInterface& robot;
            GripperInterface& gripper;
            CameraInterface& camera;
     };


     The SCADA system can see both:


     {
          "component_id": "pick_skill_01",
          "state": "EXECUTING",
          "execution_step": "CLOSE_GRIPPER",
          "progress_percent": 60,
          "active_command_id": 1042
     }


     The main state is standardized, while the internal execution step is component-specific.


     11. Error propagation between components
     Suppose the robot reports a drive fault while the Pick skill is executing.


          Robot                                                                                      FAULTED

          Drive fault detected




          Pick skill                                                                                STOPPING

          Interrupt active execution




          Pick skill                                                                      RECOVERY_REQUIRED

          Workpiece state must be verified




          Production cell                                                                 RECOVERY_REQUIRED

          Affected production cannot continue

         Example of error propagation. Each component evaluates the impact on its own operation rather than
         blindly copying the child state.


     Each error should retain its original source and causal relationships.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                 97/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 97, relevant subject portion](assets/09-page-097.png)

</details>

## PDF page 98

```text
12/9/26, 9:55 AM                                                          Robot Stop Methods




     {
         "component_id": "pick_skill_01",
         "error_code": "DEPENDENCY_EXECUTION_FAILED",
         "source_component": "robot_01",
         "cause_error_id": "robot-error-4711",
         "execution_step": "MOVE_TO_PICK",
         "recovery_required": true
     }


     If the robot fault disappears, the Pick skill should not necessarily return to READY .

     The robot might have recovered successfully, but the Pick skill still needs to determine whether
     the workpiece was grasped, moved or dropped.

     Component recovery and process recovery are separate.


     12. Resource management
     Once you introduce multiple skills, resource ownership becomes essential.

     Imagine:

            PickSkill requires Robot 1 and Gripper 1.
            PlaceSkill requires Robot 1 and Gripper 1.
            InspectSkill requires Robot 1 and Camera 1.

     All three skills may appear ready when the robot is idle, but only compatible operations should
     be allowed to start together.


                         Pick                                       Place                      Inspect




                                                         Resource Manager
                                            Reservation · Ownership · Conflict detection




                        Robot                                     Gripper                      Camera
                     Reserved: Pick                              Reserved: Pick                Available




     I would implement a centralized resource manager supporting:


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                             98/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 98, relevant subject portion](assets/09-page-098.png)

</details>

## PDF page 99

```text
12/9/26, 9:55 AM                                                       Robot Stop Methods



           Exclusive and shared reservations.
           Atomic acquisition of multiple required resources.
           Ownership tracking.
           Reservation timeouts.
           Deadlock prevention.
           Resource release after completion.
           Resource reconciliation after errors or communication loss.
           Recovery-specific ownership.

     A timeout must not automatically release a resource if the previous physical operation may still
     be active.

     Resource ownership should be independent of the main state machine. A robot can be READY
     but reserved for a particular skill and therefore unavailable to another skill.


     13. Generic component communication interface
     Based on your previous idea of using a communication function block, I would generalize this
     as well.

     Instead of every component requiring a communication FB, every component implements an
     execution interface. Physical devices can then use a dedicated communication FB internally.



                                                    Middleware / Orchestrator




                                                                 IComponent
                                            Request · Status · Events · Errors · Capabilities




                        Robot                                     Camera                          Pick Skill



                    Robot Comm FB                            Camera Comm FB                       Skill executor




                    Robot controller                         Camera hardware                    Other components




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                     99/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 99, relevant subject portion](assets/09-page-099.png)

</details>

## PDF page 100

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     From the orchestrator's perspective, it does not matter whether it is communicating with a
     camera, a robot or a skill.

     The common interface remains identical.


     interface IComponent {
           RequestResult request(ComponentRequest request);
           ComponentStatus getStatus();
           ComponentCapabilities getCapabilities();
           AvailableActions getAvailableActions();
           ErrorList getActiveErrors();
           RecoveryOptions getRecoveryOptions();
     };


     The component-specific parameters can be passed using typed request objects or validated
     command schemas.


     14. Generic component status structure
     I would define a standardized status structure that every component publishes cyclically or on
     change.


     struct ComponentStatus {
           ComponentID id;
           ComponentType type;


           ComponentState state;
           HealthState health;
           RecoveryState recovery;


           bool available;
           bool initialized;
           bool enabled;


           DataQuality quality;


           std::optional<CommandID> activeCommand;
           std::optional<CommandResult> lastResult;


           AvailableActions availableActions;
           std::vector<BlockingReason> blockingReasons;
           std::vector<ComponentError> activeErrors;




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                        100/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 100, relevant subject portion](assets/09-page-100.png)

</details>

## PDF page 101

```text
12/9/26, 9:55 AM                                                    Robot Stop Methods



           uint64_t stateRevision;
           Timestamp lastUpdate;
     };


     Then each component extends this structure with its own specific information.

     Generic status                  Robot-specific              Camera-specific           Skill-specific

     Component state                 Joint position              Exposure                  Current step

     Health                          Motion state                Image quality             Progress

     Active command                  Safety state                Acquisition state         Active dependencies

     Active errors                   Drive state                 Calibration state         Process context

     Recovery state                  Operating mode              Trigger mode              Checkpoint

     Available actions               TCP position                Last image ID             Reserved resources


     The SCADA system can display any newly introduced component using the generic status, even
     before a specialized visualization has been implemented.


     15. Additional states worth considering
     Depending on your requirements, there are a few additional states you might want to
     introduce.

     Optional state                   Purpose

      DISABLED                        Component intentionally disabled by configuration or operator.

      SHUTTING_DOWN                   Component is performing an orderly shutdown.

      ABORTING                        Execution is being terminated without preserving normal continuation context.

      ABORTED                         Execution has been aborted and termination confirmed.

      RESUMING                        Resume requested but execution has not yet been confirmed.

      COMPLETING                      Execution finished but verification, cleanup or result processing is ongoing.

      COMPLETED                       Execution finished and waiting for lifecycle acknowledgment.

      SUSPENDED                       Execution temporarily interrupted by an external prerequisite.

      WAITING_FOR_RESOURCE            Execution waiting for required resources.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                        101/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 101, relevant subject portion](assets/09-page-101.png)

</details>

## PDF page 102

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods




      WAITING_FOR_INPUT               Execution waiting for an external input.


     I would not necessarily add all of these to the main state machine.

     For example, WAITING_FOR_RESOURCE and WAITING_FOR_INPUT can be internal substates of
      STARTING or EXECUTING .

     Similarly, COMPLETED can be a command result instead of a permanent component state.

     The important question for each proposed state is whether it changes the component's public
     command permissions or whether it is simply additional diagnostic information.


     16. Comparison with existing architectural concepts
     There are existing industrial and software architecture concepts worth considering before
     finalizing your design.

     Concept                           Relevance

     PackML                            Standardized operational states and command transitions for machines.

     OPC UA Programs                   Standardized lifecycle for executable programs.

     OPC UA Robotics                   Robot-specific information and operation models.

     PLCopen                           Function block command and completion semantics.

     ISA-88                            Hierarchical equipment and procedural models.

     Skill-based automation            Separation of equipment functionality from production orchestration.

     Composite pattern                 Uniform interface for individual and composite components.

     State pattern                     Encapsulation of state-dependent behavior.

     Template Method pattern           Common lifecycle logic with component-specific implementations.

     Dependency injection              Components receive required interfaces instead of constructing dependencies.


     PackML and ISA-88 are particularly interesting for your use case because your architecture is
     moving toward a generic automation platform rather than just robot middleware.


     17. Recommended overall class structure


     AutomationMiddleware/
     │


https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                        102/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 102, relevant subject portion](assets/09-page-102.png)

</details>

## PDF page 103

```text
12/9/26, 9:55 AM                                                 Robot Stop Methods



     ├── Core/
     │     ├── ComponentBase
     │     ├── IComponent
     │     ├── ComponentStateMachine
     │     ├── ComponentRegistry
     │     ├── ComponentCapabilities
     │     ├── ComponentStatus
     │     ├── ComponentEvent
     │     └── ComponentRequest
     │
     ├── Managers/
     │     ├── CommandManager
     │     ├── ErrorManager
     │     ├── RecoveryManager
     │     ├── ResourceManager
     │     ├── DependencyManager
     │     └── AuthorityManager
     │
     ├── Components/
     │     ├── Devices/
     │     │       ├── Robot
     │     │       ├── Gripper
     │     │       ├── Camera
     │     │       └── Conveyor
     │     │
     │     ├── Skills/
     │     │       ├── Pick
     │     │       ├── Place
     │     │       ├── Inspect
     │     │       └── MoveTo
     │     │
     │     └── Composite/
     │             ├── Station
     │             ├── RobotCell
     │             └── ProductionSequence
     │
     ├── Adapters/
     │     ├── RobotCommunicationFB
     │     ├── GripperCommunicationFB
     │     ├── CameraCommunicationFB
     │     └── SimulationAdapter
     │
     └── Interfaces/
           ├── SCADAInterface




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                        103/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 103, relevant subject portion](assets/09-page-103.png)

</details>

## PDF page 104

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods



           ├── PLCInterface
           └── OPCUAInterface



     18. Recommended separation of state information
     Ultimately, I would design every component around five independent state dimensions.


          Dimension 1
          Operational state
          What is the component currently doing?
          READY · EXECUTING · PAUSED · STOPPED



          Dimension 2
          Health state
          Does the component have any problems?
          HEALTHY · WARNING · DEGRADED · FAULT



          Dimension 3

          Availability state
          Is the component accessible and enabled?
          AVAILABLE · UNAVAILABLE · DISABLED



          Dimension 4
          Recovery state
          Does something need to be restored?
          NONE · REQUIRED · IN_PROGRESS · FAILED



          Dimension 5
          Resource state
          Who can currently use the component?
          FREE · RESERVED · OWNED · UNKNOWN




                                         Derived capabilities and blocking reasons
                                             CanStart · CanStop · CanReset · CanRecover




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                              104/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 104, relevant subject portion](assets/09-page-104.png)

</details>

## PDF page 105

```text
12/9/26, 9:55 AM                                                   Robot Stop Methods



     Where the main lifecycle includes states such as FAULTED or UNAVAILABLE , those states should
     be coordinated with the corresponding supporting dimensions through a central transition
     policy—not independently modified in multiple places.

     Safety, motion, communication and other specialized states are added only to components that
     need them. Ordinary component states must not replace safety-rated status or authorization.




     19. My recommended design principles
     For this architecture, I would establish the following rules:

           One common main state machine implementation for all executable components.
           One common request, status, error and event interface.
           Component-specific execution logic.
           Optional capabilities rather than mandatory support for every operation.
           Parent and child components maintain independent states.
           Explicit dependency and resource management.
           Consistent propagation of stop, abort and recovery requests.
           Independent command results and component states.
           No direct state manipulation by derived classes.
           Recovery must restore component and process consistency.
           All state transitions must be explainable and traceable.
           Physical safety functions remain independent of ordinary orchestration.

     I have assumed an asynchronous, non-safety-rated middleware with components that can
     execute operations. The code examples are language-independent architectural pseudocode
     expressed in a C++-like syntax; they can also be implemented using IEC 61131-3 Structured
     Text and function blocks.

     The most important abstraction in your architecture would therefore no longer be Robot .

     It would be Component .

     A robot, a camera, a gripper, a Pick skill and an entire production cell are all components that
     provide functionality, accept requests, report their states, manage errors and support recovery.
     The middleware can orchestrate all of them through the same fundamental interface.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 105, relevant subject portion](assets/09-page-105.png)

</details>

