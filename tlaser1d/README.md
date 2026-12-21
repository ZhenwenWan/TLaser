# TLaser1D

TLaser's standalone five-layer laser web app, following APD/PDetector's four-workspace design.
It runs without an APD checkout, Elmer, Gmsh, custom DLLs, or a Lasers installation.

```powershell
.\run_tlaser1d.ps1
```

Open http://127.0.0.1:8502. Stop the terminal with Ctrl+C. TLaser3D runs separately on port 8501.
The legacy `app.py` and `run_tlaser.ps1` still open TLaser3D.

The five fixed roles are **n-cladding → n-waveguide → active → p-waveguide → p-cladding**.
The [mathematical formulation](../Doc/TLaser1D_Model.md) specifies the implemented equations and boundary conditions.
Each has editable thickness, donor/acceptor density, refractive index and thermal conductivity.
Save/load the complete versioned JSON configuration, including advanced rate and transport coefficients.
UI layer dimensions use µm and doping uses cm⁻³; exported fields use metres and m⁻³.
Bias is positive on the p contact, and positive reported current flows into that contact.
At equilibrium the computed current can have a tiny signed roundoff value.
Optical power is the sum of front and rear output, with both also exported separately.

## Workspaces

1. **Simulator:** solve forward-bias LIV and inspect potential, electron/hole density,
   temperature, TE0 mode and convergence/conservation diagnostics at each voltage.
   Export JSON, LIV/profile CSV and a self-contained HTML report. Saved runs survive restarts.
   A selected PINN automatically falls back to physics with a recorded reason when its guard fails.
2. **PINN surrogate:** generate whole-device training/validation/test splits for one or two
   selected features. Train a two-hidden-layer neural reduced field decoder using data and
   the actual native finite-volume residual, boundary and photon-balance losses.
   Import/export numeric-only ZIP models. Only accepted models drive prediction, fitting or design.
3. **Calibrator:** upload measured JSON or CSV, or load the synthetic example. Supply known
   device metadata, voltage/current/total optical power and positive uncertainties. Choose
   unknown trained options and bounds; all other options stay fixed. Review weighted residuals,
   sensitivity rank, local uncertainty and an independent physical simulator recheck.
   Apply an estimated configuration only after the fit passes the simulator recheck.
4. **Inverse designer:** load a synthetic target, upload target JSON, or use a physics result.
   Create a persistent campaign. Each experiment independently solves the coupled simulator.
   Add its evidence to a private dataset and train a trial PINN; retain the old active model
   whenever an update fails the unchanged held-out gates. Reopen or continue saved campaigns.

The Simulator has directly editable **Five-layer stack**, **Cavity and optics**,
**Transport and heat**, and **Voltage sweep** panels. Apply device inputs before
running. Results group LIV, efficiency, bias-selectable depth profiles with layer
bands, diagnostics and exports; chart units are mA, mW, µm and cm⁻³.

The PINN workspace separates **Learning controls**, **Verify with native simulator**
and **Model library**. Verification uses editable parameters inside the trained
domain and performs a fresh native solve. It shows current/power RMS and maximum
errors, response overlays, signed relative errors and approximate neural fields
against native fields. Changing the controls, model or solver invalidates old checks.
Verification settings update immediately; only the verification button runs a new native solve.

The Calibrator provides an editable LIV/uncertainty table in mA/mW, initial estimates
and bounded fit controls. Its result view compares initial/fitted PINN and native
rechecks with input data, displays residuals and local uncertainty, and gates applying
the fit. The Inverse designer provides an editable target table, campaign seed and
experiment count; review predicted/verified scores, accepted updates, best parameters
and the best native response/fields against the target. Saved campaigns retain their
own targets. English and Chinese controls and visible chart labels stay synchronized.

Artifacts are isolated under `runs/tlaser1d/`; delivered reference evidence lives in `results/`.
English and Chinese interfaces expose the same computations. Computational workflows run locally;
GitHub Pages provides the presentation/documentation surface, not a hosted Python runtime.

## Physics and numerical scope

The native solver couples finite-volume Poisson, Scharfetter–Gummel electron/hole drift-diffusion,
and steady heat conduction. Carriers use logarithmic quasi-Fermi unknowns. A sparse damped
Newton method also solves the positive cavity photon density; adaptive voltage continuation
reduces failed steps rather than presenting them as accepted solutions.

A separate 1D slab TE0 eigenproblem supplies the transverse optical intensity and active confinement.
The active layer adds radiative/Auger recombination and logarithmic stimulated gain to SRH transport.
Mirror loss is `-log(R_front R_rear)/(2 L)`. The lattice closure includes electrical work,
nonradiative pair heat and internal photon absorption; radiative/stimulated pair energy escapes.
This reduced closure is not a full carrier-energy or thermodynamic model.

All layers share **one effective direct-gap carrier material**. Doping, index and thermal
conductivity vary by layer, but heterojunction band offsets, quantum confinement, quantum-well
capture/escape, degeneracy, longitudinal spatial hole burning, avalanche, tunneling and transient
response are absent. Parameters are illustrative, not a validated commercial epitaxial recipe.
Use TLaser3D for the existing longitudinal/transverse spatial coupling.

The PINN is a **discrete physics-informed reduced-order decoder**, not continuous-coordinate
PDE autodifferentiation. Backpropagation uses the native sparse residual Jacobian. Neural fields
remain approximations and are never labeled Newton-converged. A quartic trend is supplemented
by a trainable two-tanh-layer network and a POD field basis; no claim about neural ablation benefit
or hardware latency is made.

## Delivered evidence and guards

The delivered domain varies only `internal_loss_m1 = [900, 1100]`; every other input, layer,
mesh, material coefficient and voltage point must match the bundled case. There are 9 training,
4 validation and 4 independent test devices. Whole curves stay together in each split.
Current acceptance limits are 2% RMS and 5% maximum; total optical-power limits are 5% RMS
and 10% maximum, with denominator floors of 1e-9 A and 1e-8 W. The test set is reported
after gating and does not enter training. These floors matter near zero bias and below threshold.

See [`results/acceptance.json`](results/acceptance.json),
[`results/pinn/metadata.json`](results/pinn/metadata.json), and
[`results/calibration/result.json`](results/calibration/result.json).
The synthetic calibration hides 1040 m⁻¹; the inverse campaign contains three independent
experiments targeting a synthetic 1060 m⁻¹ device. A wider [800,1200] trial failed the near-threshold
power gate and is retained under `results/pinn_rejected_wide_domain/`; it is not activated.

Local sensitivity does not prove global parameter uniqueness. Search is bounded candidate
exploration, not proof of global optimality/infeasibility. Repeated feedback acceptance reuses
validation devices and can introduce selection bias; fresh external test devices are needed
for claims after model selection. No measured-device validation or production deployment is claimed.

## Commands

```powershell
python -m tlaser1d solve --config tlaser1d/examples/five_layer.json --output runs/tlaser1d/example
python -m tlaser1d dataset --domain tlaser1d/examples/domain.json
python -m tlaser1d train --dataset runs/tlaser1d/dataset
python -m tlaser1d calibrate
python -m tlaser1d inverse-create
python -m tlaser1d inverse-step --steps 3
python -m tlaser1d validate
python verify_release.py
```

Use a fresh output directory for a new campaign; its model/dataset are copied privately.
Source provenance and numerical adaptations are recorded in [PROVENANCE.md](PROVENANCE.md).
