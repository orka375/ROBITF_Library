# TwinCAT ADS → RoboDK Meca500 R3 simulator

This adds `MAIN.MECA_SIM : ROBOT_MECA500` to the same PLC as `MECA_CHARLIE`
and `SIM_UR`. The `FB_2_COMM_MECA.TcPOU` adapter shares the same orientation conversions with the physical Meca500.

## Prerequisites

- TwinCAT runtime with ADS symbol access (normally PLC ADS port 851).
- Python packages: `pyads`, `robodk`, and the existing `sim.py` dependencies.
- RoboDK running with the official Meca500 R3 robot loaded and **renamed to
  `MECA_SIM`**. The UR robot should remain named `UR5e`.
- **No EtherCAT links** for any `MAIN.MECA_SIM.MECA_COMM` `AT %I*` /
  `AT %Q*` variables. Keep physical `MECA_CHARLIE` mapping untouched.
- Download the updated PLC program, then confirm
  `MAIN.MECA_SIM.MECA_COMM.bInProcessDataValid` is ADS-writeable.

## Start

Edit `config.yaml`:

```yaml
meca_ads:
  enabled: true
  ams_net_id: "YOUR.TWINCAT.AMS.NET.ID"
  ads_port: 851
  plc_ip: "127.0.0.1"
  plc_symbol_prefix: "MAIN.MECA_SIM.MECA_COMM"
  robot_name: "MECA_SIM"
  poll_seconds: 0.05
```

Run `python sim.py` as usual. URScript/Dashboard/RTDE continue as before;
the Meca ADS task runs concurrently. You can also run:

```sh
python meca_ads.py --ams-net-id YOUR.TWINCAT.AMS.NET.ID --plc-ip 127.0.0.1
```

Do **not** run both Meca ADS workers simultaneously.

## Wire contract

On bridge startup, the PLC must first publish `bOutSetPoint=FALSE` and
`nOutMoveId=0`. Until then, the bridge ignores held requests to avoid replaying
a motion with an unknown outcome after a process restart. Motion MoveIDs use
1001..65534 and checkpoint MoveIDs use 1..1000, as allocated by the PLC adapter.
Both sequences reject duplicates and delayed older IDs and allow forward wrap.
See [command submission guarantees](../../10_Twincat/RobotInterface/COMM_COMMAND_ONCE.md)
for reconnect behavior, ID constraints, and restart limits.

The bridge reads the Meca instance's existing `bOutActivate`,
`bOutHome`, `bOutSetPoint`, `nOutMoveId`, `nOutMotionCommand`, and
`rOutArgument1..6` PLC symbols by ADS. It writes `bInActivated`,
`bInHomed`, `bInBusy`, `nInMoveId`, `rInJoint1..6`, `rInTcpX..Rz`,
error/status bits, and dynamic type IDs.

Mecademic distinguishes:

- `MoveID`: nonzero changing transaction identifier, echoed in `nInMoveId`
  when **accepted into the queue**, not when completed. `0` is reserved for
  continuous velocity-mode commands.
- `MotionCommandID`: `1` MoveJoints; `2` MovePose; `3` MoveLin;
  `4` MoveLinRelTrf; `5` MoveLinRelWrf; `17` SetCheckpoint.
  Commands 1–5, SetTrf (13, used by PLC SetTCP), and SetCheckpoint (17)
  are supported by the ADS bridge. Checkpoints are acknowledged while a move is
  running and reported reached only after completion. Failed or cleared moves
  discard their checkpoint; reached/discarded feedback stays latched.

Reference: https://resources.mecademic.com/en/doc/MC-PM-MECA500/latest/manual/communicating-over-cyclic-protocols.html

**Limitations:** Meca activation and homing are logical simulation states;
physical safety signals are not simulated or safety-rated. Full command coverage is pending. This code has not been integration
tested on a live TwinCAT/RoboDK installation. The ADS bridge writes by
symbol and must not be connected to a real EtherCAT-mapped robot.

## Euler angles and relative movement

Mecademic's native orientation is **mobile XYZ**, `Rx(alpha) * Ry(beta) * Rz(gamma)`, with angles in **degrees**. RoboDK's `TxyzRxyz_2_Pose` and `Pose_2_TxyzRxyz` expect/return **radians**; the bridge now explicitly converts degrees ↔ radians at the ADS boundary (including SetTrf and TCP feedback). RoboDK's native XYZ matrix functions preserve Mecademic's rotation order.

The **PLC standard** is a different convention, `Rz(yaw)*Ry(pitch)*Rx(roll)`, in radians. The `FB_2_COMM_MECA` PLC adapter now converts between these conventions for MoveJ/MoveL target orientation, SetTCP, and TCP feedback. These adapter changes also affect the **physical** Meca500, so validate mixed-axis rotations and TCP offsets in simulation before deploying the updated PLC to the physical controller.

`MoveLinRelTrf` (ID 4) applies the requested native XYZ delta in the moving TCP axes: `T_target = T_current * T_delta`. `MoveLinRelWrf` (ID 5) uses WRF-aligned axes with origin at the current TCP: `T_target = Trans(current_position) * T_delta * Trans(-current_position) * T_current`. Both are sent to RoboDK as linear movements. Their final pose is derived from the live RoboDK TCP when the command is executed.

UR_SIM already supports relative motions **at the PLC robot API level** through `FB_1_ROB.ResolveRelativeTarget` (TRF and WRF included). These are resolved into absolute targets before dispatch to URScript; the UR simulation protocol doesn't require separate relative command IDs.

## Native robot-base references (both simulators)

Both simulators preserve the active RoboDK reference frames configured in the
station at startup. The UR bridge converts Cartesian BRF targets and feedback
between the robot base and its active frame without changing that frame.
Neither simulator removes station frames or resets a robot reference frame.

Point synchronization now creates targets as station-level items, scoped by
robot name (`PM_UR5e_PM_01_...`, `PM_MECA_SIM_PM_01_...`). Target poses
are transformed to/from each robot's base on import/export. No `PM_BRF`
reference frame is created.
