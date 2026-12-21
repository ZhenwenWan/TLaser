"""Run repository regressions and audit delivered TLaser1D evidence without altering models."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys
import unittest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("runs/release_check"))
    args=parser.parse_args()
    # Keep small scientific/UI regression jobs reproducible on many-core hosts.
    import torch
    torch.set_num_threads(1)
    root=Path(__file__).parent
    args.output.mkdir(parents=True,exist_ok=True)
    suite=unittest.defaultTestLoader.discover(str(root/"tests"),pattern="test_*.py")
    with (args.output/"tests.log").open("w",encoding="utf-8") as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    from tlaser1d.validation import audit
    from tlaser1d.store import write_json
    evidence=audit()
    write_json(args.output/"tlaser1d_audit.json",evidence)
    report={"timestamp_utc":datetime.now(timezone.utc).isoformat(),"tests_run":result.testsRun,
        "failures":len(result.failures),"errors":len(result.errors),"skipped":len(result.skipped),
        "skipped_reasons":[reason for _,reason in result.skipped],"tlaser1d_audit_passed":evidence["passed"],
        "passed":result.wasSuccessful() and evidence["passed"]}
    write_json(args.output/"release.json",report)
    print(json.dumps(report,indent=2))
    return 0 if report["passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
