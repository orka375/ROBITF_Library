"""RoboDK bridge for PLC bistable gripper and a user-driven sensor pen.

PLC GRIPPER_BISTABLE_PLC owns bOut and SET_T.bGripLevel. The bridge reads
bOut as the output command, not the obsolete GRIPPER_SIM handshake.
The sensor pen's bInput is deliberately never written by the bridge.
"""
import asyncio
import logging
import math

LOG = logging.getLogger("ur_robodk")


class ToolAdsBridge:
    def __init__(self, simulator, cfg):
        self.sim = simulator
        self.cfg = cfg
        self.prefix = cfg.get("plc_symbol_prefix", "MAIN.TOOL_UR_SIM")
        self.pen_prefix = cfg.get("pen_symbol_prefix", "MAIN.TOOL_SIM_PEN")
        self.connection = None
        self.robot_identity = None
        self.last_tcp = None
        self.last_selection = None
        self.last_grip = None

    async def read(self, symbol):
        return await asyncio.to_thread(self.connection.read_by_name, symbol)

    async def poll(self):
        robot_id = id(self.sim.robot)
        if robot_id != self.robot_identity:
            self.robot_identity = robot_id
            self.last_tcp = None
            self.last_selection = None
            self.last_grip = None

        gripper_active = bool(await self.read(self.prefix + ".bToolActive"))
        # Both current PLC tool FBs publish their mounting state.
        pen_active = bool(await self.read(self.pen_prefix + ".bToolActive"))
        if gripper_active and pen_active:
            LOG.warning("TOOL | Both gripper and pen report mounted; ignoring ambiguous state")
            return
        selected = "gripper" if gripper_active else ("pen" if pen_active else None)
        if selected != self.last_selection:
            if self.last_selection == "gripper" and selected != "gripper":
                try:
                    await self.sim.call_robot("release_held")
                except Exception as exc:
                    LOG.warning("TOOL | release on gripper unmount failed: %s", exc)
            self.last_selection = selected
            self.last_tcp = None
            self.last_grip = None

        if selected:
            prefix = self.prefix if selected == "gripper" else self.pen_prefix
            names = ("x", "y", "z", "roll", "pitch", "yaw")
            pose = tuple(float(await self.read(prefix + ".SET_T.TCPOffset." + n)) for n in names)
            if not all(math.isfinite(x) for x in pose):
                raise ValueError("Non-finite PLC tool TCP offset")
        else:
            pose = (0.0,) * 6
        if pose != self.last_tcp:
            # URScript SetTCP is the authoritative TCP writer. ADS observes
            # mounting/offsets only; it must not race the native command.
            self.last_tcp = pose
            LOG.info("TOOL | mounted=%s expected TCP(mm/rad)=%s", selected, pose)

        if selected != "gripper":
            return

        # The PLC sets bOut in Grip/Release. Do not write it back over ADS:
        # it is a PLC OUTPUT and must have one owner, the tool FB.
        output = bool(await self.read(self.prefix + ".bOut"))
        grip_level = bool(await self.read(self.prefix + ".SET_T.bGripLevel"))
        gripped = output == grip_level
        if gripped == self.last_grip:
            return
        if gripped:
            try:
                name = await self.sim.call_robot(
                    "grip_nearest",
                    float(self.cfg.get("pickup_tolerance_mm", 20.0)),
                    str(self.cfg.get("workpiece_keyword", "Part_")))
                LOG.info("TOOL | grip bOut=%s attached %s", output, name)
            except Exception as exc:
                LOG.warning("TOOL | grip attempt failed: %s", exc)
                return  # Retry while PLC output requests gripping.
        else:
            try:
                name = await self.sim.call_robot("release_held")
                LOG.info("TOOL | release bOut=%s detached %s", output, name)
            except Exception as exc:
                LOG.warning("TOOL | release failed: %s", exc)
                return
        self.last_grip = gripped

    async def run(self):
        try:
            import pyads
        except ImportError as exc:
            LOG.error("TOOL | pyads required: %s", exc)
            return
        interval = max(0.02, float(self.cfg.get("poll_seconds", 0.05)))
        while True:
            try:
                self.connection = pyads.Connection(
                    self.cfg["ams_net_id"], int(self.cfg.get("ads_port", 851)),
                    self.cfg.get("plc_ip", "127.0.0.1"))
                await asyncio.to_thread(self.connection.open)
                LOG.info("TOOL | ADS connected gripper=%s pen=%s", self.prefix, self.pen_prefix)
                self.robot_identity = None
                self.last_selection = None
                self.last_tcp = None
                self.last_grip = None
                while True:
                    if self.sim.robot is not None:
                        await self.poll()
                    await asyncio.sleep(interval)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                LOG.warning("TOOL | ADS bridge unavailable: %s", exc)
                await asyncio.sleep(2)
            finally:
                if self.connection is not None:
                    try:
                        await asyncio.to_thread(self.connection.close)
                    except Exception:
                        pass
                self.connection = None
