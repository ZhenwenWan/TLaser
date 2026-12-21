"""Persistent simulator-in-the-loop search with gated neural feedback updates."""
from copy import deepcopy
import json
from pathlib import Path
from shutil import copyfile
import numpy as np
from .config import validate, config_id, fingerprint
from .dataset import case_at
from .physics import solve_curve
from .inference import load, metric_error, CURRENT_FLOOR, POWER_FLOOR
from .store import write_json


def validate_target(target,model):
    if not isinstance(target,dict) or target.get("app")!="TLaser1D" or target.get("schema_version")!=1:
        raise ValueError("Expected a TLaser1D target")
    c=validate(target.get("known_config"))
    reason=model.guard(c)
    if reason:
        raise ValueError(reason)
    for key in ("current_A","optical_power_W"):
        a=np.asarray(target.get(key),dtype=float)
        if a.shape!=(len(c["voltages_V"]),) or not np.isfinite(a).all() or (key=="optical_power_W" and np.any(a<0)):
            raise ValueError("Target arrays must match the known voltage grid and be finite")
    return deepcopy(target)


def target_from_curve(curve):
    if curve.get("app")!="TLaser1D" or curve.get("engine")!="physics":
        raise ValueError("A target example must come from an independent physics curve")
    return {"app":"TLaser1D","schema_version":1,"known_config":deepcopy(curve["config"]),
        "current_A":[p["current_A"] for p in curve["points"]],
        "optical_power_W":[p["optical_power_W"] for p in curve["points"]],
        "source":"synthetic simulator target; not measured device data"}


def score(target,i,p):
    ir,_=metric_error(target["current_A"],i,CURRENT_FLOOR)
    pr,_=metric_error(target["optical_power_W"],p,POWER_FLOOR)
    return float(np.hypot(ir,pr))


def create(target,model_path,dataset,output,seed=621):
    model=load(model_path)
    target=validate_target(target,model)
    output=Path(output).resolve()
    if (output/"campaign.json").exists():
        raise ValueError("Campaign already exists; reopen it or choose a fresh output directory")
    output.mkdir(parents=True,exist_ok=True)
    dataset=Path(dataset)
    manifest=json.loads((dataset/"manifest.json").read_text(encoding="utf-8"))
    if not manifest.get("complete") or manifest["solver_fingerprint"]!=fingerprint() or manifest["base_config"]!=model.meta["base_config"] or manifest["domain"]!=model.meta["domain"]:
        raise ValueError("Campaign requires the complete dataset used to train this model")
    # A private copy makes feedback resumable without changing released evidence.
    (output/"dataset").mkdir(exist_ok=True)
    for row in manifest["rows"]:
        if Path(row["path"]).name!=row["path"]:
            raise ValueError("Invalid dataset path")
        copyfile(dataset/row["path"],output/"dataset"/row["path"])
    write_json(output/"dataset/manifest.json",manifest)
    source=Path(model_path)
    source=source/"model.zip" if source.is_dir() else source
    copyfile(source,output/"active_model.zip")
    campaign={"app":"TLaser1D","schema_version":1,"kind":"inverse_campaign","seed":seed,
        "target":target,"solver_fingerprint":fingerprint(),"experiments":[],"active_model":"active_model.zip",
        "status":"ready","limits":"Bounded candidate search; no global-optimum or infeasibility guarantee. Repeated validation gates introduce selection bias."}
    write_json(output/"campaign.json",campaign)
    return campaign


