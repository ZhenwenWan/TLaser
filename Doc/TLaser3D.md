# TLaser3D

TLaser3D is the new name for TLaser's existing quasi-3D web app. Its physics
couples a longitudinal 1D laser solver to transverse 2D carrier, optical and thermal fields.
The 3D geometry is a reference visualization; the name does not assert a full 3D PDE solve.

```powershell
.\run_tlaser3d.ps1
# http://127.0.0.1:8501
```

Or run `python -m streamlit run app_tlaser3d.py --server.port 8501`.
The legacy `app.py` and `run_tlaser.ps1` remain compatible aliases.
TLaser1D runs separately with `run_tlaser1d.ps1` on port 8502.

Existing device configuration, 15-part geometry, meshing, simulator-core workspaces,
PINN dataset/training, prediction, LIV calibration and the VCSEL demonstration are retained.
The optional external Lasers/Elmer/Gmsh environment is still needed for spatial field jobs;
the bundled longitudinal predictor and new TLaser1D do not require it.

See [device release guide](device_model_release.md),
[CAE guide](cae_implementation.md), and [solver validation](solver_validation.md).
Their older use of the name TLaser refers to TLaser3D. Existing data/model formats and
saved job locations are retained. The new TLaser1D uses its own schema and `runs/tlaser1d/`.

中文：TLaser3D 是现有准三维应用的新名称，保留纵向一维与横向二维耦合、15 部件几何、
网格、场求解、代理训练、预测和参数标定，以及 VCSEL 演示。它不是完整三维偏微分方程模型。
使用 `run_tlaser3d.ps1`，默认端口 8501。旧启动方式继续兼容；新 TLaser1D 默认使用端口 8502。
空间场作业仍依赖可选 Lasers/Elmer/Gmsh 环境。
