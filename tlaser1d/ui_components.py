"""Shared bilingual input panels and scientific result views for TLaser1D."""
from copy import deepcopy
import json
import numpy as np
import pandas as pd
import streamlit as st
from .config import validate, dumps

LAYER_NAMES=[('n-cladding','n 型包层'),('n-waveguide','n 侧波导'),('active','有源层'),
             ('p-waveguide','p 侧波导'),('p-cladding','p 型包层')]
COLORS=['#64ffda','#ffb86b','#78a9ff','#e89ce8','#f87878']
# Label, Chinese label, minimum, maximum, widget step.
PARAMETERS={
 'cavity_length_um':('Cavity length (µm)','腔长 (µm)',100.,2000.,10.),
 'ridge_width_um':('Ridge width (µm)','脊宽 (µm)',1.,20.,.1),
 'rear_reflectivity':('Rear reflectivity','后镜反射率',.01,.999,.01),
 'front_reflectivity':('Front reflectivity','前镜反射率',.01,.999,.01),
 'wavelength_nm':('Wavelength (nm)','波长 (nm)',1000.,2000.,10.),
 'internal_loss_m1':('Internal optical loss (m⁻¹)','内部光损耗 (m⁻¹)',100.,5000.,10.),
 'gain_m1':('Logarithmic gain (m⁻¹)','对数增益 (m⁻¹)',500.,15000.,100.),
 'transparency_m3':('Transparency density (m⁻³)','透明载流子密度 (m⁻³)',1e22,1e25,1e22),
 'group_index':('Group index','群折射率',1.,6.,.1),
 'beta':('Spontaneous emission factor','自发辐射耦合系数',1e-8,.01,1e-5),
 'ambient_K':('Ambient temperature (K)','环境温度 (K)',280.,380.,1.),
 'thermal_resistance_K_W':('Package thermal resistance (K/W)','封装热阻 (K/W)',1.,300.,1.),
 'tau_s':('Carrier lifetime (s)','载流子寿命 (s)',2e-10,2e-8,1e-10),
 'B_m3_s':('Radiative coefficient (m³/s)','辐射复合系数 (m³/s)',1e-18,1e-14,1e-17),
 'C_m6_s':('Auger coefficient (m⁶/s)','俄歇复合系数 (m⁶/s)',0.,1e-39,1e-42),
 'intrinsic_m3':('Intrinsic density (m⁻³)','本征载流子浓度 (m⁻³)',1e16,1e20,1e16),
 'electron_mobility_m2_Vs':('Electron mobility (m²/V·s)','电子迁移率 (m²/V·s)',.001,1.,.001),
 'hole_mobility_m2_Vs':('Hole mobility (m²/V·s)','空穴迁移率 (m²/V·s)',.0001,.2,.0001),
}


def label(key,t):
    return t(*PARAMETERS[key][:2])


def number(key,value,t,widget_key,bounds=None):
    _,_,lo,hi,step=PARAMETERS[key]
    if bounds is not None:
        lo,hi=map(float,bounds)
    return st.number_input(label(key,t),min_value=lo,max_value=hi,value=float(value),
        step=min(step,(hi-lo)/10),format='%.6g',key=widget_key)


