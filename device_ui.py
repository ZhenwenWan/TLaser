"""Six CAE workspaces sharing one edge-emitter device configuration."""
from copy import deepcopy
import json
import numpy as np
import matplotlib.pyplot as plt
import streamlit as st
from ui_language import language_choice
from ui_language import present,error_text,translate,progress_text
from device_model import (default_config, validate_config, dumps, loads, surrogate_inputs,
                          DESIGN_BOUNDS, PHYSICAL_BOUNDS, PHYSICAL_UNITS)
from device_geometry import geometry_3d
from device_workflow import simulate, demo_measurements, fit_measurements


def style_plot(fig, axes):
    """Keep the previous dashboard's navy chart palette."""
    fig.set_facecolor("#0d1117")
    for ax in axes:
        ax.set_facecolor("#172a45")
        ax.tick_params(colors="#e6f1ff")
        ax.xaxis.label.set_color("#e6f1ff")
        ax.yaxis.label.set_color("#e6f1ff")
        ax.grid(alpha=.25, color="#8892b0")
        for spine in ax.spines.values():
            spine.set_color("#233554")
        for line, color in zip(ax.lines, ["#ff7b72", "#64ffda"]):
            line.set_color(color)
        legend = ax.get_legend()
        if legend:
            legend.get_frame().set_facecolor("#172a45")
            for label in legend.get_texts():
                label.set_color("#e6f1ff")


def render_device_workflow(surrogate, lang):
    from device_sections import render_simulator_core, render_pinn_surrogate
    from cae_ui import render_field_jobs, render_training_jobs
    from cae_workspace import render_workspace

    def t(en, cn):
        return cn if lang == "CN" else en

    st.session_state.setdefault("ridge_config", default_config())
    st.session_state.setdefault("ridge_fit", None)
    st.session_state.setdefault("ridge_applied", False)
    c = deepcopy(st.session_state.ridge_config)
    selected = st.session_state.get("ridge_active_model")
    if selected:
        from cae_jobs import job_path
        from cae_training import ValidatedSurrogate
        try:
            surrogate = ValidatedSurrogate(job_path(selected))
        except (OSError, ValueError, KeyError) as ex:
            st.error(error_text(ex,t))
            surrogate = None
    tabs = st.tabs([t('Geometry','几何'),t('Mesh','网格'),t('Simulator','仿真'),
                    'PINN',t('Prediction','预测'),t('Calibration','标定')])
    with tabs[0]:
        render_device_model(c, lang, t)
    with tabs[1]:
        render_workspace(c,t,workspace='mesh')
    with tabs[2]:
        render_field_jobs(c, t)
        with st.expander(t('L-I-V sweep','L-I-V 扫描')):
            render_simulator_core(c, t)
    with tabs[3]:
        training,model=st.tabs([t('Training','训练'),t('Model','模型')])
        with training:
            render_training_jobs(c, t)
        with model:
            if selected:
                st.info(t("Active trained model: ", "当前训练模型：") + selected[:8])
                if st.button(t("Return to bundled nominal model", "恢复内置标称模型")):
                    st.session_state.pop("ridge_active_model", None)
                    st.session_state.pop("ridge_pinn_check", None)
                    st.rerun()
            render_pinn_surrogate(c, surrogate, t)
    with tabs[4]:
        render_prediction(c, surrogate, t)
    with tabs[5]:
        render_calibration(c, t)


