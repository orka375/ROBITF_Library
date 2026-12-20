"""Minimal visual UR5e controller for TwinCAT -> RoboDK. Not safety-rated."""
from __future__ import annotations

import asyncio
import logging
import json
import os
import subprocess
import sys
import math
import re
import struct
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

LOG = logging.getLogger("ur_robodk")


class PrettyFormatter(logging.Formatter):
    COLORS = {"DEBUG": "\x1b[90m", "INFO": "\x1b[36m",
              "WARNING": "\x1b[33m", "ERROR": "\x1b[31m",
              "CRITICAL": "\x1b[91m"}

    def format(self, record):
        stamp = self.formatTime(record, "%H:%M:%S")
        category = getattr(record, "category", "SYSTEM")
        line = f"{stamp} | {record.levelname:<7} | {category:<10} | {record.getMessage()}"
        if record.exc_info:
            line += "\n" + self.formatException(record.exc_info)
        if sys.stderr.isatty():
            return self.COLORS.get(record.levelname, "") + line + "\x1b[0m"
        return line


def event(category, message, *args, level=logging.INFO):
    LOG.log(level, message, *args, extra={"category": category})


# UR RTDE type identifiers. The request/response frame is [uint16 size][uint8 type][payload].
REQUEST_PROTOCOL_VERSION = 86
GET_URCONTROL_VERSION = 118
SETUP_OUTPUTS = 79
SETUP_INPUTS = 73
START = 83
PAUSE = 80
DATA = 85

OUTPUT_TYPES = {
    "timestamp": "DOUBLE", "actual_TCP_pose": "VECTOR6D",
    "actual_q": "VECTOR6D", "actual_TCP_speed": "VECTOR6D",
    "actual_qd": "VECTOR6D", "robot_mode": "INT32",
    "runtime_state": "UINT32", "robot_status_bits": "UINT32",
    "safety_status_bits": "UINT32",
    **{"output_int_register_%d" % i: "INT32" for i in range(24, 28)},
}
INPUT_TYPES = {
    "speed_slider_mask": "UINT32",
    "speed_slider_fraction": "DOUBLE",
    "standard_digital_output_mask": "UINT8",
    "standard_digital_output": "UINT8",
    "input_int_register_24": "INT32",
    **{"input_double_register_%d" % i: "DOUBLE" for i in range(24, 30)},
}
TYPE_FORMATS = {"DOUBLE": "d", "VECTOR6D": "6d", "INT32": "i",
                "UINT32": "I", "UINT8": "B", "UINT64": "Q", "BOOL": "?"}


def packet(kind: int, body: bytes = b"") -> bytes:
    return struct.pack(">HB", len(body) + 3, kind) + body


def read_fields(payload: bytes, names: list[str], types: dict[str, str]):
    fmt = ">" + "".join(TYPE_FORMATS[types[name]] for name in names)
    if len(payload) != struct.calcsize(fmt):
        raise ValueError("RTDE data length mismatch: got %d expected %d" %
                         (len(payload), struct.calcsize(fmt)))
    vals = struct.unpack(fmt, payload)
    result, pos = {}, 0
    for name in names:
        count = 6 if types[name] == "VECTOR6D" else 1
        result[name] = vals[pos:pos + count] if count > 1 else vals[pos]
        pos += count
    return result


def encode_fields(values: dict, names: list[str], types: dict[str, str]) -> bytes:
    fmt = ">" + "".join(TYPE_FORMATS[types[n]] for n in names)
    flat = []
    for name in names:
        v = values[name]
        flat.extend(v if types[name] == "VECTOR6D" else [v])
    return struct.pack(fmt, *flat)


def ur_pose_to_mat(p):
    """UR axis-angle [m,m,m,rad,rad,rad] -> RoboDK Mat [mm]."""
    from robodk.robomath import UR_2_Pose
    x, y, z, rx, ry, rz = p
    return UR_2_Pose([x * 1000, y * 1000, z * 1000, rx, ry, rz])


def mat_to_ur_pose(m):
    """RoboDK Mat -> UR rotation vector, using stable quaternion extraction."""
    # RoboDK's pose_2_UR produces x,y,z in mm, rx,ry,rz in radians.
    from robodk.robomath import Pose_2_UR
    v = list(Pose_2_UR(m))
    return [v[0] / 1000, v[1] / 1000, v[2] / 1000, *v[3:6]]


def angular_velocity(previous, current, dt):
    """Base-frame rotation increment, avoiding axis-angle wrap discontinuities."""
    from robodk.robomath import invH
    delta = ur_pose_to_mat(current) * invH(ur_pose_to_mat(previous))
    return [x / dt for x in mat_to_ur_pose(delta)[3:]]


