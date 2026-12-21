# TLaser1D five-layer mathematical model

This document describes the implemented equations, rather than a future device model.
See [app usage](../tlaser1d/README.md) and [numerical evidence](../tlaser1d/results/acceptance.json).

## Geometry, units and unknowns

Depth x runs from the n contact through n-cladding, n-waveguide, active,
p-waveguide and p-cladding to the p contact. Thickness, donors, acceptors,
refractive index and thermal conductivity are specified independently per layer.
Transport uses one common effective direct-gap material: there are no band offsets.
The public JSON uses µm/cm⁻³ for geometry/doping; numerical equations use SI.

The nodal unknowns are electrostatic potential φ, positive electron/hole densities
n/p and lattice temperature T, supplemented by a positive lumped photon density S.
Log quasi-Fermi variables enforce carrier positivity. The Newton photon unknown is log S.

## Carrier and electrostatic equations

With E = −dφ/dx, complete dopant ionization and Boltzmann statistics:

```text
d/dx (ε dφ/dx) + q (p − n + ND − NA) = 0
Jn = q μn n E + q Dn dn/dx
Jp = q μp p E − q Dp dp/dx
Dn,p = μn,p kB T / q
dJn/dx = q R,       dJp/dx = −q R
R = R_SRH + χactive (R_rad + R_Auger + R_stim)
R_SRH = (np − ni(T)²) / [τp(n + ni) + τn(p + ni)]
R_rad = B (np − ni(T)²)
R_Auger = C (n + p)(np − ni(T)²) / 2
g = g0 log(sqrt(np) / Ntransparency)
R_stim = vg g S ℓmode w(x)
```

The native kernel uses temperature-dependent intrinsic density (normalized
Varshni/effective-DOS law) and power-law mobilities. Temperature is shared
between carriers and lattice; separate carrier-energy equations are not solved.
Negative material gain represents absorption rather than an artificial zero-gain clip.

Carrier fluxes use cancellation-resistant Scharfetter–Gummel expressions.
Control-volume averaging preserves the physical active-layer thickness at interfaces.
Total conventional current is conserved; reported terminal current is
`I = −area × mean(Jn + Jp)`, positive into the p contact under forward bias.

## Optical mode and cavity

A uniform 1201-node transverse grid solves the scalar TE0 slab eigenproblem:

```text
d²ψ/dx² + k0² nopt(x)² ψ = βmode² ψ
ψ(0) = ψ(Lstack) = 0
w(x) = |ψ|² / integral(|ψ|² dx)
Γ = integral_active w dx
ℓmode = dactive / Γ
vg = c / ng
αfront,rear = −log(Rfront,rear) / (2 Lcavity)
αmirror = αfront + αrear
0 = vg [integral_active(g w dx) − αinternal − αmirror] S
    + βspont / ℓmode × integral_active(B n p dx)
Pfront,rear = vg αfront,rear S (h c / wavelength) area ℓmode
```

The spontaneous cavity source uses Bnp, including a negligible thermal-equilibrium
photon population. Stimulated recombination and modal photon gain use the same
normalized mode, so their integrated exchange is consistent. The longitudinal
cavity is lumped: no forward/backward longitudinal profiles or spatial hole burning.
The outer optical boundaries approximate evanescent decay through finite claddings.
Stacks without a guided fundamental mode are rejected.

## Reduced lattice heat closure

```text
−d/dx (κ(x) dT/dx) = Q
Q = (Jn + Jp) E
    + [q Eg(T) + 3 kB T] (R_SRH + χactive R_Auger)
    + vg αinternal S (h c / wavelength) ℓmode w(x)
```

Radiative/stimulated pair energy escapes the carrier-lattice closure. Internal
photon absorption heats the lattice. This inherited reduced closure does not
resolve carrier energy flux, thermoelectric terms or complete thermodynamics.
The heat-conservation check refers specifically to this implemented equation.
Layer conductivity is CV-averaged with harmonic face conductance.

## Boundary conditions and nonlinear solution

Both electrical contacts are neutral ohmic reservoirs with n−p=ND−NA and
np=ni(Tambient)². Their potentials include the equilibrium density offset;
the p-side contact additionally receives the specified positive terminal voltage.
The left thermal contact is a package Robin sink with
`h = 1/(Rthermal × area)` and the right thermal contact is insulated.
The isothermal control sets every T to ambient and explicitly disables the
lattice-balance acceptance interpretation.

Each sweep starts from a Poisson–Boltzmann equilibrium seed. A sparse damped
Newton iteration solves all nodal equations and the global photon equation
together. The Jacobian adds one global photon row/column to the native
four-field block matrix. Voltage steps are at most 25 mV; failed continuation
steps are subdivided. Nonconverged final states are never experimental truth.
The default acceptance tolerance is 2e-8 on the scaled nonlinear residual;
current/heat conservation are checked independently of that scaling.

## Verification and interpretation

Tests cover an exact heated resistor, native directional Jacobians and an
autograd derivative check, zero-bias mass action/contact constraints,
current/heat/photon balance, mode rejection, positive carriers, optical output
below forward electrical input and independent mesh refinement.
The delivered 32-to-64-cells-per-layer comparison at 0.9 V is stored separately.

The PINN uses the same discrete residual/Jacobian in training; its reduced
neural fields are approximate and are not declared Newton-converged.
Held-out agreement is with this simulator within a narrow domain. It establishes
neither experimental-device accuracy nor the omitted heterojunction/quantum,
degeneracy, longitudinal, transient, avalanche or tunneling physics.
