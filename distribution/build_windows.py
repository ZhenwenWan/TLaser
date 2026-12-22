"""Build Windows CPython 3.12 application bundles with compiled implementation modules.

Build products contain native extensions, curated numeric/example resources and
small generic launchers. Python implementation files, C output and Git metadata
remain in the private build tree.
"""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import textwrap

HERE=Path(__file__).resolve().parent
TLASER_ROOT_MODULES=['cad_dimensions','cae_coupling','cae_elmer','cae_fields','cae_jobs',
    'cae_mesh','cae_section','cae_tetra','cae_training','cae_ui','cae_validation',
    'cae_worker','cae_workspace','device_geometry','device_model','device_sections',
    'device_ui','device_workflow','mesh_grading','mesh_ui','section_ui','tetra_ui','ui_language']


def replace_function(source,name,replacement):
    tree=ast.parse(source)
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    lines=source.splitlines(keepends=True)
    return ''.join(lines[:node.lineno-1])+replacement+'\n\n'+''.join(lines[node.end_lineno:])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--application',choices=['TLaser','PDetector'],required=True)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--only-1d',action='store_true')
    args=parser.parse_args()
    source=args.source.resolve();output=args.output.resolve()
    if output.exists():
        raise SystemExit('Choose a new build folder; existing output is preserved')
    implementation=output/'private_build';bundle=output/'application'
    implementation.mkdir(parents=True);bundle.mkdir()
    files=[]
    if args.application=='TLaser':
        files += list((source/'tlaser1d').glob('*.py'))
        files += list((source/'tlaser1d/native').glob('*.py'))
        if not args.only_1d:
            files += [source/(name+'.py') for name in TLASER_ROOT_MODULES]
            files += list((source/'calibration').glob('*.py'))
            files += list((source/'surrogate').glob('*.py'))
            files += list((source/'simulator').glob('*.py'))
        core=['tlaser1d/config.py','tlaser1d/physics.py','tlaser1d/native/electrothermal.py','tlaser1d/native/carriers.py']
        # Match the source model's canonical UTF-8/LF provenance on every platform.
        fingerprint=hashlib.sha256(b''.join((source/p).read_text(encoding='utf-8-sig').encode() for p in core)).hexdigest()
        fingerprints={'TLaser1D':fingerprint}
        resources=['tlaser1d/results','tlaser1d/examples']
        if not args.only_1d:
            resources+=['data','assets','validation/solver_baseline','.streamlit']
    else:
        for folder in ['pdetector','apd1dsolver','fvm_carriers_1d','reference','simulator']:
            files += [p for p in (source/folder).glob('*.py') if not p.name.startswith('test_')]
        core=['fvm_carriers_1d/solver.py','apd1dsolver/solver.py','reference/model.py','pdetector/config.py','pdetector/physics.py']
        fingerprint=hashlib.sha256(b''.join((source/p).read_bytes() for p in core)).hexdigest()
        fingerprints={'PDetector':fingerprint}
        resources=['pdetector/examples','pdetector/results','pdetector/web.html','simulator/results/baseline','output/pdf']
    original_hashes={}
    extensions=[]
    public_stubs={}
    imports={
        'from pinn_surrogate import':'from surrogate.pinn_surrogate import',
        'from quasi_3d_synthesizer import':'from simulator.quasi_3d_synthesizer import',
        'from vcsel_simulator import':'from simulator.vcsel_simulator import',
        'from vcsel_validator import':'from calibration.vcsel_validator import',
        'from vcsel_calibrate import':'from calibration.vcsel_calibrate import',
        'from model import':'from surrogate.model import',
    }
    for path in files:
        relative=path.relative_to(source)
        original_hashes[relative.as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
        text=path.read_text(encoding='utf-8-sig')
        if path.name=='__init__.py':
            # Package markers contain no implementation; regenerate minimal markers.
            public_stubs[relative.as_posix()]=''
            if relative.as_posix()=='apd1dsolver/__init__.py':
                public_stubs[relative.as_posix()]='from .solver import Material, Contact, ThermalBoundary, Device, ConvergenceError\n'
            continue
        if relative.as_posix()=='tlaser1d/config.py':
            text=replace_function(text,'fingerprint',"def fingerprint(root=None):\n    from app_runtime import fingerprint as compiled_fingerprint\n    return compiled_fingerprint('TLaser1D')")
        if relative.as_posix()=='pdetector/physics.py':
            text=replace_function(text,'fingerprint',"def fingerprint():\n    from app_runtime import fingerprint as compiled_fingerprint\n    return compiled_fingerprint('PDetector')")
        if relative.as_posix()=='cae_training.py':
            text=text.replace('hashlib.sha256((ROOT/"simulator/quasi_3d_synthesizer.py").read_bytes()).hexdigest()',
                '__import__("app_runtime").source_sha256("simulator/quasi_3d_synthesizer.py")')
            text=text.replace('runpy.run_path(str(ROOT/"surrogate/train.py"), run_name="__main__")',
                'from surrogate.train import main as train_main\n        train_main()')
        if relative.as_posix()=='cae_mesh.py':
            first=text.index("    spec = importlib.util.spec_from_file_location") if '    spec = importlib.util.spec_from_file_location' in text else text.index("    spec=importlib.util.spec_from_file_location")
            end=text.index('\n',text.index('spec.loader.exec_module',first))
            text=text[:first]+'    import _lasers_mesher as mesher'+text[end:]
        if relative.as_posix()=='pdetector/validation.py':
            text=text.replace("hashlib.sha256((ROOT.parent/Path(name)).read_bytes()).hexdigest()",'__import__("app_runtime").source_sha256(name)')
        for old,new in imports.items():
            text=text.replace(old,new)
        if path.name=='__main__.py':
            relative=relative.with_name('application_cli.py')
        if relative.as_posix()=='cae_worker.py':
            relative=Path('cae_worker_native.py')
            public_stubs['cae_worker.py']='import sys\nfrom cae_worker_native import main\nmain(sys.argv[1])\n'
        destination=implementation/relative
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_text(text,encoding='utf-8')
        extensions.append(relative)
    if args.application=='TLaser' and not args.only_1d:
        for name in ['app_tlaser3d.py','assets/elmer/lasers_mesher.py']:
            original_hashes[name]=hashlib.sha256((source/name).read_bytes()).hexdigest()
        text=(source/'app_tlaser3d.py').read_text(encoding='utf-8-sig')
        for old,new in imports.items():
            text=text.replace(old,new)
        text=text.replace('\nimport calibrate\n','\nfrom calibration import calibrate\n')
        # The Streamlit bootstrap calls a function on every rerun, not a cached import.
        (implementation/'tlaser3d_app.py').write_text('def main():\n'+textwrap.indent(text,'    '),encoding='utf-8')
        extensions.append(Path('tlaser3d_app.py'))
        mesher=implementation/'_lasers_mesher.py'
        mesher.write_text((source/'assets/elmer/lasers_mesher.py').read_text(encoding='utf-8-sig'),encoding='utf-8')
        extensions.append(Path('_lasers_mesher.py'))
        public_stubs['app_tlaser3d.py']='from tlaser3d_app import main\nmain()\n'
    if args.application=='TLaser':
        public_stubs['app_tlaser1d.py']='from tlaser1d.ui import main\nmain()\n'
    shutil.copy2(HERE/'app_runtime.py',implementation/'app_runtime.py')
    extensions.append(Path('app_runtime.py'))
    for folder in {p.parent for p in extensions if p.parent!=Path('.')}:
        (implementation/folder/'__init__.py').touch(exist_ok=True)
        public_stubs.setdefault((folder/'__init__.py').as_posix(),'')
    setup='''from setuptools import setup,Extension
from Cython.Build import cythonize
from Cython.Compiler import Options
Options.docstrings=False
paths=PATHS
if __name__=='__main__':
    setup(name='compiled-application',ext_modules=cythonize([Extension(str(p[:-3]).replace('/','.'),[p],extra_compile_args=['/O2','/utf-8']) for p in paths],compiler_directives={'language_level':3,'annotation_typing':False,'infer_types':False,'binding':True,'embedsignature':True},nthreads=0))
'''.replace('PATHS',repr([p.as_posix() for p in extensions]))
    (implementation/'setup.py').write_text(setup,encoding='utf-8')
    subprocess.run([sys.executable,'setup.py','build_ext','--build-lib',str(bundle),'--build-temp',str(output/'objects'),'--parallel','2'],cwd=implementation,check=True)
    for relative,text in public_stubs.items():
        path=bundle/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text,encoding='utf-8')
    allowed={'.json','.npz','.npy','.zip','.pt','.png','.svg','.csv','.html','.md','.pdf','.sif','.boundary','.elements','.header','.names','.nodes','.toml','.vtu','.pvd','.msh','.stl','.log','.txt'}
    for relative in resources:
        path=source/relative
        if path.is_file():
            targets=[path]
        else:
            targets=[p for p in path.rglob('*') if p.is_file()]
        for item in targets:
            if item.suffix.lower() not in allowed or '__pycache__' in item.parts:
                continue
            target=bundle/item.relative_to(source);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(item,target)
    # Include the 1D public theme even in the small build probe.
    if args.application=='TLaser' and (source/'.streamlit/config.toml').exists():
        (bundle/'.streamlit').mkdir(exist_ok=True);shutil.copy2(source/'.streamlit/config.toml',bundle/'.streamlit/config.toml')
    manifest={'application':args.application,'python_abi':'cp312','platform':'win_amd64',
        'solver_fingerprints':fingerprints,'original_source_sha256':original_hashes,
        'compiled_sha256':{p.relative_to(bundle).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in bundle.rglob('*.pyd')},
        'public_bootstraps':list(public_stubs)}
    (bundle/'application_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps({'application':args.application,'compiled_modules':len(manifest['compiled_sha256']),'bundle':str(bundle)},indent=2))


if __name__=='__main__':
    main()
