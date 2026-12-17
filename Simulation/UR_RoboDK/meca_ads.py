"""RoboDK Meca500 R3 simulator backed by TwinCAT ADS symbols.

Only use with an isolated V2 FB_A0_Transport_Mecademic instance and unlinked PDOs.
This software is not a safety-rated robot controller.
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import math
import time

from robodk_tool import apply_sim_tcp, get_sim_tool

LOG = logging.getLogger("meca_ads")


def meca_native_to_mat(values):
    """Mecademic native mobile XYZ Euler angles in degrees -> RoboDK matrix."""
    from robodk.robomath import TxyzRxyz_2_Pose
    return TxyzRxyz_2_Pose([*values[:3], *(math.radians(a) for a in values[3:])])


def mat_to_meca_native(pose):
    """RoboDK matrix -> Mecademic native XYZ Euler angles in degrees."""
    from robodk.robomath import Pose_2_TxyzRxyz
    values = Pose_2_TxyzRxyz(pose)
    return [*map(float, values[:3]), *(math.degrees(a) for a in values[3:])]


def relative_from_absolute(current, absolute_target):
    """Express an absolute BRF Cartesian target as a delta from live TCP.

    This is a simulation-side conversion only. RoboDK MoveL accepts an
    absolute pose, so the delta must be recomposed before execution.
    """
    from robodk.robomath import invH
    delta_trf = invH(current) * absolute_target
    return delta_trf, current * delta_trf


def relative_target(current, delta_native, command):
    """Resolve Mecademic relative TCP move in its native reference frame.

    TRF: current * delta. WRF: translation in world axes, with the
    delta orientation applied before the current orientation.
    """
    from robodk.robomath import transl
    delta = meca_native_to_mat(delta_native)
    if command == MOVE_LIN_REL_TRF:
        return current * delta
    if command == MOVE_LIN_REL_WRF:
        x, y, z = (float(current[i, 3]) for i in range(3))
        return transl(x, y, z) * delta * transl(-x, -y, -z) * current
    raise ValueError(f"Unsupported relative command: {command}")


# Mecademic cyclic MotionCommandID, NOT MoveID.
# https://resources.mecademic.com/en/doc/MC-PM-MECA500/latest/manual/communicating-over-cyclic-protocols.html
MOVE_JOINTS = 1
MOVE_POSE = 2
MOVE_LIN = 3
MOVE_LIN_REL_TRF = 4
MOVE_LIN_REL_WRF = 5
SET_TRF = 13
SET_CHECKPOINT = 17
SET_JOINT_VEL = 8
SET_JOINT_ACC = 9
SET_CART_ANG_VEL = 10
SET_CART_LIN_VEL = 11
SET_CART_ACC = 12
SET_CONF = 15
SET_AUTO_CONF = 16
SET_MOVE_MODE = 49
SETTING_COMMANDS = {8, 9, 10, 11, 12, 49, SET_CONF, SET_AUTO_CONF}


def meca_configuration(joints_deg):
    _, q2, q3, _, q5, _ = map(math.radians, joints_deg[:6])
    shoulder = 135 * math.sin(q2) + 38 * math.sin(q2 + q3) + 120 * math.cos(q2 + q3)
    elbow = q3 + math.atan(60 / 19)
    if abs(shoulder) < .001 or abs(elbow) < 1e-6 or abs(q5) < 1e-6:
        return None
    return tuple(1 if x > 0 else -1 for x in (shoulder, elbow, q5))

OUTPUT_TYPES = {
    "bOutActivate": "BOOL", "bOutDeactivate": "BOOL",
    "bOutHome": "BOOL", "bOutResetError": "BOOL",
    "bOutPause": "BOOL", "bOutClearMove": "BOOL", "bOutResume": "BOOL",
    "bOutSetPoint": "BOOL", "nOutMoveId": "UINT",
    "nOutMotionCommand": "UDINT",
    **{f"nOutDynamicType{i}": "UDINT" for i in range(4)},
    **{f"rOutArgument{i}": "REAL" for i in range(1, 7)},
}
FEEDBACK_TYPES = {
    "bInProcessDataValid": "BOOL", "bInBusy": "BOOL",
    "nNativeSampleSequence": "UDINT", "bVelocityFeedbackValid": "BOOL",
    "nVelocitySampleSequence": "UDINT",
    **{f"stJointVelocity.joint{i}": "LREAL" for i in range(1, 7)},
    "bInActivated": "BOOL", "bInHomed": "BOOL",
    "bInCollision": "BOOL", "bInWorkZone": "BOOL",
    "bInMonitoringMode": "BOOL", "nInErrorCode": "UINT",
    "nInCheckpointReached": "UINT", "nInCheckpointDiscarded": "UINT",
    "nInMoveId": "UINT", "nInFifoSpace": "UINT",
    "bInPaused": "BOOL", "bInEob": "BOOL", "bInEom": "BOOL",
    "bInCleared": "BOOL", "bInExcessiveTorque": "BOOL",
    "bInEStop": "BOOL", "bInPStop2": "BOOL",
    "bInConnectionDropped": "BOOL", "bInResetReady": "BOOL",
    "bInVMotorOn": "BOOL",
    **{f"rInJoint{i}": "REAL" for i in range(1, 7)},
    **{f"rInTcp{axis}": "REAL" for axis in ("X", "Y", "Z", "Rx", "Ry", "Rz")},
    **{f"nInDynamicType{i}": "UDINT" for i in range(4)},
}


def is_new_sequence_id(value, previous, lower, upper):
    """Compare wrapping IDs; advances must be less than half the ID range."""
    if not lower <= value <= upper:
        return False
    if previous == 0:
        return True
    size = upper - lower + 1
    distance = (value - previous) % size
    return 0 < distance < size / 2


def is_internal_move_id(value):
    """V2 wire MoveIDs 1..1000 for all commands.

    The PLC restarts this counter in ClearNativeCommand, so ordering cannot be
    enforced. Like the native controller, any change from the last echoed
    MoveID is a new command; _command() rejects an unchanged MoveID.
    """
    return 1 <= value <= 1000


class MecaAdsSimulator:
    def __init__(self, ams_net_id, ads_port=851, plc_ip="127.0.0.1",
                 prefix="MAIN.MECA_SIM.MECA_COMM", robot_name="MECA_SIM",
                 poll_seconds=0.05, reference_frame_name=None, fifo_capacity=None):
        self.ams_net_id, self.ads_port, self.plc_ip = ams_net_id, ads_port, plc_ip
        self.desired_configuration = None
        self.prefix, self.robot_name = prefix, robot_name
        self.reference_frame_name = reference_frame_name or robot_name
        self.poll_seconds = poll_seconds
        self.config_fifo_capacity = int(fifo_capacity) if fifo_capacity is not None else None
        self.fifo_capacity = None
        self.sample_sequence = 0
        self.previous_joints = None
        self.previous_time = None
        self.joint_velocity = [0.0] * 6
        self.velocity_valid = False
        self.plc = None
        self.rdk = None
        self.robot = None
        self.sim_tool = None
        self.moving = False
        self.activated = False
        self.homed = False
        self.paused = False
        self.cleared = False
        self.error = 0
        self.failed_moves = 0
        self.motion_failure_baseline = 0
        self.motion_discarded = False
        self.pending_checkpoint = 0
        self.checkpoint_reached = 0
        self.checkpoint_discarded = 0
        self.last_move_id = 0
        self.last_motion_move_id = 0
        self.last_checkpoint_move_id = 0
        # A new bridge process must observe the PLC's cleared output image first.
        # An old SetPoint=1 at startup has an unknown outcome and must not be replayed.
        self.session_armed = False
        self.previous_setpoint = False
        self.motion_task = None
        self.joints = [0.0] * 6
        self.tcp = [0.0] * 6
        self.robot_lock = asyncio.Lock()
        self.dynamics = {}
        # Acceleration percentage needs a station-specific reference; do not
        # pretend the native controller's acceleration curve is reproduced.
        self.joint_accel_deg_s2 = 1000.0
        self.cart_accel_mm_s2 = 1000.0

    def _name(self, field):
        return f"{self.prefix}.{field}"

    def _read(self):
        # One ADS sum-read avoids inconsistent motion command snapshots.
        names = [self._name(field) for field in OUTPUT_TYPES]
        values = self.plc.read_list_by_name(names)
        return {field: values[self._name(field)] for field in OUTPUT_TYPES}

    def _write(self, data):
        # One ADS sum-write per cycle. Per-symbol writes cost one round trip
        # each (~45 x 20 ms), which slowed MoveID acknowledgements to ~1 s and
        # let multi-step PLC commands (dynamics preamble + move) time out.
        unknown = set(data) - set(FEEDBACK_TYPES)
        if unknown:
            raise KeyError(f"Unknown feedback fields: {sorted(unknown)}")
        # Publish the generation last, after the sampled image and velocity.
        data = dict(data)
        sequence = data.pop("nNativeSampleSequence", None)
        result = self.plc.write_list_by_name(
            {self._name(field): value for field, value in data.items()})
        failed = {name: code for name, code in result.items() if code != "no error"}
        if failed:
            raise RuntimeError(f"ADS sum-write failed: {failed}")
        if sequence is not None:
            import pyads
            self.plc.write_by_name(self._name("nNativeSampleSequence"), sequence, pyads.PLCTYPE_UDINT)

    async def _robot_call(self, fn, *args, **kwargs):
        async with self.robot_lock:
            return await asyncio.to_thread(fn, *args, **kwargs)

    async def _snapshot(self):
        if self.robot is None:
            raise ConnectionError("RoboDK Meca robot unavailable")

        def read_image():
            joints = [float(x) for x in self.robot.Joints().list()[:6]]
            tcp = mat_to_meca_native(self.robot.Pose())
            return joints, tcp, bool(self.robot.Busy()), time.monotonic()

        joints, tcp, robodk_busy, timestamp = await self._robot_call(read_image)
        if len(joints) != 6 or len(tcp) != 6 or not all(map(math.isfinite, joints + tcp)):
            raise ValueError("Invalid Meca feedback sample")
        dt = timestamp - self.previous_time if self.previous_time is not None else 0
        self.velocity_valid = self.previous_joints is not None and dt > 0
        if self.velocity_valid:
            self.joint_velocity = [math.radians(q - old) / dt
                                   for q, old in zip(joints, self.previous_joints)]
            self.velocity_valid = all(map(math.isfinite, self.joint_velocity))
        self.previous_joints, self.previous_time = joints, timestamp
        self.joints, self.tcp = joints, tcp
        self.moving = robodk_busy or (
            self.motion_task is not None and not self.motion_task.done())
        self.sample_sequence = self.sample_sequence % 0xFFFFFFFF + 1

    def _update_checkpoint(self, discard=False):
        if not self.pending_checkpoint:
            return
        if discard or self.motion_discarded or self.failed_moves != self.motion_failure_baseline:
            self.checkpoint_discarded = self.pending_checkpoint
        elif self.moving or (self.motion_task is not None and not self.motion_task.done()):
            return
        else:
            self.checkpoint_reached = self.pending_checkpoint
        self.pending_checkpoint = 0

    async def _move(self, command, args):
        try:
            if command in (MOVE_JOINTS, MOVE_POSE, MOVE_LIN, MOVE_LIN_REL_TRF, MOVE_LIN_REL_WRF):
                await self._apply_dynamics()
            if command == MOVE_JOINTS:
                await self._robot_call(self.robot.MoveJ, args, blocking=False)
            elif command in (MOVE_POSE, MOVE_LIN):
                target = meca_native_to_mat(args)
                if command == MOVE_LIN:
                    # PLC command 3 is an absolute BRF target. Derive the
                    # corresponding relative TRF delta from the *live* TCP,
                    # not cached ADS feedback, so a short jog is represented
                    # as a short local displacement.
                    current = await self._robot_call(self.robot.Pose)
                    delta, target = relative_from_absolute(current, target)
                    LOG.info(
                        "MECA | MoveL relative from live TCP | delta(TRF)=%s "
                        "| absolute BRF=%s",
                        [round(v, 5) for v in mat_to_meca_native(delta)],
                        [round(v, 5) for v in mat_to_meca_native(target)])
                # Validate the endpoint before executing the Cartesian path.
                if command == MOVE_POSE and self.desired_configuration is not None:
                    tool = await self._robot_call(self.robot.PoseTool)
                    solutions = await self._robot_call(self.robot.SolveIK_All, target, tool)
                else:
                    solutions = await self._robot_call(self.robot.SolveIK_All, target)
                if solutions.size(1) == 0:
                    raise ValueError(
                        f"Unreachable Cartesian target (BRF mm, native XYZ deg): {args}; "
                        f"current TCP: {self.tcp}"
                    )
                if command == MOVE_POSE and self.desired_configuration is not None:
                    candidates = [[float(solutions[row, col]) for row in range(6)]
                                  for col in range(solutions.size(1))]
                    candidates = [q for q in candidates if meca_configuration(q) == self.desired_configuration]
                    if not candidates:
                        raise ValueError('No IK solution for requested Meca500 configuration')
                    target = min(candidates, key=lambda q: sum((a-b)**2 for a,b in zip(q, self.joints)))
                move = self.robot.MoveJ if command == MOVE_POSE else self.robot.MoveL
                try:
                    await self._robot_call(move, target, blocking=False)
                except Exception:
                    if command == MOVE_LIN:
                        # Diagnose *after* MoveL fails. MoveL_Test may change
                        # RoboDK's robot pose, so preserve/restore start joints.
                        start_joints = [float(v) for v in
                                        (await self._robot_call(self.robot.Joints)).list()]
                        try:
                            test_result = await self._robot_call(
                                self.robot.MoveL_Test, start_joints, target)
                            meaning = {
                                0: "path feasible in test (check live motion state)",
                                -1: "endpoint reachable, but straight-line path infeasible",
                                -2: "Cartesian endpoint unreachable",
                            }.get(test_result, f"collision/path status {test_result}")
                            LOG.warning(
                                "MECA | LINEAR PATH DIAGNOSTIC | result=%s (%s) "
                                "| start joints(deg)=%s | target(BRF)=%s",
                                test_result, meaning,
                                [round(v, 3) for v in start_joints], args,
                            )
                        except Exception as test_exc:
                            LOG.warning("MECA | MoveL_Test unavailable: %s", test_exc)
                        finally:
                            # Restore the exact starting configuration: the
                            # test API may leave RoboDK at a sampled pose.
                            await self._robot_call(self.robot.setJoints, start_joints)
                    raise
            elif command == SET_TRF:
                if self.sim_tool is None:
                    self.sim_tool = await self._robot_call(get_sim_tool, self.rdk, self.robot)
                await self._robot_call(
                    apply_sim_tcp, self.robot, self.sim_tool, meca_native_to_mat(args))
            elif command in (MOVE_LIN_REL_TRF, MOVE_LIN_REL_WRF):
                current = await self._robot_call(self.robot.Pose)
                target = relative_target(current, args, command)
                await self._robot_call(self.robot.MoveL, target, blocking=False)
            else:
                raise NotImplementedError(f"MotionCommandID {command}")
            self.moving = True
            while await self._robot_call(self.robot.Busy):
                await asyncio.sleep(self.poll_seconds)
            self.moving = False
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            # Preserve checkpoint failure evidence; do not claim target reached.
            # The native checkpoint handshake reports the failure to the PLC.
            self.failed_moves += 1
            LOG.warning(
                "MECA | ⚠ MOTION NOT EXECUTED | cmd=%s | target=%s | "
                "TCP=%s | reason=%s: %s | failures=%d",
                command, args, self.tcp, type(exc).__name__,
                str(exc) or "RoboDK target/path not reachable", self.failed_moves,
            )
            LOG.debug("MECA motion failure details", exc_info=True)
        finally:
            self.moving = False

    async def _apply_dynamics(self):
        d = self.dynamics
        await self._robot_call(
            self.robot.setSpeed, d.get(SET_CART_LIN_VEL, -1),
            d[SET_JOINT_VEL] * 5 if SET_JOINT_VEL in d else -1,
            d[SET_CART_ACC] * self.cart_accel_mm_s2 / 100 if SET_CART_ACC in d else -1,
            d[SET_JOINT_ACC] * self.joint_accel_deg_s2 / 100 if SET_JOINT_ACC in d else -1)
        # RoboDK setSpeed has no independent Cartesian angular speed argument.
        # Keep the native value for diagnostics rather than treating it as joint speed.

    async def _command(self, output):
        active = bool(output["bOutSetPoint"])
        move_id = int(output["nOutMoveId"])
        if not active:
            self.previous_setpoint = False
            if move_id == 0:
                self.session_armed = True
            return
        if not self.session_armed:
            return
        if move_id == 0:
            LOG.warning("Ignoring position command with MoveID=0 (reserved for velocity mode)")
            return
        # Never reexecute a command ID already accepted, even when the PLC
        # drops bOutSetPoint between polls or the ADS connection reconnects.
        if move_id == self.last_move_id or self.previous_setpoint:
            return
        if self.paused or not self.activated or self.error:
            return
        command = int(output["nOutMotionCommand"])
        if not self.homed and command != SET_TRF:
            return
        args = [float(output[f"rOutArgument{i}"]) for i in range(1, 7)]
        if command in SETTING_COMMANDS:
            if self.moving or self.pending_checkpoint:
                return
            if not is_internal_move_id(move_id):
                return
            if command in (SET_CONF, SET_AUTO_CONF):
                if command == SET_CONF:
                    if any(x not in (-1.0, 1.0) for x in args[:3]):
                        return
                    self.desired_configuration = tuple(int(x) for x in args[:3])
                elif args[0] == 1.0:
                    self.desired_configuration = None
                else:
                    return
                self.last_checkpoint_move_id = move_id
                self.last_move_id = move_id
                self.previous_setpoint = True
                return
            value = args[0]
            upper = 100 if command in (8, 9, 12) else 1000
            valid = value == 0 if command == SET_MOVE_MODE else 0.001 <= value <= upper
            if not valid:
                LOG.warning("Invalid native dynamics command %s: %s", command, value)
                return
            self.dynamics[command] = value
            self.last_checkpoint_move_id = move_id
            self.last_move_id = move_id
            self.previous_setpoint = True
            return
        # A checkpoint is queued behind the accepted motion, including while
        # RoboDK is busy. Its MoveID echo is acceptance, not completion.
        if command == SET_CHECKPOINT:
            if not is_internal_move_id(move_id):
                return
            checkpoint = args[0]
            if self.pending_checkpoint or not 1 <= checkpoint <= 8000 or not checkpoint.is_integer():
                LOG.warning("Invalid or occupied checkpoint: %s; not acknowledging", checkpoint)
                return
            self.pending_checkpoint = int(checkpoint)
            self.last_checkpoint_move_id = move_id
            self.last_move_id = move_id
            self.previous_setpoint = True
            return
        if self.moving or self.pending_checkpoint:
            return
        if not is_internal_move_id(move_id):
            return
        if command not in (MOVE_JOINTS, MOVE_POSE, MOVE_LIN, SET_TRF,
                           MOVE_LIN_REL_TRF, MOVE_LIN_REL_WRF):
            LOG.warning("Unsupported MotionCommandID %s: not acknowledging", command)
            return
        LOG.info("Meca motion target: id=%d cmd=%d native=%s; tcp feedback=%s",
                 move_id, command, args, self.tcp)
        self.last_move_id = move_id
        self.last_motion_move_id = move_id
        self.previous_setpoint = True
        # Match the PLC's nInMoveId acknowledgment: accepted into queue,
        # not movement completion.
        self.moving = True
        self.motion_failure_baseline = self.failed_moves
        self.motion_discarded = False
        self.motion_task = asyncio.create_task(self._move(command, args))
        LOG.info("Accepted MoveID=%d MotionCommandID=%d args=%s",
                 move_id, command, args)

    async def _cycle(self, output):
        if output["bOutDeactivate"]:
            self.activated = self.homed = False
        elif output["bOutActivate"]:
            self.activated = True
        if output["bOutHome"] and self.activated:
            self.homed = True  # Logical home; no implicit RoboDK motion.
        if output["bOutResetError"]:
            self.error = 0
        if output["bOutClearMove"] or output["bOutDeactivate"]:
            self.motion_discarded = True
            self._update_checkpoint(discard=True)
            if self.motion_task is not None and not self.motion_task.done():
                self.motion_task.cancel()
                try:
                    await self.motion_task
                except asyncio.CancelledError:
                    pass
                await self._robot_call(self.robot.Stop)
            elif self.moving:
                await self._robot_call(self.robot.Stop)
            self.moving = False
        if output["bOutPause"] or output["bOutClearMove"]:
            self.paused = True
            self.cleared = bool(output["bOutClearMove"])
            if self.moving:
                await self._robot_call(self.robot.Stop)
                self.moving = False
        if output["bOutResume"] and not output["bOutPause"] and not output["bOutClearMove"]:
            self.paused = self.cleared = False
        await self._command(output)
        await self._snapshot()
        self._update_checkpoint()
        state = {
            "bInProcessDataValid": True, "bInBusy": self.moving,
            "bInActivated": self.activated, "bInHomed": self.homed,
            "bInCollision": False, "bInWorkZone": False,
            "bInMonitoringMode": False, "nInErrorCode": self.error,
            "nInCheckpointReached": self.checkpoint_reached,
            "nInCheckpointDiscarded": self.checkpoint_discarded,
            "nInMoveId": self.last_move_id,
            # The executing move is no longer queued; allow a following checkpoint.
            "nInFifoSpace": max(0, self.fifo_capacity - int(bool(self.pending_checkpoint))),
            "nNativeSampleSequence": self.sample_sequence,
            "nVelocitySampleSequence": self.sample_sequence,
            "bVelocityFeedbackValid": self.velocity_valid,
            **{f"stJointVelocity.joint{i}": self.joint_velocity[i-1]
               for i in range(1, 7)},
            "bInPaused": self.paused, "bInEob": not self.moving,
            "bInEom": not self.moving, "bInCleared": self.cleared,
            "bInExcessiveTorque": False, "bInEStop": False,
            "bInPStop2": False, "bInConnectionDropped": False,
            "bInResetReady": self.error != 0,
            "bInVMotorOn": self.activated,
            **{f"nInDynamicType{i}": int(output[f"nOutDynamicType{i}"])
               for i in range(4)},
        }
        state.update({f"rInJoint{i}": self.joints[i-1] for i in range(1, 7)})
        state.update({f"rInTcp{key}": self.tcp[i]
                      for i, key in enumerate(("X", "Y", "Z", "Rx", "Ry", "Rz"))})
        await asyncio.to_thread(self._write, state)

    async def _disconnect(self):
        self.session_armed = self.previous_setpoint = False
        self.velocity_valid = False
        self.previous_joints = self.previous_time = None
        self.motion_discarded = True
        self._update_checkpoint(discard=True)
        if self.motion_task is not None and not self.motion_task.done():
            self.motion_task.cancel()
            await asyncio.gather(self.motion_task, return_exceptions=True)
        try:
            if self.robot is not None:
                await self._robot_call(self.robot.Stop)
        except Exception as exc:
            LOG.warning("MECA | Could not stop virtual robot: %s", exc)
        self.moving = False
        if self.plc is not None:
            try:
                await asyncio.to_thread(self._write, {
                    "bInProcessDataValid": False, "bVelocityFeedbackValid": False,
                    "bInConnectionDropped": True})
            except Exception:
                pass  # The V2 generation watchdog also detects loss of writes.
            try:
                await asyncio.to_thread(self.plc.close)
            except Exception:
                pass
            self.plc = None

    async def run(self):
        import pyads
        from robodk.robolink import Robolink, ITEM_TYPE_ROBOT, RUNMODE_SIMULATE
        self.rdk = await asyncio.to_thread(Robolink)
        await asyncio.to_thread(self.rdk.setRunMode, RUNMODE_SIMULATE)
        self.robot = await asyncio.to_thread(self.rdk.Item, self.robot_name, ITEM_TYPE_ROBOT)
        if not self.robot.Valid():
            raise RuntimeError(f"RoboDK robot '{self.robot_name}' not found")
        # Preserve the station's existing Meca500 placement and active frame.
        # configure_robot_frame() resets the frame to identity and can modify
        # linked station geometry; the ADS bridge must not do that at startup.
        frame_pose = await self._robot_call(self.robot.PoseFrame)
        LOG.info("MECA | Preserving existing RoboDK reference frame: %s", frame_pose)
        LOG.info("MECA | Waiting for SetPoint=0 and MoveID=0 before accepting commands")
        while True:
            try:
                if self.plc is None:
                    self.plc = pyads.Connection(self.ams_net_id, self.ads_port, self.plc_ip)
                    await asyncio.to_thread(self.plc.open)
                    # Read the commissioned capacity or require an explicit simulation override.
                    self.fifo_capacity = self.config_fifo_capacity
                    if self.fifo_capacity is None:
                        self.fifo_capacity = int(await asyncio.to_thread(
                            self.plc.read_by_name, self._name("nFifoCapacity"), pyads.PLCTYPE_UINT))
                    if not 1 <= self.fifo_capacity <= 65535:
                        raise ValueError("Set meca_ads.fifo_capacity to the V2 commissioned FIFO capacity")
                    self.sample_sequence = int(await asyncio.to_thread(
                        self.plc.read_by_name, self._name("nNativeSampleSequence"), pyads.PLCTYPE_UDINT))
                    self.session_armed = self.previous_setpoint = False
                    self.previous_joints = self.previous_time = None
                    self.velocity_valid = False
                    LOG.info("Connected to TwinCAT %s:%d, prefix %s",
                             self.ams_net_id, self.ads_port, self.prefix)
                output = await asyncio.to_thread(self._read)
                await self._cycle(output)
            except asyncio.CancelledError:
                await self._disconnect()
                raise
            except Exception as exc:
                LOG.warning("MECA | V2 feedback cycle unavailable: %s; retrying", exc)
                LOG.debug("MECA cycle diagnostic", exc_info=True)
                await self._disconnect()
                await asyncio.sleep(2.0)
            await asyncio.sleep(self.poll_seconds)


def main():
    parser = argparse.ArgumentParser(description="TwinCAT ADS Meca500 RoboDK bridge")
    parser.add_argument("--ams-net-id", required=True)
    parser.add_argument("--ads-port", type=int, default=851)
    parser.add_argument("--plc-ip", default="127.0.0.1")
    parser.add_argument("--robot", default="MECA_SIM")
    parser.add_argument("--prefix", default="MAIN.MECA_SIM.MECA_COMM")
    parser.add_argument("--frame", default="MECA_SIM")
    parser.add_argument("--fifo-capacity", type=int)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    simulator = MecaAdsSimulator(args.ams_net_id, args.ads_port,
                                  args.plc_ip, args.prefix, args.robot,
                                  reference_frame_name=args.frame, fifo_capacity=args.fifo_capacity)
    asyncio.run(simulator.run())


if __name__ == "__main__":
    main()
