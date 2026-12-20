"""Offline evaluation of the actual pure ST limit expressions and source contracts.

This is not a TwinCAT compiler or runtime test.
"""
import math
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[2] / 'TwinCAT Project1'


def evaluate_limits(values, low=-30., high=30., enabled=True):
    node = ET.parse(ROOT / 'COMMON/POUs/Geometry/F_ValidJointReference.TcPOU')
    code = node.findtext('./POU/Implementation/ST')
    result = False
    env = {'F_IsFinite': math.isfinite,
           'joints': NS(**dict(zip(('joint'+str(i) for i in range(1,7)), values))),
           'limits': NS(bEnforceJoints=enabled,
                        stJointMin=NS(**{'joint'+str(i): low for i in range(1,7)}),
                        stJointMax=NS(**{'joint'+str(i): high for i in range(1,7)}))}
    for statement in code.split(';'):
        if not statement.strip():
            continue
        lhs, expression = statement.split(':=', 1)
        assert lhs.strip() == 'F_ValidJointReference'
        expression = expression.replace('AND', 'and')
        env['F_ValidJointReference'] = result
        result = eval(expression.strip(), {'__builtins__': {}}, env)
    return result


class JointContractTests(unittest.TestCase):
    def test_actual_limit_expression_zero_and_multiple_turns(self):
        self.assertTrue(evaluate_limits([0.] * 6))
        self.assertTrue(evaluate_limits([8 * math.pi] * 6))
        self.assertTrue(evaluate_limits([-30., 30., 0., 0., 0., 0.]))

    def test_actual_limit_expression_rejects_every_bad_joint(self):
        for i in range(6):
            for value in (31., -31., math.nan, math.inf, -math.inf):
                q = [0.] * 6
                q[i] = value
                with self.subTest(joint=i, value=value):
                    self.assertFalse(evaluate_limits(q))

    def test_actual_limit_expression_requires_configured_finite_limits(self):
        for low, high, enabled in ((0., 0., True), (1., -1., True), (-math.inf, 30., True), (-30., math.inf, True), (-30., 30., False)):
            self.assertFalse(evaluate_limits([0.] * 6, low, high, enabled))

    def test_modified_plc_xml_and_control_flow_blocks_are_balanced(self):
        files = [ROOT / p for p in (
            'DEVICES/POUs/Motion/FB_D2_MotionDevice.TcPOU',
            'FEATURES/POUs/Points/FB_F2_PointManager.TcPOU',
            'ADAPTER/POUs/Robot/FB_A0_Transport_UR.TcPOU',
            'ADAPTER/POUs/Robot/FB_A5_Comm_UR.TcPOU')]
        for path in files:
            tree = ET.parse(path)
            for st in tree.findall('.//ST'):
                code = re.sub(r"'(?:\$'|[^'])*'|\(\*.*?\*\)|//[^\n]*", '', st.text or '', flags=re.S)
                for begin, end in (('IF','END_IF'), ('FOR','END_FOR'), ('CASE','END_CASE'), ('WHILE','END_WHILE')):
                    self.assertEqual(len(re.findall(r'\b'+begin+r'\b', code)), len(re.findall(r'\b'+end+r'\b', code)), (path.name, begin))

    def test_native_hint_keeps_cartesian_pose_and_correlated_error_branch(self):
        tree = ET.parse(ROOT / 'ADAPTER/POUs/Robot/FB_A0_Transport_UR.TcPOU')
        code = tree.findtext("./POU/Method[@Name='BuildScript']/Implementation/ST")
        self.assertIn("line := '  target_pose = p['", code)
        self.assertIn('get_inverse_kin(target_pose,qnear=q_near)', code)
        self.assertIn('get_inverse_kin_has_solution(target_pose,qnear=q_near)', code)
        self.assertIn('write_output_integer_register(26,4)', code)
        self.assertIn('write_output_integer_register(27,8001)', code)
        self.assertIn('movej(q_target,a=', code)

    def test_metadata_survives_tool_offset_copy(self):
        tree = ET.parse(ROOT / 'COMMON/POUs/Geometry/F_OffsetTargetTool.TcPOU')
        code = tree.findtext('./POU/Implementation/ST')
        self.assertIn('stTarget           := stBase;', code)
        self.assertIn('E_JointTargetMode.ExplicitJoints', code)


    def test_hmi_joint_controls_have_valid_json_and_unique_ids(self):
        import json
        hmi = ROOT.parents[1] / 'ROBITF_HMI/ROBHMI'
        for relative in ('Parameters/UC_PointEditor', 'Parameters/UC_MotionParameters', 'Features/Points/UC_PointManager'):
            path = hmi / 'UserControl' / (relative + '.usercontrol')
            text = path.read_text(encoding='utf-8-sig')
            ids = re.findall(r'<div\s+id="([^"]+)"', text)
            self.assertEqual(len(ids), len(set(ids)), relative)
            for match in re.finditer(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', text, re.S):
                json.loads(match[1])
            json.loads(path.with_suffix('.usercontrol.json').read_text(encoding='utf-8-sig'))

    def test_ads_cache_exposes_joint_payload_and_capture_identity(self):
        import json
        hmi = ROOT.parents[1] / 'ROBITF_HMI/ROBHMI'
        config = json.loads((hmi / 'Server/TcHmiSrv/TcHmiSrv.Config.default.json').read_text(encoding='utf-8-sig'))
        expected = {'ST_Target': 'eJointMode', 'ST_StoredPoint': 'bJointsValid',
                    'ST_MotionStatus': 'bJointFeedbackValid',
                    'ST_HMI_POINTMANAGER_C': 'nEditedPointId',
                    'ST_HMI_POINTMANAGER_S': 'nLastCaptureRequestId'}
        seen = set()
        def walk(value):
            if isinstance(value, dict):
                for key, item in value.items():
                    name = key.split('.')[-1]
                    if name in expected and isinstance(item, dict) and 'properties' in item:
                        self.assertIn(expected[name], item['properties'], key)
                        seen.add(name)
                    walk(item)
            elif isinstance(value, list):
                for item in value: walk(item)
        walk(config)
        self.assertEqual(seen, set(expected))

if __name__ == '__main__':
    unittest.main()
