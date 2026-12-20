"""Architectural regression checks for manually scheduled component FB calls.

No PLC connection, no invocation of application components.
"""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

PLC = Path(__file__).resolve().parents[1] / 'TwinCAT Project1'


def pou(name):
    return ET.parse(next(PLC.rglob(name + '.TcPOU'))).find('POU')


def code(cls, method):
    return pou(cls).find(f"Method[@Name='{method}']/Implementation/ST").text


class ComponentCallTests(unittest.TestCase):
    def test_every_library_component_forwards_its_manual_call(self):
        objects = {}
        for path in PLC.rglob('*.TcPOU'):
            node = ET.parse(path).find('POU')
            decl = node.findtext('Declaration') or ''
            parent = re.search(r'FUNCTION_BLOCK\s+\w+\s+EXTENDS\s+(\w+)', decl)
            objects[path.stem] = (node, parent[1] if parent else None)

        def component(name):
            return name == 'FB_0_Component' or (name in objects and objects[name][1] and component(objects[name][1]))

        checked = 0
        for name, (node, parent) in objects.items():
            if not component(name):
                continue
            checked += 1
            self.assertIn("{attribute 'reflection'}", node.findtext('Declaration'), name)
            body = node.findtext('Implementation/ST')
            if parent:
                self.assertIn('SUPER^();', body, name)
            else:
                self.assertIn('PrepareDirectCycle()', body)
                self.assertIn('RunDirectCycle(_directContext)', body)
        self.assertGreater(checked, 35)

    def test_init_never_increments_a_global_instance_counter(self):
        body = code('FB_0_Component', 'FB_init')
        self.assertNotIn('Acquire(', body)
        self.assertNotIn('GVL_COMPONENTS.', body)
        self.assertNotIn(' + 1', body)

    def test_identity_table_has_keys_instead_of_online_change_sensitive_pointers(self):
        path = PLC / 'COMMON/DUTs/Component/ST_ComponentIdentityEntry.TcDUT'
        declaration = ET.parse(path).findtext('DUT/Declaration')
        self.assertIn('sInstancePath', declaration)
        self.assertNotIn('POINTER', declaration)
        self.assertNotIn('I_Component', declaration)
        body = code('FB_U_ComponentIdentityRegistry', 'Acquire')
        self.assertIn('aEntries[i].sInstancePath = sInstancePath', body)
        self.assertIn('aEntries[i].nComponentId = nRequestedId', body)
        self.assertIn('IF NOT bAllowOverride', body)

    def test_core_derives_identity_and_owner_without_numeric_setup(self):
        body = code('FB_0_Component', 'ResolveSetupContext')
        self.assertIn('OWNER.GetIdentity()', body)
        self.assertIn("stIdentity.sName = ''", body)
        self.assertIn('ResolveIdentity(stRequested.stIdentity.nComponentId)', body)
        identity = code('FB_0_Component', 'ResolveIdentity')
        self.assertIn('RIGHT(_instancePath, pathLength - lastDot)', identity)
        self.assertIn('RIGHT(_instancePath, pathLength - firstDot)', identity)

    def test_direct_context_is_derived_from_the_real_plc_task(self):
        body = pou('F_ComponentCycleContext').findtext('Implementation/ST')
        self.assertIn('Tc2_System.GETCURTASKINDEXEX()', body)
        self.assertIn('TwinCAT_SystemInfoVarList._TaskInfo[idx].CycleTime', body)
        self.assertIn('TwinCAT_SystemInfoVarList._TaskInfo[idx].CycleCount', body)
        self.assertIn('elapsed100ns MOD 10000', body)
        self.assertIn('IF GVL_COMPONENTS.aTaskCycles[idx].nSequence = 0', body)
        self.assertIn('_lastDirectCycle = _directContext.nCycleId', code('FB_0_Component', 'PrepareDirectCycle'))

    def test_parent_devices_do_not_schedule_child_components_in_direct_mode(self):
        for cls in ('FB_D2_MotionDevice', 'FB_A4_Robot_UR'):
            body = code(cls, 'ServiceCycle')
            for line in body.splitlines():
                if re.search(r'\b(?:MOTION|SAFETY|PM|JOG|UR_COMM)\.(?:Cyclic|ServiceCycle|ServiceFiles)\(', line):
                    self.assertIn('IF NOT IsDirectCallMode() THEN', line)

    def test_manual_calls_use_the_specific_device_feature_and_file_cycles(self):
        expected = {
            'FB_0_Component': 'Cyclic(stContext)',
            'FB_D1_Device': 'ServiceCycle(stContext)',
            'FB_F2_Communication': 'ServiceCycle(stContext)',
            'FB_F2_Jog': 'ServiceCycle(stContext)',
            'FB_F2_PointManager': 'ServiceFiles(stContext)',
        }
        for cls, call in expected.items():
            self.assertIn(call, code(cls, 'RunDirectCycle'))
        self.assertIn('SetupFeatures(stDiagnostic => diagnostic)', code('FB_D2_MotionDevice', 'PrepareDirectDependencies'))


if __name__ == '__main__':
    unittest.main()
