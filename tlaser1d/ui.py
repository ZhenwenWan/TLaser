"""Bilingual TLaser1D shell; numerical work runs only on explicit actions."""
import json
from pathlib import Path
import zipfile
import streamlit as st
from ui_language import language_choice,configure_ui_language
from .config import default_config
from .store import save_run
from ui_language import error_text,present

ROOT=Path(__file__).parent


@st.cache_data(max_entries=8)
def read_json(path,stamp):
    return json.loads(Path(path).read_text(encoding='utf-8'))


@st.cache_resource(max_entries=4)
def read_model(path,stamp):
    from .inference import load
    return load(path)


def json_at(path):
    path=Path(path)
    return read_json(str(path),path.stat().st_mtime_ns)


def fresh_folder(kind):
    return save_run(kind,{'status':'created'}).parent


def active_model():
    if 'laser1d_model' not in st.session_state and (ROOT/'results/pinn/model.zip').exists():
        path=ROOT/'results/pinn/model.zip'
        st.session_state.laser1d_model=read_model(str(path),path.stat().st_mtime_ns)
        st.session_state.laser1d_model_path=str(path)
    return st.session_state.get('laser1d_model')


def main():
    st.set_page_config(page_title='TLaser1D',page_icon=':material/flare:',layout='wide',initial_sidebar_state='expanded')
    st.session_state.setdefault('laser1d_language','EN')
    language=st.session_state.laser1d_language
    configure_ui_language(language)
    t=lambda en,cn:cn if language=='CN' else en
    st.sidebar.title('TLaser1D')
    lang=language_choice('selectbox','语言' if language=='CN' else 'Language',['EN','CN'],
        format_func=lambda value:({'EN':'英文','CN':'中文'} if language=='CN' else {'EN':'English','CN':'Chinese'})[value],
        key='laser1d_language',t=t,_sidebar=True)
    # A language change updates all labels in the same rerun, including the selector.
    if lang!=language:st.rerun()
    t=lambda en,cn:cn if lang=='CN' else en
    st.sidebar.caption(t('Five-layer semiconductor laser laboratory','五层半导体激光器实验室'))
    st.session_state.setdefault('laser1d_config',default_config())
    st.session_state.setdefault('laser1d_config_revision',0)
    st.session_state.setdefault('laser1d_dataset',str(ROOT/'results/dataset'))
    options=['Simulator','PINN surrogate','Calibrator','Inverse designer']
    names=[t('Simulator','模拟器'),t('PINN surrogate','PINN 代理模型'),t('Calibrator','参数标定'),t('Inverse designer','逆向设计')]
    with st.sidebar:
        st.subheader(t('Main menu','主要菜单'))
        selected=language_choice('radio',t('Choose a workspace','选择工作区'),options,
            format_func=lambda value:f'{options.index(value)+1:02d} · {names[options.index(value)]}',
            label_visibility='collapsed',key='laser1d_workspace',t=t)
        descriptions=[
            t('Configure the device and inspect its native response.','配置器件并查看原生仿真响应。'),
            t('Train, review and independently verify a learned model.','训练、审查并独立验证学习模型。'),
            t('Fit unknown parameters and review native rechecks.','拟合未知参数并检查原生复核结果。'),
            t('Set targets and run iterative design experiments.','设置目标并运行迭代设计实验。')]
        st.caption(descriptions[options.index(selected)])
        with st.container(border=True):
            st.markdown('**'+t('Current device','当前器件')+'**')
            c=st.session_state.laser1d_config
            st.caption(t('Five editable layers','五个可编辑层'))
            st.caption(t('Voltage sweep','电压扫描')+f": {c['voltages_V'][0]:g}–{c['voltages_V'][-1]:g} V")
            st.caption(t('Native simulator available','原生模拟器可用'))
        suffix='_CN' if lang=='CN' else ''
        st.link_button(t('User guide','用户指南'),f'https://zhenwenwan.github.io/Pages/Projects/TLaser1D/index{suffix}.html#user-guide',icon=':material/help:')
        st.link_button(t('Source code','源代码'),'https://github.com/ZhenwenWan/TLaser',icon=':material/code:')
    st.title('TLaser1D')
    st.caption(t('Simulation, learning, calibration and inverse design for a five-layer semiconductor laser.',
        '面向五层半导体激光器的仿真、学习、标定与逆向设计。'))
    from .ui_workspaces import simulator,surrogate,calibrator,inverse
    try:
        [simulator,surrogate,calibrator,inverse][options.index(selected)](st.session_state.laser1d_config,t)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,zipfile.BadZipFile) as error:
        st.error(t('Workflow stopped: ','工作流已停止：')+error_text(error,t))
    with st.expander(t('Model scope and release evidence','模型适用范围与发布验证')):
        st.write(t('Finite-volume Poisson, electron/hole drift-diffusion and steady heat couple to a transverse TE0 eigenmode and a lumped cavity photon balance. Each layer has independent thickness, doping, index and thermal conductivity; carrier transport uses one common effective direct-gap material.',
            '有限体积泊松、电子/空穴漂移扩散与稳态热传导耦合横向 TE0 本征模及集总腔光子平衡。各层厚度、掺杂、折射率与热导率独立，载流子输运使用统一的等效直接带隙材料。'))
        st.caption(t('No heterojunction band offsets, quantum wells, longitudinal hole burning or measured-device validation. Neural fields are approximations, not Newton-converged simulator fields.',
            '未包含异质结带阶、量子阱、纵向空间烧孔，尚无实测器件验证。神经场为近似结果，不等同于牛顿收敛的模拟器场。'))
        if (ROOT/'results/acceptance.json').exists():
            st.json(present(json_at(ROOT/'results/acceptance.json'),t),expanded=False)
