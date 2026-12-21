# Numerical source provenance

The two numerical kernels were copied from the user's APD workspace snapshot
on 21 December 2026. That newer workspace has no committed Git HEAD, so exact
source SHA-256 values identify the imported files:

- `apd1dsolver/solver.py`: `c1fef10cf8e51d0d72433c9fc5cbfe0b19c5837edba6383135e5e78c36102d7e`
- `fvm_carriers_1d/solver.py`: `d93e5f33fb2fc2029eb5504d33f94d23d8936e3706abf355ece3dd40fafc21c9`

`apd1dsolver/solver.py` becomes `native/electrothermal.py`; its initialization
import changes to the local `.carriers` module. `fvm_carriers_1d/solver.py`
becomes `native/carriers.py` unchanged. The inherited cm-unit kernel is used
only for the Poisson-Boltzmann initial guess. The accepted coupled laser
solution uses the SI electrothermal kernel with exact SI charge/Boltzmann constants.

TLaser1D's `physics.py` extends these kernels with five-layer CV-averaged
properties, transverse TE0, active radiative/Auger/stimulated recombination,
layer-dependent heat conduction and a global positive cavity photon unknown.
Its sparse Newton matrix contains the native four-field blocks plus the
global photon row and column. The APD avalanche/photogeneration model is
not copied into the laser model. There is no runtime import from APD.

The four-workspace application structure, whole-device split, guarded discrete
PINN and simulator feedback pattern follow APD/PDetector; TLaser1D's workflow
modules are specific to its laser equations and schemas. Numerical tests include
an independent exact heated-resistor solution, directional Jacobian/autograd
checks, equilibrium/contact constraints, current/heat/photon balance and mesh refinement.
