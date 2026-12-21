"""Build the private-source public TLaser brochures."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name('build_private_pages.py')),run_name='__main__')
