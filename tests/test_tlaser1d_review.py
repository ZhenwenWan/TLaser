"""Verify edited units, fresh native comparisons, and stale-result identity guards."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
from tlaser1d.config import default_config,config_id
from tlaser1d.inference import load
from tlaser1d.review import (measurement_rows,edited_measurement,target_rows,edited_target,
                            verify_model,model_identity)

ROOT=Path(__file__).resolve().parents[1]


class WorkspaceReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=load(ROOT/'tlaser1d/results/pinn')

    def test_measurement_editor_units_and_uncertainty_guards(self):
        measurement=json.loads((ROOT/'tlaser1d/examples/measurement.json').read_text())
        rows=measurement_rows(measurement)
        rows[-1]['current_mA']=600.
        rows[-1]['power_mW']=70.
        result=edited_measurement(measurement,rows,measurement['known_config'])
        self.assertEqual(result['points'][-1]['current_A'],.6)
        self.assertEqual(result['points'][-1]['optical_power_W'],.07)
        self.assertEqual(measurement['source'],'synthetic simulator demonstration')
        rows[-1]['sigma_power_mW']=0.
        with self.assertRaises(ValueError):
            edited_measurement(measurement,rows,measurement['known_config'])

    def test_target_editor_keeps_model_grid_and_validates_values(self):
        target=json.loads((ROOT/'tlaser1d/examples/target.json').read_text())
        rows=target_rows(target)
        rows[-1]['power_mW']=72.
        result=edited_target(target,rows,self.model)
        self.assertAlmostEqual(result['optical_power_W'][-1],.072)
        rows[-1]['voltage_V']=1.
        with self.assertRaises(ValueError):
            edited_target(target,rows,self.model)
        rows=target_rows(target)
        rows[-1]['power_mW']=-1.
        with self.assertRaises(ValueError):
            edited_target(target,rows,self.model)

    def test_review_calls_fresh_native_solver_and_tracks_model_changes(self):
        native=json.loads((ROOT/'tlaser1d/results/example/result.json').read_text())
        c=default_config()
        with patch('tlaser1d.physics.solve_curve',return_value=native) as solve:
            report=verify_model(self.model,c)
        solve.assert_called_once_with(c,None)
        self.assertEqual(report['config_id'],config_id(c))
        self.assertTrue(report['passed'])
        changed=deepcopy(self.model)
        changed.arrays['net_4.bias'][0]+=.001
        self.assertNotEqual(model_identity(changed),report['model_identity'])
        bad=deepcopy(c)
        bad['ambient_K']=301.
        with patch('tlaser1d.physics.solve_curve') as solve:
            with self.assertRaises(ValueError):
                verify_model(self.model,bad)
            solve.assert_not_called()


if __name__=='__main__':
    unittest.main()
