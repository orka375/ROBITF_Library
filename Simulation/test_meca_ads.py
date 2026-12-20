"""Checkpoint handshake tests without ADS or RoboDK connections."""
import asyncio
import unittest
from unittest.mock import Mock

from meca_ads import (
    MecaAdsSimulator, MOVE_JOINTS, SET_CHECKPOINT, SET_TRF,
    is_new_sequence_id, mat_to_meca_native,
)


class CheckpointTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.sim = MecaAdsSimulator("test")
        self.sim.activated = self.sim.homed = True

    async def asyncSetUp(self):
        await self.sim._command({"bOutSetPoint": False, "nOutMoveId": 0})

    def output(self, command, move_id, argument=0):
        return {
            "bOutSetPoint": True, "nOutMoveId": move_id,
            "nOutMotionCommand": command,
            **{f"rOutArgument{i}": argument if i == 1 else 0 for i in range(1, 7)},
        }

    async def start_motion(self, fail=False, move_id=1001):
        self.release = asyncio.Event()

        async def move(command, args):
            await self.release.wait()
            if fail:
                self.sim.failed_moves += 1
            self.sim.moving = False

        self.sim._move = move
        await self.sim._command(self.output(MOVE_JOINTS, move_id))

    async def test_set_trf_updates_tool_item_and_completes_checkpoint(self):
        from robodk.robomath import eye
        from plc_pose import plc_pose_to_mat

        self.sim.rdk, self.sim.robot = Mock(), Mock()
        self.sim.rdk.ItemList.return_value = []
        self.sim.robot.Busy.return_value = False
        tool = self.sim.robot.AddTool.return_value
        expected = plc_pose_to_mat((-20, -20, 25, 0.2, -0.3, 0.4))
        for index, pose in enumerate((expected, eye(4), expected), start=1):
            output = self.output(SET_TRF, 1000 + index)
            output.update({f"rOutArgument{i}": value
                           for i, value in enumerate(mat_to_meca_native(pose), start=1)})
            await self.sim._command(output)
            await self.sim.motion_task
            self.assertEqual(self.sim.failed_moves, 0)
            self.assertIs(self.sim.sim_tool, tool)
            actual = tool.setPoseTool.call_args.args[0]
            for row in range(4):
                for col in range(4):
                    self.assertAlmostEqual(actual[row, col], pose[row, col], places=9)
            tool.setVisible.assert_called_with(index != 2)
            selected = self.sim.robot.setPoseTool.call_args.args[0]
            self.assertIs(selected, actual if index == 2 else tool)
            await self.sim._command(self.output(SET_CHECKPOINT, index, index))
            self.sim._update_checkpoint()
            self.assertEqual(self.sim.checkpoint_reached, index)
        self.assertEqual(self.sim.robot.AddTool.call_count, 1)
        tool.setPose.assert_not_called()
        tool.Scale.assert_not_called()
        self.sim.robot.setPoseFrame.assert_not_called()
        self.sim.robot.setJoints.assert_not_called()

    async def test_dynamics_and_checkpoint_share_internal_ids(self):
        for move_id, command, value in [(1, 49, 0), (2, 8, 20), (3, 9, 50),
                                         (4, 11, 100), (5, 10, 30), (6, 12, 40)]:
            await self.sim._command(self.output(command, move_id, value))
            self.assertEqual(self.sim.last_move_id, move_id)
            self.assertIsNone(self.sim.motion_task)
        await self.start_motion()
        await self.sim._command(self.output(SET_CHECKPOINT, 7, 8))
        self.release.set()
        await self.sim.motion_task
        self.sim._update_checkpoint()
        self.assertEqual(self.sim.checkpoint_reached, 8)

    async def test_restart_does_not_execute_stale_high_setpoint(self):
        self.sim = MecaAdsSimulator("restarted")
        self.sim.activated = self.sim.homed = True
        await self.sim._command(self.output(MOVE_JOINTS, 1001))
        self.assertIsNone(self.sim.motion_task)
        self.assertEqual(self.sim.last_move_id, 0)
        # SetPoint alone is insufficient: require the whole idle handshake.
        await self.sim._command({"bOutSetPoint": False, "nOutMoveId": 1001})
        self.assertFalse(self.sim.session_armed)
        await self.sim._command({"bOutSetPoint": False, "nOutMoveId": 0})
        await self.start_motion()
        self.release.set()
        await self.sim.motion_task

    async def test_motion_not_replayed_after_checkpoint_or_ads_reconnect(self):
        await self.start_motion()
        original_task = self.sim.motion_task
        self.release.set()
        await original_task
        await self.sim._command(self.output(SET_CHECKPOINT, 1, 7))
        self.sim._update_checkpoint()
        # A dropped ADS connection retains both sequence watermarks.
        self.sim.plc = None
        await self.sim._command({"bOutSetPoint": False, "nOutMoveId": 0})
        for _ in range(20):
            await self.sim._command(self.output(MOVE_JOINTS, 1001))
        self.assertIs(self.sim.motion_task, original_task)
        self.assertEqual(self.sim.last_move_id, 1)

    async def test_older_request_rejected_after_newer_motion(self):
        await self.start_motion(move_id=1002)
        original_task = self.sim.motion_task
        self.release.set()
        await original_task
        await self.sim._command(self.output(MOVE_JOINTS, 1001))
        self.assertIs(self.sim.motion_task, original_task)
        self.assertEqual(self.sim.last_move_id, 1002)

    async def test_motion_and_checkpoint_ids_wrap_independently(self):
        self.sim.last_motion_move_id = 65534
        self.sim.last_checkpoint_move_id = 1000
        await self.start_motion()
        self.release.set()
        await self.sim.motion_task
        await self.sim._command(self.output(SET_CHECKPOINT, 1, 7))
        self.sim._update_checkpoint()
        self.assertEqual(self.sim.last_motion_move_id, 1001)
        self.assertEqual(self.sim.checkpoint_reached, 7)

    async def test_checkpoint_accepted_after_plc_restarts_internal_ids(self):
        # Trace: SetTRF 1019 acked, then SetCheckpoint MoveID 5 never echoed,
        # because an earlier sequence had left the internal watermark at 12.
        await self.sim._command(self.output(SET_CHECKPOINT, 12, 1))
        self.sim._update_checkpoint()
        await self.sim._command({"bOutSetPoint": False, "nOutMoveId": 0})
        await self.start_motion(move_id=1019)
        self.release.set()
        await self.sim.motion_task
        await self.sim._command(self.output(SET_CHECKPOINT, 5, 5))
        self.assertEqual(self.sim.last_move_id, 5)
        self.sim._update_checkpoint()
        self.assertEqual(self.sim.checkpoint_reached, 5)

    async def test_checkpoint_acknowledged_while_busy_and_reached_after_motion(self):
        await self.start_motion()
        checkpoint = self.output(SET_CHECKPOINT, 1, 7)
        await self.sim._command(checkpoint)
        self.assertEqual(self.sim.last_move_id, 1)
        self.sim._update_checkpoint()
        self.assertEqual(self.sim.checkpoint_reached, 0)
        self.release.set()
        await self.sim.motion_task
        self.sim._update_checkpoint()
        self.assertEqual(self.sim.checkpoint_reached, 7)
        await self.sim._command(checkpoint)
        self.assertEqual(self.sim.pending_checkpoint, 0)
        self.sim._update_checkpoint()
        self.assertEqual(self.sim.checkpoint_reached, 7)

    async def test_failed_motion_discards_checkpoint(self):
        await self.start_motion(fail=True)
        self.release.set()
        await self.sim.motion_task
        await self.sim._command(self.output(SET_CHECKPOINT, 1, 8))
        self.sim._update_checkpoint()
        self.assertEqual(self.sim.checkpoint_discarded, 8)
        self.assertEqual(self.sim.checkpoint_reached, 0)

    async def test_clear_cancels_motion_and_publishes_discarded_checkpoint(self):
        await self.start_motion()
        await self.sim._command(self.output(SET_CHECKPOINT, 1, 9))
        state = {}

        async def snapshot():
            pass

        async def robot_call(fn):
            fn()

        class Robot:
            def Stop(self):
                pass

        self.sim.robot = Robot()
        self.sim._snapshot = snapshot
        self.sim._robot_call = robot_call
        self.sim._write = state.update
        output = self.output(SET_CHECKPOINT, 1, 9)
        output.update({key: False for key in (
            "bOutDeactivate", "bOutActivate", "bOutHome", "bOutResetError",
            "bOutPause", "bOutResume")})
        output["bOutClearMove"] = True
        output.update({f"nOutDynamicType{i}": 0 for i in range(4)})
        await self.sim._cycle(output)
        self.assertTrue(self.sim.motion_task.cancelled())
        self.assertEqual(state["nInCheckpointDiscarded"], 9)
        self.assertEqual(state["nInCheckpointReached"], 0)
        self.assertTrue(state["bInCleared"])


class SequenceTests(unittest.TestCase):
    def test_serial_number_boundaries(self):
        for value, previous, expected in (
            (1001, 0, True), (0, 0, False), (1000, 0, False),
            (65535, 0, False), (1001, 1001, False),
            (1002, 1001, True), (1001, 1002, False),
            (1001, 65534, True), (65534, 1001, False),
            (33267, 1001, True), (33268, 1001, False),
        ):
            with self.subTest(value=value, previous=previous):
                self.assertEqual(is_new_sequence_id(value, previous, 1001, 65534), expected)


if __name__ == "__main__":
    unittest.main()
