"""Offline checks of the actual CSV codec and RoboDK scan invalidation."""
import math
import tempfile
import types
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from point_store import Point, HEADER_V2, loads, dumps, atomic_write


class PointStoreTests(unittest.TestCase):
    def setUp(self):
        self.point = Point(1, 'Teach', 0, (1.25, -2.5, 3.0, .1, .2, .3))

    def test_roundtrip_all_modes_and_multiple_turns(self):
        for mode in range(3):
            for joints in ((0.0,) * 6, (8 * math.pi, -9 * math.pi, .1, .2, .3, .4)):
                with self.subTest(mode=mode, joints=joints):
                    p = replace(self.point, joints=joints, joint_mode=mode)
                    self.assertEqual(loads(dumps([p], schema='mm_rad_v3')), [p])

    def test_unavailable_roundtrip(self):
        self.assertEqual(loads(dumps([self.point], schema='mm_rad_v3')), [self.point])

    def test_old_files_default_to_unavailable_and_automatic(self):
        self.assertEqual(loads(dumps([self.point])), [self.point])
        legacy = 'id;name;pose_kind;frame_id;x;y;z;rx;ry;rz\n1;Teach;POSE_3D;0;.001;0;0;0;0;0\n'
        p = loads(legacy)[0]
        self.assertEqual(p.pose[0], 1.0)
        self.assertIsNone(p.joints)
        self.assertEqual(p.joint_mode, 0)

    def test_v2_joint_file_without_mode(self):
        text = ';'.join(HEADER_V2) + '\n1;Teach;POSE_3D;0;0;0;0;0;0;0;mm_rad_v2;1;0;0;0;0;0;0\n'
        p = loads(text)[0]
        self.assertEqual(p.joints, (0.0,) * 6)
        self.assertEqual(p.joint_mode, 0)

    def test_no_silent_loss_to_current_plc_format(self):
        p = replace(self.point, joints=(0.0,) * 6)
        with self.assertRaisesRegex(ValueError, 'migration'):
            dumps([p], schema="mm_rad_v1")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'points.txt'
            path.write_text('unchanged')
            with self.assertRaises(ValueError):
                atomic_write(path, [replace(p, joint_mode=3)])
            self.assertEqual(path.read_text(), 'unchanged')

    def test_invalid_data(self):
        for mode in (-1, 3, True, 1.0):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                dumps([replace(self.point, joint_mode=mode)], schema='mm_rad_v3')
        for mode in (1, 2):
            with self.assertRaisesRegex(ValueError, 'requires valid'):
                dumps([replace(self.point, joint_mode=mode)], schema='mm_rad_v3')
        for values in ((1.0,) * 5, (math.nan,) * 6, (math.inf,) * 6):
            with self.assertRaises(ValueError):
                dumps([replace(self.point, joints=values)], schema='mm_rad_v3')

    def test_corrupt_rows_are_rejected(self):
        text = dumps([replace(self.point, joints=(0.0,) * 6)], schema='mm_rad_v3')
        lines = text.splitlines()
        row = lines[1].split(';')
        for index, bad in ((10, 'mm_rad_v2'), (11, 'true'), (12, 'nan'), (12, 'inf'), (18, '3'), (18, '1.0')):
            damaged = row.copy()
            damaged[index] = bad
            with self.subTest(index=index, bad=bad), self.assertRaises(ValueError):
                loads(lines[0] + '\n' + ';'.join(damaged))
        with self.assertRaises(ValueError):
            loads(lines[0] + '\n' + ';'.join(row[:-1]))
        with self.assertRaises(ValueError):
            loads(lines[0] + '\n' + lines[1] + '\n' + ';'.join(row[:-1]))


class PointSyncTests(unittest.TestCase):
    def test_scan_invalidates_changed_measurement_pair(self):
        # No RoboDK runtime or robot connection: exercise scan with a matrix stub.
        robomath = types.ModuleType('robodk.robomath')
        robomath.invH = lambda x: x
        robodk = types.ModuleType('robodk')
        robodk.robomath = robomath
        with patch.dict(sys.modules, {'robodk': robodk, 'robodk.robomath': robomath}):
            from point_sync import PointSync
            class Matrix:
                def __mul__(self, other): return other
            target = types.SimpleNamespace(isJointTarget=lambda: False, PoseAbs=lambda: Matrix())
            sync = PointSync.__new__(PointSync)
            sync.point_file = Path(__file__)
            sync.robot = types.SimpleNamespace(PoseAbs=lambda: Matrix())
            sync.targets = lambda: {1: ('Teach', target)}
            sync.target_ref = lambda target: 0
            pose = (1., 2., 3., .1, .2, .3)
            old = Point(1, 'Teach', 0, pose, joints=(0.,) * 6, joint_mode=1)
            with patch('point_sync.read', return_value=[old]), patch('point_sync.mat_to_plc_pose', return_value=pose):
                self.assertEqual(sync.scan(), [old])
            with patch('point_sync.read', return_value=[old]), patch('point_sync.mat_to_plc_pose', return_value=(2., *pose[1:])):
                result = sync.scan()[0]
                self.assertIsNone(result.joints)
                self.assertEqual(result.joint_mode, 0)
            with patch('point_sync.read', return_value=[replace(old, ref_frame=1)]), patch('point_sync.mat_to_plc_pose', return_value=pose):
                self.assertIsNone(sync.scan()[0].joints)


if __name__ == '__main__':
    unittest.main()
