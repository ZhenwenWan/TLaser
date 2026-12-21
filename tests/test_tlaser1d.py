"""Independent numerical conservation, native Jacobians and end-to-end contracts."""
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import numpy as np
from tlaser1d.config import default_config,validate,config_id,fingerprint
from tlaser1d.physics import LaserDevice,optical_mode,solve_curve
from tlaser1d.native.electrothermal import Device,Material,Contact,ThermalBoundary,Q,ConvergenceError
from tlaser1d.dataset import validate_domain,case_at
from tlaser1d.store import write_json

ROOT=Path(__file__).resolve().parents[1]


class SchemaTests(unittest.TestCase):
    def test_roundtrip_and_layer_roles(self):
        c=default_config()
        self.assertEqual(validate(json.loads(json.dumps(c))),c)
        self.assertEqual(len(c["layers"]),5)
        self.assertEqual(config_id(c),config_id(validate(c)))

    def test_reject_invalid_configs(self):
        for key,value in [("ambient_K",True),("internal_loss_m1",float("nan")),("voltages_V",[.1,.2]),
                          ("voltages_V",[0.,.2,.1]),("voltages_V",[0.,float("inf")]),("cells_per_layer",16.),("isothermal",1)]:
            c=default_config()
            c[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                validate(c)
        c=default_config()
        c["layers"][2]["role"]="APD multiplication"
        with self.assertRaises(ValueError):
            validate(c)

    def test_unknown_fields_and_model_domains(self):
        c=default_config()
        c["unknown"]=1
        with self.assertRaises(ValueError):
            validate(c)
        c=default_config()
        with self.assertRaises(ValueError):
            validate_domain(c,{"ambient_K":[290,310]})
        with self.assertRaises(ValueError):
            validate_domain(c,{"internal_loss_m1":[1100,1200]})
        self.assertEqual(case_at(c,{"internal_loss_m1":[900,1100]},[.5]),c)

    def test_atomic_json_rejects_nonfinite(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.json"
            write_json(p,{"valid":1})
            with self.assertRaises(ValueError):
                write_json(p,{"bad":float("nan")})
            self.assertEqual(json.loads(p.read_text()),{"valid":1})

    def test_source_fingerprint_survives_windows_and_unix_checkouts(self):
        files=["config.py","physics.py","native/electrothermal.py","native/carriers.py"]
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary)
            for name in files:
                path=root/name
                path.parent.mkdir(parents=True,exist_ok=True)
                text=(ROOT/"tlaser1d"/name).read_text(encoding="utf-8-sig")
                path.write_bytes(text.encode("utf-8"))
            expected=fingerprint(root)
            for name in files:
                path=root/name
                path.write_bytes(path.read_text(encoding="utf-8").replace("\n","\r\n").encode("utf-8"))
            self.assertEqual(fingerprint(root),expected)
            self.assertEqual(fingerprint(),expected)


class NativeNumericsTests(unittest.TestCase):
    def test_exact_resistor_and_quadratic_temperature(self):
        m=Material(srh=False,mu_n_exponent=0.,mu_p_exponent=0.)
        x=np.linspace(0,2e-6,41)
        left=Contact.ohmic(1e21,m)
        right=Contact.ohmic(1e21,m,voltage=.04)
        d=Device(x,1e21,0.,left,right,material=m)
        n,p=left.electron,left.hole
        current=-Q*(m.mu_n*n+m.mu_p*p)*.04/x[-1]
        heat=-current*.04/x[-1]
        expected=300+heat*x*(x[-1]-x)/(2*m.kappa)
        initial=np.column_stack((left.potential+.04*x/x[-1],np.full(len(x),n),np.full(len(x),p),np.full(len(x),300.)))
        r=d.solve(initial,tolerance=1e-11)
        np.testing.assert_allclose(r["fluxes"][:,1]+r["fluxes"][:,2],current,rtol=1e-8)
        np.testing.assert_allclose(r["fields"][:,3],expected,atol=2e-7,rtol=0)
        self.assertLess(r["report"]["lattice_balance_relative"],1e-7)

    def test_coupled_native_jacobian_direction(self):
        c=default_config()
        d=LaserDevice(c,0.,optical_mode(c))
        y=d.initial()
        d.photons=1e10
        z=np.r_[y.ravel(),np.log(d.photons)]
        direction=np.random.default_rng(42).normal(size=len(z))
        h=2e-7
        actual=(d.coupled_residual(z+h*direction)-d.coupled_residual(z-h*direction))/(2*h)
        predicted=d.coupled_jacobian(z)@direction
        self.assertLess(np.linalg.norm(actual-predicted)/np.linalg.norm(actual),2e-5)

    def test_native_autograd_gradient(self):
        import torch
        from tlaser1d.pinn import NativeConstraints
        c=default_config()
        c["cells_per_layer"]=8
        d=LaserDevice(c,0.,optical_mode(c))
        z=np.r_[d.initial().ravel(),np.log(1e12)]
        direction=np.random.default_rng(62).normal(size=len(z))
        a=torch.tensor(z,dtype=torch.float64,requires_grad=True)
        loss=NativeConstraints.apply(a,d).square().mean()
        loss.backward()
        h=2e-6
        f=lambda v:np.mean(np.arcsinh(d.coupled_residual(v))**2)
        numerical=(f(z+h*direction)-f(z-h*direction))/(2*h)
        analytic=float(a.grad.numpy()@direction)
        self.assertAlmostEqual(numerical/analytic,1.,places=4)

    def test_no_confined_optical_mode_rejected(self):
        c=default_config()
        for layer in c["layers"]:
            layer["index"]=3.17
        with self.assertRaises(ValueError):
            optical_mode(c)


class CoupledLaserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config=default_config()
        cls.curve=solve_curve(cls.config)

    def test_fields_conservation_and_cavity(self):
        r=self.curve
        for p,f in zip(r["points"],r["profiles"]):
            d=f["diagnostics"]
            self.assertLess(d["maximum_residual"],2e-8)
            self.assertLess(d["photon_residual"],2e-8)
            self.assertTrue(d["positive_carriers"])
            if p["voltage_V"]>=.55:
                self.assertLess(d["current_relative_spread"],2e-5)
                self.assertLess(d["lattice_balance_relative"],2e-5)
                self.assertLess(p["optical_power_W"],p["current_A"]*p["voltage_V"])
            self.assertGreaterEqual(p["peak_temperature_K"],self.config["ambient_K"]-1e-8)
        self.assertGreater(r["points"][-1]["optical_power_W"],.01)
        self.assertGreater(r["points"][-1]["peak_temperature_K"],301.)
        last=r["profiles"][-1]["diagnostics"]
        self.assertLess(abs(last["modal_gain_m1"]/last["total_loss_m1"]-1),.001)

    def test_zero_bias_equilibrium_and_contacts(self):
        p=self.curve["profiles"][0]
        d=LaserDevice(self.config,0.,optical_mode(self.config))
        product=np.array(p["electron_m3"])*p["hole_m3"]
        np.testing.assert_allclose(product,d.material.ni(300.)**2,rtol=1e-5)
        for idx,b in [(0,d.left),(-1,d.right)]:
            self.assertAlmostEqual(p["potential_V"][idx],b.potential,places=7)
            self.assertAlmostEqual(p["electron_m3"][idx]/b.electron,1.,places=7)

    def test_refined_current_and_power(self):
        c=deepcopy(self.config)
        c["cells_per_layer"]=32
        c["voltages_V"]=[0.,.9]
        fine=solve_curve(c)
        coarse=self.curve["points"][-1]
        last=fine["points"][-1]
        self.assertLess(abs(last["current_A"]/coarse["current_A"]-1),.04)
        self.assertLess(abs(last["optical_power_W"]/coarse["optical_power_W"]-1),.04)

    def test_isothermal_control(self):
        c=deepcopy(self.config)
        c["isothermal"]=True
        c["voltages_V"]=[0.,.75]
        r=solve_curve(c)
        np.testing.assert_allclose(r["profiles"][-1]["temperature_K"],300.,atol=1e-8)
        self.assertFalse(r["profiles"][-1]["diagnostics"]["lattice_balance_enforced"])

    def test_csv_and_html_interoperate(self):
        from tlaser1d.exports import curve_csv,profile_csv,html_report
        import csv
        rows=list(csv.DictReader(io.StringIO(curve_csv(self.curve))))
        self.assertEqual(len(rows),len(self.config["voltages_V"]))
        self.assertIn("electron_m3",profile_csv(self.curve["profiles"][-1]))
        self.assertIn("TLaser1D",html_report(self.curve))
        json.dumps(self.curve,allow_nan=False)


class DeliveredWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tlaser1d.pinn import load
        cls.model=load(ROOT/"tlaser1d/results/pinn")

    def test_accepted_model_and_independent_test(self):
        self.assertTrue(self.model.meta["accepted"])
        self.assertTrue(self.model.meta["independent_test"]["passed"])
        self.assertIsNone(self.model.guard(default_config()))
        result=self.model.predict(default_config())
        self.assertEqual(result["engine"],"PINN")
        self.assertGreater(result["points"][-1]["optical_power_W"],.01)

    def test_fixed_inputs_extrapolation_and_stale_physics(self):
        for key,value in [("internal_loss_m1",1200.),("ambient_K",301.),("cells_per_layer",32)]:
            c=default_config()
            c[key]=value
            self.assertIsNotNone(self.model.guard(c))
        meta=deepcopy(self.model.meta)
        from tlaser1d.pinn import Model
        meta["solver_fingerprint"]="old"
        self.assertIsNotNone(Model(meta,self.model.arrays).guard(default_config()))
        meta["solver_fingerprint"]=fingerprint()
        meta["accepted"]=False
        self.assertIsNotNone(Model(meta,self.model.arrays).guard(default_config()))

    def test_numeric_bundle_roundtrip_and_shape_guard(self):
        from tlaser1d.pinn import load,save
        with tempfile.TemporaryDirectory() as tmp:
            path=save(self.model,tmp)
            restored=load(path)
            np.testing.assert_allclose(restored.raw([[.5]]),self.model.raw([[.5]]))
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as z:
            z.writestr("model.pkl","untrusted")
        with self.assertRaises(ValueError):
            load(out.getvalue())

    def test_width_feature_power_matches_native_cavity_volume(self):
        from tlaser1d.pinn import Model
        meta=deepcopy(self.model.meta)
        meta["domain"]={"ridge_width_um":[2.7,3.3]}
        model=Model(meta,self.model.arrays)
        for u in (.1,.9):
            _,power,state=model.decoded([[u]])
            c=case_at(default_config(),meta["domain"],[u])
            d=LaserDevice(c,.9,optical_mode(c))
            expected=d.vg*(d.mirror_front+d.mirror_rear)*d.photon_energy*d.area*d.mode_length*np.exp(state[0,-1,-1])
            self.assertAlmostEqual(power[0,-1]/expected,1.,places=12)

    def test_campaign_recovers_pending_feedback_without_duplicate_solve(self):
        from shutil import copytree
        from unittest.mock import patch
        from tlaser1d.inverse import step
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary)/"campaign"
            copytree(ROOT/"tlaser1d/results/campaign",folder)
            campaign=json.loads((folder/"campaign.json").read_text())
            count=len(campaign["experiments"])
            campaign["status"]="feedback_pending"
            campaign["experiments"][-1]["feedback"]="pending"
            write_json(folder/"campaign.json",campaign)
            with patch("tlaser1d.inverse.solve_curve",side_effect=AssertionError("Saved experiment must not be rerun")):
                result=step(folder,1)
            self.assertEqual(len(result["experiments"]),count)
            self.assertEqual(result["status"],"ready")
            self.assertIn(result["experiments"][-1]["feedback"],["accepted","rejected_by_heldout_gate"])

    def test_measurement_schema_and_calibration_recovery(self):
        from tlaser1d.calibrator import fit,validate_measurement
        measurement=json.loads((ROOT/"tlaser1d/examples/measurement.json").read_text())
        result=fit(self.model,measurement,["internal_loss_m1"])
        truth=json.loads((ROOT/"tlaser1d/examples/hidden_truth.json").read_text())
        self.assertTrue(result["accepted"])
        self.assertLess(abs(result["estimated_config"]["internal_loss_m1"]-truth["internal_loss_m1"]),3.)
        bad=deepcopy(measurement)
        bad["points"][0]["sigma_current_A"]=0.
        with self.assertRaises(ValueError):
            validate_measurement(bad)


if __name__=="__main__":
    unittest.main()
