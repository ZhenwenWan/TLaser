# TLaser1D

To request application access or an installation package, contact the project author at <aw4wzw@gmail.com>. After receiving the application, open its folder and follow the launch instructions below. Keep the terminal open while using the app; Ctrl+C stops it.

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