def render_device_model(c, lang, t):
    st.caption(t('Inspect the assembly, show or hide parts, and edit dimensions.',
                 '查看装配体、显示或隐藏部件并编辑尺寸。'))
    with st.expander(t("Save / load device configuration", "保存 / 加载器件配置")):
        upload = st.file_uploader(t("Configuration JSON", "配置 JSON"), type=["json"], key="ridge_upload")
        if st.button(t("Load configuration", "加载配置"), disabled=upload is None):
            try:
                st.session_state.ridge_config = loads(upload.getvalue())
                st.session_state.ridge_fit = None
                st.session_state.ridge_applied = False
                for language in ("EN","CN"):
                    st.session_state.pop("ridge_dimension_table__"+language,None)
                for key in DESIGN_BOUNDS:
                    st.session_state.pop(f"ridge_{key}", None)
                st.rerun()
            except (ValueError, TypeError) as ex:
                st.error(error_text(ex,t))
        st.download_button(t("Save configuration", "保存配置"), dumps(c), "tlaser_device.json", "application/json")

    from cad_dimensions import DIMENSIONS, NAMES_CN, defaults, validate, reference
    parts=reference()['parts']
    controls, view = st.columns([1.6, 1.4])
    with controls:
        st.markdown(t('**Dimensions**','**尺寸**'))
        st.caption(t('Independent dimensions only · µm. Shared values are edited at the first part.',
                     '仅列独立尺寸 · µm。共享尺寸仅在首个部件编辑。'))
        dims=c.get('cad_dimensions',defaults(c['geometry']['L_um']))
        rows=[{'Part':NAMES_CN[i] if lang=='CN' else parts[i]['name'],
               'Dimension':t({'x':'Length','y':'Width','z':'Height'}[axis],{'x':'长','y':'宽','z':'高'}[axis]),
               'Value':dims[key]} for i,axis,key,_ in DIMENSIONS]
        with st.form('ridge_dimensions'):
            table=st.data_editor(rows,hide_index=True,num_rows='fixed',width='stretch',height=600,
                disabled=['Part','Dimension'],key='ridge_dimension_table__'+lang,
                column_config={'Part':st.column_config.TextColumn(t('Part','部件'),width='medium'),
                               'Dimension':st.column_config.TextColumn(t('Dimension','尺寸'),width='small'),
                               'Value':st.column_config.NumberColumn(t('Value (µm)','数值 (µm)'),width='small',min_value=.001,format='%.3f',required=True)})
            submitted=st.form_submit_button(t('Update device','更新器件'),type='primary')
        if submitted:
            try:
                values=validate({key:row['Value'] for (_,_,key,_),row in zip(DIMENSIONS,table)})
                edited=deepcopy(c);edited['cad_dimensions']=values;edited['geometry']['L_um']=values['length']
                st.session_state.ridge_config=validate_config(edited)
                st.session_state.ridge_fit=None;st.session_state.ridge_applied=False
                st.rerun()
            except (ValueError,TypeError) as ex:
                st.error(error_text(ex,t))
    with view:
        with st.expander(t('View','视图')):
            true_scale = st.toggle(t("True proportions", "真实比例"), value=True, key="ridge_true_scale")
            show_context = st.toggle(t("Show substrate and facet coatings", "显示衬底与端面镀膜"), value=True,
                                     key="ridge_show_context")
            exploded = st.slider(t("Layer separation (µm)", "层间展开距离 (µm)"), 0., 8., 0., .5,
                                 key="ridge_layer_separation")
        st.plotly_chart(geometry_3d(c, lang, true_scale, show_context, exploded),
                        width="stretch", key="ridge_geometry_3d", theme=None,
                        config={"scrollZoom": True, "displaylogo": False,
                                "modeBarButtonsToAdd": ["orbitRotation", "pan3d", "resetCameraDefault3d"]})
        st.caption(t("Drag to rotate · scroll / pinch to zoom · choose Pan in the toolbar to move · reset camera to restore the view.",
                     "拖动旋转 · 滚轮／双指缩放 · 工具栏选择平移 · 重置相机恢复视角。"))
        with st.expander(t('Model details','模型说明')):
            st.caption(t('Body length and chip width are shared. Shoulder width = (chip width − ridge width) / 2. Metal width = 1.6 × ridge width. Facet height follows the layer stack. Paired shoulders, isolation and coatings share their dimensions; equal SCH or metal thicknesses remain independent.',
                         '主体腔长与芯片宽度共享。肩部宽度＝（芯片宽度－脊宽）／2；金属条宽度＝1.6×脊宽；端面高度由层叠计算。成对肩部、隔离层和镀膜分别共享尺寸；数值相同的 SCH 层或金属层厚度仍独立。'))
            st.caption(t('Full CAD dimensions; reduced transverse mesh and effective 1D/PINN dimensions are configured separately.',
                         '此处为完整 CAD 尺寸；简化横截面网格及一维／PINN 等效尺寸单独配置。'))
            st.markdown(t("[Source geometry · Lasers](https://zhenwenwan.github.io/Pages/Projects/Lasers/index.html)",
                          "[几何来源 · Lasers](https://zhenwenwan.github.io/Pages/Projects/Lasers/index.html)"))
        fit = st.session_state.ridge_fit
        if fit:
            with st.expander(t("Original / estimated device comparison", "原始 / 估计器件对比"), expanded=True):
                st.caption(t("Geometry was held fixed: the original and estimated outlines are identical.",
                             "几何尺寸固定：原始和估计配置的轮廓相同。"))
                st.table(present([{"Parameter / 参数": k, "Original / 原始": fit["original"]["physical"][k],
                           "Estimated / 估计": fit["estimated"]["physical"][k],
                           "Change / 变化": fit["estimated"]["physical"][k]-fit["original"]["physical"][k]}
                          for k in PHYSICAL_BOUNDS],t))



