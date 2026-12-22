"""Streamlit renders both languages and all four independent workspaces."""
from pathlib import Path
import unittest
import json
import tempfile
from copy import deepcopy
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from tlaser1d.config import config_id

ROOT=Path(__file__).resolve().parents[1]


class TLaser1DUITests(unittest.TestCase):
    def click(self,app,label):
        next(button for button in app.button if button.label==label).click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertFalse(app.error,[e.value for e in app.error])

    def test_edit_simulator_verify_model_and_edit_calibration_target(self):
        curve=json.loads((ROOT/'tlaser1d/results/example/result.json').read_text())
        def native(c,*args):
            result=deepcopy(curve)
            result['config']=deepcopy(c)
            result['config_id']=config_id(c)
            return result
        with tempfile.TemporaryDirectory() as temporary, \
             patch('tlaser1d.physics.solve_curve',side_effect=native) as solve, \
             patch('tlaser1d.ui_workspaces.save_run'), \
             patch('tlaser1d.ui_workspaces.fresh_folder',return_value=Path(temporary)):
            app=AppTest.from_file(str(ROOT/'app_tlaser1d.py'),default_timeout=90).run()
            app.number_input(key='laser1d_internal_loss_m1_0').set_value(1010.)
            self.click(app,'Apply device inputs')
            self.assertEqual(app.session_state.laser1d_config['internal_loss_m1'],1010.)
            self.assertTrue(any('earlier device' in value.value for value in app.warning))
            self.click(app,'Run simulation')
            self.assertEqual(solve.call_args[0][0]['internal_loss_m1'],1010.)
            self.assertEqual(app.session_state.laser1d_result['config_id'],config_id(app.session_state.laser1d_config))
            app.radio(key='laser1d_workspace__'+app.session_state.laser1d_language).set_value('PINN surrogate').run()
            app.number_input(key='laser1d_verify_internal_loss_m1').set_value(1040.)
            self.click(app,'Verify learned model against native simulator')
            self.assertEqual(solve.call_args[0][0]['internal_loss_m1'],1040.)
            self.assertEqual(app.session_state.laser1d_verification['configuration']['internal_loss_m1'],1040.)
            app.number_input(key='laser1d_verify_internal_loss_m1').set_value(1060.).run()
            self.assertTrue(any('Verification is stale' in value.value for value in app.warning))
            app.radio(key='laser1d_workspace__'+app.session_state.laser1d_language).set_value('Calibrator').run()
            app.number_input(key='laser1d_initial_internal_loss_m1_0').set_value(1010.)
            self.click(app,'Apply measurement inputs')
            self.assertEqual(app.session_state.laser1d_measurement['known_config']['internal_loss_m1'],1010.)
            report=json.loads((ROOT/'tlaser1d/results/calibration/result.json').read_text())
            report['measurement']=deepcopy(app.session_state.laser1d_measurement)
            with patch('tlaser1d.calibrator.fit',return_value=report) as fit:
                self.click(app,'Fit and recheck with physics')
                self.assertEqual(fit.call_args[0][1]['known_config']['internal_loss_m1'],1010.)
            apply=next(b for b in app.button if b.label=='Apply accepted fitted device')
            self.assertFalse(apply.disabled)
            app.radio(key='laser1d_workspace__'+app.session_state.laser1d_language).set_value('Inverse designer').run()
            self.click(app,'Apply design target')
            self.assertIn('user-defined',app.session_state.laser1d_target['source'])
            self.assertFalse(app.exception)

    def test_bilingual_workspaces_and_configuration(self):
        app=AppTest.from_file(str(ROOT/"app_tlaser1d.py"),default_timeout=90).run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        self.assertEqual(app.title[0].value,"TLaser1D")
        for name in ["PINN surrogate","Calibrator","Inverse designer","Simulator"]:
            app.radio(key="laser1d_workspace__"+app.session_state.laser1d_language).set_value(name).run()
            self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
            self.assertFalse(app.error,[e.value for e in app.error])
        app.radio(key="laser1d_workspace__"+app.session_state.laser1d_language).set_value("Calibrator").run()
        app.selectbox(key="laser1d_language__"+app.session_state.laser1d_language).set_value("CN").run()
        self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
        self.assertEqual(app.radio(key="laser1d_workspace__"+app.session_state.laser1d_language).value,"Calibrator")
        for name in ["PINN surrogate","Calibrator","Inverse designer","Simulator"]:
            app.radio(key="laser1d_workspace__"+app.session_state.laser1d_language).set_value(name).run()
            self.assertEqual(len(app.exception),0,[e.message for e in app.exception])
            self.assertFalse(app.error,[e.value for e in app.error])
        self.assertTrue(any("仿真输入" in element.value for element in app.markdown))


if __name__=="__main__":
    unittest.main()
