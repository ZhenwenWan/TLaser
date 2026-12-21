"""Interactive controls and result review for the four independent workspaces."""
from copy import deepcopy
import json
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
from .config import config_id,fingerprint,FEATURES
from .store import WORKSPACE,save_run,history,write_json
from .ui import ROOT,active_model,json_at,fresh_folder
from .ui_components import (device_inputs,figure,bands,curves,label,number,feature_table,
                            data_columns,COLORS)
from .review import (model_identity,verify_model,measurement_rows,edited_measurement,
                     target_rows,edited_target,target_points)


def progress(t):
    def show(message):
        value=str(message)
        for en,cn in [('train device','训练器件'),('validation device','验证器件'),('test device','测试器件'),
            ('Model accepted:','模型已接受：'),('validation','验证'),
            ('Rechecking fitted parameters with the independent coupled simulator','使用独立耦合模拟器复核拟合参数'),
            ('Experiment ','实验 '),(': independent simulator solve','：独立模拟器求解')]:
            value=value.replace(en,t(en,cn))
        st.caption(value)
    return show


def model_context(model,c,t):
    if model is None:
        st.info(t('Import a numeric model in the PINN workspace.','请在 PINN 工作区导入数值模型。'))
        return False
    reason=model.guard(c)
    if reason:
        st.info(t('The simulation device differs from this model’s trained domain. Model review and target controls below use its compatible reference device.',
            '仿真器件与该模型的训练域不匹配。下方模型复核及目标控件使用其兼容的参考器件。'))
        if st.button(t('Use model reference as simulation device','将模型参考器件用于仿真'),key='laser1d_use_model_case'):
            st.session_state.laser1d_config=deepcopy(model.meta['base_config'])
            st.session_state.laser1d_config_revision+=1
            st.rerun()
    return True


def profile_figures(result,t,key,reference=None):
    import plotly.graph_objects as go
    voltage=st.select_slider(t('Profile bias (V)','剖面偏压 (V)'),options=[p['voltage_V'] for p in result['points']],
        value=result['points'][-1]['voltage_V'],key=key+'_bias')
    index=[p['voltage_V'] for p in result['points']].index(voltage)
    p=result['profiles'][index]
    st.caption(t('Tinted regions follow the five applied layers, from the n contact to the p contact.',
        '背景色对应已应用的五层结构，从 n 端至 p 端。'))
    definitions=[('potential_V',t('Electrostatic potential','静电势'),t('Potential (V)','电势 (V)'),1.),
        ('temperature_K',t('Lattice temperature','晶格温度'),t('Temperature (K)','温度 (K)'),1.),
        ('carriers',t('Electron and hole densities','电子与空穴浓度'),t('Density (cm⁻³)','浓度 (cm⁻³)'),1e-6),
        ('mode',t('Transverse TE0 mode','横向 TE0 模'),t('Normalized intensity (m⁻¹)','归一化强度 (m⁻¹)'),1.)]
    for row in (definitions[:2],definitions[2:]):
        for column,(field,title,ytitle,scale) in zip(st.columns(2),row):
            fig=bands(figure(title,t('Depth (µm)','深度 (µm)'),ytitle),result['config'],t)
            if field=='mode':
                mode=result['mode']
                fig.add_trace(go.Scatter(x=np.array(mode['x_m'])*1e6,y=mode['intensity_m1'],
                    name='TE0',line=dict(color=COLORS[0]),fill='tozeroy'))
            else:
                fields=[('electron_m3',t('Electrons','电子')),('hole_m3',t('Holes','空穴'))] if field=='carriers' else [(field,title)]
                for i,(name,legend) in enumerate(fields):
                    fig.add_trace(go.Scatter(x=np.array(p['x_m'])*1e6,y=np.array(p[name])*scale,
                        name=legend if reference is None else legend+' · '+t('PINN','PINN'),line=dict(color=COLORS[i])))
                    if reference is not None:
                        actual=reference['profiles'][index]
                        fig.add_trace(go.Scatter(x=np.array(actual['x_m'])*1e6,y=np.array(actual[name])*scale,
                            name=legend+' · '+t('Native','原生'),line=dict(color=COLORS[i],dash='dash')))
                if field=='carriers':
                    fig.update_yaxes(type='log')
            column.plotly_chart(fig,width='stretch',key=key+'_'+field)
    return p


