"""Atomic numeric JSON artifacts kept independently of TLaser3D."""
import json
import os
from pathlib import Path
import tempfile
from datetime import datetime, timezone
from uuid import uuid4

WORKSPACE = Path(__file__).resolve().parents[1] / "runs" / "tlaser1d"


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, indent=2, allow_nan=False, ensure_ascii=False)
    fd, temporary = tempfile.mkstemp(prefix=".write-", suffix=".json", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(payload + "\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return path


def save_run(kind, value, root=WORKSPACE):
    if kind not in {"simulations", "calibrations", "campaigns", "datasets", "models"}:
        raise ValueError("Unknown artifact kind")
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    return write_json(Path(root) / kind / run_id / "result.json", value)


def history(kind, root=WORKSPACE):
    if kind not in {"simulations", "calibrations", "campaigns", "datasets", "models"}:
        raise ValueError("Unknown artifact kind")
    return sorted((Path(root)/kind).glob("*/result.json"), reverse=True)