@dataclass
class State:
    epoch: float = field(default_factory=time.monotonic)
    feedback_timestamp: float = 0.0
    safety_bits: int = 1
    powered: bool = False
    brakes: bool = False
    program_running: bool = False
    moving: bool = False
    joints: list[float] = field(default_factory=lambda: [0.] * 6)
    tcp: list[float] = field(default_factory=lambda: [0.] * 6)
    qd: list[float] = field(default_factory=lambda: [0.] * 6)
    tcp_speed: list[float] = field(default_factory=lambda: [0.] * 6)
    cmd_id: int = 0
    cmd_type: int = 0
    cmd_status: int = 0
    cmd_result: int = 0
    speed_fraction: float = 1.0
    outputs: list[bool] = field(default_factory=lambda: [False] * 8)
    inputs: list[bool] = field(default_factory=lambda: [False] * 8)
    tool_outputs: list[bool] = field(default_factory=lambda: [False] * 2)
    remote_control: bool = True
    gripper_feedback_valid: bool = False
    gripper_closed: bool = False
    gripper_stopped: bool = False
    object_evidence_valid: bool = False
    object_attached: bool = False
    robodk_connected: bool = False
    last_robodk_error: str = ""

    def rtde(self):
        return dict(timestamp=self.feedback_timestamp,
                    actual_TCP_pose=list(self.tcp), actual_q=list(self.joints),
                    actual_TCP_speed=list(self.tcp_speed), actual_qd=list(self.qd),
                    robot_mode=7 if self.powered and self.brakes else
                               (5 if self.powered else 3),
                    runtime_state=2 if self.program_running or self.moving else 1,
                    robot_status_bits=(1 if self.powered else 0) |
                                      (2 if self.program_running else 0),
                    safety_status_bits=self.safety_bits,
                    output_int_register_24=self.cmd_id,
                    output_int_register_25=self.cmd_type,
                    output_int_register_26=self.cmd_status,
                    output_int_register_27=self.cmd_result)


def _running_robodk():
    """Return Windows process presence and listening ports, without starting RoboDK."""
    if sys.platform != "win32":
        return False, []
    command = r"""
$ErrorActionPreference = 'Stop'
$processes = @(Get-Process -Name RoboDK -ErrorAction SilentlyContinue)
$ports = @()
if ($processes.Count -gt 0) {
    $ports = @(Get-NetTCPConnection -State Listen | Where-Object {
        $_.OwningProcess -in $processes.Id
    } | Select-Object -ExpandProperty LocalPort -Unique)
}
@{running = ($processes.Count -gt 0); ports = $ports} | ConvertTo-Json -Compress
"""
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        capture_output=True, text=True, check=True, timeout=15,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    info = json.loads(result.stdout)
    return bool(info["running"]), [int(port) for port in info["ports"]]


def connect_robodk():
    """Reuse an existing local API; launch only when no RoboDK process was found."""
    from robodk.robolink import Robolink

    preferred_port = int(os.environ.get("ROBODK_API_PORT", "20500"))
    running, ports = _running_robodk()
    for port in dict.fromkeys([preferred_port, *ports]):
        # Empty path disables the API's automatic launch, including on reconnect.
        api = None
        try:
            api = Robolink(robodk_ip="127.0.0.1", port=port, robodk_path="")
            if api.Connect() > 0:
                event("ROBODK", "Using existing RoboDK instance on port %d", port)
                return api
        except Exception as exc:
            LOG.debug("RoboDK API probe on port %d failed: %s", port, exc)
        if api is not None:
            api.Disconnect()

    # Check again in case another client started RoboDK while we were probing.
    if running or _running_robodk()[0]:
        raise ConnectionError(
            "RoboDK is running, but its API is not reachable; waiting for the existing instance")

    event("ROBODK", "No RoboDK instance found; starting RoboDK")
    api = Robolink(port=preferred_port)
    # Subsequent API reconnects must not launch another process either.
    api.APPLICATION_DIR = ""
    if api.Connect() < 1:
        api.Disconnect()
        raise ConnectionError("Could not connect to RoboDK after starting it")
    return api


