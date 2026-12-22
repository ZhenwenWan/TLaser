"""An unavailable update must not turn a successful Python check into an error."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHELLS = [path for name in ('powershell.exe', 'pwsh.exe') if (path := shutil.which(name))]


@unittest.skipUnless(os.name == 'nt' and SHELLS and shutil.which('git'), 'Requires Windows PowerShell and Git')
class WindowsLauncherTests(unittest.TestCase):
    def test_failed_update_keeps_successful_dependency_and_app_checks(self):
        # Use the real Python dependency check and real failing git fetch. Small
        # application stubs keep this test focused on the launcher's exit handling.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ('run_tlaser.ps1', 'run_tlaser1d.ps1', 'run_tlaser3d.ps1'):
                shutil.copyfile(ROOT / name, root / name)
            (root / 'tlaser1d').mkdir()
            (root / 'tlaser1d/__init__.py').write_text('')
            (root / 'tlaser1d/config.py').write_text('def default_config(): return {}\ndef validate(c): return c\n')
            (root / 'tlaser1d/physics.py').write_text('def optical_mode(c): return {"confinement": 0.25}\n')
            (root / 'device_model.py').write_text('def default_config(): return {}\n')
            (root / 'device_geometry.py').write_text('def geometry_3d(c): return type("Figure", (), {"data": [None]*30})()\n')
            def git(*args):
                subprocess.run(['git', *args], cwd=root, check=True, capture_output=True)
            git('init', '-b', 'main')
            git('add', '.')
            git('-c', 'user.name=Launcher test', '-c', 'user.email=launcher@example.invalid', 'commit', '-m', 'Fixture')
            git('remote', 'add', 'origin', 'https://github.com/ZhenwenWan/TLaser.git')
            env = os.environ.copy()
            env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env['PATH']
            # A closed loopback proxy makes fetch fail without contacting GitHub.
            env.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.proxy',
                       GIT_CONFIG_VALUE_0='http://127.0.0.1:1', GIT_TERMINAL_PROMPT='0')
            for shell in SHELLS:
                for app in ('TLaser1D', 'TLaser3D'):
                    with self.subTest(shell=shell, app=app):
                        result = subprocess.run([shell, '-NoProfile', '-ExecutionPolicy', 'Bypass',
                            '-File', str(root / ('run_' + app.lower() + '.ps1')), '-Update', '-CheckOnly'],
                            cwd=root, env=env, capture_output=True, text=True, timeout=60)
                        output = result.stdout + result.stderr
                        self.assertEqual(result.returncode, 0, output)
                        self.assertIn('GitHub could not be reached', output)
                        self.assertIn('Dependencies found', output)
                        self.assertIn(app + ' ready:', output)
                        self.assertNotIn('Required dependencies are missing', output)


if __name__ == '__main__':
    unittest.main()
