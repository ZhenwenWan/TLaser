"""Portable numeric inference for the trained PINN; PyTorch is needed only for training.

Executes the same float64 quartic trend, dense/tanh layers and POD decoder.
Bundle validation, acceptance and input-domain guards remain enforced.
"""
from copy import deepcopy
import io
import json
from pathlib import Path
import zipfile
import numpy as np
from .config import validate, fingerprint, config_id

CURRENT_FLOOR=1e-9
POWER_FLOOR=1e-8
LIMITS={"current_rms":.02,"current_max":.05,"power_rms":.05,"power_max":.10}


def polynomial(x):
    columns=[np.ones((len(x),1)),x,x*x,x*x*x,x*x*x*x]
    if x.shape[1]==2:
        columns.append(x[:,0:1]*x[:,1:2])
    return np.concatenate(columns,axis=1)


def metric_error(reference,predicted,floor):
    r=np.abs(np.asarray(predicted)-reference)/np.maximum(abs(np.asarray(reference)),floor)
    return float(np.sqrt(np.mean(r*r))),float(np.max(r))


def validate_domain(base,domain):
    from .dataset import validate_domain as check
    return check(base,domain)


class Model:
    def __init__(self,meta,arrays):
        self.meta,self.arrays=meta,arrays

    def raw(self,units):
        x=np.asarray(units,dtype=float)*2-1
        a=self.arrays
        hidden=np.tanh(x@a["net_0.weight"].T+a["net_0.bias"])
        hidden=np.tanh(hidden@a["net_2.weight"].T+a["net_2.bias"])
        return polynomial(x)@a["trend"]+hidden@a["net_4.weight"].T+a["net_4.bias"]

    def decoded(self,units):
        raw=self.raw(units)
        nv=self.meta["nv"]
        current=CURRENT_FLOOR*np.sinh(raw[:,:nv]*self.arrays["current_scale"]+self.arrays["current_mean"])
        normalized=self.arrays["state_mean"]+(raw[:,nv:]*self.arrays["coeff_scale"])@self.arrays["basis"]
        z=normalized*self.arrays["state_scale"]+self.arrays["state_offset"]
        states=z.reshape(len(raw),nv,self.meta["state_size"])
        power=self.meta["power_coefficient"]*np.exp(states[:,:,-1])
        # Mirror loss times mode volume cancels cavity length but scales with ridge width.
        if "ridge_width_um" in self.meta["domain"]:
            column=list(self.meta["domain"]).index("ridge_width_um")
            a,b=self.meta["domain"]["ridge_width_um"]
            widths=a+(b-a)*np.asarray(units)[:,column]
            power*=widths[:,None]/self.meta["base_config"]["ridge_width_um"]
        return current,power,states

    def guard(self,raw,require_valid=True):
        c=validate(raw)
        if self.meta["solver_fingerprint"]!=fingerprint():
            return "Physics changed; generate a new dataset and retrain"
        if require_valid and not self.meta.get("accepted",False):
            return "Model did not pass held-out current and power acceptance limits"
        base=deepcopy(self.meta["base_config"])
        other=deepcopy(c)
        for key,(a,b) in self.meta["domain"].items():
            if not a <= c[key] <= b:
                return key+" is outside the trained domain"
            other[key]=base[key]
        if other!=base:
            return "A fixed layer, mesh, material, operating condition or voltage grid differs from training"
        return None

    def unit(self,c):
        return [(c[k]-a)/(b-a) for k,(a,b) in self.meta["domain"].items()]

    def predict(self,raw,require_valid=True):
        from .physics import LaserDevice, optical_mode
        c=validate(raw)
        reason=self.guard(c,require_valid)
        if reason:
            raise ValueError(reason)
        current,power,states=self.decoded([self.unit(c)])
        mode=optical_mode(c)
        points,profiles=[],[]
        for j,v in enumerate(c["voltages_V"]):
            d=LaserDevice(c,v,mode)
            z=states[0,j]
            if not d._admissible(z[:-1].reshape(d.N,4)) or not np.isfinite(z).all():
                raise ValueError("Neural fields are outside the physical admissibility interval")
            f=d.fields(z[:-1].reshape(d.N,4))
            if v>0 and current[0,j]<0:
                raise ValueError("Neural prediction has negative forward terminal current")
            total=float(power[0,j])
            frac=d.mirror_front/(d.mirror_front+d.mirror_rear)
            points.append({"voltage_V":v,"current_A":float(current[0,j]),"optical_power_W":total,
                "front_power_W":total*frac,"rear_power_W":total*(1-frac),"peak_temperature_K":float(f[:,3].max()),
                "photons_m3":float(np.exp(z[-1])),"status":"surrogate"})
            residual=d.coupled_residual(z)
            profiles.append({"voltage_V":v,"x_m":d.x.tolist(),"potential_V":f[:,0].tolist(),
                "electron_m3":f[:,1].tolist(),"hole_m3":f[:,2].tolist(),"temperature_K":f[:,3].tolist(),
                "donors_m3":d.nd.tolist(),"acceptors_m3":d.na.tolist(),
                "diagnostics":{"field_status":"Approximate neural fields; not Newton-converged",
                    "maximum_residual":float(abs(residual).max())}})
        return {"app":"TLaser1D","schema_version":1,"engine":"PINN","config":c,
            "config_id":config_id(c),"solver_fingerprint":fingerprint(),"points":points,"profiles":profiles,
            "scope":"Discrete physics-informed neural approximation of five-layer coupled fields and LIV",
            "mode":{k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in mode.items()},
            "validation":deepcopy(self.meta["validation"])}