def display_curve(result,t,key='simulation'):
    from .exports import curve_csv,profile_csv,html_report
    import plotly.graph_objects as go
    last=result['points'][-1]
    st.markdown('### '+t('Simulation results','仿真结果'))
    st.caption(t('Summary at the final sweep voltage: ','扫描末端电压汇总：')+f"{last['voltage_V']:.3g} V")
    with st.container(horizontal=True):
        st.metric(t('Terminal current','端电流'),f"{last['current_A']*1e3:.3f} mA",border=True)
        st.metric(t('Total optical power','总光功率'),f"{last['optical_power_W']*1e3:.3f} mW",border=True)
        st.metric(t('Peak temperature','最高温度'),f"{last['peak_temperature_K']:.2f} K",border=True)
        st.metric(t('Active confinement','有源层光限制因子'),f"{result['mode']['confinement']:.4f}",border=True)
    liv,fields,details=st.tabs([t('LIV and efficiency','LIV 与效率'),t('Depth profiles','深度剖面'),t('Diagnostics and export','诊断与导出')])
    with liv:
        curves([(t('Simulation','仿真'),result['points'])],t,key+'_liv')
        a,b=st.columns(2)
        fig=figure(t('L–I output characteristic','L–I 输出特性'),t('Terminal current (mA)','端电流 (mA)'),t('Optical power (mW)','光功率 (mW)'))
        for i,(field,name) in enumerate([('optical_power_W',t('Total','总输出')),('front_power_W',t('Front facet','前端面')),('rear_power_W',t('Rear facet','后端面'))]):
            fig.add_trace(go.Scatter(x=[p['current_A']*1e3 for p in result['points']],y=[p[field]*1e3 for p in result['points']],
                name=name,mode='lines+markers',line=dict(color=COLORS[i])))
        a.plotly_chart(fig,width='stretch',key=key+'_li')
        fig=figure(t('Wall-plug efficiency','电光转换效率'),t('Voltage (V)','电压 (V)'),t('Efficiency (%)','效率 (%)'))
        fig.add_trace(go.Scatter(x=[p['voltage_V'] for p in result['points']],
            y=[100*p['optical_power_W']/(p['current_A']*p['voltage_V']) if p['current_A']>0 and p['voltage_V']>0 else None for p in result['points']],
            name=t('Efficiency','效率'),line=dict(color=COLORS[0]),mode='lines+markers'))
        b.plotly_chart(fig,width='stretch',key=key+'_wpe')
    with fields:
        selected=profile_figures(result,t,key+'_profile')
    with details:
        table=pd.DataFrame([{t('Voltage (V)','电压 (V)'):p['voltage_V'],t('Current (mA)','电流 (mA)'):p['current_A']*1e3,
            t('Total power (mW)','总光功率 (mW)'):p['optical_power_W']*1e3,t('Peak temperature (K)','最高温度 (K)'):p['peak_temperature_K']} for p in result['points']])
        st.dataframe(table,hide_index=True,width='stretch')
        with st.expander(t('Convergence and conservation at selected bias','所选偏压的收敛与守恒')):
            st.json(selected['diagnostics'],expanded=False)
        with st.container(horizontal=True):
            st.download_button(t('Result JSON','结果 JSON'),json.dumps(result,indent=2,allow_nan=False),'tlaser1d_result.json','application/json',key=key+'_json')
            st.download_button(t('LIV CSV','LIV CSV'),curve_csv(result),'tlaser1d_liv.csv','text/csv',key=key+'_csv')
            st.download_button(t('Profile CSV','剖面 CSV'),profile_csv(selected),'tlaser1d_profile.csv','text/csv',key=key+'_profile_csv')
            st.download_button(t('HTML report','HTML 报告'),html_report(result,st.session_state.laser1d_language),'tlaser1d_report.html','text/html',key=key+'_html')
        if result['engine']=='physics' and st.button(t('Prepare PNG / SVG figure','生成 PNG / SVG 图表'),key=key+'_figure'):
            from .plots import overview
            from tempfile import TemporaryDirectory
            with TemporaryDirectory() as temporary:
                path=overview(result,temporary)
                for ext in ('png','svg'):
                    st.download_button(ext.upper(),path.with_suffix('.'+ext).read_bytes(),'tlaser1d_overview.'+ext,
                        'image/png' if ext=='png' else 'image/svg+xml',key=key+'_'+ext)


def simulator(c,t):
    st.subheader(t('Simulator','模拟器'))
    device_inputs(c,t)
    with st.container(border=True):
        engine=st.selectbox(t('Prediction engine','预测引擎'),['Physics','PINN'],
            format_func=lambda value:t('Native simulator','原生模拟器') if value=='Physics' else t('Learned PINN','已学习的 PINN'),key='laser1d_engine')
        st.caption(t('Run uses the applied inputs above. An incompatible PINN case falls back to native physics.',
            '运行使用上方已应用的输入。与 PINN 不兼容的器件将回退到原生物理求解。'))
        if st.button(t('Run simulation','运行模拟'),type='primary'):
            st.session_state.pop('laser1d_result',None)
            with st.status(t('Solving five-layer device','正在求解五层器件'),expanded=True) as status:
                reason=None
                if engine=='PINN':
                    model=active_model()
                    reason=model.guard(c) if model else t('No active model','无可用模型')
                    if reason is None:
                        try:
                            result=model.predict(c)
                        except ValueError as error:
                            reason=str(error)
                if engine=='Physics' or reason:
                    from .physics import solve_curve
                    if reason:
                        st.warning(t('Falling back to physics: ','回退到物理模拟：')+reason)
                    result=solve_curve(c,progress(t))
                    if reason:
                        result['fallback_reason']=reason
                save_run('simulations',result)
                st.session_state.laser1d_result=result
                status.update(label=t('Completed and saved','已完成并保存'),state='complete',expanded=False)
    saved=history('simulations')
    if saved:
        with st.expander(t('Saved simulation history','已保存的模拟历史')):
            selected=st.selectbox(t('Saved run','已保存运行'),[str(p) for p in saved],format_func=lambda p:Path(p).parent.name)
            if st.button(t('Restore selected result','恢复所选结果')):
                st.session_state.laser1d_result=json_at(selected)
    if 'laser1d_result' not in st.session_state and (ROOT/'results/example/result.json').exists():
        st.session_state.laser1d_result=json_at(ROOT/'results/example/result.json')
    result=st.session_state.get('laser1d_result')
    if result:
        if result['config_id']!=config_id(c) or result['solver_fingerprint']!=fingerprint():
            st.warning(t('Displayed result belongs to an earlier device or solver. Run the applied inputs to refresh it.',
                '当前显示结果对应此前器件或求解器，请运行已应用的输入以刷新结果。'))
        st.caption(t('Displayed result: ','显示结果：')+('PINN' if result['engine']=='PINN' else t('Native simulator','原生模拟器')))
        display_curve(result,t)


