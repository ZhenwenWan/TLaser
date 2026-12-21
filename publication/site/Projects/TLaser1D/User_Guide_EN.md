# TLaser1D

The source code and applications are maintained in a private repository. Public source downloads and clone instructions are not available. Authorized users use their supplied local launchers. These pages provide public product information, workflow guides and numerical evidence.

## Launch

```powershell
.\run_tlaser1d.ps1
# http://127.0.0.1:8502
```

### Simulator

Edit layer, cavity, transport, thermal and voltage-sweep inputs. Inspect LIV, efficiency and bias-selectable depth profiles with layer shading, then export results.

### PINN surrogate

Configure learning bounds, device splits and training controls. Use the separate verification view to compare learned responses and fields with fresh native solves, including RMS and maximum errors.

### Calibrator

Edit LIV data, positive uncertainties, initial estimates and fit bounds. Review initial/fitted response overlays, native rechecks, residuals and local uncertainty before applying accepted estimates.

### Inverse designer

Edit target responses and campaign controls. Track predicted and independently verified scores, accepted model updates, best parameters and native responses through iterative experiments.

Numerical prototype; no measured-device validation. Relative denominator floors: 1e-9 A and 1e-8 W.
