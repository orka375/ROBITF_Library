"""Offline regression checks for the native UR command envelope."""
import sys
import types
import unittest
from unittest.mock import Mock, patch

from sim import Robo, Simulator, State, parse_script, encode_fields, OUTPUT_TYPES, packet, DATA


class FakePose:
    def __init__(self, name):
        self.name = name

    def __mul__(self, other):
        return FakePose(f"{self.name}*{other.name}")

    def __eq__(self, other):
        return isinstance(other, FakePose) and self.name == other.name

    def __repr__(self):
        return self.name


class FakeItem:
    item = 1

    def __init__(self):
        self.frame = FakePose("station-frame")
        self.pose = FakePose("active-frame-tcp")
        self.frame_updates = []
        self.moves = []
        self.tool = types.SimpleNamespace(
            item=2, Name=lambda: "PLC_GenericTool",
            Parent=lambda: types.SimpleNamespace(item=self.item),
        )

    def Valid(self):
        return True

    def PoseFrame(self):
        return self.frame

    def setPoseFrame(self, pose):
        self.frame_updates.append(pose)

    def setPoseTool(self, tool):
        self.tool = tool

    def Joints(self):
        return types.SimpleNamespace(list=lambda: [0.0] * 6)

    def Pose(self):
        return self.pose

    def Busy(self):
        return False

    def setSpeed(self, *_args):
        pass

    def MoveJ(self, target, blocking=False):
        self.moves.append(("MoveJ", target, blocking))


class FakeRoboDK:
    def __init__(self, item):
        self.item = item

    def setRunMode(self, _mode):
        pass

    def setSimulationSpeed(self, _speed):
        pass

    def Item(self, _name, _type):
        return self.item

    def ItemList(self, _type):
        return [self.item.tool]


