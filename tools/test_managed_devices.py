"""Offline contracts for the managed service graph and the commissioned PLC links."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / 'ROBITF_Library/TwinCAT Project1'
APP = ROOT / 'ROBITF_Application/ROBITF_APP/ROBITF_APP'
RUNTIME = APP / 'RUNTIME'
ADAPTER = LIB / 'ADAPTER'


def body(path, method):
    return ET.parse(path).findtext(f"./POU/Method[@Name='{method}']/Implementation/ST")


class ManagedDevices(unittest.TestCase):
    def test_single_cyclic_owner(self):
        main = RUNTIME / 'POUs/MAIN.TcPOU'
        startup = body(main, 'InitializeApplication')
        cycle = ET.parse(main).findtext('./POU/Implementation/ST')
        permissions = body(main, 'ApplyPermissions')
        devices = re.findall(r'(GVL_\w+\.\w+)\.SetupManaged\(', startup)
        self.assertEqual(len(set(devices)), 5)
        for device in devices:
            self.assertEqual(permissions.count(device + '.ApplyManagedPermissions('), 1)
            self.assertEqual(cycle.count(device + '.RunManaged('), 1)
        self.assertNotRegex(main.read_text(), r'Auto(Start|Power|Connect)One|\.stNativeOut|\.stNativeIn')
        self.assertLess(cycle.index('UpdateCellPermissions();'), cycle.index('.RunManaged('))
        self.assertEqual(body(main, 'Cycle_Tools').count('.RunManaged('), 5)

    def test_managed_services_do_not_submit_commands(self):
        project = ET.parse(ADAPTER / 'ADAPTER.plcproj')
        found = 0
        for item in project.findall('.//{*}Compile'):
            path = ADAPTER / item.get('Include').replace('\\', '/')
            run = body(path, 'RunManaged')
            if not run:
                continue
            found += 1
            self.assertIn('cycle.nCycleId = _managedCycle', run)
            self.assertEqual(run.count('Lifecycle.AutoStartDevice('), 1)
            self.assertNotRegex(run, r'\.(Home|Move|Reset|Resume|Trigger|StartMotion)\(')
            if 'UR_COMM' not in run:
                self.assertLess(run.index('Transport('), run.index('Channel.ServiceCycle('))
                self.assertLess(run.index('Channel.ServiceCycle('), run.index('\nServiceCycle('))
                self.assertIn("CONCAT(sHmiPath, '.Channel')", body(path, 'SetupManaged'))
        self.assertEqual(found, 5)

    def test_transport_pdo_mappings(self):
        project = ET.parse(APP / 'ROBITF_APP.tsproj')
        links = [link.get('VarA') for link in project.iter('Link')]
        symbols = [name.text for name in project.findall('.//Var/Name')]
        for prefix, vendor, inputs, outputs in (
            ('GVL_Charlie.MECA_CHARLIE', 'Robot/FB_A0_Transport_Mecademic', 46, 25),
            ('GVL_Delta.AXIS_DELTA', 'Axis/FB_A0_Transport_Beckhoff', 2, 0),
            ('GVL_Foxtrott.AXIS_FOXTROTT', 'Axis/FB_A0_Transport_Xenax', 2, 0),
        ):
            decl = ET.parse(ADAPTER / 'POUs' / (vendor + '.TcPOU')).findtext('./POU/Declaration')
            for direction, address, count in [('Inputs', 'I', inputs), ('Outputs', 'Q', outputs)]:
                path = 'PlcTask ' + direction + '^' + prefix + '.Transport.'
                names = [v[len(path):] for v in links if v.startswith(path)]
                self.assertEqual(len(set(names)), count, path)
                self.assertEqual(len(names), count, path)
                for name in names:
                    self.assertRegex(decl, rf'\b{name}\b[^\n;]*AT %{address}\*')
                    self.assertEqual(symbols.count(prefix + '.Transport.' + name), 1)
        self.assertNotIn('AT %', (RUNTIME / 'GVLs/GVL_Charlie.TcGVL').read_text())
        self.assertNotRegex('\n'.join(links), r'\^GVL_Charlie\.(?!MECA_CHARLIE\.Transport\.)')


if __name__ == '__main__':
    unittest.main()