def surrogate(c,t):
    st.subheader(t('PINN surrogate','PINN 代理模型'))
    st.write(t('Configure learning, inspect model acceptance, and compare the learned response with a fresh native solve.',
        '配置学习过程、检查模型接受情况，并使用新的原生求解对比已学习的响应。'))
    model=active_model()
    model_context(model,c,t)
    training,verification,library=st.tabs([t('Learning controls','学习控件'),t('Verify with native simulator','原生模拟器验证'),t('Model library','模型库')])
    with training:
        training_controls(c,model,t)
    with verification:
        verification_controls(model,t)
    with library:
        if model:
            (st.success if model.meta['accepted'] else st.warning)(t('Active model passed held-out gates','当前模型已通过留出验证门限') if model.meta['accepted'] else t('Model rejected; native fallback remains available','模型未通过验证，仍可使用原生求解'))
            feature_table(model.meta['base_config'],model.meta['domain'],t)
            with st.expander(t('Full acceptance evidence','完整接受证据')):
                st.json({k:model.meta[k] for k in ['domain','split_counts','validation','independent_test','field_status']},expanded=False)
            path=st.session_state.get('laser1d_model_path')
            if path and Path(path).exists():
                st.download_button(t('Export numeric model ZIP','导出数值模型 ZIP'),Path(path).read_bytes(),'tlaser1d_model.zip','application/zip')
        upload=st.file_uploader(t('Import numeric model ZIP','导入数值模型 ZIP'),type='zip',key='laser1d_model_upload')
        if st.button(t('Load model','加载模型'),disabled=upload is None):
            from .inference import load,save
            model=load(upload.getvalue())
            path=save(model,fresh_folder('models'))
            st.session_state.laser1d_model=model
            st.session_state.laser1d_model_path=str(path)
            st.rerun()


def training_controls(c,model,t):
    from .dataset import generate
    st.caption(t('Training uses the applied simulation device as the reference. Choose one or two learned parameters; all other inputs stay fixed.',
        '训练以已应用的仿真器件为参考。选择一至两个学习参数，其余输入保持固定。'))
    keys=st.multiselect(t('Learned parameters','学习参数'),list(FEATURES),default=['internal_loss_m1'],max_selections=2,
        format_func=lambda k:label(k,t),key='laser1d_train_features')
    with st.form('laser1d_train_form',border=True):
        domain={}
        left,right=st.columns(2)
        left.markdown('**'+t('Lower bound','下限')+'**')
        right.markdown('**'+t('Upper bound','上限')+'**')
        for key in keys:
            lo,hi=FEATURES[key]
            with left:
                lower=number(key,max(lo,c[key]*.9),t,'train_lo_'+key)
            with right:
                upper=number(key,min(hi,c[key]*1.1),t,'train_hi_'+key)
            domain[key]=[lower,upper]
        st.markdown('**'+t('Independent device splits','独立器件划分')+'**')
        a,b,d=st.columns(3)
        ntrain=a.number_input(t('Training devices','训练器件数'),5,40,9,key='laser1d_ntrain')
        nval=b.number_input(t('Validation devices','验证器件数'),2,12,4,key='laser1d_nval')
        ntest=d.number_input(t('Test devices','测试器件数'),2,12,4,key='laser1d_ntest')
        a,b,d=st.columns(3)
        epochs=a.number_input(t('Data epochs','数据训练轮数'),50,2000,600,50,key='laser1d_epochs')
        physics=b.number_input(t('Native physics steps','原生物理约束步数'),6,120,30,6,key='laser1d_physics_steps')
        seed=d.number_input(t('Dataset random seed','数据集随机种子'),0,1000000,621,key='laser1d_train_seed')
        submitted=st.form_submit_button(t('Generate dataset and train','生成数据集并训练'),type='primary',disabled=not keys)
    if submitted:
        from .dataset import validate_domain
        validate_domain(c,domain)
        from .pinn import train
        folder=fresh_folder('datasets')
        with st.status(t('Generating independent device curves','正在生成独立器件曲线'),expanded=True) as status:
            generate(c,domain,folder,int(ntrain),int(nval),int(ntest),seed=int(seed),progress=progress(t))
            status.update(label=t('Training and validating','正在训练与验证'))
            model_path=fresh_folder('models')
            trained=train(folder,model_path,epochs=int(epochs),physics_steps=int(physics),progress=progress(t))
            st.session_state.laser1d_dataset=str(folder)
            st.session_state.laser1d_model=trained
            st.session_state.laser1d_model_path=str(model_path/'model.zip')
            status.update(label=t('Training completed','训练已完成'),state='complete',expanded=False)
        st.rerun()
    if model:
        import plotly.graph_objects as go
        with st.container(horizontal=True):
            for split,title in [('validation',t('Validation','验证')),('independent_test',t('Independent test','独立测试'))]:
                for metric,unit in [('current',t('current RMS','电流 RMS')),('power',t('power RMS','光功率 RMS'))]:
                    st.metric(title+' · '+unit,f"{model.meta[split]['worst'][metric+'_rms']*100:.5f}%",border=True)
        fig=figure(t('Learning history','学习历史'),t('Training step','训练步'),t('Objective (log scale)','目标函数（对数坐标）'))
        rows=model.meta['training_history']
        for i,(field,name) in enumerate([('data',t('Data','数据')),('native_physics',t('Native physics','原生物理'))]):
            fig.add_trace(go.Scatter(x=[r['step'] for r in rows],y=[max(r[field],1e-16) for r in rows],name=name,line=dict(color=COLORS[i])))
        fig.update_yaxes(type='log')
        st.plotly_chart(fig,width='stretch',key='laser1d_training_history')
    st.caption(t('Training can take several minutes. Only training devices enter optimization; validation selects acceptance and independent test devices are reported afterward.',
        '训练可能需要数分钟。仅训练器件参与优化，验证集决定是否接受，随后报告独立测试器件结果。'))