class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    def test_generic_tool_creation_preserves_tcp_and_reuse_is_robot_scoped(self):
        from robodk_tool import get_sim_tool

        api, robot = Mock(), Mock()
        robot.item = 10
        other_tool = Mock()
        other_tool.Name.return_value = "PLC_GenericTool"
        other_tool.Parent.return_value.item = 20
        api.ItemList.return_value = [other_tool]
        tool = get_sim_tool(api, robot)
        robot.AddTool.assert_called_once_with(robot.PoseTool.return_value, "PLC_GenericTool")
        tool.Name.return_value = "PLC_GenericTool"
        tool.Parent.return_value.item = robot.item
        api.ItemList.return_value = [other_tool, tool]
        self.assertIs(get_sim_tool(api, robot), tool)
        self.assertEqual(robot.AddTool.call_count, 1)

    def test_ur_tcp_command_updates_tool_item_and_active_tcp(self):
        from robodk.robomath import Pose_2_UR, eye
        from plc_pose import plc_pose_to_mat

        robot = object.__new__(Robo)
        robot.item, robot.sim_tool = Mock(), Mock()
        expected = plc_pose_to_mat((12, -20, 170, 0.2, -0.3, 0.4))
        for active, pose in ((True, expected), (False, eye(4)), (True, expected)):
            native = Pose_2_UR(pose)
            native[:3] = [v / 1000 for v in native[:3]]
            command = parse_script("set_tcp(p[%s])" % ",".join(map(str, native)))
            robot.set_tcp(command["target"])
            actual = robot.sim_tool.setPoseTool.call_args.args[0]
            for row in range(4):
                for col in range(4):
                    self.assertAlmostEqual(actual[row, col], pose[row, col], places=9)
            robot.sim_tool.setVisible.assert_called_with(active)
            selected = robot.item.setPoseTool.call_args.args[0]
            if active:
                self.assertIs(selected, robot.sim_tool)
            else:
                self.assertIs(selected, actual)
        robot.sim_tool.setPose.assert_not_called()
        robot.sim_tool.Scale.assert_not_called()
        robot.item.setPoseFrame.assert_not_called()
        robot.item.setJoints.assert_not_called()

    def test_robot_startup_and_snapshot_preserve_active_frame(self):
        item = FakeItem()
        robolink = types.ModuleType("robodk.robolink")
        robolink.Robolink = lambda: FakeRoboDK(item)
        robolink.ITEM_TYPE_ROBOT = 1
        robolink.ITEM_TYPE_TOOL = 2
        robolink.RUNMODE_SIMULATE = 3
        robomath = types.ModuleType("robodk.robomath")
        robomath.eye = lambda _size: FakePose("identity")
        robomath.Pose_2_UR = lambda pose: (
            [1000.0, 2000.0, 3000.0, 0.1, 0.2, 0.3]
            if pose.name == "station-frame*active-frame-tcp" else
            (_ for _ in ()).throw(AssertionError(f"Unexpected pose: {pose}"))
        )
        robodk = types.ModuleType("robodk")
        robodk.robolink = robolink
        robodk.robomath = robomath

        with patch.dict(sys.modules, {
            "robodk": robodk,
            "robodk.robolink": robolink,
            "robodk.robomath": robomath,
        }):
            robot = Robo("UR_SIM", 1.0)
            _, tcp, _ = robot.snapshot()

        self.assertEqual(item.frame_updates, [])
        self.assertEqual(tcp, [1.0, 2.0, 3.0, 0.1, 0.2, 0.3])

    def test_cartesian_motion_preserves_active_frame(self):
        item = FakeItem()
        robot = object.__new__(Robo)
        robot.item = item
        robomath = types.ModuleType("robodk.robomath")
        robomath.invH = lambda pose: FakePose(f"inverse({pose.name})")
        robomath.UR_2_Pose = lambda _values: FakePose("base-target")
        robodk = types.ModuleType("robodk")
        robodk.robomath = robomath

        with patch.dict(sys.modules, {
            "robodk": robodk,
            "robodk.robomath": robomath,
        }):
            robot.motion("movej", ("pose", [0.0] * 6), 1.0, 1.0)

        self.assertEqual(item.frame_updates, [])
        self.assertEqual(
            item.moves,
            [("MoveJ", FakePose("inverse(station-frame)*base-target"), False)],
        )

    async def test_read_di(self):
        sim = Simulator({"digital_inputs": {3: True}})
        script = "write_output_integer_register(24,42)\nwrite_output_integer_register(25,5)\nif get_standard_digital_in(3):\nend"
        await sim.work(parse_script(script))
        self.assertEqual((sim.state.cmd_id, sim.state.cmd_status, sim.state.cmd_result), (42, 3, 1))

    async def test_gimatic_tool_output_grips_and_releases_without_touching_cmd_state(self):
        class FakeGripRobot:
            def __init__(self):
                self.calls = []

            def grip_nearest(self, tol, keyword):
                self.calls.append(("grip", tol, keyword))
                return "Part_1"

            def release_held(self):
                self.calls.append(("release",))
                return "Part_1"

        sim = Simulator({"tool_gripper": {"output": 0, "grip_level": False}})
        sim.robot = FakeGripRobot()
        sim.state.cmd_id, sim.state.cmd_status = 7, 3
        config = parse_script("def plc_gripper_config():\n  set_tool_voltage(24)\n"
                              "  set_tool_digital_output_mode(0,1)\nend\n")
        grip = parse_script("def plc_grip():\n  set_tool_digital_out(0,False)\nend\n")
        release = parse_script("def plc_grip():\n  set_tool_digital_out(0,True)\nend\n")
        self.assertEqual(config["op"], "tool_config")
        for cmd in (config, grip, release):
            await sim.tool_io(cmd)
        self.assertEqual(sim.robot.calls, [("grip", 20.0, "Part_"), ("release",)])
        self.assertEqual((sim.state.cmd_id, sim.state.cmd_status), (7, 3))
        self.assertTrue(sim.state.tool_outputs[0])

    async def test_offline_stop_not_acknowledged(self):
        sim = Simulator({})
        self.assertFalse(await sim.execute({"op": "stop"}))

    def test_packet_length_and_frozen_timestamp(self):
        s = State()
        self.assertEqual(len(packet(DATA, bytes([1]) + encode_fields(s.rtde(), list(OUTPUT_TYPES), OUTPUT_TYPES))), 236)
        self.assertEqual(s.rtde()["timestamp"], 0)