class Robo:
    def __init__(self, name, speed, frame_name='UR_SIM'):
        from robodk.robolink import ITEM_TYPE_ROBOT, RUNMODE_SIMULATE
        self.api = connect_robodk()
        self.api.setRunMode(RUNMODE_SIMULATE)
        self.api.setSimulationSpeed(speed)
        self.item = self.api.Item(name, ITEM_TYPE_ROBOT)
        if not self.item.Valid():
            raise RuntimeError("RoboDK robot named %r not found. Add UR5e to a new station." % name)
        # Preserve the reference frame already configured in the RoboDK station.
        # Do not reset a linked frame to identity or delete station frames.
        self.reference_frame = self.item.PoseFrame()
        LOG.info("UR | Preserving existing RoboDK reference frame: %s",
                 self.reference_frame)
        # A single generic RoboDK tool follows the active PLC TCP.
        from robodk_tool import get_sim_tool
        self.sim_tool = get_sim_tool(self.api, self.item)
        self.item.setPoseTool(self.sim_tool)
        self.held_object = None


    def snapshot(self):
        q = [math.radians(v) for v in self.item.Joints().list()]
        pose = mat_to_ur_pose(self.item.PoseFrame() * self.item.Pose())
        return q, pose, bool(self.item.Busy())

    def motion(self, kind, target, v, a):
        v, a = max(float(v), 0.001), max(float(a), 0.001)
        if kind == "movej":
            # UR movej speeds/accelerations are joint rad/s and rad/s2.
            self.item.setSpeed(-1, math.degrees(v), -1, math.degrees(a))
        elif kind == "movel":
            # UR movel speeds/accelerations are TCP m/s and m/s2.
            self.item.setSpeed(v * 1000, -1, a * 1000, -1)
        # target is (representation, values).
        rep, values, *extra = target
        if rep == "pose_qnear":
            qnear = [math.degrees(j) for j in extra[0]]
            dest = self.item.SolveIK(ur_pose_to_mat(values), qnear, tool=self.item.PoseTool()).list()[:6]
            if len(dest) != 6:
                raise ValueError("No inverse kinematics solution for taught joint reference")
        elif rep == "pose":
            from robodk.robomath import invH
            dest = invH(self.item.PoseFrame()) * ur_pose_to_mat(values)
        else:
            dest = [math.degrees(j) for j in values]
        if kind == "movej":
            self.item.MoveJ(dest, blocking=False)
        elif kind == "movel":
            self.item.MoveL(dest, blocking=False)
        else:
            raise ValueError(kind)

    def at_target(self, target):
        rep, values, *_ = target
        if rep == "joints":
            actual = [math.radians(v) for v in self.item.Joints().list()]
            return max(abs(a - b) for a, b in zip(actual, values)) <= 1e-3
        from robodk.robomath import invH
        current = self.item.PoseFrame() * self.item.Pose()
        delta = mat_to_ur_pose(invH(ur_pose_to_mat(values)) * current)
        return math.sqrt(sum(v*v for v in delta[:3])) <= .001 and math.sqrt(
            sum(v*v for v in delta[3:])) <= .002

    def set_tcp(self, p):
        # Keep the generic grasping tool synchronized with URScript SetTCP.
        from robodk_tool import apply_sim_tcp
        pose = ur_pose_to_mat(p)
        apply_sim_tcp(self.item, self.sim_tool, pose)

    def tool_tcp(self, xyzrpy_mm_rad):
        """Set the generic RoboDK TCP from PLC tool settings (mm, rad)."""
        from plc_pose import plc_pose_to_mat
        from robodk_tool import apply_sim_tcp
        pose = plc_pose_to_mat(xyzrpy_mm_rad)
        apply_sim_tcp(self.item, self.sim_tool, pose)

    def grip_nearest(self, tolerance_mm, keyword):
        """RoboDK attaches the nearest eligible object to this tool."""
        if self.held_object is not None and self.held_object.Valid():
            return self.held_object.Name()
        item = self.sim_tool.AttachClosest(
            keyword=keyword, tolerance_mm=tolerance_mm)
        if not item.Valid():
            return None  # Closed gripper, but no object detected.
        self.held_object = item
        return item.Name()

    def release_held(self):
        """Drop the held part at its current absolute station pose."""
        if self.held_object is None or not self.held_object.Valid():
            return None
        item = self.held_object
        item.setParentStatic(self.api.ActiveStation())
        self.held_object = None
        return item.Name()

    def stop(self):
        self.item.Stop()

    def busy(self):
        return bool(self.item.Busy())


# Expressions are restricted to numeric PLC-generated URScript, never eval'd.
NUM = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
REG = re.compile(r"write_output_integer_register\s*\(\s*(\d+)\s*,\s*(-?\d+)\s*\)")
MOTION = re.compile(r"\b(movej|movel)\s*\(\s*(p\s*)?\[\s*([^\]]+)\]\s*(?:,\s*a\s*=\s*(" +
                    NUM + r"))?\s*(?:,\s*v\s*=\s*(" + NUM + r"))?", re.I)
TCP = re.compile(r"\bset_tcp\s*\(\s*p\s*\[\s*([^\]]+)\]", re.I)
DO = re.compile(r"\bset_standard_digital_out\s*\(\s*(\d+)\s*,\s*(True|False|0|1)\s*\)", re.I)
TOOL_DO = re.compile(r"\bset_tool_digital_out\s*\(\s*(\d+)\s*,\s*(True|False|0|1)\s*\)", re.I)
TOOL_CONFIG = re.compile(r"\b(?:set_tool_voltage|set_tool_digital_output_mode)\s*\(", re.I)
# Tool I/O scripts (GRIPPER_GIMATIC) are not native motion commands.
TOOL_OPS = ("set_tool_do", "tool_config")


def numbers(s):
    xs = [t.strip() for t in s.split(",")]
    if len(xs) != 6 or any(not re.fullmatch(NUM, t) for t in xs):
        raise ValueError("Expected six numeric values: " + s)
    return [float(x) for x in xs]


def parse_script(text):
    regs = {int(k): int(v) for k, v in REG.findall(text)}
    motion = MOTION.search(text)
    q_pose = re.search(r'\btarget_pose\s*=\s*p\[([^\]]+)\]', text)
    q_near = re.search(r'\bq_near\s*=\s*\[([^\]]+)\]', text)
    q_move = re.search(r'\bmovej\s*\(q_target,\s*a\s*=\s*(' + NUM + r'),\s*v\s*=\s*(' + NUM + r')(?:,\s*r\s*=\s*' + NUM + r')?\)', text)
    tcp = TCP.search(text)
    dout = DO.search(text)
    # Support both joint and linear deceleration stop commands.
    stop = re.search(r"\b(?:stopj|stopl)\s*\(", text, re.I)
    if stop:
        op, target, v, a = "stop", None, 0., 0.
    elif q_pose and q_near and q_move:
        op, target = 'movej', ('pose_qnear', numbers(q_pose.group(1)), numbers(q_near.group(1)))
        a, v = float(q_move.group(1)), float(q_move.group(2))
    elif motion:
        op = motion.group(1).lower()
        target = ("pose" if motion.group(2) else "joints", numbers(motion.group(3)))
        a = float(motion.group(4) or 1.2)
        v = float(motion.group(5) or 0.25)
    elif tcp:
        op, target, v, a = "set_tcp", numbers(tcp.group(1)), 0., 0.
    elif dout:
        op, target, v, a = "set_do", (int(dout.group(1)), dout.group(2).lower() in ("true", "1")), 0., 0.
    elif re.search(r"\bget_standard_digital_in\s*\(", text):
        op, target, v, a = "read_di", int(re.search(r"get_standard_digital_in\s*\(\s*(\d+)\s*\)", text).group(1)), 0., 0.
    elif tool_dout := TOOL_DO.search(text):
        op, target, v, a = "set_tool_do", (int(tool_dout.group(1)), tool_dout.group(2).lower() in ("true", "1")), 0., 0.
    elif TOOL_CONFIG.search(text):
        op, target, v, a = "tool_config", None, 0., 0.
    else:
        raise ValueError("Unsupported URScript command")
    return dict(op=op, target=target, velocity=v, acceleration=a,
                id=regs.get(24, 0), type=regs.get(25, 0))


