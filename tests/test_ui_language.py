"""Language selection controls app text without resetting device/menu state."""
from pathlib import Path
import json
import re
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from ui_language import translate,error_text,progress_text,present

ROOT=Path(__file__).resolve().parents[1]


def labels(app):
    values=[]
    for kind in ['title','header','subheader','caption','markdown','info','warning','error','success','button','checkbox','radio','selectbox','multiselect','metric','expander','tabs','file_uploader','number_input','download_button','text_input','text_area','toggle']:
        for item in getattr(app,kind,[]):
            value=getattr(item,'label',getattr(item,'value',''))
            if isinstance(value,str):values.append(value)
            if kind in ['radio','selectbox','multiselect']:values.extend(item.options)
    return values


class UILanguageTests(unittest.TestCase):
    def test_browser_translation_opt_out_follows_each_apps_language(self):
        with patch('cae_workspace.read_jobs',return_value=[]), \
             patch('cae_ui.read_jobs',return_value=[]),patch('mesh_ui.read_jobs',return_value=[]):
            for entry,prefix in [('app_tlaser1d.py','laser1d'),('app_tlaser3d.py','tlaser3d')]:
                app=AppTest.from_file(str(ROOT/entry),default_timeout=120).run()
                for language,locale in [('EN','en'),('CN','zh-CN'),('EN','en')]:
                    current=app.session_state[prefix+'_language']
                    if current!=language:
                        app.selectbox(key=prefix+'_language__'+current).set_value(language).run()
                    self.assertFalse(app.exception,[e.message for e in app.exception])
                    scripts=[item.proto.srcdoc for item in app.get('iframe')]+[item.proto.body for item in app.get('html')]
                    self.assertTrue(any("documentElement.lang = '"+locale+"'" in script and
                        "setAttribute('translate', 'no')" in script and "notranslate" in script for script in scripts))
                    if language=='EN':
                        self.assertFalse(any(re.search('[\u4e00-\u9fff]',value) for value in labels(app)))

    def test_large_doping_values_are_editable_as_scientific_floats(self):
        app=AppTest.from_file(str(ROOT/'app_tlaser1d.py'),default_timeout=120).run()
        for language in ['EN','CN']:
            if language=='CN':app.selectbox(key='laser1d_language__EN').set_value('CN').run()
            table=next(frame.value for frame in app.dataframe if 'donor_cm3' in frame.value.columns)
            self.assertEqual(table['donor_cm3'].dtype.kind,'f')
            self.assertEqual(table['acceptor_cm3'].dtype.kind,'f')
            self.assertEqual(table['donor_cm3'].iloc[0],.5)
            self.assertEqual(table['acceptor_cm3'].iloc[-1],.5)
        app.session_state['laser1d_layers_0__CN_scaled']={'edited_rows':{0:{'donor_cm3':.8}},'added_rows':[],'deleted_rows':[]}
        next(b for b in app.button if b.label=='应用器件输入').click().run()
        self.assertFalse(app.exception,[e.message for e in app.exception])
        self.assertEqual(app.session_state.laser1d_config['layers'][0]['donor_cm3'],8e17)

    def test_chinese_result_views_translate_nested_diagnostics_and_metadata(self):
        native=json.loads((ROOT/'tlaser1d/results/example/result.json').read_text())
        documents=[native['config'],native['profiles'][-1]['diagnostics'],
                   json.loads((ROOT/'tlaser1d/results/acceptance.json').read_text())]
        def check_keys(value):
            if isinstance(value,dict):
                for key,item in value.items():
                    if re.search('[a-zA-Z]',key):
                        self.assertNotEqual(translate(key,'CN'),key,key)
                    check_keys(item)
            elif isinstance(value,list):
                for item in value:check_keys(item)
        for document in documents:
            original=json.dumps(document,sort_keys=True)
            check_keys(document)
            present(document,lambda en,cn:cn)
            self.assertEqual(json.dumps(document,sort_keys=True),original)
        # A Chinese phrase containing a slash is already localized.
        self.assertEqual(translate('深度 / 厚度 (µm)','EN'),'深度 / 厚度 (µm)')

    def test_vcsel_legends_and_manual_calibration_follow_language(self):
        texts=[]
        def capture(fig,**kwargs):
            for ax in fig.axes:
                texts.extend([ax.get_title(),ax.get_xlabel(),ax.get_ylabel()])
                texts.extend(line.get_label() for line in ax.lines if not line.get_label().startswith('_'))
                if ax.get_legend():texts.extend(x.get_text() for x in ax.get_legend().get_texts())
        with patch('streamlit.pyplot',side_effect=capture), \
             patch('cae_workspace.read_jobs',return_value=[]), \
             patch('cae_ui.read_jobs',return_value=[]),patch('mesh_ui.read_jobs',return_value=[]):
            app=AppTest.from_file(str(ROOT/'app_tlaser3d.py'),default_timeout=120).run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            app.multiselect(key='ridge_selected__EN').set_value(['R_series','alpha_i']).run()
            app.selectbox(key='tlaser3d_language__EN').set_value('CN').run()
            self.assertEqual(app.multiselect(key='ridge_selected__CN').value,['R_series','alpha_i'])
            self.assertIn('串联电阻 Rs',app.multiselect(key='ridge_selected__CN').options)
            texts.clear()
            app.selectbox(key='tlaser3d_device__CN').set_value('vcsel').run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertIn('注入电流',texts)
            self.assertIn('孔径半径',texts)
            self.assertNotIn('Injected Current',texts)
            app.radio(key='tlaser3d_mode__CN').set_value('calibration').run()
            next(c for c in app.checkbox if c.label=='启用手动滑块调整').check().run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertIn('目标数据',texts)
            self.assertIn('手动拟合',texts)
            texts.clear()
            app.selectbox(key='tlaser3d_language__CN').set_value('EN').run()
            self.assertFalse(app.exception,[e.message for e in app.exception])
            self.assertFalse(any(re.search('[\u4e00-\u9fff]',value) for value in labels(app)+texts))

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
                if name=='Simulator':
                    from tlaser1d.ui_components import LAYER_NAMES
                    layers=next(frame.value for frame in app.dataframe if 'role' in frame.value.columns)
                    self.assertEqual(layers['role'].tolist(),[pair[language=='CN'] for pair in LAYER_NAMES])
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
