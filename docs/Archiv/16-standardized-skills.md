# Standardized manipulation skills

PickAt, PlaceAt and PressButton inherit FB_StandardSkill. Concrete FBs contain no
local variables, pointers, motion tokens, timers or command report tracking.
The base snapshots the value-type Param and resolves taught points before starting
the workload. The shared child FB_StandardOperation executes one typed step at a
time through I_SkillRuntime and is cycled exactly once by its parent. It uses the
same inherited lifecycle, child tracking and correlated results.

## Wiring (no hardware is automatically configured)
- Allocate one FB_ManipulationRuntime and one concrete skill instance. Bind runtime
  to the configured FB_Manipulator (I_ManipulationDevice) and optionally the active
  FB_Gripper (I_SkillGripper). Assign live application permission, part-presence
  evidence and, for PressButton, fresh press/retract signals. For Pick/Place, part
  presence must be independent, valid evidence; gripper position alone is insufficient.
- Call skill.BindRuntime(runtime, distinct child component ID) before normal Setup.
  Configure the skill with Config, cycle it with its assigned host ID, and Start it.
  Child setup/config/start is handled internally. Continue to cycle device/adapter
  instances through their established owners before cycling the skill.
- Set inherited Param by value and Execute with a new nonzero execution ID.
  Named target points are loaded from the manipulator PointManager. Explicit targets
  are optional. Both must be in BRF; WRF/CRF/TRF are rejected pending a general
  frame resolver. Approach direction follows V1 tool-frame travel convention.
  Pick uses linear retreat, Place joint retreat, PressButton linear retreat with
  optional named home. PressButton waits for valid live confirmation and retract
  permission, rather than using a raw pointer to a PLC variable.
- The runtime acquires a single skill motion lease for the run, allocates command
  IDs on the device, verifies correlated terminal completion and releases the lease
  only on verified end. The gripper is not released on interruption.
- Pause freezes sequence and child identity. In-flight bounded gripper actuation
  may settle; it is not blindly replayed. A functional motion stop is not a safety
  stop. An interrupted motion may only be reissued as a new absolute command if
  the owning application explicitly validates the remaining path, part, tool and
  interlocks and calls AuthorizeReplan with the current skill execution, child
  step and command IDs. Fresh device evidence, no unresolved command outcome,
  a valid owned lease and explicit Resume remain required. No native relative
  replay or automatic post-fault restart is implemented.
- A FAULTED device may require explicit ReleaseForDeviceRecovery after verified
  hold, then its existing Reset/Recover/Start sequence. The application must keep
  the workspace and gripper reserved during this interval; the skill reacquires
  its motion lease only on continuation. Stop retains a functional stop inhibit
  until explicitly cleared through the device's existing mechanism.
- This batch does not replace safety PLC functions, force control, physical
  grip detection or workspace validation. It does not establish that a point
  is collision-free. The robot lease and gripper actuation reservation are retained across steps;
  the application must also coordinate tool changes and workspace access. No global
  multi-device reservation registry exists yet.

## Regression
MAIN.fbStandardSkillTests runs 14 hardware-free assertions using the real skills,
real operation and common lifecycle with a mock runtime. Expected bDone and
bAllPassed TRUE, nPassed 14, nFailed 0. Existing test suites remain enabled and
MAIN.nRegressionExpected increases from 268 to 282.
TwinCAT XAE compilation and hardware validation remain required.