class Simulator:
    def __init__(self, cfg):
        self.cfg = cfg
        self.state = State()
        self.state.safety_bits = int(cfg.get('initial_safety_bits', 1))
        self.state.remote_control = bool(cfg.get('remote_control', True))
        for pin, value in cfg.get('digital_inputs', {}).items():
            if not 0 <= int(pin) < 8:
                raise ValueError('Invalid digital input pin')
            self.state.inputs[int(pin)] = bool(value)
        self.robot = None
        self.retry_seconds = float(cfg.get("reconnect_seconds", 3))
        self._last_offline_notice = 0.0
        self.sessions = {"DASHBOARD": 0, "SCRIPT": 0, "RTDE": 0}
        self.queue = asyncio.Queue()
        self.stop_requested = asyncio.Event()
        self.robot_lock = asyncio.Lock()
        self.worker_task = None
        self.ever_connected = False

    async def call_robot(self, method_name, *args):
        async with self.robot_lock:
            if self.robot is None:
                raise ConnectionError("RoboDK is disconnected")
            try:
                return await asyncio.to_thread(getattr(self.robot, method_name), *args)
            except Exception as exc:
                # A target-reachability error is NOT a connection loss.
                if exc.__class__.__name__ in ("TargetReachError", "TargetNotReachError"):
                    raise
                if isinstance(exc, (ConnectionError, BrokenPipeError, OSError, EOFError)) or (
                        "connection" in str(exc).lower() or "socket" in str(exc).lower()):
                    self.robot = None
                    self.state.robodk_connected = False
                    self.invalidate_tool_feedback()
                    self.state.last_robodk_error = str(exc)
                    event("ROBODK", "Connection lost: %s", exc, level=logging.ERROR)
                raise

    async def reconnect(self):
        # Do not hold the RoboDK lock during a long connection retry.
        async with self.robot_lock:
            if self.robot is not None:
                return True
            try:
                robot = await asyncio.to_thread(
                    Robo, self.cfg["robot_name"], self.cfg["simulation_speed"],
                    self.cfg.get("reference_frame_name", "UR_SIM"))
                self.robot = robot
                self.state.robodk_connected = True
                self.invalidate_tool_feedback()
                if not self.ever_connected and (self.cfg.get("tool_gripper") or {}).get("enabled", True):
                    # New virtual actuator starts in a known released state.
                    # Reconnection after loss needs explicit reconciliation instead.
                    self.state.gripper_closed = False
                    self.state.gripper_stopped = self.state.gripper_feedback_valid = True
                    self.state.object_evidence_valid = True
                self.ever_connected = True
                self.state.last_robodk_error = ""
                event("ROBODK", "CONNECTED | Robot '%s'", self.cfg["robot_name"])
                return True
            except Exception as exc:
                self.state.robodk_connected = False
                self.state.last_robodk_error = str(exc)
                now = time.monotonic()
                if now - self._last_offline_notice > 15:
                    event("ROBODK", "OFFLINE | %s | retry every %.1fs",
                          exc, self.retry_seconds, level=logging.WARNING)
                    self._last_offline_notice = now
                return False

    async def connection_manager(self):
        while True:
            if self.robot is None:
                await self.reconnect()
            await asyncio.sleep(self.retry_seconds)

    async def status_panel(self):
        while True:
            s = self.state
            event("STATUS",
                  "RoboDK=%s | Dashboard=%d Script=%d RTDE=%d | PLCpower=%s | "
                  "Motion=%s | Cmd=%d/%d | TCP(mm)=[%.1f, %.1f, %.1f]",
                  "ONLINE" if s.robodk_connected else "OFFLINE",
                  self.sessions["DASHBOARD"], self.sessions["SCRIPT"], self.sessions["RTDE"],
                  "ON" if s.powered else "OFF", "MOVING" if s.moving else "IDLE",
                  s.cmd_id, s.cmd_status,
                  s.tcp[0]*1000, s.tcp[1]*1000, s.tcp[2]*1000)
            await asyncio.sleep(float(self.cfg.get("status_interval_seconds", 10)))


    async def sample(self):
        old_q, old_p, old_t = None, None, time.monotonic()
        while True:
            try:
                if self.robot is None:
                    await asyncio.sleep(self.retry_seconds)
                    old_q = old_p = None
                    continue
                q, p, busy = await self.call_robot("snapshot")
                t = time.monotonic()
                dt = max(t - old_t, 1e-4)
                self.state.joints, self.state.tcp = q, p
                if old_q is not None:
                    self.state.qd = [(x-y)/dt for x, y in zip(q, old_q)]
                    self.state.tcp_speed = [(x-y)/dt for x, y in zip(p[:3], old_p[:3])] + angular_velocity(old_p, p, dt)
                else:
                    self.state.qd = [0.] * 6
                    self.state.tcp_speed = [0.] * 6
                self.state.feedback_timestamp = t - self.state.epoch
                self.state.moving = bool(busy)
                if (busy or self.state.program_running) and self.state.safety_bits & 0x7F4:
                    await self.execute(dict(op="stop"))
                old_q, old_p, old_t = q, p, t
            except Exception as exc:
                event("ROBODK", "Sampling failed: %s", exc, level=logging.WARNING)
                old_q = old_p = None
            await asyncio.sleep(1.0 / self.cfg["sampling_hz"])

    def invalidate_tool_feedback(self):
        s = self.state
        s.gripper_feedback_valid = s.gripper_stopped = False
        s.object_evidence_valid = s.object_attached = False

    async def tool_io(self, cmd):
        """Native flange I/O; command completion and object evidence are separate."""
        s = self.state
        if self.robot is None:
            raise ConnectionError("RoboDK unavailable")
        if cmd["op"] == "tool_config":
            # Virtual controller configuration is accepted; no physical voltage is driven.
            return
        pin, val = cmd["target"]
        outputs = s.outputs if cmd["op"] == "set_do" else s.tool_outputs
        if not 0 <= pin < len(outputs):
            raise ValueError("Invalid tool output pin")
        outputs[pin] = val
        grip_cfg = self.cfg.get("tool_gripper") or {}
        family = "standard" if cmd["op"] == "set_do" else "tool"
        if family != grip_cfg.get("output_family", "tool"):
            return
        if not grip_cfg.get("enabled", True) or pin != int(grip_cfg.get("output", 0)):
            return
        # Valid feedback can report an actuator in motion. Clearing validity
        # would withdraw V2 bActuationPermitted while the command is active.
        s.object_evidence_valid = False
        s.gripper_stopped = False
        try:
            closed = val == bool(grip_cfg.get("grip_level", False))
            if closed:
                name = await self.call_robot(
                    "grip_nearest", float(grip_cfg.get("pickup_tolerance_mm", 20.0)),
                    str(grip_cfg.get("workpiece_keyword", "Part_")))
                s.object_attached = name is not None
                event("TOOL", "GRIP attached=%s", name)
            else:
                name = await self.call_robot("release_held")
                s.object_attached = False
                event("TOOL", "RELEASE detached=%s", name)
            if self.stop_requested.is_set() or s.safety_bits & 0x7F4:
                raise RuntimeError("Tool operation interrupted")
            s.gripper_closed = closed
            s.gripper_stopped = s.gripper_feedback_valid = s.object_evidence_valid = True
        except Exception:
            self.invalidate_tool_feedback()
            raise

    async def stop_confirmed(self):
        if not await self.execute(dict(op="stop")):
            return False
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            if self.robot is None:
                return False
            if not await self.call_robot("busy") and not self.state.program_running:
                return True
            await asyncio.sleep(.02)
        return False

    async def execute(self, cmd):
        s = self.state
        if cmd["op"] == "stop":
            self.stop_requested.set()
            if self.robot is None:
                return False
            try:
                await self.call_robot("stop")
                return True
            except Exception as exc:
                event("MOTION", "Stop failed: %s", exc, level=logging.ERROR)
                return False
        if self.worker_task and not self.worker_task.done():
            event("MOTION", "Rejected command %s: another command in progress", cmd.get("id"), level=logging.WARNING)
            # Do not overwrite the active command's native evidence.
            return False
        self.stop_requested.clear()
        # Latch acceptance before another socket coroutine may dispatch a command.
        s.cmd_id, s.cmd_type, s.cmd_status, s.cmd_result = cmd["id"], cmd["type"], 1, 0
        s.program_running = True
        self.worker_task = asyncio.create_task(self.work(cmd))
        return True

    async def work(self, cmd):
        s = self.state
        s.cmd_id, s.cmd_type, s.cmd_status, s.cmd_result = cmd["id"], cmd["type"], 1, 0
        s.program_running = True
        event("MOTION", "ACCEPTED id=%d op=%s target=%s v=%.4f a=%.4f",
              cmd["id"], cmd["op"], cmd["target"], cmd["velocity"], cmd["acceleration"])
        try:
            op = cmd["op"]
            if self.robot is None or not s.robodk_connected:
                raise ConnectionError("RoboDK unavailable")
            if self.stop_requested.is_set() or s.safety_bits & 0x7F4 or not s.remote_control:
                raise RuntimeError("Controller stopped or unavailable")
            if not s.powered:
                raise RuntimeError("Robot not powered")
            s.cmd_status = 2
            if op in ("movej", "movel"):
                if self.robot is None:
                    raise ConnectionError("RoboDK unavailable; command rejected, RTDE remains online")
                if self.stop_requested.is_set():
                    raise RuntimeError("Motion stopped before submission")
                if s.safety_bits & 0x7F4:
                    raise RuntimeError("Simulated safety stop/fault")
                if not s.powered or not s.brakes:
                    raise RuntimeError("Robot not powered / brakes not released")
                await self.call_robot("motion", op, cmd["target"],
                                      cmd["velocity"] * s.speed_fraction,
                                      cmd["acceleration"])
                s.cmd_status = 2
                event("MOTION", "RUNNING id=%d", cmd["id"])
                # RoboDK calls are nonblocking; Busy() must be observed and then clear.
                deadline = time.monotonic() + 120
                saw_busy = False
                while time.monotonic() < deadline:
                    if self.stop_requested.is_set() or s.safety_bits & 0x7F4 or not s.remote_control:
                        await self.execute(dict(op="stop"))
                        raise RuntimeError("Motion stopped")
                    busy = await self.call_robot("busy")
                    saw_busy |= bool(busy)
                    if not busy and (saw_busy or time.monotonic() > deadline - 119.8):
                        if self.stop_requested.is_set():
                            raise RuntimeError("Motion stopped")
                        if await self.call_robot("at_target", cmd["target"]):
                            break
                        if saw_busy:
                            raise RuntimeError("RoboDK stopped before reaching target")
                    await asyncio.sleep(.02)
                else:
                    await self.execute(dict(op="stop"))
                    raise TimeoutError("RoboDK movement timed out")
            elif op == "set_tcp":
                await self.call_robot("set_tcp", cmd["target"])
            elif op == "set_do":
                pin, val = cmd["target"]
                if not 0 <= pin < len(s.outputs):
                    raise ValueError("Invalid output pin")
                s.outputs[pin] = val
                await self.tool_io(cmd)
            elif op == "read_di":
                pin = cmd["target"]
                if not 0 <= pin < len(s.inputs):
                    raise ValueError("Invalid input pin")
                s.cmd_result = int(s.inputs[pin])
            elif op in TOOL_OPS:
                await self.tool_io(cmd)
            else:
                raise ValueError("Unsupported operation: " + op)
            if self.stop_requested.is_set() or s.safety_bits & 0x7F4 or not s.robodk_connected:
                raise RuntimeError("Command interrupted before completion")
            s.cmd_status = 3
            event("MOTION", "FINISHED id=%d", cmd["id"])
        except Exception as exc:
            event("MOTION", "FAILED id=%d | %s: %s", cmd["id"], type(exc).__name__, exc, level=logging.ERROR)
            LOG.debug("Motion traceback", exc_info=True)
            s.cmd_status, s.cmd_result = 4, 1
        finally:
            s.program_running = False

    async def dashboard(self, reader, writer):
        self.sessions["DASHBOARD"] += 1
        event("DASHBOARD", "CONNECT %s", writer.get_extra_info("peername"))
        writer.write(b"Connected: Universal Robots Dashboard Server\n")
        await writer.drain()
        try:
            while line := await reader.readline():
                command = line.decode("ascii", "replace").strip().lower()
                if command != "is in remote control":
                    event("DASHBOARD", "RX %s", command)
                s = self.state
                if command == "power on":
                    if s.remote_control and not s.safety_bits & 0x7F4:
                        s.powered = True
                        reply = "Powering on"
                    else:
                        reply = "Power on rejected"
                elif command == "power off":
                    stopped = await self.stop_confirmed()
                    if stopped:
                        s.powered, s.brakes = False, False
                    reply = "Powering off" if stopped else "Failed to stop robot"
                elif command == "brake release":
                    if s.safety_bits & 0x7F4 or not s.remote_control or not s.powered:
                        reply = "Brake release rejected: controller not ready"
                    else:
                        s.powered, s.brakes = True, True
                        reply = "Brake releasing"
                elif command == "robotmode":
                    reply = "Robotmode: " + ("RUNNING" if s.brakes else "IDLE" if s.powered else "POWER_OFF")
                elif command == "running":
                    reply = "Program running: " + ("true" if s.program_running else "false")
                elif command == "programstate":
                    reply = "PLAYING" if s.program_running else "STOPPED"
                elif command == "is in remote control":
                    reply = "true" if s.remote_control else "false"
                elif command == "get operational mode":
                    reply = "AUTOMATIC"
                elif command == "play":
                    reply = "Starting program"
                elif command == "pause":
                    reply = "Pausing program"
                elif command == "stop":
                    stopped = await self.stop_confirmed()
                    reply = "Stopped" if stopped else "Failed to stop robot"
                elif command == "restart safety":
                    if not s.remote_control or s.program_running or s.moving or s.safety_bits & 0xE4 or s.safety_bits & 0x410:
                        reply = "Cannot restart safety during a safety stop"
                    elif s.safety_bits & 0x300:
                        s.safety_bits = 1
                        s.powered = s.brakes = False
                        reply = "Restarting safety"
                    else:
                        reply = "No safety fault to restart"
                elif command == "unlock protective stop":
                    if (s.remote_control and not s.program_running and not s.moving
                            and s.safety_bits & 0x414 and not s.safety_bits & 0x3E0):
                        s.safety_bits = (s.safety_bits & ~0x414) | 1
                        reply = "Protective stop releasing"
                    else:
                        reply = "Cannot unlock protective stop"
                elif command == "close safety popup" or command == "close popup":
                    reply = "closing popup"
                else:
                    LOG.info("Unsupported Dashboard command: %s", command)
                    reply = "Could not understand: " + command
                if command != "is in remote control":
                    event("DASHBOARD", "TX %s", reply)
                writer.write((reply + "\n").encode("ascii"))
                await writer.drain()
        except (ConnectionError, OSError) as exc:
            event("DASHBOARD", "Client disconnected: %s", exc, level=logging.WARNING)
        finally:
            self.sessions["DASHBOARD"] -= 1
            writer.close()
            await writer.wait_closed()
            event("DASHBOARD", "DISCONNECT")

    async def script(self, reader, writer):
        self.sessions["SCRIPT"] += 1
        event("SCRIPT", "CONNECT %s", writer.get_extra_info("peername"))
        try:
            chunks = []
            while True:
                chunk = await asyncio.wait_for(reader.read(4096), timeout=2.0)
                if not chunk:
                    break
                chunks.append(chunk)
                # PLC closes after sending. For persistent clients, recognize a complete program.
                if re.search(rb"(?m)^end\r?\n", b"".join(chunks)):
                    break
                if sum(map(len, chunks)) > 65536:
                    raise ValueError("URScript exceeds 64 KiB")
            script = b"".join(chunks).decode("ascii", "replace")
            if script.strip():
                cmd = parse_script(script)
                event("SCRIPT", "RECEIVED id=%d op=%s %s", cmd["id"], cmd["op"], cmd["target"])
                if cmd["op"] != "stop" and cmd["id"] <= 0:
                    raise ValueError("Missing native command token")
                await self.execute(cmd)
        except Exception as exc:
            event("SCRIPT", "Malformed script / transport error: %s", exc, level=logging.ERROR)
            LOG.debug("Script traceback", exc_info=True)
        finally:
            self.sessions["SCRIPT"] -= 1
            writer.close()
            await writer.wait_closed()
            event("SCRIPT", "DISCONNECT")

    async def rtde(self, reader, writer):
        self.sessions["RTDE"] += 1
        event("RTDE", "CONNECT %s", writer.get_extra_info("peername"))
        outputs, inputs = [], []
        out_id, in_id, streaming, frequency = 1, 1, False, self.cfg["rtde_hz"]
        send_lock = asyncio.Lock()
        async def send(kind, body=b""):
            async with send_lock:
                writer.write(packet(kind, body))
                await writer.drain()

        async def publish():
            while True:
                if streaming and outputs:
                    data = encode_fields(self.state.rtde(), outputs, OUTPUT_TYPES)
                    await send(DATA, bytes([out_id]) + data)
                await asyncio.sleep(1 / max(1., frequency))

        sender = asyncio.create_task(publish())
        def report_sender_failure(task):
            if not task.cancelled():
                exc = task.exception()
                if exc is not None:
                    event("RTDE", "Streaming publisher failed: %s", exc, level=logging.ERROR)
                    writer.close()
        sender.add_done_callback(report_sender_failure)
        try:
            while True:
                head = await reader.readexactly(3)
                size, kind = struct.unpack(">HB", head)
                if size < 3 or size > 8192:
                    raise ValueError("Invalid RTDE frame size %d" % size)
                body = await reader.readexactly(size - 3)
                if kind == REQUEST_PROTOCOL_VERSION:
                    version = struct.unpack(">H", body)[0]
                    await send(kind, bytes([1 if version == 2 else 0]))
                elif kind == GET_URCONTROL_VERSION:
                    await send(kind, struct.pack(">4I", 5, 15, 0, 0))
                elif kind == SETUP_OUTPUTS:
                    frequency = struct.unpack(">d", body[:8])[0]
                    frequency = min(max(frequency, 1.), 125.)
                    names = body[8:].decode("ascii").split(",")
                    valid = all(n in OUTPUT_TYPES for n in names)
                    outputs = names if valid else []
                    event("RTDE", "OUTPUTS %s @ %.1f Hz", names, frequency)
                    await send(kind, bytes([out_id if valid else 0]) +
                               ",".join(OUTPUT_TYPES[n] if n in OUTPUT_TYPES else "NOT_FOUND" for n in names).encode("ascii"))
                elif kind == SETUP_INPUTS:
                    names = body.decode("ascii").split(",")
                    valid = all(n in INPUT_TYPES for n in names)
                    inputs = names if valid else []
                    event("RTDE", "INPUTS %s", names)
                    await send(kind, bytes([in_id if valid else 0]) +
                               ",".join(INPUT_TYPES[n] if n in INPUT_TYPES else "NOT_FOUND" for n in names).encode("ascii"))
                elif kind == START:
                    streaming = True
                    event("RTDE", "STREAMING START")
                    await send(kind, b"\x01")
                elif kind == PAUSE:
                    streaming = False
                    event("RTDE", "STREAMING PAUSE")
                    await send(kind, b"\x01")
                elif kind == DATA and body:
                    if body[0] != in_id or not inputs:
                        continue
                    try:
                        values = read_fields(body[1:], inputs, INPUT_TYPES)
                        if values.get("speed_slider_mask", 0) & 1:
                            self.state.speed_fraction = max(0., min(1., values["speed_slider_fraction"]))
                        mask = values.get("standard_digital_output_mask", 0)
                        vals = values.get("standard_digital_output", 0)
                        for i in range(8):
                            if mask & (1 << i):
                                self.state.outputs[i] = bool(vals & (1 << i))
                    except ValueError as ex:
                        LOG.warning("%s", ex)
                else:
                    LOG.debug("Ignored RTDE packet type %s", kind)
        except asyncio.IncompleteReadError as exc:
            if exc.partial:
                event("RTDE", "Client closed mid-packet: received %d of %d bytes", len(exc.partial), exc.expected, level=logging.WARNING)
            else:
                event("RTDE", "Client closed TCP connection (EOF)")
        except (ConnectionError, OSError) as exc:
            event("RTDE", "Client socket error: %s", exc, level=logging.WARNING)
        except Exception as exc:
            event("RTDE", "Protocol / socket error: %s", exc, level=logging.ERROR)
            LOG.debug("RTDE traceback", exc_info=True)
        finally:
            self.sessions["RTDE"] -= 1
            sender.cancel()
            await asyncio.gather(sender, return_exceptions=True)
            writer.close()
            await writer.wait_closed()
            event("RTDE", "DISCONNECT")


