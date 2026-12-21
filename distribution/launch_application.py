"""Public local-server launcher. Does not install or update packages at startup."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('application', choices=['TLaser1D', 'TLaser3D', 'PDetector'])
    parser.add_argument('--port', type=int)
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    port = args.port or {'TLaser1D': 8502, 'TLaser3D': 8501, 'PDetector': 8766}[args.application]
    os.chdir(ROOT)
    with socket.socket() as probe:
        if probe.connect_ex(('127.0.0.1', port)) == 0:
            raise SystemExit(f'Port {port} is already in use. Close the other app or use --port.\n端口已被占用，请关闭已有程序或通过 --port 指定其他端口。')
    from app_runtime import manifest
    installed = manifest()['application']
    if installed != ('PDetector' if args.application == 'PDetector' else 'TLaser'):
        raise SystemExit('This application is not included in this package.')
    url = f'http://127.0.0.1:{port}'
    print(f'{args.application}: {url}\nKeep this window open. Ctrl+C stops the app. / 保持窗口打开，Ctrl+C 停止应用。', flush=True)
    if args.application == 'PDetector':
        from pdetector.server import serve
        serve(port=port, open_browser=not args.no_browser)
        return
    env = os.environ.copy()
    env.pop('PYTHONPATH', None)
    env.pop('PYTHONHOME', None)
    child = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run',
        f'app_{args.application.lower()}.py', '--server.address=127.0.0.1',
        f'--server.port={port}', '--server.headless=true', '--browser.gatherUsageStats=false'], env=env)
    def open_when_ready():
        for _ in range(120):
            if child.poll() is not None:
                return
            try:
                with urllib.request.urlopen(url + '/_stcore/health', timeout=1) as response:
                    if response.status == 200:
                        if not args.no_browser:
                            webbrowser.open(url)
                        return
            except OSError:
                time.sleep(.5)
        print('Startup is taking longer than expected. Check this window for errors.\n启动时间较长，请检查本窗口中的错误。', flush=True)
    threading.Thread(target=open_when_ready, daemon=True).start()
    try:
        return child.wait()
    except KeyboardInterrupt:
        child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


if __name__ == '__main__':
    raise SystemExit(main())