def step(output,steps=1,progress=None):
    from .pinn import train
    if type(steps) is not int or not 1<=steps<=10:
        raise ValueError("Run 1–10 iterations at a time")
    output=Path(output)
    campaign=json.loads((output/"campaign.json").read_text(encoding="utf-8"))
    if campaign["solver_fingerprint"]!=fingerprint():
        raise ValueError("Campaign physics is stale")
    if campaign.get("status")=="feedback_pending":
        # Finish the saved experiment before proposing anything new. The checkpoint
        # is durable before feedback starts, so recovery never reruns that solve.
        experiment=campaign["experiments"][-1]
        model=load(output/campaign["active_model"])
        manifest=json.loads((output/"dataset/manifest.json").read_text(encoding="utf-8"))
        if experiment["config_id"] not in {r["config_id"] for r in manifest["rows"]}:
            copyfile(output/experiment["path"],output/"dataset"/experiment["path"])
            manifest["rows"].append({"split":"train","unit":model.unit(experiment["configuration"]),
                "config_id":experiment["config_id"],"path":experiment["path"]})
            write_json(output/"dataset/manifest.json",manifest)
        trial=train(output/"dataset",output/f"trial_{experiment['iteration']:03d}",epochs=300,physics_steps=12,progress=progress)
        experiment["trial_validation"]=trial.meta["validation"]
        experiment["feedback"]="accepted" if trial.meta["accepted"] else "rejected_by_heldout_gate"
        if trial.meta["accepted"]:
            temporary=output/"next_model.zip"
            copyfile(output/f"trial_{experiment['iteration']:03d}/model.zip",temporary)
            temporary.replace(output/"active_model.zip")
        campaign["status"]="ready"
        campaign["best_verified_score"]=min(e["verified_score"] for e in campaign["experiments"])
        write_json(output/"campaign.json",campaign)
        steps-=1
    for _ in range(steps):
        iteration=len(campaign["experiments"])+1
        model=load(output/campaign["active_model"])
        target=validate_target(campaign["target"],model)
        domain=model.meta["domain"]
        rng=np.random.default_rng(campaign["seed"]+iteration)
        candidates=rng.uniform(0,1,(400,len(domain)))
        currents,powers,_=model.decoded(candidates)
        order=sorted(range(len(candidates)),key=lambda i:score(target,currents[i],powers[i]))
        manifest=json.loads((output/"dataset/manifest.json").read_text(encoding="utf-8"))
        seen={r["config_id"] for r in manifest["rows"]}
        index=next((i for i in order if config_id(case_at(model.meta["base_config"],domain,candidates[i])) not in seen),None)
        if index is None:
            raise ValueError("No unseen candidate available")
        c=case_at(model.meta["base_config"],domain,candidates[index])
        if progress:
            progress(f"Experiment {iteration}: independent simulator solve")
        curve=solve_curve(c)
        exp_path=f"experiment_{iteration:03d}.json"
        write_json(output/exp_path,curve)
        actual=score(target,[p["current_A"] for p in curve["points"]],[p["optical_power_W"] for p in curve["points"]])
        # Record experimental truth before attempting the optional model update.
        experiment={"iteration":iteration,"path":exp_path,"config_id":curve["config_id"],
            "configuration":c,"predicted_score":score(target,currents[index],powers[index]),
            "verified_score":actual,"feedback":"pending"}
        campaign["experiments"].append(experiment)
        campaign["status"]="feedback_pending"
        write_json(output/"campaign.json",campaign)
        copyfile(output/exp_path,output/"dataset"/exp_path)
        manifest["rows"].append({"split":"train","unit":candidates[index].tolist(),"config_id":curve["config_id"],"path":exp_path})
        write_json(output/"dataset/manifest.json",manifest)
        try:
            trial=train(output/"dataset",output/f"trial_{iteration:03d}",epochs=300,physics_steps=12,progress=progress)
            experiment["trial_validation"]=trial.meta["validation"]
            if trial.meta["accepted"]:
                # Model replacement is atomic, so an interrupted update cannot corrupt the active model.
                temporary=output/"next_model.zip"
                copyfile(output/f"trial_{iteration:03d}/model.zip",temporary)
                temporary.replace(output/"active_model.zip")
                experiment["feedback"]="accepted"
            else:
                experiment["feedback"]="rejected_by_heldout_gate"
        except (ValueError,RuntimeError) as e:
            experiment["feedback"]="failed"
            experiment["feedback_reason"]=str(e)
        campaign["status"]="ready"
        campaign["best_verified_score"]=min(e["verified_score"] for e in campaign["experiments"])
        write_json(output/"campaign.json",campaign)
    return campaign