def render_prediction(c, surrogate, t):
    with st.expander(t('Operating conditions','工作条件')):
        with st.form('ridge_operating'):
            edited=deepcopy(c)
            fields=[('geometry','w_um','Effective active width (µm)','等效有源宽度 (µm)'),
                    ('geometry','d_um','Effective active thickness (µm)','等效有源厚度 (µm)'),
                    ('optical','R1','Rear reflectivity','后端反射率'),('optical','R2','Front reflectivity','前端反射率'),
                    ('operating','T0_K','Ambient temperature (K)','环境温度 (K)'),
                    ('operating','I_active_A','Active-region current (A)','有源区电流 (A)')]
            for section,key,en,cn in fields:
                low,high=DESIGN_BOUNDS[key]
                edited[section][key]=st.number_input(t(en,cn),low,high,float(c[section][key]),key=f'ridge_{key}',format='%.3f')
            apply=st.form_submit_button(t('Apply conditions','应用工作条件'))
        if apply:
            st.session_state.ridge_config=validate_config(edited)
            st.session_state.ridge_fit=None;st.session_state.ridge_applied=False;st.rerun()

    st.caption(t('Predict performance using the active model or compare with the simulator.',
                 '使用当前模型预测性能，或与模拟器对比。'))
    backend = language_choice('radio',t("Prediction source", "预测来源"),
                       ["model", "physics"], horizontal=True, key="ridge_prediction_source",
                       format_func=lambda value:t("Physical simulator","物理模拟器") if value=="physics" else
                       (t("Trained PINN","已训练 PINN") if hasattr(surrogate,"physical") else t("Nominal PINN","标称 PINN")),t=t)
    try:
        if backend != "physics":
            if surrogate is None:
                st.warning(t("Nominal surrogate is unavailable. Choose the physical simulator.",
                             "标称代理模型不可用，请选择物理模拟器。"))
                return
            if hasattr(surrogate, "physical") and surrogate.physical != c["physical"]:
                st.error(t("The saved physical constants differ from this model's training constants. Restore the training configuration or retrain.",
                           "保存的物性常数与训练常数不同，请恢复训练配置或重新训练。"))
                return
            out = surrogate.predict(**surrogate_inputs(c))
            power, wpe, current, z, n, p = out["P_opt"], out["wpe"], out["I_total"], out["z_grid"], out["N"], out["P"]
            st.caption(t("Seven-input surrogate with fixed training constants; fitted constants are not model inputs.",
                         "七输入代理模型采用固定训练常数；拟合物性常数不属于模型输入。"))
        else:
            applied = st.session_state.ridge_applied and st.session_state.ridge_fit is not None
            active = st.session_state.ridge_fit["estimated"] if applied else c
            out = simulate(active)[0]
            power, wpe, current, z, n, p = out["power_W"], out["wpe"], out["current_total_A"], out["z_um"], out["N"], out["P"]
            st.caption(t("Simulator with accepted fitted constants." if applied else "Simulator with saved configuration constants.",
                         "模拟器使用已接受的拟合常数。" if applied else "模拟器使用当前配置中的常数。"))
        a, b, cc = st.columns(3)
        a.metric(t("Both-facet power", "双端面总光功率"), f"{power*1000:.3f} mW")
        b.metric(t("Wall-plug efficiency","电光转换效率"), f"{wpe*100:.3f}%")
        cc.metric(t("Terminal current", "端口电流"), f"{current:.4f} A")
        fig, axes = plt.subplots(1, 2, figsize=(10, 3))
        axes[0].plot(z, n/1e18); axes[0].set(xlabel="z (µm)", ylabel="N (10¹⁸ cm⁻³)")
        axes[1].plot(z, p*1000); axes[1].set(xlabel="z (µm)", ylabel="P (mW)")
        style_plot(fig, axes)
        fig.tight_layout(); st.pyplot(fig); plt.close(fig)
    except (ValueError, RuntimeError) as ex:
        st.error(error_text(ex,t))
    return



