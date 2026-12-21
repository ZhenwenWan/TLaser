"""Public installation bootstrap; requires Windows x64 CPython 3.12."""
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')


def main():
    if sys.version_info[:2] != (3, 12) or platform.machine().lower() not in ('amd64', 'x86_64') or sys.platform != 'win32':
        raise SystemExit('Install 64-bit CPython 3.12 first: https://www.python.org/downloads/windows/\nThen run Install.cmd again. / 请先安装 64 位 CPython 3.12。')
    os.chdir(ROOT)
    python = ROOT / '.venv/Scripts/python.exe'
    if not python.exists():
        print('Creating local environment / 创建本地环境...', flush=True)
        venv.EnvBuilder(with_pip=True).create(ROOT / '.venv')
    env = os.environ.copy()
    env.pop('PYTHONPATH', None)
    env.pop('PYTHONHOME', None)
    print('Installing dependencies. First installation can take several minutes.\n正在安装依赖，首次安装可能需要数分钟。', flush=True)
    subprocess.run([str(python), '-m', 'pip', 'install', '--disable-pip-version-check', '-r', 'requirements.txt'], env=env, check=True)
    subprocess.run([str(python), 'check_installation.py'], env=env, check=True)
    (ROOT / 'installation.json').write_text(json.dumps({'python': sys.version, 'status': 'ready'}, indent=2), encoding='utf-8')
    print('Installation complete. Double-click Start_*.cmd.\n安装完成，请双击相应 Start_*.cmd。', flush=True)


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(f'Installation failed (exit {error.returncode}). Check the error above, then retry Install.cmd.\n安装失败，请检查上面的错误后重试。')
