"""Tests for taught joint references without a live robot or PLC."""
import unittest
from point_store import Point, dumps, loads, HEADER_V1
from meca_ads import meca_configuration
from sim import parse_script


class JointReferenceTests(unittest.TestCase):
    def test_point_roundtrip(self):
        p = Point(1, "P", 3, (100., 20., 30., .1, .2, .3))
        self.assertEqual(loads(dumps([p])), [p])

    def test_v2_point_store_requires_explicit_migration_of_joint_references(self):
        p = Point(1, "P", 3, (100., 20., 30., .1, .2, .3),
                  joints=(.1, -.2, .3, .4, -.5, 6.))
        with self.assertRaisesRegex(ValueError, 'explicit migration required'):
            dumps([p], schema="mm_rad_v1")

    def test_legacy_point_has_no_reference(self):
        text = ";".join(HEADER_V1) + "\n1;P;POSE_3D;0;1;2;3;0;0;0;mm_rad_v1\n"
        p = loads(text)[0]
        self.assertIsNone(p.joints)
        self.assertIsNone(loads(dumps([p]))[0].joints)

    def test_invalid_reference(self):
        p = Point(1, "P", 0, (1., 2., 3., 0., 0., 0.), joints=(0., 0., 0., 0., 0., float("nan")))
        with self.assertRaises(ValueError):
            dumps([p], schema="mm_rad_v1")

    def test_meca_configuration(self):
        self.assertEqual(meca_configuration([0, 0, 0, 0, 30, 0]), (1, 1, 1))
        self.assertEqual(meca_configuration([0, -70, -100, 0, -30, 0]), (-1, -1, -1))
        self.assertIsNone(meca_configuration([0, 0, 0, 0, 0, 0]))

    def test_urscript_qnear_parsing(self):
        script = """def plc_ba():
  write_output_integer_register(24,1234)
  write_output_integer_register(25,1)
  target_pose = p[0.1,0.2,0.3,0,0,0]
  q_near = [0,-1,2,0,0,0]
  if get_inverse_kin_has_solution(target_pose,q_near):
    q_target = get_inverse_kin(target_pose,q_near)
    movej(q_target,a=0.2,v=0.1)
  end
end
"""
        cmd = parse_script(script)
        self.assertEqual(cmd["op"], "movej")
        self.assertEqual(cmd["id"], 1234)
        self.assertEqual(cmd["target"], ("pose_qnear", [.1,.2,.3,0.,0.,0.], [0.,-1.,2.,0.,0.,0.]))
        self.assertEqual(cmd["velocity"], .1)
        self.assertEqual(cmd["acceleration"], .2)


if __name__ == "__main__":
    unittest.main()