def save(model,output):
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    data=io.BytesIO()
    np.savez_compressed(data,**model.arrays)
    with zipfile.ZipFile(output/"model.zip","w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("metadata.json",json.dumps(model.meta,indent=2,allow_nan=False))
        z.writestr("arrays.npz",data.getvalue())
    from .store import write_json
    write_json(output/"metadata.json",model.meta)
    return output/"model.zip"


def load(source):
    if isinstance(source,(str,Path)):
        source=Path(source)
        source=source/"model.zip" if source.is_dir() else source
    elif isinstance(source,bytes):
        source=io.BytesIO(source)
    with zipfile.ZipFile(source) as z:
        if set(z.namelist())!={"metadata.json","arrays.npz"} or len(z.infolist())!=2 or sum(v.file_size for v in z.infolist())>32_000_000:
            raise ValueError("Expected a numeric-only model bundle up to 32 MB")
        meta=json.loads(z.read("metadata.json"))
        if meta.get("format")!=1 or meta.get("app")!="TLaser1D" or meta.get("kind")!="discrete_PINN" or meta.get("width")!=32:
            raise ValueError("Unsupported model metadata")
        base=validate(meta["base_config"])
        validate_domain(base,meta["domain"])
        n=5*base["cells_per_layer"]+1
        if meta.get("nv")!=len(base["voltages_V"]) or meta.get("state_size")!=n*4+1:
            raise ValueError("Model shape disagrees with the five-layer mesh")
        with np.load(io.BytesIO(z.read("arrays.npz")),allow_pickle=False) as archive:
            if sum(v.file_size for v in zipfile.ZipFile(io.BytesIO(z.read("arrays.npz"))).infolist())>64_000_000:
                raise ValueError("Expanded arrays exceed 64 MB")
            arrays={key:archive[key].copy() for key in archive.files}
        if any(a.dtype.kind not in "fi" or not np.isfinite(a).all() for a in arrays.values()):
            raise ValueError("Model contains nonfinite or nonnumeric arrays")
        modes=len(arrays.get("basis",[]))
        if not 1<=modes<=12:
            raise ValueError("Invalid decoder rank")
        total=meta["nv"]*meta["state_size"]
        expected={"state_offset":(total,),"state_scale":(total,),"state_mean":(total,),
            "basis":(modes,total),"coeff_scale":(modes,),"current_mean":(meta["nv"],),"current_scale":(meta["nv"],)}
        poly_dim=1+4*len(meta["domain"])+(1 if len(meta["domain"])==2 else 0)
        expected["trend"]=(poly_dim,meta["nv"]+modes)
        dim=len(meta["domain"])
        out=meta["nv"]+modes
        expected.update({"net_0.weight":(32,dim),"net_0.bias":(32,),
            "net_2.weight":(32,32),"net_2.bias":(32,),
            "net_4.weight":(out,32),"net_4.bias":(out,)})
        if set(arrays)!=set(expected) or any(arrays[k].shape!=shape for k,shape in expected.items()):
            raise ValueError("Invalid model array shapes")
        if any(np.any(arrays[k]<=0) for k in ["state_scale","current_scale","coeff_scale"]):
            raise ValueError("Model scales must be positive")
        if meta.get("accepted") and (not meta.get("validation",{}).get("passed") or
            any(meta["validation"]["worst"][k]>v for k,v in LIMITS.items())):
            raise ValueError("Model acceptance metadata contradicts its validation errors")
    return Model(meta,arrays)