def verification_controls(model,t):
    if model is None:
        return
    candidate=deepcopy(model.meta['base_config'])
    st.caption(t('Edit parameters within the trained bounds. Verification runs the native simulator independently at the displayed device; it does not reuse stored training curves.',
        '在训练范围内编辑参数。验证对所示器件独立运行原生模拟器，不复用已保存的训练曲线。'))
    # Keep settings reactive so an edit invalidates old comparisons immediately.
    # The expensive native solve still runs only on the explicit button.
    with st.container(border=True):
        for key,bounds in model.meta['domain'].items():
            candidate[key]=number(key,candidate[key],t,'laser1d_verify_'+key,bounds)
        submitted=st.button(t('Verify learned model against native simulator','对照原生模拟器验证已学习模型'),type='primary',disabled=not model.meta['accepted'])
    if submitted:
        st.session_state.pop('laser1d_verification',None)
        with st.status(t('Running independent native verification','正在运行独立原生验证'),expanded=True) as status:
            report=verify_model(model,candidate,progress(t))
            folder=fresh_folder('models')
            write_json(folder/'verification.json',report)
            st.session_state.laser1d_verification=report
            status.update(label=t('Verification completed','验证已完成'),state='complete',expanded=False)
    report=st.session_state.get('laser1d_verification')
    if report is None:
        st.info(t('Run verification to see overlay curves, relative errors and field comparisons.','运行验证以查看叠加曲线、相对误差与物理场对比。'))
        return
    if report['config_id']!=config_id(candidate) or report['model_identity']!=model_identity(model) or report['solver_fingerprint']!=fingerprint():
        st.warning(t('Verification is stale for these controls, model or solver. Run it again.','验证结果与当前控件、模型或求解器不一致，请重新运行。'))
        return
    (st.success if report['passed'] else st.warning)(t('This device passed all current/power gates','该器件通过全部电流/光功率门限') if report['passed'] else t('This device failed one or more gates','该器件未通过部分门限'))
    with st.container(horizontal=True):
        for metric,name in [('current_rms',t('Current RMS','电流 RMS')),('current_max',t('Current maximum','电流最大误差')),
            ('power_rms',t('Power RMS','光功率 RMS')),('power_max',t('Power maximum','光功率最大误差'))]:
            st.metric(name,f"{report['errors'][metric]*100:.5f}%",help=t('Limit: ','门限：')+f"{report['limits'][metric]*100:g}%",border=True)
    overlay,fields=st.tabs([t('Response and errors','响应与误差'),t('Field comparison','物理场对比')])
    with overlay:
        curves([(t('Native simulator','原生模拟器'),report['native']['points']),('PINN',report['surrogate']['points'])],t,'verification')
        import plotly.graph_objects as go
        fig=figure(t('Signed relative error','带符号相对误差'),t('Voltage (V)','电压 (V)'),t('Error (%)','误差 (%)'))
        for i,(field,name,floor) in enumerate([('current_A',t('Current','电流'),1e-9),('optical_power_W',t('Power','光功率'),1e-8)]):
            native=np.array([p[field] for p in report['native']['points']])
            learned=np.array([p[field] for p in report['surrogate']['points']])
            fig.add_trace(go.Scatter(x=candidate['voltages_V'],y=100*(learned-native)/np.maximum(abs(native),floor),name=name,mode='lines+markers',line=dict(color=COLORS[i])))
        st.plotly_chart(fig,width='stretch',key='verification_errors')
        st.caption(t('Relative-error denominators use floors of 1e-9 A and 1e-8 W. This one-device check does not replace independent held-out validation.',
            '相对误差分母下限为 1e-9 A 与 1e-8 W。单器件复核不能代替独立留出验证。'))
    with fields:
        profile_figures(report['surrogate'],t,'verification_fields',reference=report['native'])
        st.caption(t('PINN fields remain approximate; the dashed native fields are independently converged solutions.','PINN 场仍为近似结果，虚线原生场来自独立收敛求解。'))
    st.download_button(t('Verification report JSON','验证报告 JSON'),json.dumps(report,indent=2,allow_nan=False),'tlaser1d_verification.json','application/json')


