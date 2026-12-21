# TLaser1D

The source code and applications are maintained in a private repository. Public source downloads and clone instructions are not available. Authorized users use their supplied local launchers. These pages provide public product information, workflow guides and numerical evidence.

## Launch

```powershell
.\run_tlaser1d.ps1
# http://127.0.0.1:8502
```

### Simulator

Edit the five-layer stack, run the coupled forward model, inspect LIV and bias-selectable carrier, potential and temperature fields, and export JSON, CSV, PNG/SVG and HTML.

### PINN surrogate

Generate whole-device training, validation and test splits. Train with native finite-volume residuals and boundary/photon constraints. Accepted numeric models provide fast inference without loading the training framework.

### Calibrator

Fit selected unknown options to LIV measurements with known device metadata and positive uncertainties. Review sensitivity, local uncertainty and an independent physical recheck before applying results.

### Inverse designer

Propose designs inside the trained domain. Each experiment is a fresh simulator solve. Assimilate evidence into trial models, accepting updates only after unchanged held-out validation gates pass.

Numerical prototype; no measured-device validation. Relative denominator floors: 1e-9 A and 1e-8 W.
