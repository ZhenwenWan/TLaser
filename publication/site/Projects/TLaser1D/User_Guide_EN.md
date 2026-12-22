# TLaser1D · User guide

## Public download

Download TLaser-Windows-x64-2026.12.22.zip from https://zhenwenwan.github.io/Pages/Downloads/TLaser-Windows-x64-2026.12.22.zip. Application access is public; no account or access request is required. This is a Windows x64 local web application.

## Install Python once

Install the official Python install manager from https://www.python.org/downloads/windows/, then run py install 3.12 in a terminal to obtain 64-bit CPython 3.12. If you already have 64-bit CPython 3.12, skip this step. The Windows application installer uses this tested Python version.

## Extract and install

Extract the ZIP completely into a writable folder such as C:\Apps\TLaser. Open the extracted TLaser folder and double-click Install.cmd. It creates a local .venv and downloads CPU dependencies; the first install requires internet, several minutes and about 4 GB of free disk space. Wait for Installation complete. If an error appears, read it in the console and rerun Install.cmd after fixing it.

## Start the application

Double-click Start_TLaser1D.cmd. The browser opens at http://127.0.0.1:8502. Keep the terminal open; Ctrl+C stops the server. Normal startup uses installed local files and does not download updates. To choose another port, run Start_TLaser1D.cmd --port 8512 from a terminal.

## Save and update

Export cases, models and results before replacing an installation. For an update, extract the new package into a new folder, run its Install.cmd and import your saved data. Do not copy the old .venv across releases. Local addresses are served on your own computer, not a hosted online simulation service.

## Source code and installation from source

TLaser source code is public at https://github.com/ZhenwenWan/TLaser. Download https://github.com/ZhenwenWan/TLaser/archive/refs/heads/main.zip or run git clone https://github.com/ZhenwenWan/TLaser.git. In the TLaser folder, create a Python 3.12 virtual environment, install requirements.txt, then run .\run_tlaser1d.ps1. On Linux/macOS, run python -m streamlit run app_tlaser1d.py --server.port 8502.


### Simulator

Edit layer, cavity, transport, thermal and voltage-sweep inputs. Inspect LIV, efficiency and bias-selectable depth profiles with layer shading, then export results.

### PINN surrogate

Configure learning bounds, device splits and training controls. Use the separate verification view to compare learned responses and fields with fresh native solves, including RMS and maximum errors.

### Calibrator

Edit LIV data, positive uncertainties, initial estimates and fit bounds. Review initial/fitted response overlays, native rechecks, residuals and local uncertainty before applying accepted estimates.

### Inverse designer

Edit target responses and campaign controls. Track predicted and independently verified scores, accepted model updates, best parameters and native responses through iterative experiments.

Numerical prototype; no measured-device validation. Relative denominator floors: 1e-9 A and 1e-8 W.