def calibrator(c,t):
    calibration_workspace(c,t)


def inverse(c,t):
    inverse_workspace(c,t)


def calibration_workspace(c,t):
    from .calibrator import parse_measurement,fit
    st.subheader(t('Calibrator','参数标定'))
    model=active_model()
    if not model_context(model,c,t):
        return
    inputs,results=st.tabs([t('Measurement and fit controls','测量与拟合控件'),t('Calibration results','标定结果')])
    with inputs:
        st.caption(t('Use measured LIV with positive uncertainties, or edit the labeled synthetic example. Optical power is the sum of both facets.',
            '使用带有正值不确定度的实测 LIV，或编辑明确标记的合成示例。光功率为两个端面的输出总和。'))
        upload=st.file_uploader(t('Measured LIV JSON / CSV','实测 LIV JSON / CSV'),type=['json','csv'],key='laser1d_measurement_upload')
        with st.container(horizontal=True):
            if st.button(t('Load measurement','加载测量'),disabled=upload is None):
                st.session_state.laser1d_measurement=parse_measurement(upload.getvalue(),upload.name,c)
                st.session_state.laser1d_measurement_revision=st.session_state.get('laser1d_measurement_revision',0)+1
                st.rerun()
            if st.button(t('Load delivered synthetic example','加载内置合成示例')):
                st.session_state.laser1d_measurement=json_at(ROOT/'examples/measurement.json')
                st.session_state.laser1d_measurement_revision=st.session_state.get('laser1d_measurement_revision',0)+1
                st.rerun()
        st.session_state.setdefault('laser1d_measurement',json_at(ROOT/'examples/measurement.json'))
        measurement=st.session_state.laser1d_measurement
        revision=st.session_state.get('laser1d_measurement_revision',0)
        source=measurement.get('source','')
        st.info(t('Synthetic simulator example; this is not measured device data.','合成模拟器示例，并非实测器件数据。') if 'synthetic' in source else t('User-supplied or edited data; verify provenance and units.','用户提供或编辑的数据，请核实来源与单位。'))
        with st.form('laser1d_measurement_form',border=True):
            st.markdown('**'+t('LIV data and one-sigma uncertainties','LIV 数据与一倍标准差不确定度')+'**')
            table=st.data_editor(pd.DataFrame(measurement_rows(measurement)),disabled=['voltage_V'],hide_index=True,
                column_config=data_columns(t,True),key=f'laser1d_measurement_table_{revision}',width='stretch')
            known=deepcopy(measurement['known_config'])
            st.markdown('**'+t('Initial parameter estimates','参数初始估计')+'**')
            for key,bounds in model.meta['domain'].items():
                known[key]=number(key,float(np.clip(known[key],*bounds)),t,f'laser1d_initial_{key}_{revision}',bounds)
            if st.form_submit_button(t('Apply measurement inputs','应用测量输入')):
                st.session_state.laser1d_measurement=edited_measurement(measurement,table.to_dict('records'),known)
                st.session_state.laser1d_measurement_revision=revision+1
                st.rerun()
        curves([(t('Input measurement','输入测量'),measurement['points'])],t,'measurement_inputs',uncertainties=measurement['points'])
        reason=model.guard(measurement['known_config'])
        if reason:
            st.warning(t('These known device inputs are incompatible with the active model. Import a matching model or compatible data before fitting.',
                '已知器件输入与当前模型不兼容。拟合前请导入匹配模型或兼容数据。'))
        with st.expander(t('Known device metadata','已知器件元数据')):
            st.json(measurement['known_config'],expanded=False)
        selected=st.multiselect(t('Unknown parameters to estimate','待估计未知参数'),list(model.meta['domain']),
            default=list(model.meta['domain'])[:1],format_func=lambda key:label(key,t),key='laser1d_fit_features')
        with st.form('laser1d_fit_form',border=True):
            bounds={}
            a,b=st.columns(2)
            a.markdown('**'+t('Search lower bound','搜索下限')+'**')
            b.markdown('**'+t('Search upper bound','搜索上限')+'**')
            for key in selected:
                lo,hi=model.meta['domain'][key]
                with a:
                    lower=number(key,lo,t,'laser1d_fit_lo_'+key,[lo,hi])
                with b:
                    upper=number(key,hi,t,'laser1d_fit_hi_'+key,[lo,hi])
                bounds[key]=[lower,upper]
            submitted=st.form_submit_button(t('Fit and recheck with physics','拟合并运行物理复核'),
                disabled=reason is not None or not selected,type='primary')
        if submitted:
            st.session_state.pop('laser1d_fit',None)
            with st.status(t('Fitting parameters and rechecking physics','正在拟合参数并复核物理结果'),expanded=True) as status:
                report=fit(model,measurement,selected,bounds,progress=progress(t))
                report['model_identity']=model_identity(model)
                save_run('calibrations',report)
                st.session_state.laser1d_fit=report
                st.session_state.laser1d_fit_delivered=False
                status.update(label=t('Calibration completed','标定已完成'),state='complete',expanded=False)
        st.download_button(t('Measurement JSON','测量 JSON'),json.dumps(measurement,indent=2,allow_nan=False),'tlaser1d_measurement.json','application/json')
    with results:
        if st.button(t('View delivered calibration example','查看内置标定示例')):
            st.session_state.laser1d_fit=json_at(ROOT/'results/calibration/result.json')
            st.session_state.laser1d_fit_delivered=True
        report=st.session_state.get('laser1d_fit')
        if report:
            stale=(report['measurement']!=measurement or report.get('model_identity')!=model_identity(model)
                or report['physics_recheck']['solver_fingerprint']!=fingerprint())
            delivered=st.session_state.get('laser1d_fit_delivered',False)
            if delivered:
                st.caption(t('Delivered synthetic example, shown for review. Run a fresh fit to apply a result.','内置合成示例，仅供查看。请运行新的拟合后再应用结果。'))
            elif stale:
                st.warning(t('Saved fit is stale for the current measurement, model or solver. Run a fresh fit before applying it.',
                    '已保存拟合与当前测量、模型或求解器不一致。应用前请重新拟合。'))
            calibration_results(report,t,allow_apply=not stale and not delivered)
        else:
            st.info(t('Run a fit or view the delivered example to review estimated parameters, response overlays and residuals.',
                '运行拟合或查看内置示例，以检查参数估计、响应叠加图与残差。'))