def device_inputs(c,t):
    revision=st.session_state.laser1d_config_revision
    st.markdown('### '+t('Simulation inputs','仿真输入'))
    st.caption(t('Edit the device, apply the inputs, then run the selected solver. The same saved device is available to the other workspaces.',
        '编辑器件并应用输入，再运行所选求解器。其他工作区可使用同一份已保存器件配置。'))
    edited=deepcopy(c)
    with st.form('laser1d_device_form',border=True):
        stack,optics,transport,sweep=st.tabs([t('Five-layer stack','五层结构'),t('Cavity and optics','谐振腔与光学'),
            t('Transport and heat','输运与热学'),t('Voltage sweep','电压扫描')])
        with stack:
            table=pd.DataFrame([{**layer,'role':t(*names)}
                for layer,names in zip(c['layers'],LAYER_NAMES)])
            # Streamlit rejects integer-valued numbers above 2^53 even in float
            # columns. Scale only the editor view, restoring cm^-3 on submission.
            table=table.astype({'donor_cm3':float,'acceptor_cm3':float})
            table[['donor_cm3','acceptor_cm3']]/=1e18
            st.caption(t('Doping units: 10¹⁸ cm⁻³ (0.5 = 5 × 10¹⁷ cm⁻³).',
                '掺杂浓度单位：10¹⁸ cm⁻³（0.5 = 5 × 10¹⁷ cm⁻³）。'))
            layers=st.data_editor(table,disabled=['role'],hide_index=True,width='stretch',key=f'laser1d_layers_{revision}__'+t('EN','CN')+'_scaled',
                column_config={
                    'role':st.column_config.TextColumn(t('Layer','层')),
                    'thickness_um':st.column_config.NumberColumn(t('Thickness (µm)','厚度 (µm)'),min_value=.02,max_value=5.,step=.01,required=True),
                    'donor_cm3':st.column_config.NumberColumn(t('Donors (10¹⁸ cm⁻³)','施主 (10¹⁸ cm⁻³)'),min_value=0.,max_value=1.,format='%.6g',required=True),
                    'acceptor_cm3':st.column_config.NumberColumn(t('Acceptors (10¹⁸ cm⁻³)','受主 (10¹⁸ cm⁻³)'),min_value=0.,max_value=1.,format='%.6g',required=True),
                    'index':st.column_config.NumberColumn(t('Refractive index','折射率'),min_value=1.,max_value=5.,step=.01,required=True),
                    'kappa_W_mK':st.column_config.NumberColumn(t('Conductivity (W/m·K)','热导率 (W/m·K)'),min_value=1.,max_value=500.,required=True)})
            st.caption(t('Applied structure preview; edits take effect after Apply device inputs.',
                '已应用结构预览；编辑将在应用器件输入后生效。'))
            layer_figure(c,t)
        with optics:
            cols=st.columns(2)
            for i,key in enumerate(list(PARAMETERS)[:10]):
                with cols[i%2]:
                    edited[key]=number(key,c[key],t,f'laser1d_{key}_{revision}')
        with transport:
            cols=st.columns(2)
            for i,key in enumerate(list(PARAMETERS)[10:]):
                with cols[i%2]:
                    edited[key]=number(key,c[key],t,f'laser1d_{key}_{revision}')
            edited['isothermal']=st.checkbox(t('Isothermal control','等温对照'),value=c['isothermal'],key=f'laser1d_iso_{revision}')
        with sweep:
            st.caption(t('Positive forward bias is applied to the p contact. Use 2–61 increasing voltages from 0 to 1.2 V, starting at zero.',
                '正向偏置施加于 p 端。输入 2–61 个从零开始严格递增的电压，范围为 0–1.2 V。'))
            volts=st.text_input(t('Voltages (V, comma separated)','电压 (V，逗号分隔)'),value=', '.join(str(v) for v in c['voltages_V']),key=f'laser1d_voltages_{revision}')
            edited['cells_per_layer']=st.number_input(t('Cells per layer','每层网格数'),8,96,int(c['cells_per_layer']),key=f'laser1d_mesh_{revision}')
        apply=st.form_submit_button(t('Apply device inputs','应用器件输入'),type='primary')
    if apply:
        edited['layers']=layers.to_dict('records')
        for layer,original in zip(edited['layers'],c['layers']):
            layer['role']=original['role']
            layer['donor_cm3']*=1e18
            layer['acceptor_cm3']*=1e18
        edited['voltages_V']=[float(v.strip()) for v in volts.split(',')]
        st.session_state.laser1d_config=validate(edited)
        st.session_state.laser1d_config_revision+=1
        st.rerun()
    with st.expander(t('Import, export and reset device','导入、导出与重置器件')):
        uploaded=st.file_uploader(t('Complete device JSON','完整器件 JSON'),type='json',key='laser1d_import_config')
        if st.button(t('Load configuration','加载配置'),disabled=uploaded is None):
            if uploaded.size>1_000_000:
                raise ValueError(t('Configuration exceeds 1 MB','配置超过 1 MB'))
            st.session_state.laser1d_config=validate(json.loads(uploaded.getvalue().decode('utf-8-sig')))
            st.session_state.laser1d_config_revision+=1
            st.rerun()
        with st.container(horizontal=True):
            st.download_button(t('Export device JSON','导出器件 JSON'),dumps(c),'tlaser1d_device.json','application/json')
            if st.button(t('Restore default device','恢复默认器件')):
                from .config import default_config
                st.session_state.laser1d_config=default_config()
                st.session_state.laser1d_config_revision+=1
                st.rerun()


