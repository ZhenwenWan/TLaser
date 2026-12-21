"""Public installation checks; no long simulation or training at install time."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    from app_runtime import manifest
    app = manifest()['application']
    import numpy
    import scipy
    import torch
    if app == 'TLaser':
        import streamlit
        import plotly
        from tlaser1d.config import default_config
        from tlaser1d.inference import load
        model = load(ROOT / 'tlaser1d/results/pinn/model.zip')
        error = model.guard(default_config())
        if error:
            raise RuntimeError(error)
        from surrogate.pinn_surrogate import PINNSurrogate
        PINNSurrogate(ROOT)
    else:
        from pdetector.pinn import load
        load(ROOT / 'pdetector/results/pinn/model.zip')
        from pdetector.server import make_server
        server = make_server(port=0)
        server.server_close()
        server.executor.shutdown(wait=True, cancel_futures=True)
    print(json.dumps({'application': app, 'status': 'ready', 'numpy': numpy.__version__, 'scipy': scipy.__version__, 'torch': torch.__version__}, indent=2), flush=True)


if __name__ == '__main__':
    main()
