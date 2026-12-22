"""Language selection controls app text without resetting device/menu state."""
from pathlib import Path
import re
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from ui_language import translate,error_text,progress_text,present

ROOT=Path(__file__).resolve().parents[1]


def labels(app):
    values=[]
    for kind in ['title','header','subheader','caption','markdown','info','warning','error','success','button','checkbox','radio','selectbox','metric','expander','file_uploader','number_input']:
        for item in getattr(app,kind,[]):
            value=getattr(item,'label',getattr(item,'value',''))
            if isinstance(value,str):values.append(value)
            if kind in ['radio','selectbox']:values.extend(item.options)
    return values


class UILanguageTests(unittest.TestCase):
    def test_sidebar_navigation_and_language_preserve_device(self):
        app=AppTest.from_file(str(ROOT/'app_tlaser1d.py'),default_timeout=120).run()
        self.assertEqual(len(app.sidebar.radio),1)
        self.assertTrue(app.sidebar.radio[0].key.startswith('laser1d_workspace__'))
        app.number_input(key='laser1d_internal_loss_m1_0').set_value(1010.)
        next(b for b in app.button if b.label=='Apply device inputs').click().run()
        for language in ['CN','EN']:
            app.selectbox(key='laser1d_language__'+app.session_state.laser1d_language).set_value(language).run()
            for name in ['PINN surrogate','Calibrator','Inverse designer','Simulator']:
                app.radio(key='laser1d_workspace__'+app.session_state.laser1d_language).set_value(name).run()
                self.assertFalse(app.exception,[e.message for e in app.exception])
                self.assertFalse(app.error,[e.value for e in app.error])
                self.assertEqual(app.session_state.laser1d_config['internal_loss_m1'],1010.)
                self.assertFalse(any('TLaser3D' in value for value in labels(app)))
                if language=='EN':
                    self.assertFalse(any(re.search('[\u4e00-\u9fff]',value) for value in labels(app)))
            app.radio(key='laser1d_workspace__'+app.session_state.laser1d_language).set_value('Calibrator').run()
            app.selectbox(key='laser1d_language__'+app.session_state.laser1d_language).set_value('CN' if language=='EN' else 'EN').run()
            self.assertEqual(app.radio(key='laser1d_workspace__'+app.session_state.laser1d_language).value,'Calibrator')

    def test_edge_emitter_and_vcsel_choices_survive_language_switch(self):
        with patch('cae_workspace.read_jobs',return_value=[]),patch('cae_ui.read_jobs',return_value=[]),patch('mesh_ui.read_jobs',return_value=[]):
            app=AppTest.from_file(str(ROOT/'app_tlaser3d.py'),default_timeout=120).run()
            app.radio(key='ridge_prediction_source__'+app.session_state.tlaser3d_language).set_value('physics').run()
            app.radio(key='ridge_measurement_source__'+app.session_state.tlaser3d_language).set_value('demo').run()
            app.selectbox(key='tlaser3d_language__'+app.session_state.tlaser3d_language).set_value('CN').run()
            self.assertEqual(app.radio(key='ridge_prediction_source__'+app.session_state.tlaser3d_language).value,'physics')
            self.assertEqual(app.radio(key='ridge_measurement_source__'+app.session_state.tlaser3d_language).value,'demo')
            self.assertIn('物理模拟器',app.radio(key='ridge_prediction_source__'+app.session_state.tlaser3d_language).options)
            self.assertNotIn('Physical simulator',app.radio(key='ridge_prediction_source__'+app.session_state.tlaser3d_language).options)
            app.selectbox(key='tlaser3d_device__'+app.session_state.tlaser3d_language).set_value('vcsel').run()
            app.radio(key='tlaser3d_mode__'+app.session_state.tlaser3d_language).set_value('calibration').run()
            app.selectbox(key='tlaser3d_language__'+app.session_state.tlaser3d_language).set_value('EN').run()
            self.assertEqual(app.selectbox(key='tlaser3d_device__'+app.session_state.tlaser3d_language).value,'vcsel')
            self.assertEqual(app.radio(key='tlaser3d_mode__'+app.session_state.tlaser3d_language).value,'calibration')
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertFalse(any(re.search('[\u4e00-\u9fff]',value) for value in labels(app)))

    def test_statuses_and_diagnostics_are_views_of_original_artifacts(self):
        t=lambda en,cn:cn
        data={'state':'converged','physics_error':{'current_rms':.01}}
        translated=present(data,t)
        self.assertEqual(data['state'],'converged')
        self.assertEqual(translated['状态'],'已收敛')
        self.assertEqual(progress_text('test device 2/4',t),'测试器件 2/4')
        self.assertEqual(progress_text('Experiment 3: independent simulator solve',t),'实验 3：独立原生求解')
        self.assertIn('内部光损耗',error_text('internal_loss_m1 is outside the trained domain',t))
        self.assertEqual(translate('Parameter / 参数','EN'),'Parameter')
        self.assertEqual(translate('Parameter / 参数','CN'),'参数')


if __name__=='__main__':unittest.main()
