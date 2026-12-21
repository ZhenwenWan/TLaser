"""Five-layer finite-volume DD/Poisson/heat coupled to a lumped cavity photon balance.

The transverse TE0 optical mode is solved in 1D. A common effective semiconductor
material is used for carrier transport; heterojunction band offsets, quantum wells,
longitudinal spatial hole burning and measured-device accuracy are not modeled.
"""
import time
import warnings
import numpy as np
from scipy.linalg import eigh_tridiagonal
from scipy.sparse import bmat, csr_matrix
from scipy.sparse.linalg import spsolve, MatrixRankWarning
from .config import validate, config_id, fingerprint
from .native.electrothermal import (Device, Material, Contact, ThermalBoundary,
    Q, KB, VREF, TREF, NREF, ConvergenceError)

HC = 6.62607015e-34 * 299792458.


def optical_mode(c):
    """Dirichlet slab TE0 eigenmode, normalized integral of intensity = 1."""
    ends = np.cumsum([v["thickness_um"] for v in c["layers"]]) * 1e-6
    # Independent uniform optical mesh avoids a nonuniform eigenproblem metric.
    x = np.linspace(0., ends[-1], 1201)
    h = x[1] - x[0]
    region = np.minimum(np.searchsorted(ends, x, side="right"), 4)
    n = np.array([v["index"] for v in c["layers"]])[region]
    k0 = 2*np.pi/(c["wavelength_nm"]*1e-9)
    diag = -2/h**2 + (k0*n[1:-1])**2
    ev, vec = eigh_tridiagonal(diag, np.full(len(diag)-1, 1/h**2),
        select="i", select_range=(len(diag)-1, len(diag)-1))
    intensity = np.r_[0., vec[:, 0]**2, 0.]
    intensity /= np.trapezoid(intensity, x)
    active = (x >= ends[1]) & (x <= ends[2])
    gamma = np.trapezoid(intensity*active, x)
    if gamma <= 1e-5 or ev[0] <= (k0*max(c["layers"][0]["index"], c["layers"][-1]["index"]))**2:
        raise ValueError("Stack does not support a confined TE0 mode; increase core index/thickness")
    return {"x_m": x, "intensity_m1": intensity, "confinement": float(gamma),
            "effective_index": float(np.sqrt(ev[0])/k0)}


