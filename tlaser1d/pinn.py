"""Discrete physics-informed neural field decoder with whole-device validation.

Only numeric JSON/NPZ is serialized. Training uses the actual sparse coupled
DD/Poisson/heat/photon residual and its Jacobian, not an asserted physics label.
"""
from copy import deepcopy
import io
import json
from pathlib import Path
import zipfile
import numpy as np
import torch
from torch import nn
from .config import validate, fingerprint, config_id
from .dataset import case_at, validate_domain
from .physics import LaserDevice, optical_mode
from .native.electrothermal import Q, VREF

DTYPE=torch.float64
CURRENT_FLOOR=1e-9
POWER_FLOOR=1e-8
LIMITS={"current_rms":.02,"current_max":.05,"power_rms":.05,"power_max":.10}


def polynomial(x):
    columns=[torch.ones((len(x),1),dtype=x.dtype),x,x*x,x*x*x,x*x*x*x]
    if x.shape[1]==2:
        columns += [x[:,0:1]*x[:,1:2]]
    return torch.cat(columns,dim=1)


def network(dim,out,width=32):
    net=nn.Sequential(nn.Linear(dim,width),nn.Tanh(),nn.Linear(width,width),nn.Tanh(),nn.Linear(width,out)).to(dtype=DTYPE)
    nn.init.zeros_(net[-1].weight)
    nn.init.zeros_(net[-1].bias)
    return net


def state_of(curve):
    values=[]
    for point,p in zip(curve["points"],curve["profiles"]):
        f=np.column_stack([p["potential_V"],p["electron_m3"],p["hole_m3"],p["temperature_K"]])
        values.append(np.r_[LaserDevice.unknowns(f).ravel(),np.log(point["photons_m3"])])
    return np.array(values)


class NativeConstraints(torch.autograd.Function):
    @staticmethod
    def forward(ctx,z,device):
        a=z.detach().cpu().numpy().copy()
        residual=device.coupled_residual(a)
        ctx.a,ctx.device,ctx.residual=a,device,residual
        return torch.as_tensor(np.arcsinh(residual),dtype=z.dtype,device=z.device)

    @staticmethod
    def backward(ctx,grad):
        value=ctx.device.coupled_jacobian(ctx.a).T @ (grad.detach().cpu().numpy()/np.sqrt(1+ctx.residual**2))
        return torch.as_tensor(value,dtype=grad.dtype,device=grad.device),None


def metric_error(reference,predicted,floor):
    r=np.abs(np.asarray(predicted)-reference)/np.maximum(abs(np.asarray(reference)),floor)
    return float(np.sqrt(np.mean(r*r))),float(np.max(r))


class Model:
    def __init__(self,meta,arrays):
        self.meta,self.arrays=meta,arrays
        self.net=network(len(meta["domain"]),meta["nv"]+len(arrays["basis"]),meta["width"])
        self.net.load_state_dict({k:torch.tensor(arrays["net_"+k],dtype=DTYPE) for k in self.net.state_dict()})
        self.net.eval()

    def raw(self,units):
        x=torch.tensor(np.asarray(units)*2-1,dtype=DTYPE)
        with torch.no_grad():
            return (polynomial(x)@torch.tensor(self.arrays["trend"],dtype=DTYPE)+self.net(x)).numpy()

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


def evaluate(model,rows):
    report=[]
    for row,curve in rows:
        i,p,_=model.decoded([row["unit"]])
        ir=[q["current_A"] for q in curve["points"]]
        pr=[q["optical_power_W"] for q in curve["points"]]
        a,b=metric_error(ir,i[0],CURRENT_FLOOR)
        e,f=metric_error(pr,p[0],POWER_FLOOR)
        report.append({"current_rms":a,"current_max":b,"power_rms":e,"power_max":f})
    return {"devices":report,"worst":{k:max(r[k] for r in report) for k in LIMITS},
        "passed":all(all(r[k]<=v for k,v in LIMITS.items()) for r in report)}


