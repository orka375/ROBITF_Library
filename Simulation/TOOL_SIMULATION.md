# Simulated robot tools

The simulated robots carry the same tools as their physical counterparts, as
**separate PLC instances** (never shared with the real robots):

| Robot | Slot | Instance | Type | Mirrors |
|---|---|---|---|---|
| `UR_SIM` | `paTools[1]` | `MAIN.TOOL_SIM_GIMATIC` (+ `S_GRIP_SIM_GIMATIC`) | `GRIPPER_GIMATIC` | `TOOL_GIMATIC` |
| `UR_SIM` | `paTools[2]` | `MAIN.TOOL_SIM_TeachTool` | `TOOL_SENSOR` | `TOOL_TeachTool` |
| `UR_SIM` | `paTools[3]` | `MAIN.TOOL_SIM_CAMERA` | `TOOL_CAMERA` | `TOOL_CAMERA` |
| `MECA_SIM` | `pATools[1]` | `MAIN.TOOL_MS_EMAG` (+ `S_GRIP_MS_EMAG`) | `GRIPPER_BISTABLE_PLC` | `TOOL_EMAG` |
| `MECA_SIM` | `pATools[2]` | `MAIN.TOOL_MS_SENS` | `TOOL_SENSOR` | `TOOL_SENS` |

Settings (TCP offsets, grip level, tool output) are configured identically in
`MAIN.Configure_UR_SIM` / `MAIN.Configure_MECA_SIM`. The `%I*`/`%Q*` symbols of
the simulated tools are deliberately **not linked** to I/O, so sensor inputs
(`bInput`) can be written by the user over ADS.

## UR_SIM Gimatic gripper in RoboDK

`GRIPPER_GIMATIC` actuates the UR tool flange output through URScript on port
30002: on configure `set_tool_voltage(24)` / `set_tool_digital_output_mode(...)`,
on Grip/Release `set_tool_digital_out(nToolOutput, value)`. `sim.py` handles
these scripts separately from native motion commands (they do not change the
RTDE command id/status). When `value == ur5e.tool_gripper.grip_level` on
`ur5e.tool_gripper.output`, the nearest RoboDK object whose name contains
`workpiece_keyword` within `pickup_tolerance_mm` is attached; otherwise the held
part is released. Keep `output`/`grip_level` equal to `SET_GRIP_SIM_GIMATIC_HW`
(`nToolOutput = 0`, `bGripLevel = FALSE`).

## PLC TCP offset to RoboDK tool

Both robots use a separate `PLC_GenericTool` item attached to their own flange.
On tool activation/change, the PLC sends the selected tool's `SET_T.TCPOffset`
through URScript `set_tcp` (UR_SIM) or SetTrf command 13 (MECA_SIM). The bridge
updates the generic tool item's TCP and selects that item as the robot's active
tool. Translation and orientation are converted from each controller's native
units; the offset remains relative to the flange, not the station reference frame.

The tool item is reused on subsequent activations and simulator restarts. A new
item starts with the robot's existing TCP until the PLC supplies an offset.
A zero TCP command (sent by the PLC on tool deactivation) hides the simulated
tool and selects a standalone flange TCP on the robot. The next nonzero TCP
command shows and selects the same simulated tool again. This protocol cannot
distinguish an intentionally zero-offset active tool from "no tool".

The bridge uses `tool.setPoseTool(...)` to change the TCP, not `tool.setPose(...)`
(which does not change a tool item's TCP). It does not scale or resize geometry.

This is activation-driven, not continuous ADS polling. After editing a PLC tool
offset, reactivate the tool to send it to RoboDK. Restart `sim.py` to load bridge
changes, then reactivate the tool. No extra YAML setting or `tool_ads` worker is
needed. The bridge does not move joints or change reference frames to set a TCP.

## Legacy `tool_ads.py`

`tool_ads.py` mirrored the former `TOOL_UR_SIM` (bistable PLC gripper) and
`TOOL_SIM_PEN` over ADS. Those instances no longer exist; keep
`tool_ads.enabled: false`.
