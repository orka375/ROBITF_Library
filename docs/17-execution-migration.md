# V1 migration, batch 2

DropAt, PickPlace and DetectColor use the standardized skill lifecycle. PickPlace
uses one retained robot/gripper reservation and optional middle point. Both
approach directions use the V2 convention (direction of travel toward the
target); V1 PickPlace used the opposite offset sign, so review imported values.
All concrete sequences have no local infrastructure variables.

Standalone FB_DeviceOperation owns a runtime instead of assuming a skill owns
it. Bind one runtime, then Setup, Config, cycle, Start and Execute as for a skill.
Set Param.Velocity, Param.Acceleration, Param.Deceleration, Param.Jerk,
Param.Target, Param.Joints, Param.Pose, Param.Pin, Param.bOutputValue,
Param.bRelativeJoints, Param.nScene and Param.tTimeout directly. Optional
sPointName resolves a taught point for absolute MoveL/MoveJ. BuildStep maps
these public parameters to the internal command snapshot; command IDs are
assigned by the device. The old Param.stSettings member is removed.
The current operation runtime still requires BRF targets; native capabilities
and limits remain authoritative. fValue is reserved for adapters that use it.
FB_MoveTo uses an axis runtime via BindMotion; FB_GoTo uses a robot. Device
capability checks still determine which commands are accepted. Relative/joint
vector/IO commands are never replayed after an interrupted result. Only an
approved absolute Cartesian replacement can use the existing replan mechanism.
GetLastCommandResult on the manipulation runtime exposes correlated IO results.

FB_CameraRuntime reserves I_OperationCamera, waits for command-correlated
measurement response, and decodes V1 scene-1 P/F brightness classification
without confusing length bytes with classifications. Unknown PP/FF is a
valid telegram but not a valid color classification. Pause permits a pending
bounded exposure to settle; a failed exposure may be retried only with explicit
correlated approval and fresh device readiness. GetMeasurement/GetColor expose
the last run's data; invalid or mismatched results are not accepted.
FB_PalletManager is a feature, not a motion skill. Configure dimensions and fill
order before Start; reserve an indexed position and commit exactly once after
verified placement. No power-cycle persistence is provided.

Not migrated here: physical tool changer (V1 simulated mechanical exchange),
single/multi-view Landmark geometry and native
UR 3Points program control. These need the missing physical/resource and
measurement contracts. Native axis homing and AMR navigation/docking remain unsupported by the current motion-device command validation. StopMotion
remains a control, not an operation. No unsupported capability is simulated as
success. Hardware and TwinCAT XAE validation are required.

## Regression

MAIN.fbMigratedExecutionTests executes 20 assertions for sequence order, both
PickPlace targets, standalone operation correlation/hold/resume, color telegram
validation and pallet reservation/commit. The aggregate expected count is
344. These use a deterministic mock runtime; physical runtime and
TwinCAT XAE compilation remain unverified.

## Sensor-guided search

FB_FindObjectZ and FB_Unstack now inherit FB_StandardSkill. Set nSensorToolId,
start point, actual tool-frame travel direction, bounded search distance, search
and retract velocities, calibrated signed offset (FindObjectZ), and save name
(Unstack). Unstack requires positive tool Z and stores the measured sensor TCP.
The specified sensor tool must already be installed and reconciled; no automatic
tool change occurs. The application must supply fresh bSearchSensorValid,
bObjectDetected and bSearchRetractPermitted, independent safety interlocks,
validated workspace and conservative motion settings. First valid detection
captures the correlated TCP pose and requests functional stop; standstill and
retract permission are verified before normal progress. Invalid feedback and
unconfirmed stop block continuation. No object at limit requires a deliberate
new execution after the application resolves the cause; no automatic repeat.
Unstack stores a BRF point through an atomic point-manager edit that refuses to
clobber an existing manual edit. Search results are read from runtime.GetSearchResult().
V1 FindObjectZ inverted its direction enum; review direction when importing recipes.
No physical force-control or safety-rated sensor stop is implemented.

MAIN.fbSearchExecutionTests adds 16 assertions using the real shared runtime
and a simulated manipulator. Aggregate expected count: 360.
TwinCAT compile and physical validation are still required.

FB_MoveHome and FB_MoveSafe are named MoveJ operations, defaulting to HOME and
SAFE; Param.sPointName may override the taught point. They are not native axis
homing or safety-rated moves. The two additional regressions bring the expected
aggregate to 362 (22 migrated-execution and 16 search assertions).

### Operation offsets and Boolean arguments

`Param.Offset : ST_Pose` adds XYZ and RPY components in the target reference
frame, matching the existing skill offset convention. It applies after named
point resolution to absolute Cartesian moves and to the displacement of
relative Cartesian moves; it is not a joint offset or tool-frame composition.
`Param.bValue : BOOL` maps to the internal command Boolean. For SetDO and
MoveJJoints it is OR-ed with `bOutputValue` or `bRelativeJoints`, respectively;
set both corresponding flags FALSE for a false command value. Both values are
snapshotted at execution acceptance. TwinCAT compilation remains required.
