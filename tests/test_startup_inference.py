"""Cold-start imports and numerical parity for the two launchable apps."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1]


class FastInferenceTests(unittest.TestCase):
    def test_five_layer_numeric_decoder_matches_training_engine(self):
        from tlaser1d.inference import load
        from tlaser1d.pinn import Model
        numeric=load(ROOT/'tlaser1d/results/pinn')
        original=Model(numeric.meta,numeric.arrays)
        points=np.array([[0.],[.13],[.5],[.87],[1.]])
        np.testing.assert_allclose(numeric.raw(points),original.raw(points),atol=2e-13,rtol=2e-13)
        for actual,expected in zip(numeric.decoded(points),original.decoded(points)):
            np.testing.assert_allclose(actual,expected,rtol=2e-12,atol=2e-13)

    def test_nominal_predictor_matches_original_network(self):
        import torch
        from surrogate.model import PINNLaser
        from surrogate.pinn_surrogate import PINNSurrogate
        torch.set_num_threads(1)
        model=PINNLaser()
        model.load_state_dict(torch.load(ROOT/'data/pinn_laser_model.pt',map_location='cpu',weights_only=True))
        numeric=PINNSurrogate(ROOT)
        self.assertIsNotNone(numeric.weights)
        for current in [.03,.10,.25]:
            x=np.array([.9,.05,.03,298.,current,2.8e-4,.342e-4],dtype=np.float32)
            x=(x-numeric.in_min)/(numeric.in_max-numeric.in_min)
            with torch.no_grad():
                original=model(torch.tensor(x[None,:])).numpy()[0]
            a=numeric.weights
            from scipy.special import erf,expit
            value=x[None,:]
            for layer in (0,2,4):
                value=value@a[f'net.{layer}.weight'].T+a[f'net.{layer}.bias']
                value=.5*value*(1+erf(value/np.float32(np.sqrt(2.))))
            actual=expit(value@a['net.6.weight'].T+a['net.6.bias'])[0]
            np.testing.assert_allclose(actual,original,atol=3e-7,rtol=2e-5)

    def test_default_apps_do_not_import_training_framework(self):
        for entry in ['app_tlaser1d.py','app_tlaser3d.py']:
            code="""import json,sys,time
from streamlit.testing.v1 import AppTest
started=time.perf_counter()
app=AppTest.from_file(sys.argv[1],default_timeout=45).run()
assert not app.exception,[e.message for e in app.exception]
assert 'torch' not in sys.modules,'Default screen imported training framework'
print(json.dumps({'entry':sys.argv[1],'seconds':time.perf_counter()-started,'torch_imported':False,'title':app.title[0].value,'metrics':len(app.metric)}))
"""
            result=subprocess.run([sys.executable,'-c',code,str(ROOT/entry)],cwd=ROOT,
                capture_output=True,text=True,timeout=60)
            self.assertEqual(result.returncode,0,result.stderr[-2000:])
            report=json.loads(result.stdout.splitlines()[-1])
            self.assertGreater(report['metrics'],0)
            self.assertLess(report['seconds'],30.)


if __name__=='__main__':
    unittest.main()