def render_calibration(c, t):
    st.caption(t('Estimate selected parameters from measured operating data.', '根据实测工作数据估计所选参数。'))
    with st.expander(t('Calibration method','标定方法')):
        st.write(t('The current inverse workflow fits the physical simulator to active-current L-I-V data. A verified ML inverse model is not connected yet.',
                   '当前反演流程用有源区电流 L-I-V 数据拟合物理模拟器，尚未接入经过验证的 ML 逆模型。'))
        st.write(t('Terminal-current data require a conversion model before fitting.', '端口电流数据需先通过转换模型处理再拟合。'))
    source = language_choice('radio',t("Measurement source", "测量来源"), ["upload", "demo"], horizontal=True, key="ridge_measurement_source",
                      format_func=lambda value:t("Upload JSON","上传 JSON") if value=="upload" else t("Synthetic demo","合成演示"),t=t)
    measurement = st.file_uploader(t("Measured LIV JSON", "测量 LIV JSON"), type=["json"], key="ridge_measurement") if source=="upload" else None
    template = {"current_semantics": "active_region", "current_A": [.05, .1, .2, .3, .4],
                "voltage_V": [1.5]*5, "optical_power_W": [.001]*5,
                "metadata": {**c["geometry"], **c["optical"], "T0": c["operating"]["T0_K"], "source": "replace_example_values"}}
    st.download_button(t("Measurement JSON template", "测量 JSON 模板"), json.dumps(template, indent=2), "tlaser_liv_template.json", "application/json")
    selected = language_choice("multiselect", t("Parameters to estimate", "待估计参数"), list(PHYSICAL_BOUNDS), default=["R_series"], key="ridge_selected", format_func=lambda value:translate(value,t('EN','CN')), t=t)
    st.caption(t("Start with a small identifiable subset. Five-parameter LIV fits can be ambiguous.",
                 "建议先选择少量可辨识参数；五参数 LIV 拟合可能不唯一。"))
    if st.button(t("Run calibration", "运行标定"), type="primary"):
        try:
            if source=="upload" and measurement is None:
                raise ValueError(t("Upload measurements or choose the synthetic demo.", "请上传测量数据或选择合成演示。"))
            with st.spinner(t("Fitting the selected physical parameters…", "正在拟合所选物理参数…")):
                data = json.loads(measurement.getvalue()) if measurement else demo_measurements(c, selected)
                st.session_state.ridge_fit = fit_measurements(c, data, selected)
                st.session_state.ridge_applied = False
            st.rerun()
        except (ValueError, TypeError, RuntimeError) as ex:
            st.error(error_text(ex,t))
    fit = st.session_state.ridge_fit
    if fit:
        st.write(t("Optimizer", "优化器"), progress_text(fit["message"],t))
        a, b = st.columns(2)
        a.metric(t("Normalized loss before", "拟合前归一化损失"), f"{fit['loss_before']:.6g}")
        b.metric(t("Normalized loss after", "拟合后归一化损失"), f"{fit['loss_after']:.6g}")
        if fit["acceptable"]:
            st.success(t("Converged with improved fit and no detected bound/sensitivity warning. Review before applying.",
                         "已收敛，拟合改善，未发现边界或灵敏度问题。请审阅后应用。"))
        else:
            st.warning(t("Candidate only: convergence, improvement, bounds, or identifiability checks did not pass. It cannot be applied.",
                         "仅为候选结果：收敛、改善、边界或可辨识性检查未通过，不能应用。"))
        with st.expander(t("Fit diagnostics", "拟合诊断")):
            st.json(present({k: fit[k] for k in ("success", "iterations", "acceptance_loss_limit", "bounds_reached", "sensitivity", "insensitive_parameters", "jacobian_condition")},t))
            st.caption(t("Local sensitivity is a diagnostic, not proof of unique identification or measured-device accuracy.",
                         "局部灵敏度仅供诊断，不证明参数唯一性或实测器件精度。"))
        currents = np.asarray(fit["measurements"]["current_A"])
        before = simulate(fit["original"], currents)
        after = simulate(fit["estimated"], currents)
        order = np.argsort(currents)
        fig, axes = plt.subplots(1, 2, figsize=(10, 3.5))
        for ax, field, measured, scale, ylabel in [
            (axes[0], "power_W", "optical_power_W", 1000, t("Power (mW)","光功率 (mW)")),
            (axes[1], "voltage_V", "voltage_V", 1, t("Voltage (V)","电压 (V)"))]:
            ax.scatter(currents, np.asarray(fit["measurements"][measured])*scale, label=t("Measured","测量"))
            ax.plot(currents[order], np.asarray([o[field] for o in before])[order]*scale, label=t("Original","原始"))
            ax.plot(currents[order], np.asarray([o[field] for o in after])[order]*scale, label=t("Estimated","估计"))
            ax.set(xlabel=t("Active current (A)","有源区电流 (A)"), ylabel=ylabel); ax.legend()
        style_plot(fig, axes)
        fig.tight_layout(); st.pyplot(fig); plt.close(fig)
        if st.button(t("Use fitted constants for simulator prediction", "模拟预测使用拟合常数"), disabled=not fit["acceptable"]):
            st.session_state.ridge_applied = True
            st.rerun()
            st.success(t("Applied. Select physical simulator in the prediction workflow.", "已应用。请在预测界面选择物理模拟器。"))
        st.download_button(t("Save estimated configuration", "保存估计配置"), dumps(fit["estimated"]), "tlaser_estimated_device.json", "application/json")
        st.download_button(t("Save calibration report", "保存标定报告"), json.dumps(fit, indent=2, ensure_ascii=False, allow_nan=False), "tlaser_calibration.json", "application/json")