def calibration_results(report,t,allow_apply):
    import plotly.graph_objects as go
    (st.success if report['accepted'] else st.warning)(t('Fit passed native simulator recheck','拟合通过原生模拟器复核') if report['accepted'] else t('Fit did not pass acceptance','拟合未通过接受门限'))
    with st.container(horizontal=True):
        st.metric(t('Native current RMS error','原生复核电流 RMS 误差'),f"{report['physics_error']['current_rms']*100:.5f}%",border=True)
        st.metric(t('Native power RMS error','原生复核光功率 RMS 误差'),f"{report['physics_error']['power_rms']*100:.5f}%",border=True)
        st.metric(t('Local sensitivity rank','局部敏感度秩'),f"{report['rank']} / {len(report['selected'])}",border=True)
        st.metric(t('Fit evaluations','拟合评估次数'),report['evaluations'],border=True)
    st.dataframe(pd.DataFrame([{t('Parameter','参数'):label(k,t),t('Initial','初值'):report['measurement']['known_config'][k],
        t('Estimated','估计值'):report['estimated_config'][k],t('Local σ','局部 σ'):report['local_sigma'][k]} for k in report['selected']]),hide_index=True,width='stretch')
    if report['at_bound']:
        st.warning(t('An estimate touches a search bound; the local uncertainty is limited.','估计值接近搜索边界，局部不确定度的解释受限。'))
    curves([(t('Measured / target data','测量 / 目标数据'),report['measurement']['points']),
        (t('Initial PINN','初始 PINN'),report['before']['points']),
        (t('Fitted PINN','拟合 PINN'),report['after']['points']),
        (t('Native recheck','原生复核'),report['physics_recheck']['points'])],t,'calibration_overlay',uncertainties=report['measurement']['points'])
    fig=figure(t('Native recheck residuals','原生复核残差'),t('Voltage (V)','电压 (V)'),t('Residual / measurement σ','残差 / 测量 σ'))
    for i,(field,sigma,name) in enumerate([('current_A','sigma_current_A',t('Current','电流')),('optical_power_W','sigma_power_W',t('Power','光功率'))]):
        fig.add_trace(go.Scatter(x=[p['voltage_V'] for p in report['measurement']['points']],
            y=[(a[field]-b[field])/b[sigma] for a,b in zip(report['physics_recheck']['points'],report['measurement']['points'])],
            name=name,mode='lines+markers',line=dict(color=COLORS[i])))
    st.plotly_chart(fig,width='stretch',key='calibration_residuals')
    st.caption(t('Residuals above use measurement uncertainty only. The fit itself also accounts for held-out surrogate RMS error. Local sensitivity does not establish global uniqueness.',
        '上图残差仅按测量不确定度归一化；拟合本身还计入留出代理模型 RMS 误差。局部敏感度不证明全局唯一性。'))
    with st.expander(t('Sensitivity and acceptance details','敏感度与接受详情')):
        st.json({k:report[k] for k in ['rank','singular_values','physics_error','weighted_residuals']},expanded=False)
    if st.button(t('Apply accepted fitted device','应用已接受的拟合器件'),disabled=not (report['accepted'] and allow_apply)):
        st.session_state.laser1d_config=deepcopy(report['estimated_config'])
        st.session_state.laser1d_config_revision+=1
        st.rerun()
    st.download_button(t('Calibration report JSON','标定报告 JSON'),json.dumps(report,indent=2,allow_nan=False),'tlaser1d_calibration.json','application/json')


