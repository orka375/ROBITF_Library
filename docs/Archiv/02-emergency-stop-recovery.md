# Emergency-stop recovery

Source: PDF pages 5–9. The text blocks below preserve the extracted source text verbatim. Page images preserve the visual content.

## PDF page 5

```text
You said:


                                                       what are possbility for the future after a e stop how to recover


     ChatGPT said:

     After an Emergency Stop (E-Stop), there are several possible recovery strategies. The
     appropriate one depends on the robot's condition, the interrupted process, the environment
     and the safety requirements.

     It is important to distinguish between resetting the E-Stop, recovering the robot, and
     resuming operation. Resetting an E-Stop must not itself initiate robot motion.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                            5/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 5, relevant subject portion](assets/02-page-005.png)

</details>

## PDF page 6

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     1. Possible recovery strategies

     Recovery strategy                  Description

     Resume motion                      Continue the interrupted trajectory from the stopped position.

     Restart motion command             Execute the interrupted motion command again from the current position.

     Resume program                     Continue program execution from the interruption point.

     Restart current instruction        Repeat the last interrupted program instruction.

     Restart current task               Repeat the current operation, such as a pick-and-place cycle.

     Restart from checkpoint            Continue from a predefined recovery point.

     Restart program                    Execute the entire program from the beginning.

     Replan trajectory                  Calculate a new collision-free trajectory from the current position.

     Move to safe position              Move to a predefined recovery position using a validated recovery procedure.

     Return to home                     Return the robot to its predefined home position via a safe path.

     Manual recovery                    An authorized operator manually jogs the robot out of its current situation.

     Reinitialize robot                 Reinitialize the controller, drives or motion system.

     Re-reference / Homing              Reestablish axis position references if position validity has been lost.

     Process recovery                   Restore gripper, payload, tooling and process state before restarting.

     Abort operation                    Cancel the current task without resuming production.

     Maintenance intervention           Keep the robot unavailable until a fault or mechanical issue has been resolved.


     All recovery motions require the appropriate safety conditions and a separate intentional start
     or motion command.


     2. E-Stop recovery state machine




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                            6/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 6, relevant subject portion](assets/02-page-006.png)

</details>

## PDF page 7

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods




                                                                 Running

                                                                      E-Stop triggered


                                                  Emergency stopped



                                               Identify and resolve cause



                                           Manually release / reset E-Stop



                                                  Verify safety conditions



                                     Reset faults / enable drives as needed



                                                   Recovery required
                                                   Select recovery strategy




                     Resume                              Restart / Replan                 Manual recovery




                                                    Authorized motion
                                                  Separate intentional start

        Conceptual recovery workflow. If any safety check fails, the robot remains stopped. Recovery motions
        also require authorization.




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                 7/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 7, relevant subject portion](assets/02-page-007.png)

</details>

## PDF page 8

```text
12/9/26, 9:55 AM                                                        Robot Stop Methods



     ISO 10218-1:2025 and ISO 13850:2015 require deliberate manual reset of the emergency stop
     function without initiating a restart.               StudyLib +1




     3. Recovery automation levels

     Recovery mode                                 Operator involvement

     Fully manual recovery                         Operator determines and executes all recovery steps.

     Guided recovery                               HMI guides the operator through recovery instructions.

     Semi-automatic recovery                       Operator selects and authorizes a recovery strategy.

     Automatic trajectory recovery                 Robot calculates and executes a recovery trajectory after authorization.

     Automatic process recovery                    System restores process state after an intentional restart.

     Automatic restart on E-Stop release           Not permitted.



     4. What needs to be checked before recovery?

     Property                                 Recovery consideration

     Robot position                           Is the actual position known and valid?

     Trajectory                               Is the interrupted trajectory still valid?

     Program pointer                          Is the execution context preserved?

     Payload                                  Is the object still attached to the robot?

     Gripper                                  Is the gripper open or closed?

     Environment                              Has anything moved during the stop?

     Collision                                Is the robot in contact with an obstacle?

     External axes                            Are all axes synchronized?

     Process state                            Is the interrupted operation still valid?

     PLC state                                Are the robot and PLC synchronized?

     Pending commands                         Are there stale or buffered motion commands?

     Safety state                             Are all necessary safety conditions fulfilled?




https://chatgpt.com/share/6b191752-fd3c-83eb-bc00-25791c7f776b                                                                8/188

```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 8, relevant subject portion](assets/02-page-008.png)

</details>

## PDF page 9

```text
12/9/26, 9:55 AM                                                     Robot Stop Methods



     5. Suggested recovery commands for a robot API
     If you are designing a generic robot interface, I would consider the following commands:

     Command                             Purpose

      reset_safety()                     Safety acknowledgment where permitted; not a substitute for manual E-Stop
                                         reset.

      clear_faults()                     Clear recoverable controller faults.

      enable_drives()                    Restore drive readiness.

      resume_motion()                    Continue interrupted motion.

      resume_program()                   Continue program execution.

      restart_motion()                   Restart the interrupted motion.

      restart_task()                     Restart the current task.

      restart_program()                  Restart the entire program.

      recover_to_checkpoint()            Recover to a defined checkpoint.

      recover_to_safe_pose()             Execute a validated recovery movement.

      replan_motion()                    Generate a new trajectory.

      home()                             Execute a homing procedure.

      abort()                            Discard the interrupted operation.

      reinitialize()                     Reinitialize the robot system.


     These are conceptual API names, not manufacturer-specific commands or validated safety
     functions.

     I would also introduce a dedicated RECOVERY_REQUIRED state instead of transitioning directly
     from EMERGENCY_STOPPED to IDLE .

     This allows the application to distinguish between a robot that is technically ready to move and
     one that is logically ready to continue its interrupted task.

     
```

<details>
<summary>Original PDF page image</summary>

![Original PDF page 9, relevant subject portion](assets/02-page-009.png)

</details>

