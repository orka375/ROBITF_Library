# RoboDK ↔ TwinCAT PointManager (manual sync)

The PLC PointManager CSV remains authoritative. RoboDK is an **explicitly synchronized editor**, not a live write-through database. No changes are made to PLC motion controls.

## Commands (from `20_Simulation/UR_RoboDK`)

```powershell
python point_sync.py import --file "C:\\Users\\Public\\Documents\\SIM_UR_saved_points.txt" --robot UR5e
# Edit PM_01_Pick etc. Cartesian targets in the RoboDK station
python point_sync.py preview --file "C:\\Users\\Public\\Documents\\SIM_UR_saved_points.txt" --robot UR5e
python point_sync.py export --file "C:\\Users\\Public\\Documents\\SIM_UR_saved_points.txt" --robot UR5e --confirm
python -m unittest test_point_store.py
```

* Import: create/update managed Cartesian targets under the `PM_BRF` station frame. Refuse extra managed targets rather than silently remove them.
* Preview: show added/deleted/modified targets compared with the saved file.
* Export: validate, back up the prior file (`.txt.bak`), and atomically replace the point file. Existing files are never overwritten without explicit `--confirm`.
* The managed target name format is `PM_01_Pick`; IDs remain stable across target reorderings. Rename the suffix to change the saved point name.
* Synchronization is **not automatic**. Save the RoboDK station separately (`.rdk`).

## Coordinate contract

`ST_StoredPoint`: `id;name;pose_kind;ref_frame;x;y;z;rx;ry;rz;unit_version` with `;` separator and `mm_rad_v1`. Position is mm; angles are **PLC ZYX roll/pitch/yaw in radians**: `R = Rz(yaw) * Ry(pitch) * Rx(roll)`. They are not UR axis-angle rotation vectors. The `plc_pose.py` adapter converts explicitly to and from RoboDK matrices.

Only `BRF=0` is currently supported for import/export. `WRF=1`, `TRF=2`, and `CRF=3` are deliberately not imported as robot-base targets. The `PM_BRF` RoboDK frame must coincide with the UR5e base.

PointManager accepts **10 points**, IDs 1–10, distinct names, and `POSE_3D` only for this bridge.

## Safety and conflict handling

**Stop motion and finish editing in the PLC before export.** Do not allow the TwinCAT `FB_PointManager` file state machine to write at the same time; the Python export cannot lock a PLC-owned file across processes. The export checks the source content for changes and writes to a same-directory temporary file before replacement, but does not provide distributed locking.

A user must press **Load File** in the TwinCAT HMI after exporting; Python does not force a PLC reload. This keeps production motion commands under PLC control. Confirm a target's TCP and frame settings before executing motions.

RoboDK unavailable: the sync command fails with an explanatory exception; the separate UR simulator can continue operating. The bridge does not delete unmanaged RoboDK targets.

## Scope

This first version supports manual file ↔ station synchronization; there is no new PLC HMI sync button, ADS write-through, live file watcher, joint target conversion, or WRF/TRF frame conversion. These should be added only after verifying live station pose round-trips and TwinCAT CSV imports.
