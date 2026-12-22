# TLaser3D - Application guide

## Public source access

TLaser source code is publicly available at https://github.com/ZhenwenWan/TLaser. Clone the repository to get the source. No account or access request is required.

## Install Python and dependencies

Use 64-bit Python 3.12 from https://www.python.org/downloads/windows/. Run git clone https://github.com/ZhenwenWan/TLaser.git, then cd TLaser. Create the environment with python3.12 -m venv .venv, then run .\.venv\Scripts\python.exe -m pip install -r requirements.txt. The first dependency installation needs internet and can take several minutes.

## Start the application

Run .\run_tlaser3d.ps1. The browser opens at http://127.0.0.1:8501. Keep the terminal open; Ctrl+C stops the server. Normal startup uses local files without updating them. To choose another port, run .\run_tlaser3d.ps1 -Port 8511. On Linux/macOS, activate the environment and run python -m streamlit run app_tlaser3d.py --server.port 8501.

## Save and update

Export cases, models and results before updating. Stop the server with Ctrl+C. In the cloned repository run git pull --ff-only origin main, then .\.venv\Scripts\python.exe -m pip install -r requirements.txt and restart the selected launcher. Git preserves local changes and refuses unsafe merges. Local addresses are served on your own computer, not a hosted simulation service.

## Device workflow

Geometry: edit dimensions and save or load a complete case. Mesh: inspect reference geometry and configure meshing. Simulator: configure physical field jobs or run an L-I-V sweep. PINN: generate data, train, inspect gates and activate accepted models. Prediction: inspect power, efficiency and profiles. Calibration: upload compatible measurements or use a labeled synthetic demo; review and apply accepted fits. Changed cases mark old results as stale.

## Model scope

TLaser3D couples longitudinal 1D and transverse 2D modeling. Its 3D assembly is a geometry reference. External spatial field jobs require a compatible Lasers/Elmer/Gmsh environment. Synthetic agreement does not establish measured-device accuracy. TLaser1D runs separately with run_tlaser1d.ps1 at port 8502.

## Full project documentation

https://zhenwenwan.github.io/Pages/TLaser3D.html
