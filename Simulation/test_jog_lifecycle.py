"""Real simulator sockets and Robo.motion; only the RoboDK station item is fake.

These checks do not replace running the compiled PLC against a simulation station.
"""
import asyncio
import math
import struct
import types
import unittest

from robodk.robomath import eye
from sim import (Robo, Simulator, DATA, OUTPUT_TYPES, REQUEST_PROTOCOL_VERSION,
                 SETUP_OUTPUTS, START, packet, read_fields)


class StationItem:
    def __init__(self):
        self.joints = [0.] * 6
        self.pose = eye(4)
        self.target = None
        self.moving = False
        self.moves = []
        self.speeds = []
        self.stops = 0

    def PoseFrame(self): return eye(4)
    def Pose(self): return self.pose
    def PoseTool(self): return eye(4)
    def Joints(self): return types.SimpleNamespace(list=lambda: self.joints[:])
    def Busy(self): return self.moving
    def setSpeed(self, *args): self.speeds.append(args)

    def MoveL(self, dest, blocking=False):
        self.moves.append(('MoveL', dest, blocking))
        self.target = ('pose', dest)
        self.moving = True

    def MoveJ(self, dest, blocking=False):
        self.moves.append(('MoveJ', dest, blocking))
        self.target = ('joints' if isinstance(dest, list) else 'pose', dest)
        self.moving = True

    def Stop(self):
        self.stops += 1
        self.moving = False

    def finish(self):
        kind, target = self.target
        if kind == 'joints': self.joints = target[:]
        else: self.pose = target
        self.moving = False


class JogLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.sim = Simulator({'rtde_hz': 100, 'sampling_hz': 100})
        self.item = StationItem()
        self.sim.robot = object.__new__(Robo)
        self.sim.robot.item = self.item
        self.sim.state.robodk_connected = True
        self.servers = []
        for handler in (self.sim.dashboard, self.sim.script, self.sim.rtde):
            self.servers.append(await asyncio.start_server(handler, '127.0.0.1', 0))
        self.writers = []
        self.dashboard_reader, self.dashboard_writer = await self.connect(0)
        self.assertIn(b'Universal Robots', await self.dashboard_reader.readline())
        self.sample = asyncio.create_task(self.sim.sample())

    async def asyncTearDown(self):
        self.sample.cancel()
        if self.sim.worker_task and not self.sim.worker_task.done():
            await self.sim.execute({'op': 'stop'})
            await self.sim.worker_task
        await asyncio.gather(self.sample, return_exceptions=True)
        for writer in self.writers:
            writer.close()
            await writer.wait_closed()
        for server in self.servers:
            server.close()
            await server.wait_closed()
        await asyncio.sleep(.02)

    async def connect(self, index):
        reader, writer = await asyncio.open_connection('127.0.0.1', self.servers[index].sockets[0].getsockname()[1])
        self.writers.append(writer)
        return reader, writer

    async def dashboard(self, command):
        self.dashboard_writer.write((command+'\n').encode())
        await self.dashboard_writer.drain()
        return (await asyncio.wait_for(self.dashboard_reader.readline(), 2)).decode().strip()

    async def until(self, condition):
        async with asyncio.timeout(3):
            while not condition(): await asyncio.sleep(.01)

    async def power_up(self):
        self.assertFalse(self.sim.state.powered)
        self.assertEqual(await self.dashboard('is in remote control'), 'true')
        self.assertEqual(await self.dashboard('power on'), 'Powering on')
        await self.until(lambda: self.sim.state.rtde()['robot_mode'] == 5)
        self.assertEqual(await self.dashboard('brake release'), 'Brake releasing')
        await self.until(lambda: self.sim.state.rtde()['robot_mode'] == 7)

    async def send_jog(self, token, opcode=0, values=None):
        values = values or [.1, .2, .3, 0., 0., 0.]
        op = 'movel' if opcode == 0 else 'movej'
        rep = '' if opcode == 1 else 'p'
        velocity, acceleration = (.025, .1) if opcode == 0 else (.1, .2)
        script = (f'def plc_ba():\n  write_output_integer_register(24,{token})\n'
                  f'  write_output_integer_register(25,{opcode})\n'
                  '  write_output_integer_register(26,2)\n'
                  f'  {op}({rep}{values},a={acceleration},v={velocity},res=0)\n'
                  '  write_output_integer_register(26,3)\nend\n')
        reader, writer = await self.connect(1)
        writer.write(script.encode('ascii'))
        await writer.drain()
        await asyncio.wait_for(reader.read(), 2)
        await self.until(lambda: self.sim.state.cmd_id == token)

    async def rtde_frame(self, reader):
        head = await asyncio.wait_for(reader.readexactly(3), 2)
        size, kind = struct.unpack('>HB', head)
        return kind, await reader.readexactly(size-3)

    async def rtde_client(self):
        reader, writer = await self.connect(2)
        for kind, body in [(REQUEST_PROTOCOL_VERSION, struct.pack('>H', 2)),
                           (SETUP_OUTPUTS, struct.pack('>d', 100.) + ','.join(OUTPUT_TYPES).encode()),
                           (START, b'')]:
            writer.write(packet(kind, body))
            await writer.drain()
            response_kind, _ = await self.rtde_frame(reader)
            self.assertEqual(response_kind, kind)
        return reader

    async def feedback(self, reader, token, status):
        async with asyncio.timeout(3):
            while True:
                kind, body = await self.rtde_frame(reader)
                if kind != DATA: continue
                data = read_fields(body[1:], list(OUTPUT_TYPES), OUTPUT_TYPES)
                if data['output_int_register_24'] == token and data['output_int_register_26'] == status:
                    return data

    async def test_cold_start_release_and_second_jog_over_script_dashboard_rtde(self):
        await self.power_up()
        rtde = await self.rtde_client()
        await self.send_jog(101)
        await self.until(lambda: self.item.moving)
        await self.feedback(rtde, 101, 2)
        self.assertEqual(await self.dashboard('stop'), 'Stopped')
        await self.feedback(rtde, 101, 4)
        self.assertFalse(self.item.moving)
        self.assertTrue(self.sim.worker_task.done())
        self.assertGreaterEqual(self.item.stops, 1)
        await self.send_jog(102, 1, [math.pi/18, 0., 0., 0., 0., 0.])
        await self.until(lambda: self.item.moving)
        self.item.finish()
        feedback = await self.feedback(rtde, 102, 3)
        self.assertEqual(feedback['output_int_register_25'], 1)
        self.assertEqual(feedback['runtime_state'], 1)
        self.assertEqual([move[0] for move in self.item.moves], ['MoveL', 'MoveJ'])
        self.assertAlmostEqual(self.item.moves[-1][1][0], 10.)
        self.assertEqual(self.item.speeds[0], (25., -1, 100., -1))

    async def test_all_25_direction_targets_reach_native_robodk_calls(self):
        await self.power_up()
        for direction in range(1, 26):
            with self.subTest(direction=direction):
                opcode = 0 if direction <= 6 else 1 if direction <= 24 and direction >= 13 else 2
                values = [.1, .2, .3, 0., 0., 0.] if opcode != 1 else [0.]*6
                if direction <= 24:
                    axis = (direction-1)//2 if direction <= 12 else (direction-13)//2
                    values[axis] += (1 if direction % 2 else -1) * (.01 if direction <= 6 else math.pi/18)
                await self.send_jog(200+direction, opcode, values)
                await self.until(lambda: self.item.moving)
                self.item.finish()
                await asyncio.wait_for(self.sim.worker_task, 2)
                self.assertEqual(self.sim.state.cmd_status, 3)
        self.assertEqual(sum(m[0] == 'MoveL' for m in self.item.moves), 6)
        self.assertEqual(sum(m[0] == 'MoveJ' for m in self.item.moves), 19)

    async def test_missing_brakes_and_safety_stop_prevent_motion(self):
        await self.dashboard('power on')
        await self.send_jog(301)
        await asyncio.wait_for(self.sim.worker_task, 2)
        self.assertEqual(self.sim.state.cmd_status, 4)
        self.assertEqual(self.item.moves, [])
        await self.dashboard('brake release')
        self.sim.state.safety_bits = 4
        await self.send_jog(302)
        await asyncio.wait_for(self.sim.worker_task, 2)
        self.assertEqual(self.sim.state.cmd_status, 4)
        self.assertEqual(self.item.moves, [])


if __name__ == '__main__':
    unittest.main()
