"""Bounded weighted LIV calibration and independent coupled-physics recheck."""
from copy import deepcopy
import csv
import io
import json
import numpy as np
from scipy.optimize import least_squares
from .config import validate, config_id
from .physics import solve_curve
from .inference import CURRENT_FLOOR, POWER_FLOOR, metric_error


def synthetic_measurement(c):
    curve=solve_curve(c)
    return {"app":"TLaser1D","schema_version":1,"source":"synthetic simulator demonstration",
        "known_config":deepcopy(c),"points":[{
            "voltage_V":p["voltage_V"],"current_A":p["current_A"],"optical_power_W":p["optical_power_W"],
            "sigma_current_A":max(abs(p["current_A"])*.01,CURRENT_FLOOR),
            "sigma_power_W":max(p["optical_power_W"]*.01,POWER_FLOOR)} for p in curve["points"]]}


def parse_measurement(content, filename, known_config=None):
    if len(content)>5_000_000:
        raise ValueError("Measurement exceeds 5 MB")
    text=content.decode("utf-8-sig") if isinstance(content,bytes) else content
    if filename.lower().endswith(".csv"):
        if known_config is None:
            raise ValueError("CSV needs an explicit known configuration")
        rows=list(csv.DictReader(io.StringIO(text)))
        required={"voltage_V","current_A","optical_power_W","sigma_current_A","sigma_power_W"}
        if not rows or set(rows[0])!=required:
            raise ValueError("CSV columns: voltage_V,current_A,optical_power_W,sigma_current_A,sigma_power_W")
        value={"schema_version":1,"app":"TLaser1D","known_config":known_config,
            "source":"uploaded measurement; provenance supplied by user",
            "points":[{k:float(v) for k,v in row.items()} for row in rows]}
    else:
        value=json.loads(text)
    return validate_measurement(value)


def validate_measurement(raw):
    if not isinstance(raw,dict) or raw.get("schema_version")!=1 or raw.get("app")!="TLaser1D":
        raise ValueError("Expected TLaser1D measurement schema version 1")
    c=validate(raw.get("known_config"))
    points=raw.get("points")
    if not isinstance(points,list) or len(points)!=len(c["voltages_V"]):
        raise ValueError("Measurement must match every point on the known voltage grid")
    required={"voltage_V","current_A","optical_power_W","sigma_current_A","sigma_power_W"}
    for v,p in zip(c["voltages_V"],points):
        if not isinstance(p,dict) or set(p)!=required:
            raise ValueError("Measurement requires voltage, current, total optical power and both uncertainties")
        if any(isinstance(p[k],bool) or not isinstance(p[k],(int,float)) for k in required) or not np.isfinite(list(p.values())).all():
            raise ValueError("All measurement values must be finite numbers")
        if p["voltage_V"]!=v or p["sigma_current_A"]<=0 or p["sigma_power_W"]<=0 or p["optical_power_W"]<0:
            raise ValueError("Invalid measurement grid, power or uncertainties")
    return deepcopy(raw)


def fit(model, measurement, selected, bounds=None, progress=None):
    m=validate_measurement(measurement)
    base=m["known_config"]
    reason=model.guard(base)
    if reason:
        raise ValueError(reason)
    if not isinstance(selected,list) or not selected or len(set(selected))!=len(selected) or any(k not in model.meta["domain"] for k in selected):
        raise ValueError("Select distinct options within the trained model domain")
    domain=model.meta["domain"]
    bounds=bounds or {k:domain[k] for k in selected}
    if set(bounds)!=set(selected):
        raise ValueError("Supply bounds for exactly the selected unknowns")
    low,high=[],[]
    for k in selected:
        a,b=bounds[k]
        lo,hi=domain[k]
        if not np.isfinite([a,b]).all() or not lo<=a<b<=hi or not a<=base[k]<=b:
            raise ValueError("Fit bounds/initial guess must be within the trained domain")
        low.append(a)
        high.append(b)
    low,high=np.array(low),np.array(high)
    span=high-low
    obs_i=np.array([p["current_A"] for p in m["points"]])
    obs_p=np.array([p["optical_power_W"] for p in m["points"]])
    err=model.meta["validation"]["worst"]
    si=np.hypot([p["sigma_current_A"] for p in m["points"]],err["current_rms"]*np.maximum(abs(obs_i),CURRENT_FLOOR))
    sp=np.hypot([p["sigma_power_W"] for p in m["points"]],err["power_rms"]*np.maximum(obs_p,POWER_FLOOR))

    def candidate(u):
        c=deepcopy(base)
        c.update({k:float(v) for k,v in zip(selected,low+span*u)})
        return c

    def residual(u):
        c=candidate(u)
        i,p,_=model.decoded([model.unit(c)])
        return np.r_[(i[0]-obs_i)/si,(p[0]-obs_p)/sp]

    initial=(np.array([base[k] for k in selected])-low)/span
    before=model.predict(base)
    result=least_squares(residual,initial,bounds=(np.zeros(len(low)),np.ones(len(low))),max_nfev=200,
        xtol=1e-10,ftol=1e-10,gtol=1e-10,diff_step=1e-4)
    estimated=candidate(result.x)
    after=model.predict(estimated)
    if progress:
        progress("Rechecking fitted parameters with the independent coupled simulator")
    physics=solve_curve(estimated)
    sv=np.linalg.svd(result.jac,compute_uv=False)
    rank=int(np.sum(sv>max(sv[0]*1e-7,1e-12)))
    covariance=np.linalg.pinv(result.jac.T@result.jac)
    uncertainty=span*np.sqrt(np.maximum(np.diag(covariance),0.)) if rank==len(selected) else np.full(len(selected),np.nan)
    pi=[p["current_A"] for p in physics["points"]]
    pp=[p["optical_power_W"] for p in physics["points"]]
    ir,im=metric_error(obs_i,pi,CURRENT_FLOOR)
    pr,pm=metric_error(obs_p,pp,POWER_FLOOR)
    at_bound=bool(np.any((result.x<.001)|(result.x>.999)))
    accepted=bool(result.success and rank==len(selected) and ir<=.05 and pr<=.10)
    return {"app":"TLaser1D","schema_version":1,"kind":"calibration","measurement":m,
        "selected":selected,"bounds":bounds,"estimated_config":estimated,"config_id":config_id(estimated),
        "accepted":accepted,"optimizer_success":bool(result.success),"message":result.message,
        "at_bound":at_bound,"evaluations":int(result.nfev),"rank":rank,"singular_values":sv.tolist(),
        "local_sigma":{k:float(v) if np.isfinite(v) else None for k,v in zip(selected,uncertainty)},
        "identifiability":"Local weighted sensitivity only; this does not prove global parameter uniqueness. Bound-constrained uncertainties are approximate.",
        "weighted_residuals":result.fun.tolist(),"before":before,"after":after,"physics_recheck":physics,
        "physics_error":{"current_rms":ir,"current_max":im,"power_rms":pr,"power_max":pm}}