class LaserDevice(Device):
    def __init__(self, c, voltage, mode):
        self.config, self.voltage = c, float(voltage)
        ends = np.cumsum([v["thickness_um"] for v in c["layers"]])*1e-6
        starts = np.r_[0., ends[:-1]]
        x = np.unique(np.concatenate([np.linspace(a, b, c["cells_per_layer"]+1) for a,b in zip(starts, ends)]))
        # CV-averaged coefficients exactly preserve active thickness at interfaces.
        faces = np.r_[x[0], (x[:-1]+x[1:])/2, x[-1]]
        frac = np.array([np.maximum(0., np.minimum(faces[1:], b)-np.maximum(faces[:-1], a)) /
                         np.diff(faces) for a,b in zip(starts, ends)])
        nd = np.array([v["donor_cm3"] for v in c["layers"]]) @ frac * 1e6
        na = np.array([v["acceptor_cm3"] for v in c["layers"]]) @ frac * 1e6
        self.active = frac[2]
        self.kappa = np.array([v["kappa_W_mK"] for v in c["layers"]]) @ frac
        self.mode_weight = np.interp(x, mode["x_m"], mode["intensity_m1"])
        self.area = c["cavity_length_um"]*c["ridge_width_um"]*1e-12
        self.mode_length = c["layers"][2]["thickness_um"]*1e-6/mode["confinement"]
        self.vg = 299792458./c["group_index"]
        self.photon_energy = HC/(c["wavelength_nm"]*1e-9)
        length = c["cavity_length_um"]*1e-6
        self.mirror_front = -np.log(c["front_reflectivity"])/(2*length)
        self.mirror_rear = -np.log(c["rear_reflectivity"])/(2*length)
        self.loss = c["internal_loss_m1"]+self.mirror_front+self.mirror_rear
        self.photons = 1.
        m = Material(name="TLaser1D effective direct-gap homojunction", ni_300=c["intrinsic_m3"],
            eg0_eV=.88, varshni_alpha=3e-4, varshni_beta=300.,
            mu_n=c["electron_mobility_m2_Vs"], mu_p=c["hole_mobility_m2_Vs"],
            tau_n=c["tau_s"], tau_p=c["tau_s"], temperature_min=280., temperature_max=440.)
        left = Contact.ohmic(nd[0]-na[0], m, temperature=c["ambient_K"])
        right = Contact.ohmic(nd[-1]-na[-1], m, voltage=voltage, temperature=c["ambient_K"])
        tl = ThermalBoundary("fixed", c["ambient_K"]) if c["isothermal"] else ThermalBoundary(
            "robin", c["ambient_K"], 1/(c["thermal_resistance_K_W"]*self.area))
        tr = ThermalBoundary("fixed" if c["isothermal"] else "insulated", c["ambient_K"])
        super().__init__(x, nd, na, left, right, material=m, thermal_left=tl, thermal_right=tr, isothermal=c["isothermal"])
        self.gain_weight = self.volume*self.active*self.mode_weight
        self.rad_weight = self.volume*self.active/self.mode_length

    def components(self, y):
        f = self.fields(y)
        n,p = f[:, 1],f[:, 2]
        excess = n*p-self.material.ni(f[:, 3])**2
        gain = self.config["gain_m1"]*np.log(np.sqrt(n*p)/self.config["transparency_m3"])
        rad = self.config["B_m3_s"]*excess
        auger = self.config["C_m6_s"]*(n+p)*excess/2
        stim = self.vg*gain*self.photons*self.mode_length*self.mode_weight
        return gain, rad, auger, stim

    def rates(self, y):
        _,rad,au,stim = self.components(y)
        return super().rates(y)+self.active*(rad+au+stim)

    def fluxes_and_heat(self, y):
        edge,heat = super().fluxes_and_heat(y)
        f = self.fields(y)
        # Replace homogeneous kappa with the actual five-layer conduction flux.
        kf = 2*self.kappa[:-1]*self.kappa[1:]/(self.kappa[:-1]+self.kappa[1:])
        edge[:, 3] = -kf*np.diff(f[:, 3])/self.dx
        _,rad,_,stim = self.components(y)
        # Radiative/stimulated pair energy leaves the carrier-lattice closure.
        escaped = self.active*(rad+stim)*(self.material.eg(f[:,3])*Q+3*KB*f[:,3])
        heat["recombination"] -= escaped
        absorption = self.vg*self.config["internal_loss_m1"]*self.photons*self.photon_energy*self.mode_length*self.mode_weight
        heat["total"] += absorption-escaped
        heat["optical_absorption"] = absorption
        return edge,heat

    def photon_residual(self, y):
        gain,_,_,_ = self.components(y)
        f = self.fields(y)
        spontaneous = self.config["beta"]*self.config["B_m3_s"]*np.dot(self.rad_weight, f[:,1]*f[:,2])
        return (np.dot(self.gain_weight, gain)-self.loss)/self.loss + spontaneous/(self.vg*self.loss*self.photons)

    def coupled_residual(self, z):
        self.photons = np.exp(z[-1])
        return np.r_[self.residual(z[:-1].reshape(self.N,4)).ravel(), self.photon_residual(z[:-1].reshape(self.N,4))]

    def coupled_jacobian(self, z):
        y = z[:-1].reshape(self.N,4)
        self.photons = np.exp(z[-1])
        a = self.jacobian(y)
        delta = 2e-5
        self.photons = np.exp(z[-1]+delta)
        plus = self.residual(y).ravel()
        self.photons = np.exp(z[-1]-delta)
        minus = self.residual(y).ravel()
        self.photons = np.exp(z[-1])
        col = (plus-minus)/(2*delta)
        f = self.fields(y)
        source = self.config["beta"]*self.config["B_m3_s"]*self.rad_weight*f[:,1]*f[:,2]/(self.vg*self.loss*self.photons)
        row = np.zeros((self.N,4))
        row[:,1] = self.config["gain_m1"]*.5*self.gain_weight/self.loss+source
        row[:,2] = row[:,1]
        return bmat([[a,csr_matrix(col[:,None])],[csr_matrix(row.reshape(1,-1)),csr_matrix([[-source.sum()]])]],format="csr")

    def initial(self):
        # Poisson-Boltzmann initialization at the actual ambient temperature.
        from .native.carriers import Model, Boundary
        t = self.config["ambient_K"]
        ni = float(self.material.ni(t))
        old = Model(self.x*100,self.nd/1e6,self.na/1e6,
            Boundary("dirichlet",self.left.potential,self.left.electron/1e6,self.left.hole/1e6),
            Boundary("dirichlet",self.right.potential,self.right.electron/1e6,self.right.hole/1e6),
            temperature_K=t,intrinsic_cm3=ni/1e6,epsilon_relative=self.material.epsilon_r)
        guess = old.fields(old.initial())
        return self.unknowns(np.column_stack((guess[:,0],guess[:,1:]*1e6,np.full(self.N,t))))

    def solve_laser(self, previous=None, tolerance=2e-8, max_iterations=100):
        started = time.perf_counter()
        if previous is None:
            y = self.initial()
            f = self.fields(y)
            photons = max(1e-10, self.config["beta"]*self.config["B_m3_s"]*np.dot(self.rad_weight,f[:,1]*f[:,2])/(self.vg*self.loss))
        else:
            f = previous["fields"].copy()
            f[:,0] += (self.voltage-previous["voltage_V"])*self.x/self.x[-1]
            y,photons = self.unknowns(f), previous["photons_m3"]
        z = np.r_[y.ravel(),np.log(photons)]
        # Keep the inherited per-equation scaling independent of optical state.
        f = self.fields(y)
        cf = np.r_[1/self.dx[0],1/self.dx[:-1]+1/self.dx[1:],1/self.dx[-1]]
        for j,mu in ((1,self.material.mu_n),(2,self.material.mu_p)):
            self.scales[:,j] = np.maximum(self.scales[:,j],Q*mu*VREF*cf*f[:,j])
        history=[]
        for iteration in range(max_iterations+1):
            r = self.coupled_residual(z)
            err,merit = float(np.max(abs(r))),np.linalg.norm(r)
            history.append({"iteration":iteration,"residual":err})
            if not np.isfinite(err):
                raise ConvergenceError("Nonfinite coupled residual")
            if err < tolerance:
                break
            if iteration == max_iterations:
                raise ConvergenceError(f"Coupled Newton limit ({err:.3g})")
            with warnings.catch_warnings():
                warnings.simplefilter("error",MatrixRankWarning)
                try:
                    step = spsolve(self.coupled_jacobian(z),-r)
                except (MatrixRankWarning,RuntimeError) as e:
                    raise ConvergenceError("Singular laser Jacobian") from e
            if not np.isfinite(step).all():
                raise ConvergenceError("Nonfinite laser step")
            sf = step[:-1].reshape(self.N,4)
            factor = min(1.,2./max(abs(sf[:,:3]).max(),1e-30),.04/max(abs(sf[:,3]).max(),1e-30),2./max(abs(step[-1]),1e-30))
            for _ in range(35):
                trial=z+factor*step
                if (-100<trial[-1]<100 and self._admissible(trial[:-1].reshape(self.N,4)) and
                    np.linalg.norm(self.coupled_residual(trial)) <= (1-1e-4*factor)*merit):
                    z=trial
                    break
                factor *= .5
            else:
                raise ConvergenceError(f"Laser line search stalled ({err:.3g})")
        self.photons=np.exp(z[-1])
        y=z[:-1].reshape(self.N,4)
        f=self.fields(y)
        edge,heat=self.fluxes_and_heat(y)
        report=self.diagnostics(y,edge,heat)
        current=-float(np.mean(edge[:,1]+edge[:,2]))*self.area
        mode_volume=self.area*self.mode_length
        front=self.vg*self.mirror_front*self.photons*self.photon_energy*mode_volume
        rear=self.vg*self.mirror_rear*self.photons*self.photon_energy*mode_volume
        gain,_,_,_=self.components(y)
        report.update(converged=True,maximum_residual=err,photon_residual=abs(self.photon_residual(y)),
            history=history,iterations=iteration,seconds=time.perf_counter()-started,
            modal_gain_m1=float(np.dot(self.gain_weight,gain)),total_loss_m1=self.loss,
            closure="Reduced steady JE + SRH/Auger pair heat + internal photon absorption; radiative/stimulated pair energy escapes. No carrier-energy transport.",
            semiconductor="Effective common direct-gap material; five-layer doping/index/kappa; Boltzmann; no band offsets or quantum confinement")
        return {"voltage_V":self.voltage,"current_A":current,"front_power_W":float(front),
            "rear_power_W":float(rear),"optical_power_W":float(front+rear),
            "peak_temperature_K":float(f[:,3].max()),"photons_m3":float(self.photons),
            "fields":f,"report":report,"x_m":self.x.copy(),"fluxes":edge,
            "donors_m3":self.nd.copy(),"acceptors_m3":self.na.copy()}