def figure(title,xlabel,ylabel):
    import plotly.graph_objects as go
    fig=go.Figure()
    fig.update_layout(title=dict(text=title,font_size=16),xaxis_title=xlabel,yaxis_title=ylabel,
        height=330,margin=dict(l=20,r=20,t=70,b=25),hovermode='x unified',
        legend=dict(orientation='h',y=1.12,x=0),font_size=12)
    return fig


def layer_figure(c,t):
    import plotly.graph_objects as go
    fig=go.Figure()
    for i,layer in enumerate(c['layers']):
        fig.add_trace(go.Bar(x=[layer['thickness_um']],y=[t('Stack','结构')],orientation='h',
            name=t(*LAYER_NAMES[i]),marker_color=COLORS[i],hovertemplate='%{x:.3g} µm<extra>%{fullData.name}</extra>'))
    fig.update_layout(barmode='stack',height=150,margin=dict(l=0,r=0,t=25,b=20),
        xaxis_title=t('Depth / thickness (µm)','深度 / 厚度 (µm)'),legend=dict(orientation='h',y=1.5))
    st.plotly_chart(fig,width='stretch',key='laser1d_stack_figure')


def bands(fig,c,t):
    start=0.
    for i,layer in enumerate(c['layers']):
        end=start+layer['thickness_um']
        fig.add_vrect(x0=start,x1=end,fillcolor=COLORS[i],opacity=.07,line_width=0,layer='below')
        start=end
    return fig


def curves(series,t,key,uncertainties=None):
    """Overlay native, learned, measured or target LIV using consistent visible units."""
    import plotly.graph_objects as go
    cols=st.columns(2)
    for column,field,title,unit in [(cols[0],'current_A',t('Terminal current','端电流'),'mA'),
                                    (cols[1],'optical_power_W',t('Total optical power','总光功率'),'mW')]:
        fig=figure(title,t('Voltage (V)','电压 (V)'),f'{title} ({unit})')
        for i,(name,points) in enumerate(series):
            error=None
            if i==0 and uncertainties is not None:
                sigma='sigma_current_A' if field=='current_A' else 'sigma_power_W'
                error=dict(type='data',array=[p[sigma]*1e3 for p in uncertainties],visible=True)
            fig.add_trace(go.Scatter(x=[p['voltage_V'] for p in points],y=[p[field]*1e3 for p in points],
                mode='lines+markers',name=name,line=dict(color=COLORS[i%len(COLORS)],width=2),
                marker_size=6,error_y=error,hovertemplate='%{y:.5g} '+unit+'<extra>%{fullData.name}</extra>'))
        column.plotly_chart(fig,width='stretch',key=key+'_'+field)


def data_columns(t,uncertainties=False):
    cols={
        'voltage_V':st.column_config.NumberColumn(t('Voltage (V)','电压 (V)'),format='%.3f'),
        'current_mA':st.column_config.NumberColumn(t('Current (mA)','电流 (mA)'),format='%.6g',required=True),
        'power_mW':st.column_config.NumberColumn(t('Total power (mW)','总光功率 (mW)'),min_value=0.,format='%.6g',required=True)}
    if uncertainties:
        cols.update({
            'sigma_current_mA':st.column_config.NumberColumn(t('Current σ (mA)','电流 σ (mA)'),min_value=1e-12,format='%.6g',required=True),
            'sigma_power_mW':st.column_config.NumberColumn(t('Power σ (mW)','光功率 σ (mW)'),min_value=1e-12,format='%.6g',required=True)})
    return cols


def feature_table(c,domain,t):
    st.dataframe(pd.DataFrame([{t('Parameter','参数'):label(k,t),t('Current value','当前值'):c[k],
        t('Lower limit','下限'):lo,t('Upper limit','上限'):hi} for k,(lo,hi) in domain.items()]),hide_index=True,width='stretch')