def inverse_workspace(c,t):
    from .inverse import create,step,target_from_curve,validate_target
    st.subheader(t('Inverse designer','逆向设计'))
    model=active_model()
    if not model_context(model,c,t):
        return
    inputs,experiments=st.tabs([t('Design target and controls','设计目标与控件'),t('Experiment results','实验结果')])
    with inputs:
        st.caption(t('Edit the target LIV response, set the campaign seed and run independent native experiments within the learned domain.',
            '编辑目标 LIV 响应、设置任务随机种子，并在学习域内运行独立原生实验。'))
        upload=st.file_uploader(t('Target JSON','目标 JSON'),type='json',key='laser1d_target_upload')
        with st.container(horizontal=True):
            if st.button(t('Load target file','加载目标文件'),disabled=upload is None):
                if upload.size>5_000_000:
                    raise ValueError(t('Target exceeds 5 MB','目标超过 5 MB'))
                st.session_state.laser1d_target=validate_target(json.loads(upload.getvalue().decode('utf-8-sig')),model)
                st.session_state.laser1d_target_revision=st.session_state.get('laser1d_target_revision',0)+1
                st.rerun()
            if st.button(t('Load delivered synthetic target','加载内置合成目标')):
                st.session_state.laser1d_target=json_at(ROOT/'examples/target.json')
                st.session_state.laser1d_target_revision=st.session_state.get('laser1d_target_revision',0)+1
                st.rerun()
            last=st.session_state.get('laser1d_result')
            if st.button(t('Use last simulation as target','使用上次模拟作为目标'),disabled=not last or last.get('engine')!='physics'):
                target=target_from_curve(last)
                validate_target(target,model)
                st.session_state.laser1d_target=target
                st.session_state.laser1d_target_revision=st.session_state.get('laser1d_target_revision',0)+1
                st.rerun()
        st.session_state.setdefault('laser1d_target',json_at(ROOT/'examples/target.json'))
        target=st.session_state.laser1d_target
        revision=st.session_state.get('laser1d_target_revision',0)
        st.caption(t('Synthetic example or user-defined design objective; this target is not measured-device validation.',
            '此处为合成示例或用户定义的设计目标，不代表实测器件验证。'))
        with st.form('laser1d_target_form',border=True):
            rows=st.data_editor(pd.DataFrame(target_rows(target)),disabled=['voltage_V'],hide_index=True,
                column_config=data_columns(t),width='stretch',key=f'laser1d_target_table_{revision}')
            if st.form_submit_button(t('Apply design target','应用设计目标')):
                st.session_state.laser1d_target=edited_target(target,rows.to_dict('records'),model)
                st.session_state.laser1d_target_revision=revision+1
                st.rerun()
        curves([(t('Applied design target','已应用设计目标'),target_points(target))],t,'inverse_target')
        st.markdown('**'+t('Learned search bounds','已学习的搜索范围')+'**')
        feature_table(model.meta['base_config'],model.meta['domain'],t)
        seed=st.number_input(t('Campaign random seed','任务随机种子'),0,1000000,621,key='laser1d_campaign_seed')
        reason=model.guard(target['known_config'])
        if reason:
            st.warning(t('Target metadata is incompatible with the active model. Import a compatible target or matching model.',
                '目标元数据与当前模型不兼容，请导入兼容目标或匹配模型。'))
        if st.button(t('Create campaign','创建实验任务'),disabled=reason is not None,type='primary'):
            folder=fresh_folder('campaigns')
            create(target,st.session_state.laser1d_model_path,st.session_state.laser1d_dataset,folder,seed=int(seed))
            st.session_state.laser1d_campaign=str(folder)
            st.success(t('Campaign created. Open Experiment results to run and inspect it.','任务已创建，请在“实验结果”中运行并查看。'))
        st.download_button(t('Export target','导出目标'),json.dumps(target,indent=2,allow_nan=False),'tlaser1d_target.json','application/json')
    with experiments:
        saved=sorted((WORKSPACE/'campaigns').glob('*/campaign.json'),reverse=True)
        delivered=ROOT/'results/campaign/campaign.json'
        if delivered.exists():
            saved.insert(0,delivered)
        if saved:
            selected=st.selectbox(t('Saved campaigns','已保存实验任务'),[str(p.parent) for p in saved],
                format_func=lambda p:t('Delivered three-experiment example','内置三次实验示例') if Path(p)==delivered.parent else Path(p).name,key='laser1d_saved_campaign')
            if st.button(t('Open campaign','打开实验任务')):
                if Path(selected)==delivered.parent:
                    from shutil import copytree
                    folder=fresh_folder('campaigns')
                    copytree(selected,folder,dirs_exist_ok=True)
                    selected=str(folder)
                campaign=json_at(Path(selected)/'campaign.json')
                st.session_state.laser1d_campaign=selected
                st.session_state.laser1d_target=deepcopy(campaign['target'])
                st.session_state.laser1d_target_revision=revision+1
                st.rerun()
        path=st.session_state.get('laser1d_campaign')
        if path:
            campaign=json_at(Path(path)/'campaign.json')
            mismatch=campaign['target']!=target or campaign['solver_fingerprint']!=fingerprint()
            if mismatch:
                st.warning(t('This saved campaign uses a different target or solver. Reopen it to restore its target, or create a new campaign.',
                    '已保存任务使用不同目标或求解器。请重新打开以恢复其目标，或创建新任务。'))
            count=st.number_input(t('New independent experiments','新增独立实验数'),1,5,1,key='laser1d_experiment_count')
            st.caption(t('Each experiment performs a fresh native solve and a gated model update. The campaign keeps its original target, seed and held-out gates.',
                '每次实验均执行新的原生求解及门限约束模型更新。任务保持原始目标、种子与留出验证门限。'))
            if st.button(t('Run independent experiments and update','运行独立实验并更新'),type='primary',disabled=mismatch):
                with st.status(t('Running campaign','正在运行实验任务'),expanded=True) as status:
                    campaign=step(path,int(count),progress(t))
                    status.update(label=t('Experiments saved','实验结果已保存'),state='complete',expanded=False)
            campaign_results(campaign,Path(path),t)
        elif delivered.exists():
            st.caption(t('Delivered synthetic campaign preview. Open a copy above to continue experimenting.','内置合成实验任务预览。请在上方打开副本后继续实验。'))
            campaign_results(json_at(delivered),delivered.parent,t)


