"""Versioned five-layer schema. Public geometry is um, doping cm^-3; solver uses SI."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

ROLES = ["n-cladding", "n-waveguide", "active", "p-waveguide", "p-cladding"]
FEATURES = {
    "internal_loss_m1": (100., 5000.),
    "gain_m1": (500., 15000.),
    "tau_s": (2e-10, 2e-8),
    "thermal_resistance_K_W": (1., 300.),
    "cavity_length_um": (100., 2000.),
    "ridge_width_um": (1., 20.),
}


def default_config():
    return {
        "schema_version": 1, "app": "TLaser1D",
        "layers": [
            {"role": role, "thickness_um": thickness, "donor_cm3": nd,
             "acceptor_cm3": na, "index": index, "kappa_W_mK": kappa}
            for role, thickness, nd, na, index, kappa in zip(
                ROLES, [1., .15, .10, .15, 1.], [5e17, 1e17, 0., 0., 0.],
                [0., 0., 0., 1e17, 5e17], [3.17, 3.40, 3.55, 3.40, 3.17],
                [68., 20., 10., 20., 68.])],
        "cavity_length_um": 300., "ridge_width_um": 3.,
        "rear_reflectivity": .90, "front_reflectivity": .30,
        "wavelength_nm": 1550., "ambient_K": 300.,
        "voltages_V": [0., .2, .4, .55, .65, .70, .75, .80, .85, .90],
        "cells_per_layer": 16, "isothermal": False,
        "thermal_resistance_K_W": 30., "internal_loss_m1": 1000.,
        "gain_m1": 12000., "transparency_m3": 1e23,
        "group_index": 3.6, "beta": 1e-4,
        "tau_s": 2e-9, "B_m3_s": 1e-16, "C_m6_s": 3e-41,
        "intrinsic_m3": 1e18, "electron_mobility_m2_Vs": .10,
        "hole_mobility_m2_Vs": .015,
    }


def _number(value, name, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(f"{name} must be finite and in [{lo:g}, {hi:g}]")


def validate(raw):
    if not isinstance(raw, dict):
        raise ValueError("A configuration must be a JSON object")
    template = default_config()
    if set(raw) != set(template) or raw.get("schema_version") != 1 or raw.get("app") != "TLaser1D":
        raise ValueError("Expected the complete TLaser1D schema version 1 (no unknown fields)")
    c = deepcopy(raw)
    if not isinstance(c["layers"], list) or len(c["layers"]) != 5:
        raise ValueError("Exactly five layers are required")
    for role, layer in zip(ROLES, c["layers"]):
        if not isinstance(layer, dict) or set(layer) != set(template["layers"][0]) or layer["role"] != role:
            raise ValueError(f"Expected fixed layer role {role}")
        for key, lo, hi in [("thickness_um", .02, 5.), ("donor_cm3", 0., 1e18),
                             ("acceptor_cm3", 0., 1e18), ("index", 1., 5.), ("kappa_W_mK", 1., 500.)]:
            _number(layer[key], key, lo, hi)
    bounds = dict(FEATURES, wavelength_nm=(1000., 2000.), ambient_K=(280., 380.),
        rear_reflectivity=(.01, .999), front_reflectivity=(.01, .999),
        transparency_m3=(1e22, 1e25), group_index=(1., 6.), beta=(1e-8, .01),
        B_m3_s=(1e-18, 1e-14), C_m6_s=(0., 1e-39), intrinsic_m3=(1e16, 1e20),
        electron_mobility_m2_Vs=(.001, 1.), hole_mobility_m2_Vs=(.0001, .2))
    for key, limits in bounds.items():
        _number(c[key], key, *limits)
    if type(c["cells_per_layer"]) is not int or not 8 <= c["cells_per_layer"] <= 96:
        raise ValueError("cells_per_layer must be an integer from 8 to 96")
    if type(c["isothermal"]) is not bool:
        raise ValueError("isothermal must be boolean")
    v = c["voltages_V"]
    if not isinstance(v, list) or not 2 <= len(v) <= 61:
        raise ValueError("Supply 2–61 strictly increasing forward voltages starting at zero")
    for voltage in v:
        _number(voltage, "voltage_V", 0., 1.2)
    if v[0] != 0. or any(a >= b for a, b in zip(v, v[1:])):
        raise ValueError("Forward voltages must start at zero and strictly increase")
    return c


def dumps(c):
    return json.dumps(validate(c), indent=2, allow_nan=False, ensure_ascii=False)


def config_id(c):
    return hashlib.sha256(json.dumps(validate(c), sort_keys=True, allow_nan=False).encode()).hexdigest()


def fingerprint(root=None):
    # Git may convert source line endings on checkout. Hash the same UTF-8/LF
    # text on Windows and Unix so provenance guards track code, not checkout style.
    root = Path(root) if root is not None else Path(__file__).parent
    return hashlib.sha256(b"".join((root / p).read_text(encoding="utf-8-sig").encode("utf-8") for p in
        ["config.py", "physics.py", "native/electrothermal.py", "native/carriers.py"])).hexdigest()