async def main():
    cfg = yaml.safe_load((Path(__file__).parent / "config.yaml").read_text())
    handler = logging.StreamHandler()
    handler.setFormatter(PrettyFormatter())
    LOG.addHandler(handler)
    LOG.setLevel(getattr(logging, str(cfg.get("log_level", "INFO")).upper(), logging.INFO))
    LOG.propagate = False
    meca_logger = logging.getLogger("meca_ads")
    meca_logger.addHandler(handler)
    meca_logger.setLevel(LOG.level)
    meca_logger.propagate = False
    ur_cfg = cfg.get("ur5e", {})
    ur_enabled = bool(ur_cfg.get("enabled", True))
    # Keep the historic top-level UR settings as defaults for older configs.
    ur_settings = dict(cfg)
    ur_settings.update({key: value for key, value in ur_cfg.items() if key != "enabled"})
    sim = Simulator(ur_settings) if ur_enabled else None
    tasks = []
    if ur_enabled:
        tasks.extend([asyncio.create_task(sim.sample()),
                      asyncio.create_task(sim.connection_manager()),
                      asyncio.create_task(sim.status_panel())])
        event("UR", "UR5e simulation enabled (%s)", ur_settings["robot_name"])
    else:
        event("UR", "UR5e simulation disabled; no UR sockets or RoboDK connection")
    tool_cfg = cfg.get("tool_ads", {})
    runtime_cfg = cfg.get("runtime_ads", {})
    if tool_cfg.get("enabled", False) and runtime_cfg.get("enabled", False):
        raise ValueError("Choose only one tool feedback ADS bridge")
    if ur_enabled and tool_cfg.get("enabled", False):
        from tool_ads import ToolAdsBridge
        tasks.append(asyncio.create_task(ToolAdsBridge(sim, tool_cfg).run()))
    if ur_enabled and runtime_cfg.get("enabled", False):
        from runtime_ads import RuntimeAdsBridge
        tasks.append(asyncio.create_task(RuntimeAdsBridge(sim, runtime_cfg).run()))
    meca_cfg = cfg.get("meca_ads", {})
    if meca_cfg.get("enabled", False):
        # A separate RoboDK client and ADS socket for MECA_SIM.  Import only
        # when enabled, so UR simulation does not require pyads.
        from meca_ads import MecaAdsSimulator
        meca = MecaAdsSimulator(
            ams_net_id=meca_cfg["ams_net_id"],
            ads_port=int(meca_cfg.get("ads_port", 851)),
            plc_ip=meca_cfg.get("plc_ip", "127.0.0.1"),
            prefix=meca_cfg.get("plc_symbol_prefix", "MAIN.MECA_SIM.MECA_COMM"),
            robot_name=meca_cfg.get("robot_name", "MECA_SIM"),
            poll_seconds=float(meca_cfg.get("poll_seconds", 0.05)),
            reference_frame_name=meca_cfg.get("reference_frame_name", "MECA_SIM"),
            fifo_capacity=meca_cfg.get("fifo_capacity"),
        )
        meca_task = asyncio.create_task(meca.run(), name="MECA_SIM ADS bridge")
        def report_meca_exit(task):
            if task.cancelled():
                return
            exc = task.exception()
            if exc is not None:
                event("MECA", "Meca bridge stopped unexpectedly: %s", exc,
                      level=logging.ERROR)
            else:
                event("MECA", "Meca bridge exited unexpectedly", level=logging.WARNING)
        meca_task.add_done_callback(report_meca_exit)
        tasks.append(meca_task)
        event("MECA", "Starting RoboDK/ADS bridge for %s", meca.robot_name)
    if cfg.get("frame_ads", {}).get("enabled", False):
        from frame_ads import run as run_frames
        tasks.append(asyncio.create_task(run_frames(cfg["frame_ads"])))
    listeners = []
    if ur_enabled:
        listeners = await asyncio.gather(
            asyncio.start_server(sim.dashboard, ur_settings["listen_host"], ur_settings["dashboard_port"]),
            asyncio.start_server(sim.script, ur_settings["listen_host"], ur_settings["script_port"]),
            asyncio.start_server(sim.rtde, ur_settings["listen_host"], ur_settings["rtde_port"]),
        )
        for listener in listeners:
            LOG.info("Listening: %s", listener.sockets[0].getsockname())
    if not tasks and not listeners:
        event("SYSTEM", "All robot simulations disabled; standing by (Ctrl+C to exit)")
    try:
        # Disabled robots require no RoboDK connection and no open network ports.
        # A no-op configuration is valid and remains alive until interrupted.
        if listeners or tasks:
            await asyncio.gather(*(s.serve_forever() for s in listeners), *tasks)
        else:
            await asyncio.Event().wait()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for listener in listeners:
            listener.close()
            await listener.wait_closed()


if __name__ == "__main__":
    asyncio.run(main())