def campaign_results(campaign,path,t):
    import plotly.graph_objects as go
    rows=campaign['experiments']
    if not rows:
        st.info(t('No experiments yet. Run the first independent experiment.','尚无实验，请运行第一次独立实验。'))
    else:
        best=min(rows,key=lambda row:row['verified_score'])
        with st.container(horizontal=True):
            st.metric(t('Completed experiments','已完成实验数'),len(rows),border=True)
            st.metric(t('Best verified score','最佳复核得分'),f"{best['verified_score']*100:.5f}%",border=True)
            st.metric(t('Best experiment','最佳实验'),best['iteration'],border=True)
            st.metric(t('Accepted model updates','已接受模型更新数'),sum(row['feedback']=='accepted' for row in rows),border=True)
        fig=figure(t('Predicted and independently verified scores','预测与独立复核得分'),t('Experiment','实验'),t('Combined relative score (%)','综合相对得分 (%)'))
        for i,(key,name) in enumerate([('predicted_score',t('Predicted','预测')),('verified_score',t('Native verified','原生复核'))]):
            fig.add_trace(go.Scatter(x=[r['iteration'] for r in rows],y=[r[key]*100 for r in rows],name=name,mode='lines+markers',line=dict(color=COLORS[i])))
        st.plotly_chart(fig,width='stretch',key='inverse_scores')
        feedback={'accepted':t('Accepted','已接受'),'rejected_by_heldout_gate':t('Rejected by held-out gate','留出门限拒绝'),
            'pending':t('Pending','待处理'),'failed':t('Failed','失败')}
        st.dataframe(pd.DataFrame([{t('Experiment','实验'):r['iteration'],t('Predicted score (%)','预测得分 (%)'):r['predicted_score']*100,
            t('Verified score (%)','复核得分 (%)'):r['verified_score']*100,t('Model update','模型更新'):feedback.get(r['feedback'],r['feedback'])} for r in rows]),hide_index=True,width='stretch')
        model_path=path/campaign['active_model']
        from .inference import load
        model=load(model_path)
        st.dataframe(pd.DataFrame([{t('Design parameter','设计参数'):label(key,t),t('Best verified value','最佳复核值'):best['configuration'][key],
            t('Lower limit','下限'):lo,t('Upper limit','上限'):hi} for key,(lo,hi) in model.meta['domain'].items()]),hide_index=True,width='stretch')
        exp_path=(path/best['path']).resolve()
        if not exp_path.is_relative_to(path.resolve()):
            raise ValueError(t('Invalid experiment path','无效实验路径'))
        curve=json_at(exp_path)
        if curve['config_id']!=best['config_id']:
            raise ValueError(t('Experiment record does not match the saved curve','实验记录与保存曲线不一致'))
        curves([(t('Design target','设计目标'),target_points(campaign['target'])),
            (t('Best native experiment','最佳原生实验'),curve['points'])],t,'inverse_best')
        with st.expander(t('Inspect best experiment fields','查看最佳实验物理场')):
            profile_figures(curve,t,'inverse_best_fields')
    st.caption(t('Bounded search does not prove a global optimum. Reused feedback holdouts introduce selection bias. The score combines current and power relative RMS errors with floors of 1e-9 A and 1e-8 W.',
        '有限范围搜索不证明全局最优，反馈重复使用留出集存在选择偏差。得分综合电流与光功率相对 RMS 误差，分母下限为 1e-9 A 与 1e-8 W。'))
    st.download_button(t('Campaign manifest','实验任务清单'),json.dumps(campaign,indent=2,allow_nan=False),'tlaser1d_campaign.json','application/json')
