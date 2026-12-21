"""Reproducible command line access to the same workflows used by the web app."""
import argparse
import json
from pathlib import Path
from .config import default_config, dumps
from .store import write_json


def main(argv=None):
    parser=argparse.ArgumentParser(description="TLaser1D five-layer laser workflows")
    sub=parser.add_subparsers(dest="command",required=True)
    example=sub.add_parser("example",help="Write the default five-layer configuration")
    example.add_argument("--output",type=Path,default=Path("tlaser1d/examples/five_layer.json"))
    solve=sub.add_parser("solve",help="Solve a complete coupled LIV curve")
    solve.add_argument("--config",type=Path)
    solve.add_argument("--output",type=Path,default=Path("runs/tlaser1d/cli"))
    ds=sub.add_parser("dataset",help="Generate whole-device training/validation/test data")
    ds.add_argument("--config",type=Path)
    ds.add_argument("--domain",type=Path,default=Path("tlaser1d/examples/domain.json"))
    ds.add_argument("--output",type=Path,default=Path("runs/tlaser1d/dataset"))
    ds.add_argument("--train-count",type=int,default=9)
    ds.add_argument("--validation-count",type=int,default=4)
    ds.add_argument("--test-count",type=int,default=4)
    tr=sub.add_parser("train")
    tr.add_argument("--dataset",type=Path,default=Path("tlaser1d/results/dataset"))
    tr.add_argument("--output",type=Path,default=Path("runs/tlaser1d/model"))
    tr.add_argument("--epochs",type=int,default=600)
    tr.add_argument("--physics-steps",type=int,default=30)
    cal=sub.add_parser("calibrate")
    cal.add_argument("--model",type=Path,default=Path("tlaser1d/results/pinn"))
    cal.add_argument("--measurement",type=Path,default=Path("tlaser1d/examples/measurement.json"))
    cal.add_argument("--unknown",nargs="+",default=["internal_loss_m1"])
    cal.add_argument("--output",type=Path,default=Path("runs/tlaser1d/calibration"))
    inv=sub.add_parser("inverse-create")
    inv.add_argument("--model",type=Path,default=Path("tlaser1d/results/pinn"))
    inv.add_argument("--dataset",type=Path,default=Path("tlaser1d/results/dataset"))
    inv.add_argument("--target",type=Path,default=Path("tlaser1d/examples/target.json"))
    inv.add_argument("--output",type=Path,default=Path("runs/tlaser1d/campaign"))
    step=sub.add_parser("inverse-step")
    step.add_argument("--campaign",type=Path,default=Path("runs/tlaser1d/campaign"))
    step.add_argument("--steps",type=int,default=1)
    check=sub.add_parser("validate",help="Audit delivered numerical and workflow evidence")
    check.add_argument("--output",type=Path,default=Path("runs/tlaser1d/acceptance.json"))
    args=parser.parse_args(argv)
    read=lambda p:json.loads(p.read_text(encoding="utf-8-sig"))
    if args.command=="example":
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(dumps(default_config())+"\n",encoding="utf-8")
    elif args.command=="solve":
        from .physics import solve_curve
        from .exports import curve_csv,html_report,profile_csv
        result=solve_curve(read(args.config) if args.config else default_config(),print)
        write_json(args.output/"result.json",result)
        (args.output/"liv.csv").write_text(curve_csv(result),encoding="utf-8")
        (args.output/"report.html").write_text(html_report(result),encoding="utf-8")
        for i,p in enumerate(result["profiles"]):
            (args.output/f"profile_{i:03d}.csv").write_text(profile_csv(p),encoding="utf-8")
        from .plots import overview
        overview(result,args.output)
    elif args.command=="dataset":
        from .dataset import generate
        generate(read(args.config) if args.config else default_config(),read(args.domain),args.output,
            args.train_count,args.validation_count,args.test_count,progress=print)
    elif args.command=="train":
        from .pinn import train
        train(args.dataset,args.output,args.epochs,args.physics_steps,print)
    elif args.command=="calibrate":
        from .pinn import load
        from .calibrator import fit
        result=fit(load(args.model),read(args.measurement),args.unknown,progress=print)
        write_json(args.output/"result.json",result)
        print("Calibration accepted:",result["accepted"])
        return 0 if result["accepted"] else 2
    elif args.command=="inverse-create":
        from .inverse import create
        create(read(args.target),args.model,args.dataset,args.output)
    elif args.command=="inverse-step":
        from .inverse import step
        campaign=step(args.campaign,args.steps,print)
        print("Best verified score:",campaign["best_verified_score"])
    elif args.command=="validate":
        from .validation import audit
        report=audit()
        write_json(args.output,report)
        print(json.dumps(report,indent=2))
        return 0 if report["passed"] else 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
