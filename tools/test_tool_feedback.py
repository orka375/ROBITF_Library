"""Evaluate the production ST Boolean expressions; no TwinCAT runtime required.

These checks cover feedback selection and adapter acknowledgement boundaries.
They do not replace a compiled PLC integration test.
"""
import itertools
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

PLC = Path(__file__).resolve().parents[1] / 'TwinCAT Project1'


def body(path, method):
    return ET.parse(PLC / path).find(
        f"./POU/Method[@Name='{method}']/Implementation/ST").text


GRIPPER = 'DEVICES/POUs/Tool/FB_D3_Gripper.TcPOU'


def boolean(expression, values):
    expression = re.sub(r'\b(AND|OR|NOT|TRUE|FALSE)\b',
                        lambda m: m[0].lower().capitalize()
                        if m[0] in ('TRUE', 'FALSE') else m[0].lower(), expression)
    expression = re.sub(r'\b[A-Za-z_]\w*(?:\.\w+)*(?:\(\))?',
                        lambda m: repr(values[m[0]]) if m[0] in values else m[0],
                        expression)
    expression = expression.replace('=', '==')
    return eval(' '.join(expression.split()), {'__builtins__': {}}, {})


def assignments(code, name):
    return re.findall(re.escape(name) + r'\s*:=\s*(.*?);', code, re.S)


class ToolFeedbackTests(unittest.TestCase):
    def test_skill_state_checks_only_installed_sensors(self):
        code = ET.parse(PLC / 'COMMON/POUs/Results/F_GripperStateMatches.TcPOU').find('./POU/Implementation/ST').text
        expression = assignments(code, 'F_GripperStateMatches')[0]
        for target, has_grip, has_release, grip, release, valid, ready, stopped in itertools.product((False, True), repeat=8):
            actual = boolean(expression, {'bExpectedGrip': target,
                'bHasGripFeedback': has_grip, 'bHasReleaseFeedback': has_release,
                'status.bGrip': grip, 'status.bRelease': release,
                'status.bValid': valid, 'status.bReady': ready, 'status.bStopped': stopped})
            expected = valid and ready and stopped and (not has_grip or grip == target) and (not has_release or release != target)
            self.assertEqual(actual, expected)

    def test_pick_object_evidence_depends_on_installed_part_sensor(self):
        expression = assignments(body('EXECUTION/POUs/Skills/FB_E4_PickAt.TcPOU', 'ObjectConfirmed'), 'ObjectConfirmed')[0]
        for required, sensor, valid, confirmed in itertools.product((False, True), repeat=4):
            self.assertEqual(boolean(expression, {'_requireObjectEvidence': required,
                '_gripperFeedback.HasPartFeedback()': sensor,
                'bObjectEvidenceValid': valid, 'bObjectConfirmed': confirmed}),
                not required or not sensor or (valid and confirmed))

    def test_place_drop_and_pickplace_require_part_evidence_only_when_available(self):
        for skill in ('DropAt', 'PlaceAt', 'PickPlace'):
            code = body(f'EXECUTION/POUs/Skills/FB_E4_{skill}.TcPOU', 'GripMatches')
            self.assertIn('F_GripperStateMatches(feedback, expected,', code)
            expression = re.search(r'AND (\(NOT _gripperFeedback.HasPartFeedback\(\).*?);', code, re.S)[1]
            for sensor, valid, held, target in itertools.product((False, True), repeat=4):
                self.assertEqual(boolean(expression, {'_gripperFeedback.HasPartFeedback()': sensor,
                    'bPartFeedbackValid': valid, 'bPartHeld': held, 'expected': target}),
                    not sensor or (valid and held == target), skill)

    def test_target_feedback_for_all_sensor_combinations(self):
        expressions = assignments(body(GRIPPER, 'GripTargetConfirmed'), 'GripTargetConfirmed')
        for target, has_grip, has_release, grip, release in itertools.product((False, True), repeat=5):
            values = {'HasGripFeedback()': has_grip, 'HasReleaseFeedback()': has_release,
                      'bGripFeedback': grip, 'bReleaseFeedback': release}
            actual = boolean(expressions[0 if target else 1], values)
            if target:
                expected = not has_grip or (grip and not (has_release and release))
            else:
                expected = not has_release or (release and not (has_grip and grip))
            self.assertEqual(actual, expected, (target, values))

    def test_sensorless_completion_still_requires_native_acknowledgement_and_stop(self):
        code = body(GRIPPER, 'ServiceCycle')
        condition = re.search(r'IF (GripTargetConfirmed\(\).*?) THEN', code).group(1)
        for ack, stopped in itertools.product((False, True), repeat=2):
            self.assertEqual(boolean(condition, {'GripTargetConfirmed()': True,
                'ActuationCompletionConfirmed()': ack, 'bActuatorStopped': stopped}), ack and stopped)
        self.assertIn('AND ConfirmStopped() AND GripTargetConfirmed()', body(GRIPPER, 'PollDeviceExecution'))

    def test_robot_cannot_skip_dispatch_using_an_absent_sensor(self):
        code = body('ADAPTER/POUs/Tool/FB_A4_Gripper_Robot.TcPOU', 'ServiceCycle')
        condition = re.search(r'IF bBusy AND NOT _issued THEN\s+IF (.*?) THEN', code, re.S).group(1)
        for target in (False, True):
            self.assertFalse(boolean(condition, {'bGripTarget': target,
                'HasGripFeedback()': False, 'HasReleaseFeedback()': False,
                'GripTargetConfirmed()': True, 'bActuatorStopped': True, 'bToolFeedbackValid': True}))
        ack = assignments(body('ADAPTER/POUs/Tool/FB_A4_Gripper_Robot.TcPOU',
                               'ActuationCompletionConfirmed'), 'ActuationCompletionConfirmed')[0]
        for issued, success, pending in itertools.product((False, True), repeat=3):
            self.assertEqual(boolean(ack, {'_issued': issued, '_commandOK': success,
                'bRobotCommandPending': pending}), issued and success and not pending)

    def test_plc_completes_only_after_the_output_is_applied(self):
        expression = assignments(body('ADAPTER/POUs/Tool/FB_A4_Gripper_PLC.TcPOU',
                                      'ActuationCompletionConfirmed'), 'ActuationCompletionConfirmed')[0]
        for target, level, output, valid, enabled in itertools.product((False, True), repeat=5):
            self.assertEqual(boolean(expression, {'bGripTarget': target, 'GetAppliedGripLevel()': level,
                'bPhysicalOutput': output, 'bPhysicalOutputValid': valid,
                'bOutputMappingEnabled': enabled}), enabled and valid and output == (target == level))

    def test_skill_status_uses_only_successful_sensorless_requests(self):
        code = body(GRIPPER, 'GetSkillGripperStatus')
        condition = re.search(r'IF (.*?) THEN', code, re.S).group(1)
        grip = assignments(code, 'GetSkillGripperStatus.bGrip')
        release = assignments(code, 'GetSkillGripperStatus.bRelease')
        for target, completed, valid, physical_grip, physical_release in itertools.product((False, True), repeat=5):
            values = {'bGripTarget': target, 'GripRequestCompleted()': completed,
                      'HasGripFeedback()': False, 'HasReleaseFeedback()': False,
                      'bToolFeedbackValid': valid, 'bGripFeedback': physical_grip,
                      'bReleaseFeedback': physical_release}
            branch = 0 if boolean(condition, values) else 1
            self.assertEqual(boolean(grip[branch], values), valid and completed and target)
            self.assertEqual(boolean(release[branch], values), valid and completed and not target)


if __name__ == '__main__':
    unittest.main()
