"""Input-table conversion and independent model review for the web workspaces."""
from copy import deepcopy
import hashlib
import json
import numpy as np
from .config import validate, config_id, fingerprint
from .inference import metric_error, CURRENT_FLOOR, POWER_FLOOR, LIMITS


def model_identity(model):
    digest=hashlib.sha256(json.dumps(model.meta,sort_keys=True,allow_nan=False).encode())
    for key in sorted(model.arrays):
        value=np.ascontiguousarray(model.arrays[key])
        digest.update(key.encode())
        digest.update(str(value.dtype).encode())
        digest.update(str(value.shape).encode())
        digest.update(value.tobytes())
    return digest.hexdigest()


def verify_model(model,configuration,progress=None):
    """Always solve native physics afresh; never substitute saved training curves."""
    from .physics import solve_curve
    c=validate(configuration)
    reason=model.guard(c)
    if reason:
        raise ValueError(reason)
    predicted=model.predict(c)
    native=solve_curve(c,progress)
    errors={}
    for key,name,floor in [('current_A','current',CURRENT_FLOOR),('optical_power_W','power',POWER_FLOOR)]:
        actual=np.array([p[key] for p in native['points']])
        estimate=np.array([p[key] for p in predicted['points']])
        rms,maximum=metric_error(actual,estimate,floor)
        errors[name+'_rms']=rms
        errors[name+'_max']=maximum
    return {'app':'TLaser1D','schema_version':1,'kind':'model_verification',
        'configuration':c,'config_id':config_id(c),'solver_fingerprint':fingerprint(),
        'model_identity':model_identity(model),'native':native,'surrogate':predicted,
        'errors':errors,'limits':LIMITS,
        'passed':all(errors[k]<=limit for k,limit in LIMITS.items())}


def measurement_rows(measurement):
    return [{'voltage_V':p['voltage_V'],'current_mA':p['current_A']*1e3,
        'power_mW':p['optical_power_W']*1e3,'sigma_current_mA':p['sigma_current_A']*1e3,
        'sigma_power_mW':p['sigma_power_W']*1e3} for p in measurement['points']]


def edited_measurement(measurement,rows,known_config):
    from .calibrator import validate_measurement
    value=deepcopy(measurement)
    value['known_config']=validate(known_config)
    value['source']='user-edited LIV table; provenance supplied by user'
    value['points']=[{'voltage_V':float(p['voltage_V']),'current_A':float(p['current_mA'])/1e3,
        'optical_power_W':float(p['power_mW'])/1e3,'sigma_current_A':float(p['sigma_current_mA'])/1e3,
        'sigma_power_W':float(p['sigma_power_mW'])/1e3} for p in rows]
    return validate_measurement(value)


def target_rows(target):
    return [{'voltage_V':v,'current_mA':i*1e3,'power_mW':p*1e3}
        for v,i,p in zip(target['known_config']['voltages_V'],target['current_A'],target['optical_power_W'])]


def edited_target(target,rows,model):
    from .inverse import validate_target
    value=deepcopy(target)
    if [float(p['voltage_V']) for p in rows]!=value['known_config']['voltages_V']:
        raise ValueError('Target voltage grid must match the model')
    value['current_A']=[float(p['current_mA'])/1e3 for p in rows]
    value['optical_power_W']=[float(p['power_mW'])/1e3 for p in rows]
    value['source']='user-defined design target; not measured device data'
    return validate_target(value,model)


def target_points(target):
    return [{'voltage_V':v,'current_A':i,'optical_power_W':p}
        for v,i,p in zip(target['known_config']['voltages_V'],target['current_A'],target['optical_power_W'])]
