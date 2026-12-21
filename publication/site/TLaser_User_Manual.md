# TLaser3D - Application guide

## Application access

To request TLaser3D or TLaser1D application access or an installation package, contact the project author at aw4wzw@gmail.com. After receiving the application, use the local launch instructions below.

## Launch

Run .\run_tlaser3d.ps1 in PowerShell from the supplied application folder. Open http://127.0.0.1:8501 and keep the terminal open. Ctrl+C stops the server.

## Startup and updates

Normal startup uses local files. Use -CheckOnly to check dependencies and geometry; use -Port 8511 when the default port is occupied. -Update explicitly checks authenticated updates with a 15-second fetch timeout. Training uses PyTorch; bundled prediction uses equivalent numeric inference.

## Device workflow

Geometry: edit dimensions and save or load a complete case. Mesh: inspect reference geometry and configure meshing. Simulator: configure physical field jobs or run an L-I-V sweep. PINN: generate data, train, inspect gates and activate accepted models. Prediction: inspect power, efficiency and profiles. Calibration: upload compatible measurements or use a labeled synthetic demo; review and apply accepted fits. Changed cases mark old results as stale.

## Model scope

TLaser3D couples longitudinal 1D and transverse 2D modeling. Its 3D assembly is a geometry reference. External spatial field jobs require a compatible Lasers/Elmer/Gmsh environment. Synthetic agreement does not establish measured-device accuracy. TLaser1D runs separately with .\run_tlaser1d.ps1 at port 8502.

## Full project documentation

https://zhenwenwan.github.io/Pages/TLaser3D.html