def train(dataset,output,epochs=600,physics_steps=30,progress=None):
    import json
    torch.set_num_threads(1)
    torch.manual_seed(621)
    if type(epochs) is not int or not 50<=epochs<=10000 or type(physics_steps) is not int or not 1<=physics_steps<=500:
        raise ValueError("epochs must be 50–10000 and physics_steps 1–500")
    dataset=Path(dataset)
    manifest=json.loads((dataset/"manifest.json").read_text(encoding="utf-8"))
    base=validate(manifest["base_config"])
    domain=validate_domain(base,manifest["domain"])
    if not manifest.get("complete") or manifest["solver_fingerprint"]!=fingerprint():
        raise ValueError("Dataset is incomplete or its physics fingerprint is stale")
    groups={"train":[],"validation":[],"test":[]}
    identifiers=set()
    for row in manifest["rows"]:
        if row["split"] not in groups or Path(row["path"]).name!=row["path"]:
            raise ValueError("Invalid dataset split or artifact path")
        curve=json.loads((dataset/row["path"]).read_text(encoding="utf-8"))
        expected=case_at(base,domain,row["unit"])
        identifier=config_id(expected)
        if identifier in identifiers or curve["config_id"]!=identifier or curve["config"]!=expected or curve["solver_fingerprint"]!=fingerprint():
            raise ValueError("Dataset has duplicate, mislabeled or stale device curves")
        if any(p["status"]!="converged" for p in curve["points"]):
            raise ValueError("Only converged independent physics curves may train a model")
        identifiers.add(identifier)
        groups[row["split"]].append((row,curve))
    if min(map(len,groups.values()))<2:
        raise ValueError("At least two whole devices per split are required")
    training=groups["train"]
    states=np.array([state_of(c).ravel() for _,c in training])
    offset=states.mean(0)
    state_scale=np.maximum(states.std(0),.03)
    normalized=(states-offset)/state_scale
    mean=normalized.mean(0)
    _,_,basis=np.linalg.svd(normalized-mean,full_matrices=False)
    basis=basis[:min(12,len(training)-1)]
    coeff=(normalized-mean)@basis.T
    coeff_scale=np.maximum(coeff.std(0),1e-8)
    ci=np.arcsinh(np.array([[p["current_A"] for p in c["points"]] for _,c in training])/CURRENT_FLOOR)
    cm=ci.mean(0)
    cs=np.maximum(ci.std(0),.1)
    target=np.column_stack(((ci-cm)/cs,coeff/coeff_scale))
    x=torch.tensor(np.array([r["unit"] for r,_ in training])*2-1,dtype=DTYPE)
    y=torch.tensor(target,dtype=DTYPE)
    trend=np.linalg.lstsq(polynomial(x).numpy(),target,rcond=1e-9)[0]
    fixed=polynomial(x)@torch.tensor(trend,dtype=DTYPE)
    net=network(x.shape[1],target.shape[1])
    opt=torch.optim.Adam(net.parameters(),lr=.004)
    for _ in range(epochs):
        opt.zero_grad()
        loss=((fixed+net(x)-y)**2).mean()
        loss.backward()
        opt.step()
    nv=len(base["voltages_V"])
    state_size=state_of(training[0][1]).shape[1]
    mode=optical_mode(base)
    d0=LaserDevice(base,0.,mode)
    power_coefficient=d0.vg*(d0.mirror_front+d0.mirror_rear)*d0.photon_energy*d0.area*d0.mode_length
    # Native residual collocation only uses training devices; validation/test stay untouched.
    collocation=[]
    for i in sorted(set([0,len(training)//2,len(training)-1])):
        row,curve=training[i]
        c=curve["config"]
        mode_i=optical_mode(c)
        for j in (nv//2,nv-1):
            d=LaserDevice(c,c["voltages_V"][j],mode_i)
            f=d.fields(state_of(curve)[j,:-1].reshape(d.N,4))
            cf=np.r_[1/d.dx[0],1/d.dx[:-1]+1/d.dx[1:],1/d.dx[-1]]
            for field,mu in ((1,d.material.mu_n),(2,d.material.mu_p)):
                d.scales[:,field]=np.maximum(d.scales[:,field],Q*mu*VREF*cf*f[:,field])
            collocation.append((i,j,d))
    bt=torch.tensor(basis,dtype=DTYPE)
    st=torch.tensor(state_scale,dtype=DTYPE)
    ot=torch.tensor(offset,dtype=DTYPE)
    mt=torch.tensor(mean,dtype=DTYPE)
    ct=torch.tensor(coeff_scale,dtype=DTYPE)
    opt=torch.optim.Adam(net.parameters(),lr=1e-4)
    history=[]
    for step in range(physics_steps):
        opt.zero_grad()
        value=fixed+net(x)
        data_loss=((value-y)**2).mean()
        i,j,d=collocation[step%len(collocation)]
        decoded=((mt+(value[i,nv:]*ct)@bt)*st+ot).reshape(nv,state_size)
        residual=NativeConstraints.apply(decoded[j],d)
        field=residual[:-1].reshape(-1,4)
        physical=field.square().mean()+residual[-1].square()+.2*field[[0,-1]].square().mean()
        loss=data_loss+.001*physical
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite physics loss; training was not accepted")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
        opt.step()
        history.append({"step":step,"data":float(data_loss.detach()),"native_physics":float(physical.detach())})
    arrays={"state_offset":offset,"state_scale":state_scale,"state_mean":mean,"basis":basis,
        "coeff_scale":coeff_scale,"current_mean":cm,"current_scale":cs,"trend":trend}
    arrays.update({"net_"+k:v.detach().numpy() for k,v in net.state_dict().items()})
    meta={"format":1,"app":"TLaser1D","kind":"discrete_PINN","base_config":base,"domain":domain,
        "solver_fingerprint":fingerprint(),"nv":nv,"state_size":state_size,"width":32,
        "power_coefficient":float(power_coefficient),"accepted":False,"limits":LIMITS,
        "floors":{"current_A":CURRENT_FLOOR,"power_W":POWER_FLOOR},
        "split_counts":{k:len(v) for k,v in groups.items()},"training_ids":[r["config_id"] for r,_ in training],
        "physics_steps":physics_steps,"epochs":epochs,"training_history":history,
        "field_status":"Approximate neural fields; not Newton-converged. No measured-device accuracy claim.",
        "method":"Quartic trend + two-tanh-layer neural POD decoder; native sparse DD/Poisson/heat/photon Jacobian backpropagation"}
    model=Model(meta,arrays)
    meta["validation"]=evaluate(model,groups["validation"])
    meta["accepted"]=meta["validation"]["passed"]
    # Test performance is reported after gating; never used to change training or acceptance.
    meta["independent_test"]=evaluate(model,groups["test"])
    save(model,output)
    if progress:
        progress(f"Model accepted: {meta['accepted']}; validation {meta['validation']['worst']}")
    return model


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
        for key,v in network(len(meta["domain"]),meta["nv"]+modes).state_dict().items():
            expected["net_"+key]=tuple(v.shape)
        if set(arrays)!=set(expected) or any(arrays[k].shape!=shape for k,shape in expected.items()):
            raise ValueError("Invalid model array shapes")
        if any(np.any(arrays[k]<=0) for k in ["state_scale","current_scale","coeff_scale"]):
            raise ValueError("Model scales must be positive")
        if meta.get("accepted") and (not meta.get("validation",{}).get("passed") or
            any(meta["validation"]["worst"][k]>v for k,v in LIMITS.items())):
            raise ValueError("Model acceptance metadata contradicts its validation errors")
    return Model(meta,arrays)
