"""Build the public-source Windows application package from an audited checkout."""
import argparse,hashlib,json,shutil
from pathlib import Path
from build_windows import TLASER_ROOT_MODULES

HERE=Path(__file__).resolve().parent


def build(source,output):
    source=source.resolve();output=output.resolve()
    if output.exists():raise ValueError('Choose a new output directory; previous builds are preserved')
    output.mkdir(parents=True)
    files=[source/(name+'.py') for name in TLASER_ROOT_MODULES+['ui_language','app_tlaser1d','app_tlaser3d','app']]
    for folder in ['tlaser1d','tlaser1d/native','surrogate','calibration','simulator']:
        files.extend((source/folder).glob('*.py'))
    resources=['tlaser1d/examples','tlaser1d/results','data','assets','validation/solver_baseline','.streamlit']
    suffixes={'.py','.json','.npz','.npy','.pt','.png','.svg','.csv','.html','.md','.pdf','.sif','.boundary','.elements','.header','.names','.nodes','.toml','.vtu','.pvd','.msh','.stl','.log','.txt','.zip','.geo'}
    for folder in resources:
        files.extend(p for p in (source/folder).rglob('*') if p.is_file() and p.suffix.lower() in suffixes and '__pycache__' not in p.parts)
    for file in sorted(set(files)):
        target=output/file.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
    shutil.copy2(HERE/'app_runtime.py',output/'app_runtime.py')
    core=['tlaser1d/config.py','tlaser1d/physics.py','tlaser1d/native/electrothermal.py','tlaser1d/native/carriers.py']
    fingerprint=hashlib.sha256(b''.join((output/p).read_text(encoding='utf-8-sig').encode() for p in core)).hexdigest()
    sources={p.relative_to(output).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in output.rglob('*.py')}
    manifest={'application':'TLaser','distribution':'public_source','platform':'win_amd64','tested_python':'3.12',
        'compiled_sha256':{},'solver_fingerprints':{'TLaser1D':fingerprint},
        'original_source_sha256':sources,'public_sources':list(sources),'public_bootstraps':[]}
    (output/'application_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps({'bundle':str(output),'public_source_modules':len(sources),'solver_fingerprint':fingerprint},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();build(args.source,args.output)
