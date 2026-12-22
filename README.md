# TLaser: TLaser3D and TLaser1D

TLaser now contains **two separate web apps**. The established quasi-3D
(longitudinal 1D + transverse 2D) app is **TLaser3D**. The new **TLaser1D**
app uses a five-layer 1D semiconductor laser model and follows APD/PDetector's
Simulator → PINN surrogate → Calibrator → Inverse designer workflow.

| App | Physics | Launcher | Default address |
| --- | --- | --- | --- |
| [TLaser3D](Doc/TLaser3D.md) | Existing coupled longitudinal 1D/transverse 2D | `run_tlaser3d.ps1` | http://127.0.0.1:8501 |
| [TLaser1D](tlaser1d/README.md) | Five-layer DD/Poisson/heat + transverse TE0 + lumped photon balance | `run_tlaser1d.ps1` | http://127.0.0.1:8502 |

Both apps can run simultaneously. The legacy `app.py` and `run_tlaser.ps1`
remain aliases for TLaser3D. A 3D geometry view does not imply a full 3D PDE solve.

## Public application download

Download the Windows x64 application bundle and follow the bilingual installation
guides from [the application page](https://zhenwenwan.github.io/Pages/TLaser.html#application-access).
Extract the ZIP, run `Install.cmd` once, then use `Start_TLaser1D.cmd` or
`Start_TLaser3D.cmd`. No account or access request is required.

Windows x64 应用包及中英文安装指南见
[应用页面](https://zhenwenwan.github.io/Pages/TLaser_CN.html#application-access)。
完整解压 ZIP，首次运行 `Install.cmd`，然后双击 `Start_TLaser1D.cmd` 或
`Start_TLaser3D.cmd`。无需账号或申请访问权限。

Maintainer packaging instructions: [distribution/README.md](distribution/README.md).

## Developer install and launch

Python 3.12 is the tested interpreter. From a fresh checkout:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
.\run_tlaser3d.ps1
# In a second terminal:
.\run_tlaser1d.ps1
```

Cross-platform launch commands:

```console
python -m streamlit run app_tlaser3d.py --server.port 8501
python -m streamlit run app_tlaser1d.py --server.port 8502
```

The PowerShell launchers probe the project environment and support the existing
local bundled-runtime fallback. `-SkipUpdate -CheckOnly` checks readiness without
starting a server; `-Port` selects another port. Ctrl+C stops the selected server.
An occupied port is rejected. Local edits are preserved by the optional updater.
Normal launches use the local checkout without network access or training-framework
imports. Use `-Update` for an authenticated update (15-second fetch timeout).
Bundled predictions use numerically equivalent NumPy inference; training still
uses PyTorch. Source code is public at [TLaser](https://github.com/ZhenwenWan/TLaser)
and [PDetector](https://github.com/ZhenwenWan/PDetector). The project pages provide
source ZIPs, clone/install instructions and the ready-to-install Windows app package.

TLaser 与 PDetector 的源代码均已重新公开。中英文项目页面提供源码 ZIP、克隆与
安装说明，以及 Windows 应用安装包。

## TLaser1D

The expanded sidebar contains Simulator, PINN surrogate, Calibrator and Inverse
designer navigation, language selection and the current device summary. Language
changes preserve the applied device and selected workspace. App labels, notes,
tables and chart titles follow the selected language.

展开的侧栏提供模拟器、PINN 代理模型、参数标定和逆向设计菜单、语言选择与当前
器件摘要。切换语言会保留已应用器件及当前工作区；界面标签、说明、表格与图表标题
使用所选语言。

Edit n-cladding, n-waveguide, active, p-waveguide and p-cladding layers; save/load
the complete versioned JSON case. Inspect voltage-selectable potential, carriers,
temperature and optical mode, and export LIV/profile CSV, JSON and HTML reports.
Train a guarded discrete PINN using native sparse finite-volume residual derivatives,
fit selected unknown options to LIV with a simulator recheck, and run independent
simulator experiments with gated feedback updates. English and Chinese interfaces
use the same backend. Local artifacts are isolated in `runs/tlaser1d/`.

Delivered evidence includes 9 training, 4 validation and 4 independent test devices,
the accepted model, a synthetic calibration and a three-experiment inverse campaign.
The shipped PINN varies **only internal loss from 900 to 1100 m⁻¹**; all other
inputs must match its case. A wider trial failed the near-threshold power gate
and remains rejected. Out-of-domain/stale predictions fall back to physics.

This is an effective common-material five-layer model: no heterojunction band
offsets, quantum wells, longitudinal hole burning or measured-device validation.
Neural fields are approximations, not Newton-converged simulator fields. Bounded
search and local uncertainty do not prove global optimality or parameter uniqueness.
See the [English app guide](tlaser1d/README.md), [中文说明](Doc/TLaser1D_CN.md),
[source provenance](tlaser1d/PROVENANCE.md) and [acceptance evidence](tlaser1d/results/acceptance.json).

## Release checks and publication

```console
python verify_release.py
python -m tlaser1d validate
```

`verify_release.py` runs repository regressions, bilingual app checks and the
delivered numerical/model/workflow audit. It writes logs to `runs/release_check/`.
The numerical checks include an exact heated resistor, native Jacobian/autograd
derivatives, equilibrium contacts, current/heat/photon balance and mesh refinement.
CI runs the same command. Optional external Lasers/Elmer/Gmsh spatial jobs are
not bundled; their existing evidence and runtime requirements remain explicit.
See the [dual-app release report](validation/dual_app_release/README.md) for the
saved test log, numerical results, portability checks and release scope.

The bilingual project and app pages are maintained under [publication/](publication/)
for the [Pages repository](https://github.com/ZhenwenWan/Pages).
GitHub Pages is the presentation/documentation surface; computation runs locally.
The project page is [TLaser](https://zhenwenwan.github.io/Pages/TLaser.html), with
separate TLaser3D and TLaser1D pages. Rebuild the publication tree with
`python publication/build_pages.py` after passing the evidence audit.

## TLaser3D technical background and existing workflows

The following existing documentation concerns TLaser3D. Earlier uses of the project
name TLaser in its guides refer to that app. Its saved configurations and model
formats are retained, independently of TLaser1D's new five-layer schema.



See the [development changelog](CHANGELOG.md) for the latest implemented features,
validation results, and remaining engineering work, and the
[CAE operating guide](Doc/cae_implementation.md) for solver setup and visualization.
The [solver validation report](Doc/solver_validation.md) includes saved curves,
transverse fields, reference comparisons, and explicitly reported failed checks.

The local dashboard now includes a shared, versioned ridge-device configuration,
interactive Lasers 15-part 3D geometry, configuration save/load, and fixed-geometry calibration
comparison. Start it with `./run_tlaser.ps1`; see
[the first-release guide](Doc/device_model_release.md) for supported workflows,
measurement semantics and limitations. Fitted prediction uses the physical
simulator; the existing seven-input PINN remains a nominal predictor.

The edge-emitter workspace has five shared-device sections in English and Chinese:

1. **Device model** — edit and save the device configuration; inspect the Lasers 15-part 3D geometry.
2. **Simulator core** — four configurable workspaces: Lasers/Gmsh mesher, transverse 2D solver, longitudinal 1D solver, and iterative 1D–2D optothermal coupling. Each supports configuration load/save, saved-run restoration and visualization. Field results include potential, carrier density, temperature and complex EM fields, with CSV/VTU export and feedback residual history.
3. **PINN surrogate** — generate a seven-input dataset by repeatedly calling the simulator, train a physics-informed network, inspect held-out validation/test errors, export the model and explicitly activate models that pass the configured gates.
4. **Instant Performance Prediction** — obtain operating-point metrics and longitudinal profiles using the nominal PINN or physical simulator, including accepted fitted constants.
5. **Instant Parameter Calibration** — upload L-I-V data or run a synthetic demo, inspect fit diagnostics, and apply accepted constants to simulator predictions.

Simulation and PINN comparison reports are flagged as stale after a device change.
Calibration remains an iterative solver; the section name does not promise a fixed
latency. The full 3D geometry is a reference visualization, while the connected
physics engines include the reduced longitudinal predictor, Lasers transverse coupled solver,
and the Lasers Task 1.6 active longitudinal carrier/optical-transport solver.
Poisson, electron/hole transport, heat and vector EM fields are solved transversely;
gain, spontaneous/stimulated emission, mirror reflections and spatial hole burning
are solved longitudinally. The two-way field workflow exchanges actual MQW area,
temperature and averaged laser absorption heating. The previous passive probe
model has been retired from new runs; old results retain their original labels.
See the CAE guide for assumptions and convergence checks. VCSEL remains a separate
demonstration with its existing prediction and calibration modes.

TLaser is a reduced-model Physics-Informed Neural Network (PINN) prediction and
parameter calibration prototype for edge-emitting telecom semiconductor diode
lasers. It combines a synthetic longitudinal simulator, a nominal surrogate, and
bounded inverse fitting. Measured-device accuracy and end-to-end response latency
require separate validation; this release does not establish a sub-5-ms guarantee.

---

## 1. Physical & Mathematical Formulation

### Coupled Carrier Rate Equation
The carrier density distribution $N(z)$ along the cavity length $z \in [0, L]$ is governed by:
$$G_{\text{inj}} - R_{\text{rec}}(N(z)) - R_{\text{stim}}(N(z), P_{\text{tot}}(z)) = 0$$

Where:
* **Injection rate**: $G_{\text{inj}} = \frac{I_{\text{active}}}{q_0 \cdot L \cdot w_{\text{active}} \cdot d_{\text{active}}}$
* **Recombination rate**: $R_{\text{rec}} = A \cdot N + B \cdot N^2 + C \cdot N^3$
* **Stimulated emission rate**: $R_{\text{stim}} = \frac{g(N) \cdot P_{\text{tot}}(z)}{w_{\text{active}} \cdot d_{\text{active}} \cdot E_{\text{phot}}}$

### Longitudinal optical transport
The simulator propagates forward and backward powers. New training jobs enforce
their discrete transport equations using total power $S=P^++P^-$ and difference
$D=P^+-P^-$, with $k=\Gamma g-\alpha_i$ and spontaneous source $s$:
$$S'=kD,\qquad D'=kS+2s,\qquad D(0)=\frac{R_1-1}{R_1+1}S(0).$$
The carrier residual uses the configured Auger multiplier, and the optical
residual uses the configured confinement and internal loss. Existing bundled
weights are retained; these changes apply to newly trained models.

### Run the CAE workflows

See [the CAE guide](Doc/cae_implementation.md) for setup, validation evidence,
fidelity boundaries and remaining engineering work. Jobs persist under `runs/`
and continue across page refreshes. They are local artifacts, excluded from Git.
The compatible Lasers runtime and its custom libraries are required for spatial
field simulation; PINN dataset generation uses the built-in longitudinal solver.

---

## 2. Installation & Quickstart

### Open TLaser3D on Windows

Stop any older TLaser server with `Ctrl+C` in its PowerShell window. If you are
using an older checkout, update its launcher once:

```powershell
cd C:\Users\aw4wz\TLaser  # Or your own TLaser checkout directory
git pull --ff-only origin main
.\run_tlaser.ps1
```

The launcher now checks GitHub on each start, updates clean `main` checkouts
with fast-forward merges, installs Plotly if missing, validates the geometry,
and prints the folder and revision being launched. It preserves local edits;
offline starts use the local revision with a warning. `-SkipUpdate` runs the
local revision, `-CheckOnly` validates without starting a server, and
`-UpdateOnly` updates the checkout without launching or installing dependencies.
An occupied port produces a message instead of silently reusing an older app.
Use `-Port 8518` to run alongside an existing server.

Open `http://127.0.0.1:8501` and keep PowerShell running. The geometry view
includes **True proportions**, **Show substrate and facet coatings**, and
**Layer separation** controls, plus 15 material parts in the legend. Drag to
rotate, scroll to zoom, and click legend entries to inspect individual layers.
The imported reference stack is a geometric visualization; reduced solver
width/thickness do not redefine its epitaxial layer dimensions.

Initialize the virtual environment and install dependencies in a PowerShell window:
```powershell
# Create virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install requirements
pip install -r requirements.txt
```

### Run Automated Pipeline Verification
Confirm the entire setup is operational by running the unified test script:
```powershell
python verify_pipeline.py
```

---

## 3. Execution Commands

### Step 1: High-Fidelity Dataset Generation
Compile simulation sweeps over the 7D parameter space:
```powershell
python simulator/generate_dataset.py --num-samples 1500
```
*(For rapid checks, run: `python simulator/generate_dataset.py --smoke-test`)*

### Step 2: PINN Surrogate Training
Train the surrogate neural network with data and physics constraints:
```powershell
python surrogate/train.py --epochs 600
```
*(For rapid checks, run: `python surrogate/train.py --smoke-test`)*

### Step 3: Parameter Calibration Loop
Fit physical laser parameter drifts against real-time measured L-I-V curves:
```powershell
python calibration/calibrate.py
```

### Step 4: Streamlit Dashboard App
Launch the interactive bilingual control dashboard:
```powershell
python -m streamlit run app_tlaser3d.py
```
Open your browser at `http://localhost:8501`.

---

## 4. Official Webpage Surface

The official landing page for publication and portfolio visualization is hosted at:
* **English Landing Page**: [https://zhenwenwan.github.io/Pages/TLaser.html](https://zhenwenwan.github.io/Pages/TLaser.html)
* **Chinese Landing Page**: [https://zhenwenwan.github.io/Pages/TLaser_CN.html](https://zhenwenwan.github.io/Pages/TLaser_CN.html)

The interactive computational dashboard is launched locally using Streamlit.

---

## 5. Verification & Validation Report

### Automated Pipeline Verification
The entire mathematical, deep learning, and optimization workflow is verified using `verify_pipeline.py`. The output verification trace is as follows:

```text
==================================================
          TLaser Pipeline Verification            
==================================================

>>> Step 1: Checking imports...
  [SUCCESS] All primary dependencies (numpy, matplotlib, streamlit, torch, scipy) imported correctly.

>>> Running Step: Dataset Generator Smoke Test...
  [SUCCESS] Dataset Generator Smoke Test completed successfully.

>>> Running Step: PINN Surrogate Training Smoke Test...
  [SUCCESS] PINN Surrogate Training Smoke Test completed successfully.

>>> Running Step: Parameter Calibration Smoke Test...
  [SUCCESS] Parameter Calibration Smoke Test completed successfully.

==================================================
  Verification Pipeline Completed: ALL STEPS PASS 
==================================================
```

### Deep Learning Surrogate Convergence Metrics
After aligning input/output scaling factors dynamically to avoid Sigmoid saturation, the surrogate model achieves high numerical fidelity:
* **Combined Multi-Physics Loss**: `2.7985e+00`
* **Data Regression MSE Loss**: `6.2821e-02`
* **Longitudinal Carrier Residual Loss**: `4.5319e+01`
* **Longitudinal Photon Propagation Loss**: `9.2086e+00`
* **Spatial Profile Smoothness Penalty**: `6.2029e-03`

---

## 6. VCSEL Digital Twin Adaptation (Extension Mode)

TLaser includes a separate **VCSEL product extension mode** to demonstrate digital-twin modeling and parameter calibration for Vertical-Cavity Surface-Emitting Lasers.

* **Simulator Core**: Located at [vcsel_simulator.py](simulator/vcsel_simulator.py). Models 1D radial current crowding, radial spatial hole burning, DBR mirrors, and self-heating thermal rollover.
* **Proposal & Roadmap**: Detailed in [vcsel_adaptation_plan.md](Doc/vcsel_adaptation_plan.md).
* **VCSEL LIV Schema**: Defined at [vcsel_liv_measurement.schema.json](data/schemas/vcsel_liv_measurement.schema.json).
* **Demonstration Video**: Recompiled animation showing radial sweeps and thermal rollover is saved at `TLaser_VCSEL_Demonstration.mp4` (generated by [generate_vcsel_animation.py](generate_vcsel_animation.py)).

> [!NOTE]
> **Reduced Physics Demonstration**: The current VCSEL modeling mode and its generated demonstration video are for demonstration purposes (reduced-order rate approximations). High-fidelity engineering deployment requires verification against measured wafer telemetry.

---

## 7. Engineering Mapping Storyline

TLaser connects high-level telecom hardware products to deep physical parameters through a structured engineering cognition path:

1. **Layer 1: Real Optical Module** - SFP/QSFP transceiver module is the standardized, testable commercial product. System testing provides measured L-I-V curves.
2. **Layer 2: Module Decomposition** - Internals contain the Transmitter Optical Sub-Assembly (TOSA), driver chip, photodiode monitor, and thermoelectric cooler (TEC).
3. **Layer 3: Laser Chip Focus** - Zooming into the TOSA package exposes the bare semiconductor ridge waveguide laser chip. Geometry parameters (L, w, d) define its boundaries.
4. **Layer 4: PLaser Physical Model** - Forward solver modeling carrier transport/recombination, electromagnetic wave intensity propagation, and self-heating thermal rollover.
5. **Layer 5: TLaser Digital Twin & Inverse Modeling** - Reverse parameter solver identifying unmeasurable drifts ($R_{\text{th}}$, $R_s$, $\alpha_i$) from LIV test data, updating the simulator to support engineering decisions (reliability diagnostics, layout changes).

---

