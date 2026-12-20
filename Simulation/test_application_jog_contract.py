"""Cross-project contracts: actual Application settings, HMI symbols and UR limits."""
from pathlib import Path
import re
import json
import unittest
import xml.etree.ElementTree as ET
import yaml

ROOT = Path(__file__).resolve().parents[3]
PLC = ROOT / 'ROBITF_Library' / 'TwinCAT Project1'


def declaration(path):
    root = ET.parse(path).getroot()
    return root.find('.//Declaration').text


class ApplicationJogContracts(unittest.TestCase):
    def test_application_dynamics_fit_bound_transport_at_full_override(self):
        settings = declaration(ROOT / 'ROBITF_Application/Application Project1/RUNTIME/GVLs/GVL_SETTINGS.TcGVL')
        jog = settings.split('JOG :=', 1)[1]
        limits = declaration(PLC / 'COMMON/DUTs/Settings/ST_Settings_Comm_UR.TcDUT')
        def setting(name):
            return float(re.search(r'\b'+name+r'\s*:=\s*([0-9.]+)', jog)[1])
        def maximum(name):
            override = re.search(r'\b'+name+r'\s*:=\s*([0-9.]+)', settings)
            return float(override[1] if override else re.search(r'\b'+name+r'\s*:\s*LREAL\s*:=\s*([0-9.]+)', limits)[1])
        for name, maximum_name, scale in [
            ('fLinearVelocity', 'fMaxLinearVelocity', 1000),
            ('fLinearAcceleration', 'fMaxLinearAcceleration', 1000),
            ('fAngularVelocity', 'fMaxJointVelocity', 1),
            ('fJointVelocity', 'fMaxJointVelocity', 1),
            ('fAngularAcceleration', 'fMaxJointAcceleration', 1),
        ]:
            with self.subTest(parameter=name):
                self.assertGreater(setting(name), 0)
                self.assertLessEqual(setting(name), maximum(maximum_name)*scale)

    def test_application_ip_matches_enabled_simulator(self):
        settings = declaration(ROOT / 'ROBITF_Application/Application Project1/RUNTIME/GVLs/GVL_SETTINGS.TcGVL')
        cfg = yaml.safe_load(Path(__file__).with_name('config.yaml').read_text())['ur5e']
        self.assertTrue(cfg['enabled'])
        self.assertEqual(re.search(r"sRobotIP\s*:=\s*'([^']+)'", settings)[1], cfg['listen_host'])
        self.assertEqual((cfg['dashboard_port'], cfg['script_port'], cfg['rtde_port']), (29999, 30002, 30004))

    def test_every_hmi_hold_direction_exists_in_plc_mailbox_and_has_one_binding(self):
        control = (ROOT / 'ROBITF_HMI/ROBHMI/UserControl/Features/Jog/UC_Jog.usercontrol').read_text(encoding='utf-8-sig')
        directions = re.findall(r"bindJog\(owner,path,status,'([^']+)'\)", control)
        self.assertEqual(len(directions), 25)
        self.assertEqual(len(set(directions)), 25)
        paths = list((PLC / 'COMMON').rglob('ST_HMI_JOG_C.TcDUT'))
        self.assertEqual(len(paths), 1)
        mailbox = declaration(paths[0])
        for direction in directions:
            self.assertRegex(mailbox, r'\b'+direction+r'\b')

    def test_execution_imports_string_functions_and_link_calls_match_receipt_api(self):
        project = ET.parse(PLC / 'EXECUTION/EXECUTION.plcproj').getroot()
        ns = {'p': 'http://schemas.microsoft.com/developer/msbuild/2003'}
        self.assertIsNotNone(project.find(".//p:PlaceholderReference[@Include='Tc2_Standard']", ns))
        pou = ET.parse(PLC / 'FEATURES/POUs/Communication/FB_F2_Communication.TcPOU').getroot()
        methods = {m.attrib['Name']: m for m in pou.findall('./POU/Method')}
        hmi = methods['HMI_ReadControl'].findtext('./Implementation/ST')
        for method in ('Connect', 'Disconnect'):
            self.assertNotIn('stDiagnostic', methods[method].findtext('Declaration'))
            self.assertNotRegex(hmi, method+r'\(req,\s*stDiagnostic\s*=>')

    def test_hmi_package_extension_configs_exist(self):
        hmi = ROOT / 'ROBITF_HMI/ROBHMI'
        config = json.loads((hmi / 'Server/TcHmiSrv/TcHmiSrv.Config.default.json').read_text(encoding='utf-8-sig'))
        extensions = config['EXTENSIONS']
        for name in ('TcHmiAlarm','TcHmiEcDiagnostics','TcHmiEventLogger','TcHmiRecipeManagement'):
            with self.subTest(extension=name):
                path = hmi / extensions[name]['PATH'].replace('\\','/') / (name+'.Config.json')
                self.assertTrue(path.is_file(), str(path))


if __name__ == '__main__':
    unittest.main()
