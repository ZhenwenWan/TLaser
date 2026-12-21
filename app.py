"""Backward-compatible entry point for TLaser3D. TLaser1D uses app_tlaser1d.py."""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).with_name("app_tlaser3d.py")), run_name="__main__")
