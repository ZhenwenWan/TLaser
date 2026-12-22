"""Add public install/launch guides and create an audited binary-only archive."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

HERE = Path(__file__).resolve().parent
VERSION = '2026.12.22'


def prepare(bundle):
    manifest = json.loads((bundle / 'application_manifest.json').read_text(encoding='utf-8'))
    app = manifest['application']
    for name in ['install_application.py', 'launch_application.py', 'check_installation.py']:
        shutil.copy2(HERE / name, bundle / name)
    requirements = '''--extra-index-url https://download.pytorch.org/whl/cpu
numpy==2.5.2
scipy==1.18.0
matplotlib==3.11.1
torch==2.16.0+cpu
reportlab==4.4.9
pypdf==6.21.4
'''
    if app == 'TLaser':
        requirements += '''plotly==6.9.0
streamlit==1.61.1
pandas==3.0.5
altair==6.2.2
jsonschema==4.26.0
opencv-python==5.0.0.93
'''
    (bundle / 'requirements.txt').write_text(requirements, encoding='utf-8')
    (bundle / 'Install.cmd').write_text('''@echo off
setlocal
cd /d "%~dp0"
set PYTHONPATH=
set PYTHONHOME=
set PYTHONUTF8=1
where py >nul 2>nul
if errorlevel 1 (python install_application.py) else (py -3.12 install_application.py)
set "result=%errorlevel%"
pause
exit /b %result%
''', encoding='ascii')
    apps = ['TLaser1D', 'TLaser3D'] if app == 'TLaser' else ['PDetector']
    for application in apps:
        (bundle / f'Start_{application}.cmd').write_text(fr'''@echo off
setlocal
cd /d "%~dp0"
set PYTHONPATH=
set PYTHONHOME=
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo Please run Install.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" launch_application.py {application} %*
set "result=%errorlevel%"
pause
exit /b %result%
''', encoding='ascii')
        # Preserve the launcher names used in the existing user workflow.
        if app == 'TLaser':
            (bundle / f'run_{application.lower()}.ps1').write_text(f'''param([int]$Port = {8502 if application=='TLaser1D' else 8501}, [switch]$CheckOnly)
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {{ throw 'Run Install.cmd first.' }}
Push-Location $PSScriptRoot
try {{
    if ($CheckOnly) {{ & $python 'check_installation.py' }}
    else {{ & $python 'launch_application.py' '{application}' '--port' $Port }}
    $result = $LASTEXITCODE
}} finally {{ Pop-Location }}
exit $result
''', encoding='utf-8')
    (bundle / 'THIRD_PARTY_NOTICES.md').write_text('''# Third-party dependencies

The installer downloads dependencies from PyPI and the official PyTorch CPU index.
Each dependency retains its own license; license texts and package metadata are
installed inside `.venv/Lib/site-packages`. No Python runtime is bundled.
''', encoding='utf-8')
    manifest['release_version'] = VERSION
    manifest['public_bootstraps'] = sorted(set(manifest['public_bootstraps']) | {'install_application.py', 'launch_application.py', 'check_installation.py'})
    (bundle / 'application_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return manifest


def archive(bundle, output):
    manifest = json.loads((bundle / 'application_manifest.json').read_text(encoding='utf-8'))
    if manifest.get('public_sources') and manifest.get('distribution')!='public_source':
        raise ValueError('Public implementation sources require an explicit public_source distribution')
    allowed_python = set(manifest['public_bootstraps']) | set(manifest.get('public_sources',[]))
    files = []
    for path in bundle.rglob('*'):
        if not path.is_file():
            continue
        relative = path.relative_to(bundle)
        if '__pycache__' in relative.parts or relative.parts[0] in {'.venv', 'workspace', 'runs'} or 'workspace' in relative.parts or path.name == 'installation.json' or path.suffix in {'.pyc', '.pyo'}:
            continue
        if path.suffix == '.py' and relative.as_posix() not in allowed_python:
            raise ValueError(f'Unexpected Python implementation: {relative}')
        if path.suffix in {'.c', '.cpp', '.h', '.pdb', '.obj', '.lib', '.exp'} or '.git' in relative.parts:
            raise ValueError(f'Private build material: {relative}')
        if path.suffix == '.zip':
            with zipfile.ZipFile(path) as nested:
                for name in nested.namelist():
                    member=Path(name)
                    if member.suffix in {'.py','.pyc','.c','.cpp','.h','.pdb'} or '.git' in member.parts:
                        raise ValueError(f'Implementation inside nested archive: {relative}/{name}')
        files.append(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(files):
            z.write(path, manifest['application'] + '/' + path.relative_to(bundle).as_posix())
    result = {'archive': output.name, 'bytes': output.stat().st_size, 'files': len(files),
        'sha256': hashlib.sha256(output.read_bytes()).hexdigest(), 'compiled_modules': len(manifest['compiled_sha256']),
        'public_source_modules':len(manifest.get('public_sources',[]))}
    output.with_suffix('.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    if args.archive:
        archive(args.bundle.resolve(), args.archive.resolve())
    else:
        prepare(args.bundle.resolve())