def solve_curve(raw, progress=None):
    c=validate(raw)
    mode=optical_mode(c)
    previous=None
    last=0.
    trace=[]

    def advance(voltage,depth=0):
        nonlocal previous,last
        d=LaserDevice(c,voltage,mode)
        try:
            result=d.solve_laser(previous)
        except ConvergenceError as e:
            trace.append({"voltage_V":float(voltage),"status":"failed_attempt","reason":str(e)})
            if previous is None or depth>=8 or abs(voltage-last)<.0005:
                raise
            advance((voltage+last)/2,depth+1)
            return advance(voltage,depth+1)
        previous,last=result,float(voltage)
        trace.append({"voltage_V":last,"status":"converged"})
        return result

    points,profiles=[],[]
    for v in c["voltages_V"]:
        if previous is None:
            advance(0.)
        while v-last>.025+1e-12:
            advance(round(last+.025,12))
        r=advance(v) if abs(v-last)>1e-12 else previous
        points.append({k:r[k] for k in ["voltage_V","current_A","front_power_W","rear_power_W",
            "optical_power_W","peak_temperature_K","photons_m3"]})
        points[-1]["status"]="converged"
        points[-1]["maximum_residual"]=r["report"]["maximum_residual"]
        f=r["fields"]
        profiles.append({"voltage_V":v,"x_m":r["x_m"].tolist(),"potential_V":f[:,0].tolist(),
            "electron_m3":f[:,1].tolist(),"hole_m3":f[:,2].tolist(),"temperature_K":f[:,3].tolist(),
            "donors_m3":r["donors_m3"].tolist(),"acceptors_m3":r["acceptors_m3"].tolist(),
            "face_x_m":((r["x_m"][:-1]+r["x_m"][1:])/2).tolist(),
            "electron_current_A_m2":r["fluxes"][:,1].tolist(),"hole_current_A_m2":r["fluxes"][:,2].tolist(),
            "electric_field_V_m":(-np.diff(f[:,0])/np.diff(r["x_m"])).tolist(),"diagnostics":r["report"]})
        if progress:
            progress(f"{v:g} V: I={r['current_A']*1e3:.3g} mA, P={r['optical_power_W']*1e3:.3g} mW")
    return {"app":"TLaser1D","schema_version":1,"engine":"physics","config":c,
        "config_id":config_id(c),"solver_fingerprint":fingerprint(),"points":points,"profiles":profiles,
        "continuation":trace,"mode":{k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in mode.items()},
        "scope":"1D five-layer effective homojunction DD/Poisson/heat + TE0 + lumped photon balance"}
