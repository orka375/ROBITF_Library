"""Source-contract checks for automatic discovery; no PLC connection."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / 'ROBITF_Library/TwinCAT Project1'
APP = ROOT / 'ROBITF_Application/ROBITF_APP/ROBITF_APP/RUNTIME'


class DiscoveryContractTests(unittest.TestCase):
    def test_reset_does_not_allocate_a_registry_snapshot_on_the_task_stack(self):
        method = ET.parse(LIB / 'CORE/POUs/HMI/FB_U_HmiRegistry.TcPOU').find(
            "./POU/Method[@Name='Reset']")
        self.assertNotIn('ST_HMI_RegistrySnapshot', method.findtext('Declaration'))
        self.assertIn('aComponents[i] := emptyComponent', method.findtext('Implementation/ST'))

    def test_all_application_setup_roots_bind_discovery_before_setup(self):
        main = ET.parse(APP / 'POUs/MAIN.TcPOU')
        methods = {m.get('Name'): m.findtext('Implementation/ST')
                   for m in main.findall('./POU/Method')}
        setup = methods['InitializeApplication']
        self.assertLess(setup.index('BindHmi();'), setup.index('.SetupManaged('))
        calls = re.sub(r'//.*', '', '\n'.join(methods.values()))
        roots = set(re.findall(r'componentSetup\.SetupComponent\((GVL_\w+\.\w+),', calls))
        managed = set(re.findall(r'(GVL_\w+\.\w+)\.SetupManaged\(', calls))
        self.assertEqual(len(managed), 5)
        self.assertGreaterEqual(len(roots), 27)
        for name in roots | managed:
            self.assertIn(f'{name}.HMI_REGISTRY := GVL_HMI.Registry;', methods['BindHmi'])
            self.assertIn(f"{name}.sHmiPath := '{name}';", methods['BindHmi'])

    def test_automatically_contained_features_propagate_the_real_parent_path(self):
        code = ET.parse(LIB / 'DEVICES/POUs/Motion/FB_D2_MotionDevice.TcPOU').find(
            "./POU/Method[@Name='SetupFeatures']/Implementation/ST").text
        for name in ('MOTION', 'SAFETY', 'PM', 'JOG'):
            prefix = code[:code.index(f'{name}.Setup(ctx)')]
            self.assertIn(f'{name}.HMI_REGISTRY := HMI_REGISTRY;', prefix)
            self.assertIn(f"{name}.sHmiPath := CONCAT(sHmiPath, '.{name}');", prefix)

    def test_new_sources_are_in_their_engineering_projects(self):
        for base in (LIB, APP):
            for project in base.rglob('*.plcproj'):
                ns = {'p': 'http://schemas.microsoft.com/developer/msbuild/2003'}
                entries = [n.attrib['Include'].replace('\\', '/') for n in ET.parse(project).findall('.//p:Compile', ns)]
                self.assertEqual(len(entries), len(set(entries)), project)
                for entry in entries:
                    self.assertTrue((project.parent / entry).exists(), (project, entry))
                if project.stem == 'COMMON':
                    self.assertIn('DUTs/HMI/Registry/ST_HMI_RegistrySnapshot.TcDUT', entries)
                    self.assertIn('Interfaces/Component/I_HmiRegistry.TcIO', entries)
                elif project.stem == 'CORE':
                    self.assertIn('POUs/HMI/FB_U_HmiRegistry.TcPOU', entries)
                elif project.stem == 'RUNTIME':
                    self.assertIn('GVLs/GVL_HMI.TcGVL', entries)

    def test_tool_relationship_is_recorded_only_on_actual_tool_registration(self):
        code = ET.parse(LIB / 'DEVICES/POUs/Motion/FB_D4_Manipulator.TcPOU').find(
            "./POU/Method[@Name='RegisterTool']/Implementation/ST").text
        binding = code.index('_registeredTools[idx] := ipTool;')
        relation = code.index("HMI_REGISTRY.Relate(b.nComponentId, a.nComponentId, 'HAS_TOOL')")
        self.assertGreater(relation, binding)


if __name__ == '__main__':
    unittest.main()
