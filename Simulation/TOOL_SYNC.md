# RoboDK tool name and TCP synchronization

Manual companion to `point_sync.py`. A tool CSV holds a stable ID, **tool name** and TCP pose. Import updates existing RoboDK tools rather than adding duplicates. Existing tool meshes are preserved; only the item name and TCP transform are changed.

## File format

Save a UTF-8 semicolon-separated file such as `SIM_UR_tools.txt`:

```csv
id;name;x;y;z;rx;ry;rz;unit_version
1;GIMATIC;0;0;120;0;0;0;mm_rad_v1
2;TeachTool;0;0;80;0;0;0;mm_rad_v1
```

Replace the example TCP values with your actual PLC `SET_T.TCPOffset` values. The tool name must match your intended tool identity. Angles use PLC ZYX roll/pitch/yaw **radians** (`Rz(yaw) * Ry(pitch) * Rx(roll)`) in the file. `plc_pose.py` converts TCP orientation to/from RoboDK matrices.

## Commands

From `20_Simulation/UR_RoboDK`:

```powershell
python tool_sync.py import --file "C:\\Users\\Public\\Documents\\SIM_UR_tools.txt" --robot UR5e
python tool_sync.py preview --file "C:\\Users\\Public\\Documents\\SIM_UR_tools.txt" --robot UR5e
python tool_sync.py export --file "C:\\Users\\Public\\Documents\\SIM_UR_tools.txt" --robot UR5e --confirm
```

Imported names become `TM_01_GIMATIC`, `TM_02_TeachTool`. The numeric ID is stable: changing a name or TCP updates the existing matching ID. Existing plain-name tools directly under the robot are reused on first import. Export backs up and validates the CSV and refuses to delete tools.

**Scope:** This script synchronizes a separate tool CSV with RoboDK. It does **not** change PLC `ST_Settings_Tool` values automatically; those settings are not presently persisted by the PLC PointManager. Transfer updated values to the PLC settings explicitly after review. This script also does not change the deferred tool simulation architecture or the `GRIPPER_SIM` ADS bridge.
