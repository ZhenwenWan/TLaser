"""Bilingual TLaser1D shell; numerical work runs only on explicit actions."""
import json
from pathlib import Path
import zipfile
import streamlit as st
from .config import default_config
from .store import save_run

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
    st.set_page_config(page_title='TLaser1D',page_icon=':material/flare:',layout='wide')
    lang=st.sidebar.selectbox('Language / 语言',['EN','CN'],key='laser1d_language')
    t=lambda en,cn:cn if lang=='CN' else en
    st.title('TLaser1D')
    st.caption(t('Simulation, learning, calibration and inverse design for a five-layer semiconductor laser.',
        '面向五层半导体激光器的仿真、学习、标定与逆向设计。'))
    st.sidebar.caption(t('TLaser3D: run_tlaser3d.ps1 · port 8501','TLaser3D：run_tlaser3d.ps1 · 端口 8501'))
    st.session_state.setdefault('laser1d_config',default_config())
    st.session_state.setdefault('laser1d_config_revision',0)
    st.session_state.setdefault('laser1d_dataset',str(ROOT/'results/dataset'))
    options=['Simulator','PINN surrogate','Calibrator','Inverse designer']
    names=[t('Simulator','模拟器'),t('PINN surrogate','PINN 代理模型'),t('Calibrator','参数标定'),t('Inverse designer','逆向设计')]
    selected=st.radio(t('Workspace','工作区'),options,format_func=lambda value:names[options.index(value)],
        horizontal=True,key='laser1d_workspace')
    from .ui_workspaces import simulator,surrogate,calibrator,inverse
    try:
        [simulator,surrogate,calibrator,inverse][options.index(selected)](st.session_state.laser1d_config,t)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,zipfile.BadZipFile) as error:
        st.error(t('Workflow stopped: ','工作流已停止：')+str(error))
    with st.expander(t('Model scope and release evidence','模型适用范围与发布验证')):
        st.write(t('Finite-volume Poisson, electron/hole drift-diffusion and steady heat couple to a transverse TE0 eigenmode and a lumped cavity photon balance. Each layer has independent thickness, doping, index and thermal conductivity; carrier transport uses one common effective direct-gap material.',
            '有限体积泊松、电子/空穴漂移扩散与稳态热传导耦合横向 TE0 本征模及集总腔光子平衡。各层厚度、掺杂、折射率与热导率独立，载流子输运使用统一的等效直接带隙材料。'))
        st.caption(t('No heterojunction band offsets, quantum wells, longitudinal hole burning or measured-device validation. Neural fields are approximations, not Newton-converged simulator fields.',
            '未包含异质结带阶、量子阱、纵向空间烧孔，尚无实测器件验证。神经场为近似结果，不等同于牛顿收敛的模拟器场。'))
        if (ROOT/'results/acceptance.json').exists():
            st.json(json_at(ROOT/'results/acceptance.json'),expanded=False)
