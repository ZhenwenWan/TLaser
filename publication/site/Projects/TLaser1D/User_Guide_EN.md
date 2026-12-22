# TLaser1D · User guide

## Public source access

TLaser source code is publicly available at https://github.com/ZhenwenWan/TLaser. Clone the repository to get the source. No account or access request is required.

## Install Python and dependencies

Use 64-bit Python 3.12 from https://www.python.org/downloads/windows/. Run git clone https://github.com/ZhenwenWan/TLaser.git, then cd TLaser. Create the environment with python3.12 -m venv .venv, then run .\.venv\Scripts\python.exe -m pip install -r requirements.txt. The first dependency installation needs internet and can take several minutes.

## Start the application

Run .\run_tlaser1d.ps1. The browser opens at http://127.0.0.1:8502. Keep the terminal open; Ctrl+C stops the server. Normal startup uses local files without updating them. To choose another port, run .\run_tlaser1d.ps1 -Port 8512. On Linux/macOS, activate the environment and run python -m streamlit run app_tlaser1d.py --server.port 8502.

## Save and update

Export cases, models and results before updating. Stop the server with Ctrl+C. In the cloned repository run git pull --ff-only origin main, then .\.venv\Scripts\python.exe -m pip install -r requirements.txt and restart the selected launcher. Git preserves local changes and refuses unsafe merges. Local addresses are served on your own computer, not a hosted simulation service.


### Simulator

Edit layer, cavity, transport, thermal and voltage-sweep inputs. Inspect LIV, efficiency and bias-selectable depth profiles with layer shading, then export results.

### PINN surrogate

Configure learning bounds, device splits and training controls. Use the separate verification view to compare learned responses and fields with fresh native solves, including RMS and maximum errors.

### Calibrator

Edit LIV data, positive uncertainties, initial estimates and fit bounds. Review initial/fitted response overlays, native rechecks, residuals and local uncertainty before applying accepted estimates.

### Inverse designer

Edit target responses and campaign controls. Track predicted and independently verified scores, accepted model updates, best parameters and native responses through iterative experiments.

Numerical prototype; no measured-device validation. Relative denominator floors: 1e-9 A and 1e-8 W.
