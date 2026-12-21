# TLaser3D - Application guide

## Public download

Download TLaser-Windows-x64-2026.12.21.zip from https://zhenwenwan.github.io/Pages/Downloads/TLaser-Windows-x64-2026.12.21.zip. Application access is public; no account or access request is required. This is a Windows x64 local web application.

## Install Python once

Install the official Python install manager from https://www.python.org/downloads/windows/, then run py install 3.12 in a terminal to obtain 64-bit CPython 3.12. If you already have 64-bit CPython 3.12, skip this step. Python 3.13/3.14 and ARM64 interpreters cannot load this cp312 x64 package.

## Extract and install

Extract the ZIP completely into a writable folder such as C:\Apps\TLaser. Open the extracted TLaser folder and double-click Install.cmd. It creates a local .venv and downloads CPU dependencies; the first install requires internet, several minutes and about 4 GB of free disk space. Wait for Installation complete. If an error appears, read it in the console and rerun Install.cmd after fixing it.

## Start the application

Double-click Start_TLaser3D.cmd. The browser opens at http://127.0.0.1:8501. Keep the terminal open; Ctrl+C stops the server. Normal startup uses installed local files and does not download updates. To choose another port, run Start_TLaser3D.cmd --port 8511 from a terminal.

## Save and update

Export cases, models and results before replacing an installation. For an update, extract the new package into a new folder, run its Install.cmd and import your saved data. Do not copy the old .venv across releases. Local addresses are served on your own computer, not a hosted online simulation service.

## Device workflow

Geometry: edit dimensions and save or load a complete case. Mesh: inspect reference geometry and configure meshing. Simulator: configure physical field jobs or run an L-I-V sweep. PINN: generate data, train, inspect gates and activate accepted models. Prediction: inspect power, efficiency and profiles. Calibration: upload compatible measurements or use a labeled synthetic demo; review and apply accepted fits. Changed cases mark old results as stale.

## Model scope

TLaser3D couples longitudinal 1D and transverse 2D modeling. Its 3D assembly is a geometry reference. External spatial field jobs require a compatible Lasers/Elmer/Gmsh environment. Synthetic agreement does not establish measured-device accuracy. TLaser1D runs separately with Start_TLaser1D.cmd at port 8502.

## Full project documentation

https://zhenwenwan.github.io/Pages/TLaser3D.html
