"""Fail-closed audit of delivered simulation, datasets, model and closed-loop evidence."""
import json
from pathlib import Path
import numpy as np
from .config import validate,config_id,fingerprint
from .pinn import load,evaluate,LIMITS

ROOT=Path(__file__).parent


def audit(root=ROOT):
    root=Path(root)
    read=lambda p:json.loads((root/p).read_text(encoding="utf-8"))
    gates={}
    details={}
    errors=[]
    try:
        curve=read("results/example/result.json")
        validate(curve["config"])
        gates["baseline_fresh"]=curve["solver_fingerprint"]==fingerprint() and curve["config_id"]==config_id(curve["config"])
        gates["baseline_nonlinear"]=all(p["maximum_residual"]<2e-8 for p in curve["points"])
        diagnostics=[p["diagnostics"] for p in curve["profiles"]]
        gates["positive_carriers"]=all(d["positive_carriers"] for d in diagnostics)
        gates["photon_balance"]=all(d["photon_residual"]<2e-8 for d in diagnostics)
        gates["current_conservation"]=all(d["current_relative_spread"]<2e-5 for p,d in zip(curve["points"],diagnostics) if p["voltage_V"]>=.55)
        gates["heat_conservation"]=all(d["lattice_balance_relative"]<2e-5 for p,d in zip(curve["points"],diagnostics) if p["voltage_V"]>=.55)
        gates["lasing"]=curve["points"][-1]["optical_power_W"]>.01
        gates["output_below_electrical_input"]=all(p["optical_power_W"]<p["current_A"]*p["voltage_V"] for p in curve["points"] if p["voltage_V"]>=.55)
        manifest=read("results/dataset/manifest.json")
        gates["dataset_complete_and_fresh"]=manifest["complete"] and manifest["solver_fingerprint"]==fingerprint()
        ids=[]
        groups={"train":[],"validation":[],"test":[]}
        for row in manifest["rows"]:
            path=Path(row["path"])
            if path.name!=row["path"]:
                raise ValueError("Invalid dataset path")
            c=read("results/dataset/"+row["path"])
            if c["solver_fingerprint"]!=fingerprint() or c["config_id"]!=config_id(c["config"]):
                raise ValueError("Stale or mislabeled dataset")
            ids.append(c["config_id"])
            groups[row["split"]].append((row,c))
        gates["whole_device_split_disjoint"]=len(ids)==len(set(ids)) and min(map(len,groups.values()))>=2
        model=load(root/"results/pinn")
        validation=evaluate(model,groups["validation"])
        test=evaluate(model,groups["test"])
        gates["accepted_neural_model"]=bool(model.meta["accepted"] and model.meta["solver_fingerprint"]==fingerprint() and validation["passed"])
        gates["independent_test_accuracy"]=test["passed"]
        gates["native_physics_training"]=model.meta["physics_steps"]>0 and all(np.isfinite(h["native_physics"]) for h in model.meta["training_history"])
        details["validation"]=validation
        details["independent_test"]=test
        details["domain"]=model.meta["domain"]
        details["split_counts"]={k:len(v) for k,v in groups.items()}
        calibration=read("results/calibration/result.json")
        truth=read("examples/hidden_truth.json")
        error=abs(calibration["estimated_config"]["internal_loss_m1"]-truth["internal_loss_m1"])
        gates["calibration_recovered_hidden_option"]=calibration["accepted"] and error<3.
        gates["calibration_fresh_physics_recheck"]=calibration["physics_recheck"]["solver_fingerprint"]==fingerprint()
        details["calibration_internal_loss_error_m1"]=error
        details["calibration_physics_error"]=calibration["physics_error"]
        campaign=read("results/campaign/campaign.json")
        experiments=campaign["experiments"]
        gates["three_independent_experiments"]=len(experiments)>=3 and len({e["config_id"] for e in experiments})==len(experiments)
        gates["campaign_fresh"]=campaign["solver_fingerprint"]==fingerprint()
        gates["campaign_physics_verified"]=all(read("results/campaign/"+e["path"])["solver_fingerprint"]==fingerprint() for e in experiments)
        gates["campaign_feedback_gated"]=all(e["feedback"] in ["accepted","rejected_by_heldout_gate"] and (e["feedback"]!="accepted" or e["trial_validation"]["passed"]) for e in experiments)
        gates["inverse_target_match"]=campaign["best_verified_score"]<.02
        details["best_inverse_verified_score"]=campaign["best_verified_score"]
        details["feedback"]=[e["feedback"] for e in experiments]
        mesh=read("results/mesh_refinement.json")
        gates["mesh_refinement"]=mesh["solver_fingerprint"]==fingerprint() and mesh["current_relative_difference"]<.04 and mesh["power_relative_difference"]<.04
        details["mesh_refinement"]=mesh
    except (OSError,ValueError,TypeError,KeyError) as e:
        errors.append(str(e))
    return {"app":"TLaser1D","schema_version":1,"solver_fingerprint":fingerprint(),
        "passed":bool(gates and all(gates.values()) and not errors),"gates":gates,"details":details,"errors":errors,
        "scope":"Software and reduced-model numerical verification; not validation against measured devices or a release of the optional external Lasers runtime."}
