"""Opt-in ADS feedback publisher for an isolated V2 simulation runtime.

Never connect this bridge to commissioned hardware. The PLC/application owns
all requests, permissions, safety inputs and the communication watchdog.
"""
from __future__ import annotations

import asyncio
import logging
import re
import time

LOG = logging.getLogger("runtime_ads")
FEEDBACK_FIELDS = (
    "bGripperFeedbackValid", "bGripFeedback", "bReleaseFeedback",
    "bActuatorStopped", "bObjectEvidenceValid", "bObjectConfirmed",
)


class RuntimeAdsBridge:
    """Publish only V2 simulated gripper and object evidence via ADS."""

    def __init__(self, simulator, cfg):
        if cfg.get("simulation_only") is not True:
            raise ValueError("ADS feedback requires simulation_only: true on an isolated PLC")
        self.sim = simulator
        self.cfg = cfg
        self.prefix = cfg.get("runtime_symbol_prefix", "GVL_RUNTIME")
        if not re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*", self.prefix):
            raise ValueError("Invalid runtime_symbol_prefix")
        self.interval = max(.02, float(cfg.get("poll_seconds", .05)))
        self.max_age = float(cfg.get("feedback_max_age_seconds", .5))
        if self.max_age <= self.interval:
            raise ValueError("feedback_max_age_seconds must exceed poll_seconds")
        self.connection = None

    def snapshot(self):
        s = self.sim.state
        age = time.monotonic() - s.epoch - s.feedback_timestamp
        fresh = (s.robodk_connected and s.feedback_timestamp > 0
                 and 0 <= age <= self.max_age)
        valid = fresh and s.gripper_feedback_valid
        object_valid = fresh and s.object_evidence_valid
        return {
            "bGripperFeedbackValid": valid,
            "bGripFeedback": valid and s.gripper_stopped and s.gripper_closed,
            "bReleaseFeedback": valid and s.gripper_stopped and not s.gripper_closed,
            "bActuatorStopped": valid and s.gripper_stopped,
            "bObjectEvidenceValid": object_valid,
            "bObjectConfirmed": object_valid and s.object_attached,
        }

    def write_feedback(self, values):
        if set(values) != set(FEEDBACK_FIELDS):
            raise ValueError("Only the defined V2 feedback fields may be written")
        data = {self.prefix + "." + name: bool(value) for name, value in values.items()}
        if not self.cfg.get("publish_gripper_feedback_valid", True):
            data.pop(self.prefix + ".bGripperFeedbackValid")
        result = self.connection.write_list_by_name(data)
        failed = {name: code for name, code in result.items() if code != "no error"}
        if failed:
            raise RuntimeError("ADS feedback write failed: " + str(failed))

    async def invalidate(self):
        if self.connection is not None:
            try:
                await asyncio.to_thread(self.write_feedback, dict.fromkeys(FEEDBACK_FIELDS, False))
            except Exception as exc:
                LOG.warning("ADS invalidation unavailable; PLC watchdog required: %s", exc)

    async def run(self):
        import pyads
        while True:
            try:
                self.connection = pyads.Connection(
                    self.cfg["ams_net_id"], int(self.cfg.get("ads_port", 851)),
                    self.cfg.get("plc_ip", "127.0.0.1"))
                await asyncio.to_thread(self.connection.open)
                await self.invalidate()
                while True:
                    await asyncio.to_thread(self.write_feedback, self.snapshot())
                    await asyncio.sleep(self.interval)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                LOG.warning("V2 simulation feedback unavailable: %s", exc)
            finally:
                await self.invalidate()
                if self.connection is not None:
                    try:
                        await asyncio.to_thread(self.connection.close)
                    except Exception as exc:
                        LOG.warning("ADS close failed: %s", exc)
                    finally:
                        self.connection = None
            await asyncio.sleep(2)
