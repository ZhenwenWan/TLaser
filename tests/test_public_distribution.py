"""Prevent accidental source/build-artifact publication in binary archives."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('public_package_recipe',ROOT/'distribution/package_windows.py')
recipe=importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)


class PublicDistributionTests(unittest.TestCase):
    def bundle(self,root):
        bundle=root/'application';bundle.mkdir()
        (bundle/'application_manifest.json').write_text(json.dumps({'application':'TLaser',
            'public_bootstraps':['start.py'],'compiled_sha256':{}}))
        (bundle/'start.py').write_text('from application import main\nmain()\n')
        return bundle

    def test_rejects_implementation_and_debug_material(self):
        for name in ['private.py','module.c','module.pdb','.git/config']:
            with self.subTest(name=name),tempfile.TemporaryDirectory() as folder:
                root=Path(folder);bundle=self.bundle(root)
                file=bundle/name;file.parent.mkdir(exist_ok=True);file.write_text('private')
                with self.assertRaises(ValueError):
                    recipe.archive(bundle,root/'public.zip')

    def test_keeps_declared_bootstrap_and_omits_local_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);bundle=self.bundle(root)
            for name in ['.venv/secret.py','tlaser1d/workspace/local.json','__pycache__/cached.pyc','runs/tlaser1d/local.json','installation.json']:
                file=bundle/name;file.parent.mkdir(parents=True,exist_ok=True);file.write_text('local')
            recipe.archive(bundle,root/'public.zip')
            with zipfile.ZipFile(root/'public.zip') as archive:
                self.assertEqual(set(archive.namelist()),{'TLaser/application_manifest.json','TLaser/start.py'})

    def test_rejects_implementation_hidden_in_resource_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);bundle=self.bundle(root)
            with zipfile.ZipFile(bundle/'model.zip','w') as archive:
                archive.writestr('internal/private.py','private implementation')
            with self.assertRaises(ValueError):
                recipe.archive(bundle,root/'public.zip')

    def test_public_source_distribution_includes_only_declared_implementation(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);bundle=self.bundle(root)
            (bundle/'application.py').write_text('def main(): pass\n')
            manifest=json.loads((bundle/'application_manifest.json').read_text())
            manifest.update(distribution='public_source',public_sources=['application.py'])
            (bundle/'application_manifest.json').write_text(json.dumps(manifest))
            recipe.archive(bundle,root/'public.zip')
            with zipfile.ZipFile(root/'public.zip') as archive:
                self.assertIn('TLaser/application.py',archive.namelist())


if __name__=='__main__':
    unittest.main()
