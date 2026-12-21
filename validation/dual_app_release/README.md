# TLaser dual-app release verification

Status: verified local scientific-prototype release candidate. Code and Pages are
prepared on coordinated review branches; this report does not imply publication,
measured-device validation or production qualification.

The isolated checkout excludes the user's earlier unrelated uncommitted changes.
It passed **82 tests, 0 failures, 0 errors, 0 skips**, followed by
the independent delivered-evidence audit. Logs and machine-readable reports are
stored beside this document. The original workspace also passed its larger
92-test suite before the final portability additions; its unrelated local
PINN_Carriers work was preserved rather than included in this release.

## Checked behavior

* TLaser3D naming, the legacy app.py alias, shared-device geometry, retained
  simulator/PINN/calibration behavior and English/Chinese UI regressions.
* TLaser1D's exact heated resistor, native Jacobian/autograd derivatives,
  equilibrium/contact constraints, positivity, photon/current/heat balance,
  isothermal control, independent mesh refinement and data exports.
* Whole-device train/validation/test separation, numeric model bundles,
  compatibility/extrapolation/stale-model guards and genuine native physics loss.
* Synthetic calibration recovery, independent simulator recheck and three
  independently verified inverse-design experiments with gated model updates.
* Recovery of pending campaign feedback without rerunning the saved experiment.
* Optical output scaling with native cavity mode volume when ridge width is trained.
* Canonical source fingerprint invariant under LF/CRLF checkouts. Existing
  numerical arrays were preserved byte-for-byte during provenance normalization.
* Both Windows launchers passed -SkipUpdate -CheckOnly. App and bilingual
  landing pages were visually inspected in Chrome using localhost previews.
* Six generated pages and 42 local links/assets passed
  the target-site publication checker. Only TLaser's own portfolio card changes.

## Delivered numerical results

| Check | Result |
| --- | --- |
| Data split | 9 training / 4 validation / 4 independent test devices |
| Shipped PINN domain | Internal loss 900–1100 m⁻¹; all other inputs fixed |
| Worst validation current RMS / maximum | 0.006370% / 0.008068% |
| Worst validation optical-power RMS / maximum | 0.012545% / 0.038061% |
| Worst independent test current RMS / maximum | 0.011163% / 0.016369% |
| Worst independent test power RMS / maximum | 0.033581% / 0.103212% |
| Calibration hidden internal loss | 1040 m⁻¹; absolute recovery error 0.007562 m⁻¹ |
| Best inverse simulator-verified target score | 0.029094% combined current/power RMS |
| Mesh current difference, 32 vs 64 cells/layer | 0.019726% |
| Mesh power difference, 32 vs 64 cells/layer | 0.003886% |

Relative error denominators are floored at 1e-9 A and 1e-8 W. The rejected
800–1200 m⁻¹ model trial remains recorded and is not activated. Reusing the
validation split for feedback selection introduces selection bias; fresh external
test devices are needed for post-selection claims.

## Release scope

TLaser1D uses a common effective direct-gap carrier material across five layers.
It omits heterojunction band offsets, quantum wells, degeneracy, longitudinal
spatial hole burning and transient behavior. Its thermal closure is reduced.
Approximate neural fields are not Newton-converged simulator fields. Local
uncertainty/search do not establish global uniqueness or optimality.

TLaser3D retains its existing quasi-3D decomposition and requires the compatible
external Lasers/Elmer/Gmsh environment for spatial field jobs. This change does
not newly qualify that external runtime. Existing field-solver reports retain
their original failed gates and limitations. The built-in predictors and TLaser1D
remain independently usable.

The apps bind to localhost and have no multi-user authentication/hosting layer.
GitHub Pages is documentation/presentation, not a Streamlit compute service.
No measured-device accuracy or end-to-end speed guarantee is made.

## Reproduce and merge

```console
python -m pip install -r requirements.txt
python verify_release.py
python -m tlaser1d validate
python publication/check_pages.py --site-root <Pages-checkout>
```

The added GitHub Actions workflow runs the repository checks on Python 3.12.
Its actual status is reported on the code PR, independently of this local report.
Merge the code PR first, then the coordinated Pages PR, so repository guide and
evidence links resolve when the new pages go live. Retain the explicit prototype
scope in release notes.
