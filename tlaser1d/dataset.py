"""Whole-device train/validation/test splits; every curve is a fresh coupled solve."""
from copy import deepcopy
from pathlib import Path
import numpy as np
from .config import FEATURES, validate, fingerprint, config_id
from .store import write_json


def validate_domain(base, domain):
    validate(base)
    if not isinstance(domain, dict) or not 1 <= len(domain) <= 2:
        raise ValueError("Choose one or two trained features")
    for key, bounds in domain.items():
        if key not in FEATURES or not isinstance(bounds, (list, tuple)) or len(bounds) != 2:
            raise ValueError("Unsupported feature or bounds")
        a,b = bounds
        lo,hi = FEATURES[key]
        if isinstance(a,bool) or isinstance(b,bool) or not np.isfinite([a,b]).all() or not lo <= a < b <= hi:
            raise ValueError(f"Invalid domain for {key}")
        if not a <= base[key] <= b:
            raise ValueError("Base configuration must lie inside the training domain")
    return deepcopy(domain)


def case_at(base, domain, unit):
    c=deepcopy(base)
    if len(unit) != len(domain):
        raise ValueError("Feature dimension mismatch")
    for (key,(a,b)),u in zip(domain.items(),unit):
        if not np.isfinite(u) or not 0 <= u <= 1:
            raise ValueError("Unit coordinates must be in [0,1]")
        c[key]=float(a+(b-a)*u)
    return validate(c)


def generate(base, domain, output, train_count=9, validation_count=4, test_count=4, seed=621, progress=None):
    from .physics import solve_curve
    base=validate(base)
    domain=validate_domain(base,domain)
    if any(type(n) is not int or not 2 <= n <= 200 for n in (train_count,validation_count,test_count)):
        raise ValueError("Split sizes must be integers in [2,200]")
    rng=np.random.default_rng(seed)
    d=len(domain)
    if d==1:
        training=np.linspace(0,1,train_count)[:,None]
    else:
        training=rng.uniform(0,1,(train_count,d))
        training[:min(4,train_count)]=np.array([[0,0],[0,1],[1,0],[1,1]])[:min(4,train_count)]
    splits={"train":training,"validation":rng.uniform(.02,.98,(validation_count,d)),
            "test":rng.uniform(.02,.98,(test_count,d))}
    manifest={"app":"TLaser1D","schema_version":1,"base_config":base,"domain":domain,
        "solver_fingerprint":fingerprint(),"seed":seed,"split_unit":"whole device curves","rows":[]}
    output=Path(output)
    if (output/"manifest.json").exists():
        raise ValueError("Dataset already exists; choose a fresh output directory")
    for split,values in splits.items():
        for i,u in enumerate(values):
            c=case_at(base,domain,u)
            if progress:
                progress(f"{split} device {i+1}/{len(values)}")
            curve=solve_curve(c)
            relative=f"{split}_{i:03d}.json"
            write_json(output/relative,curve)
            manifest["rows"].append({"split":split,"unit":u.tolist(),"config_id":config_id(c),"path":relative})
            # Checkpoint never marks an incomplete dataset as ready for training.
            manifest["complete"]=False
            write_json(output/"manifest.json",manifest)
    manifest["complete"]=True
    write_json(output/"manifest.json",manifest)
    return manifest
