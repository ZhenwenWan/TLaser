"""Bilingual local Streamlit workspaces. Numerical workflows live outside the UI."""
from copy import deepcopy
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import zipfile
import numpy as np
import pandas as pd
import altair as alt
import streamlit as st
from .config import default_config, validate, dumps, config_id, FEATURES, fingerprint
from .physics import solve_curve
from .native.electrothermal import ConvergenceError
from .store import WORKSPACE, write_json, save_run, history
from .exports import curve_csv, profile_csv, html_report

ROOT=Path(__file__).parent


@st.cache_data(max_entries=8)
def read_json(path,stamp):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@st.cache_resource(max_entries=4)
def read_model(path,stamp):
    from .pinn import load
    return load(path)


def json_at(path):
    path=Path(path)
    return read_json(str(path),path.stat().st_mtime_ns)


def fresh_folder(kind):
    path=save_run(kind,{"status":"created"}).parent
    return path


def main():
    st.set_page_config(page_title="TLaser1D",page_icon=":material/flare:",layout="wide")
    lang=st.sidebar.selectbox("Language / 语言",["EN","CN"],key="laser1d_language")
    t=lambda en,cn:cn if lang=="CN" else en
    st.title("TLaser1D")
    st.caption(t("Five layers · semiconductor transport · optical cavity · thermal feedback",
                 "五层结构 · 半导体输运 · 光学谐振腔 · 热反馈"))
    st.sidebar.caption(t("TLaser3D: run_tlaser3d.ps1 · port 8501", "TLaser3D：run_tlaser3d.ps1 · 端口 8501"))
    st.session_state.setdefault("laser1d_config",default_config())
    st.session_state.setdefault("laser1d_config_revision",0)
    st.session_state.setdefault("laser1d_dataset",str(ROOT/"results/dataset"))
    if "laser1d_model" not in st.session_state and (ROOT/"results/pinn/model.zip").exists():
        path=ROOT/"results/pinn/model.zip"
        try:
            st.session_state.laser1d_model=read_model(str(path),path.stat().st_mtime_ns)
            st.session_state.laser1d_model_path=str(path)
        except (ValueError,KeyError,zipfile.BadZipFile) as e:
            st.warning(t("Delivered model could not be loaded: ","内置模型无法加载：")+str(e))
    c=st.session_state.laser1d_config
    with st.expander(t("Device configuration · five-layer stack", "器件配置 · 五层结构")):
        revision=st.session_state.laser1d_config_revision
        st.caption(t("Thickness: µm · doping: cm⁻³ · thermal conductivity: W/(m·K). Fixed layer order, editable values.",
                     "厚度：µm · 掺杂：cm⁻³ · 热导率：W/(m·K)。层序固定，参数可编辑。"))
        with st.form("laser1d_device_form"):
            layers=st.data_editor(pd.DataFrame(c["layers"]),disabled=["role"],hide_index=True,
                key=f"laser1d_layers_{revision}")
            edited=deepcopy(c)
            cols=st.columns(3)
            for i,(key,label,cn) in enumerate([
                ("cavity_length_um","Cavity length (µm)","腔长 (µm)"),
                ("ridge_width_um","Ridge width (µm)","脊宽 (µm)"),
                ("ambient_K","Ambient temperature (K)","环境温度 (K)"),
                ("rear_reflectivity","Rear reflectivity","后镜反射率"),
                ("front_reflectivity","Front reflectivity","前镜反射率"),
                ("internal_loss_m1","Internal optical loss (m⁻¹)","内部光损耗 (m⁻¹)"),
                ("gain_m1","Logarithmic gain coefficient (m⁻¹)","对数增益系数 (m⁻¹)"),
                ("transparency_m3","Transparency density (m⁻³)","透明载流子密度 (m⁻³)"),
                ("thermal_resistance_K_W","Package thermal resistance (K/W)","封装热阻 (K/W)")]):
                with cols[i%3]:
                    edited[key]=st.number_input(t(label,cn),value=float(c[key]),format="%.6g",key=f"laser1d_{key}_{revision}")
            edited["cells_per_layer"]=st.select_slider(t("Cells per layer", "每层网格数"),[8,12,16,24,32,48,64,96],
                value=c["cells_per_layer"] if c["cells_per_layer"] in [8,12,16,24,32,48,64,96] else 16,key=f"laser1d_mesh_{revision}")
            edited["isothermal"]=st.checkbox(t("Isothermal control", "等温对照"),value=c["isothermal"],key=f"laser1d_iso_{revision}")
            volts=st.text_input(t("Forward voltages (V, comma separated)","正向电压 (V，逗号分隔)"),
                value=", ".join(str(v) for v in c["voltages_V"]),key=f"laser1d_voltages_{revision}")
            if st.form_submit_button(t("Apply device", "应用器件配置"),type="primary"):
                try:
                    edited["layers"]=layers.to_dict("records")
                    edited["voltages_V"]=[float(v.strip()) for v in volts.split(",")]
                    st.session_state.laser1d_config=validate(edited)
                    st.session_state.laser1d_config_revision+=1
                    st.rerun()
                except (ValueError,TypeError) as e:
                    st.error(str(e))
        uploaded=st.file_uploader(t("Import complete device JSON (all advanced parameters)","导入完整器件 JSON（含高级参数）"),type="json",key="laser1d_import_config")
        if st.button(t("Load configuration", "加载配置"),disabled=uploaded is None):
            try:
                if uploaded.size>1_000_000:
                    raise ValueError("Configuration exceeds 1 MB")
                st.session_state.laser1d_config=validate(json.loads(uploaded.getvalue().decode("utf-8-sig")))
                st.session_state.laser1d_config_revision+=1
                st.rerun()
            except (ValueError,TypeError,UnicodeDecodeError) as e:
                st.error(str(e))
        st.download_button(t("Export device JSON", "导出器件 JSON"),dumps(c),"tlaser1d_device.json","application/json")
        if st.button(t("Restore default device", "恢复默认器件")):
            st.session_state.laser1d_config=default_config()
            st.session_state.laser1d_config_revision+=1
            st.rerun()
    options=[t("Simulator","模拟器"),t("PINN surrogate","PINN 代理模型"),t("Calibrator","参数标定"),t("Inverse designer","逆向设计")]
    workspace=st.radio(t("Workspace","工作区"),options,horizontal=True,key="laser1d_workspace")
    try:
        if workspace==options[0]:
            simulator(c,t)
        elif workspace==options[1]:
            surrogate(c,t)
        elif workspace==options[2]:
            calibrator(c,t)
        else:
            inverse(c,t)
    except (ValueError,TypeError,KeyError,OSError,ConvergenceError,zipfile.BadZipFile) as e:
        st.error(t("Workflow stopped: ","工作流已停止：")+str(e))
    with st.expander(t("Model scope and release evidence", "模型适用范围与发布验证")):
        st.write(t("One-dimensional finite-volume Poisson, electron/hole drift-diffusion and steady heat, a transverse TE0 eigenmode, and a lumped cavity photon balance. The stack has independent layer thickness, doping, index and thermal conductivity. Carrier transport uses one common effective direct-gap material.",
            "模型包含一维有限体积泊松方程、电子/空穴漂移扩散、稳态热传导、横向 TE0 本征模与集总腔光子平衡。各层厚度、掺杂、折射率、热导率独立设置，载流子输运使用统一的等效直接带隙材料。"))
        st.caption(t("No heterojunction band offsets, quantum wells, longitudinal hole burning, avalanche, tunneling, transient response or measured-device validation. Neural fields are approximations, not Newton-converged simulator fields. This is a local scientific prototype.",
            "未包含异质结带阶、量子阱、纵向空间烧孔、雪崩、隧穿或瞬态响应；尚无实测器件验证。神经网络场是近似结果，不等同于牛顿收敛的物理场。本应用是本地科研原型。"))
        evidence=ROOT/"results/acceptance.json"
        if evidence.exists():
            st.json(json_at(evidence),expanded=False)
        st.caption(t("TLaser3D retains the existing longitudinal 1D–transverse 2D coupled workflows and optional Lasers runtime.",
                     "TLaser3D 保留原有纵向一维与横向二维耦合流程，空间场求解依赖可选 Lasers 运行环境。"))


def display_curve(result,t,key="simulation"):
    points=result["points"]
    last=points[-1]
    with st.container(horizontal=True):
        st.metric(t("Terminal current", "端电流"),f"{last['current_A']*1e3:.3f} mA",border=True)
        st.metric(t("Total optical power", "总光功率"),f"{last['optical_power_W']*1e3:.3f} mW",border=True)
        st.metric(t("Peak temperature", "最高温度"),f"{last['peak_temperature_K']:.2f} K",border=True)
        st.metric(t("Active confinement", "有源层光限制因子"),f"{result['mode']['confinement']:.4f}",border=True)
    data=pd.DataFrame(points)
    a,b=st.columns(2)
    with a:
        st.line_chart(data,x="voltage_V",y="current_A",x_label=t("Voltage (V)","电压 (V)"),y_label=t("Current (A)","电流 (A)"))
    with b:
        st.line_chart(data,x="voltage_V",y=["front_power_W","rear_power_W"],x_label=t("Voltage (V)","电压 (V)"),y_label=t("Optical power (W)","光功率 (W)"))
    choice=st.select_slider(t("Profile bias (V)", "剖面偏压 (V)"),options=[p["voltage_V"] for p in points],
        value=last["voltage_V"],key=key+"_bias")
    p=result["profiles"][[q["voltage_V"] for q in points].index(choice)]
    fields=pd.DataFrame({"Depth (µm)":np.array(p["x_m"])*1e6,"Potential (V)":p["potential_V"],
        "Electron (m⁻³)":p["electron_m3"],"Hole (m⁻³)":p["hole_m3"],"Temperature (K)":p["temperature_K"]})
    a,b=st.columns(2)
    with a:
        carriers=fields.melt("Depth (µm)",value_vars=["Electron (m⁻³)","Hole (m⁻³)"],var_name="Carrier",value_name="Density (m⁻³)")
        st.altair_chart(alt.Chart(carriers).mark_line().encode(x="Depth (µm):Q",y=alt.Y("Density (m⁻³):Q",scale=alt.Scale(type="log")),color="Carrier:N"))
        st.line_chart(fields,x="Depth (µm)",y="Potential (V)")
    with b:
        st.line_chart(fields,x="Depth (µm)",y="Temperature (K)")
        mode=result["mode"]
        st.line_chart(pd.DataFrame({"Depth (µm)":np.array(mode["x_m"])*1e6,"TE0 intensity (m⁻¹)":mode["intensity_m1"]}),x="Depth (µm)",y="TE0 intensity (m⁻¹)")
    with st.expander(t("Convergence, conservation and full results", "收敛、守恒与完整结果")):
        st.dataframe(data,hide_index=True)
        st.json(p["diagnostics"],expanded=False)
    with st.container(horizontal=True):
        st.download_button(t("Result JSON", "结果 JSON"),json.dumps(result,indent=2,allow_nan=False),"tlaser1d_result.json","application/json",key=key+"_json")
        st.download_button(t("LIV CSV", "LIV CSV"),curve_csv(result),"tlaser1d_liv.csv","text/csv",key=key+"_csv")
        st.download_button(t("Profile CSV", "剖面 CSV"),profile_csv(p),"tlaser1d_profile.csv","text/csv",key=key+"_profile")
        st.download_button(t("HTML report", "HTML 报告"),html_report(result),"tlaser1d_report.html","text/html",key=key+"_html")
    if result["engine"]=="physics" and st.button(t("Prepare PNG / SVG figure", "生成 PNG / SVG 图表"),key=key+"_figure"):
        from .plots import overview
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as temporary:
            path=overview(result,temporary)
            for ext in ("png","svg"):
                st.download_button(ext.upper(),path.with_suffix("."+ext).read_bytes(),"tlaser1d_overview."+ext,
                    "image/png" if ext=="png" else "image/svg+xml",key=key+"_"+ext)


def simulator(c,t):
    st.subheader(t("Simulator", "模拟器"))
    engine=st.selectbox(t("Prediction engine", "预测引擎"),["Physics","PINN"],key="laser1d_engine")
    if st.button(t("Run simulation", "运行模拟"),type="primary"):
        with st.status(t("Solving five-layer device", "正在求解五层器件"),expanded=True) as status:
            reason=None
            if engine=="PINN":
                model=st.session_state.get("laser1d_model")
                reason=model.guard(c) if model else "No active model"
                if reason is None:
                    try:
                        result=model.predict(c)
                    except ValueError as e:
                        reason=str(e)
            if engine=="Physics" or reason:
                if reason:
                    st.warning(t("Falling back to physics: ","回退到物理模拟：")+reason)
                result=solve_curve(c,st.write)
                if reason:
                    result["fallback_reason"]=reason
            path=save_run("simulations",result)
            st.session_state.laser1d_result=result
            status.update(label=t("Completed and saved", "已完成并保存"),state="complete",expanded=False)
            st.caption(str(path))
    saved=history("simulations")
    if saved:
        with st.expander(t("Saved simulation history", "已保存的模拟历史")):
            selected=st.selectbox(t("Saved run", "已保存运行"),[str(p) for p in saved],format_func=lambda p:Path(p).parent.name)
            if st.button(t("Restore selected result", "恢复所选结果")):
                st.session_state.laser1d_result=json_at(selected)
    if "laser1d_result" not in st.session_state and (ROOT/"results/example/result.json").exists():
        st.session_state.laser1d_result=json_at(ROOT/"results/example/result.json")
    result=st.session_state.get("laser1d_result")
    if result:
        if result["config_id"]!=config_id(c) or result["solver_fingerprint"]!=fingerprint():
            st.warning(t("Saved result is stale for the current device or solver. Run a fresh simulation.", "保存的结果与当前器件或求解器不一致，请重新运行模拟。"))
        st.caption(t("Displayed engine: ","显示结果引擎：")+result["engine"])
        display_curve(result,t)


def surrogate(c,t):
    from .dataset import generate
    from .pinn import train,load
    st.subheader(t("PINN surrogate", "PINN 代理模型"))
    st.write(t("Generate whole-device train/validation/test splits. Train a neural field decoder with the native finite-volume residual, boundary and cavity photon losses. Predictions require independent current/power gates and exact fixed-input compatibility.",
        "按完整器件划分训练、验证、测试集，利用原生有限体积残差、边界及腔光子平衡训练神经场解码器。预测必须通过独立电流/光功率门限，并严格匹配固定输入。"))
    model=st.session_state.get("laser1d_model")
    if model:
        (st.success if model.meta["accepted"] else st.warning)(t("Active model passed held-out gates", "当前模型已通过留出验证门限") if model.meta["accepted"] else t("Model rejected; physics fallback remains active", "模型未通过验证，将使用物理模拟"))
        st.json({k:model.meta[k] for k in ["domain","split_counts","validation","independent_test","field_status"]},expanded=False)
        reason=model.guard(c)
        if reason:
            st.info(reason)
        path=st.session_state.get("laser1d_model_path")
        if path and Path(path).exists():
            st.download_button(t("Export numeric model ZIP", "导出数值模型 ZIP"),Path(path).read_bytes(),"tlaser1d_model.zip","application/zip")
    upload=st.file_uploader(t("Import numeric model ZIP", "导入数值模型 ZIP"),type="zip",key="laser1d_model_upload")
    if st.button(t("Load model", "加载模型"),disabled=upload is None):
        model=load(upload.getvalue())
        folder=fresh_folder("models")
        from .pinn import save
        path=save(model,folder)
        st.session_state.laser1d_model=model
        st.session_state.laser1d_model_path=str(path)
        st.rerun()
    with st.form("laser1d_train_form"):
        keys=st.multiselect(t("Trained features (up to two)", "训练特征（最多两个）"),list(FEATURES),default=["internal_loss_m1"],max_selections=2)
        domain={}
        for key in keys:
            a,b=st.columns(2)
            lo,hi=FEATURES[key]
            with a:
                lower=st.number_input(key+" · lower",value=max(lo,c[key]*.9),format="%.6g")
            with b:
                upper=st.number_input(key+" · upper",value=min(hi,c[key]*1.1),format="%.6g")
            domain[key]=[lower,upper]
        ntrain=st.slider(t("Training devices", "训练器件数"),5,40,9)
        nval=st.slider(t("Validation devices", "验证器件数"),2,12,4)
        ntest=st.slider(t("Independent test devices", "独立测试器件数"),2,12,4)
        epochs=st.slider(t("Data training epochs", "数据训练轮数"),50,2000,600,50)
        physics=st.slider(t("Native physics steps", "原生物理约束步数"),6,120,30,6)
        submitted=st.form_submit_button(t("Generate dataset and train", "生成数据集并训练"),type="primary")
    if submitted:
        folder=fresh_folder("datasets")
        with st.status(t("Generating independent device curves", "正在生成独立器件曲线"),expanded=True) as status:
            generate(c,domain,folder,ntrain,nval,ntest,progress=st.write)
            status.update(label=t("Training and validating", "正在训练与验证"))
            model_path=fresh_folder("models")
            model=train(folder,model_path,epochs=epochs,physics_steps=physics,progress=st.write)
            st.session_state.laser1d_dataset=str(folder)
            st.session_state.laser1d_model=model
            st.session_state.laser1d_model_path=str(model_path/"model.zip")
            status.update(label=t("Training completed", "训练已完成"),state="complete",expanded=False)
        st.rerun()
    if model:
        st.line_chart(pd.DataFrame(model.meta["training_history"]),x="step",y=["data","native_physics"])
    st.caption(t("Training may take several minutes. Only training devices enter optimization; validation selects acceptance, and the independent test set is reported afterward.",
                 "训练可能需要数分钟。仅训练器件参与优化，验证集决定是否接受，独立测试集在之后报告。"))


def calibrator(c,t):
    from .calibrator import parse_measurement,synthetic_measurement,fit
    st.subheader(t("Calibrator", "参数标定"))
    model=st.session_state.get("laser1d_model")
    if not model or model.guard(c):
        st.info(t("Load an accepted model and a device inside its trained domain to calibrate.", "标定需要已通过验证的模型，以及位于训练域内的匹配器件。"))
        return
    st.caption(t("All unselected options remain fixed to the measurement's known configuration. CSV uses the current device as known metadata. Total front + rear optical power is required.",
        "未选中的参数固定为测量数据中的已知值。CSV 使用当前器件配置作为已知元数据。光功率定义为前后端面总输出。"))
    upload=st.file_uploader(t("Measured LIV JSON / CSV", "实测 LIV JSON / CSV"),type=["json","csv"],key="laser1d_measurement_upload")
    if st.button(t("Load measurement", "加载测量"),disabled=upload is None):
        st.session_state.laser1d_measurement=parse_measurement(upload.getvalue(),upload.name,c)
    if st.button(t("Load delivered synthetic example", "加载内置合成示例")):
        st.session_state.laser1d_measurement=json_at(ROOT/"examples/measurement.json")
    measurement=st.session_state.get("laser1d_measurement")
    if measurement:
        st.caption(measurement.get("source",""))
        st.dataframe(pd.DataFrame(measurement["points"]),hide_index=True)
        st.download_button(t("Measurement JSON", "测量 JSON"),json.dumps(measurement,indent=2,allow_nan=False),"tlaser1d_measurement.json","application/json")
    else:
        st.info(t("Load the synthetic example or import measured data with known device metadata and positive uncertainties.", "请加载合成示例，或导入含已知器件元数据与正值不确定度的实测数据。"))
    with st.form("laser1d_fit_form"):
        selected=st.multiselect(t("Unknown options to estimate", "待估计未知参数"),list(model.meta["domain"]),default=list(model.meta["domain"])[:1])
        bounds={}
        for key in selected:
            a,b=st.columns(2)
            lo,hi=model.meta["domain"][key]
            with a:
                lower=st.number_input(key+" fit lower",value=float(lo),format="%.6g")
            with b:
                upper=st.number_input(key+" fit upper",value=float(hi),format="%.6g")
            bounds[key]=[lower,upper]
        submitted=st.form_submit_button(t("Fit and recheck with physics", "拟合并运行物理复核"),disabled=measurement is None,type="primary")
    if submitted:
        with st.status(t("Fitting parameters", "正在拟合参数"),expanded=True) as status:
            result=fit(model,measurement,selected,bounds,progress=st.write)
            save_run("calibrations",result)
            st.session_state.laser1d_fit=result
            status.update(label=t("Calibration completed", "标定已完成"),state="complete",expanded=False)
    result=st.session_state.get("laser1d_fit")
    if result:
        (st.success if result["accepted"] else st.warning)(t("Fit passed simulator recheck", "拟合已通过模拟器复核") if result["accepted"] else t("Fit did not pass acceptance; inspect diagnostics", "拟合未通过接受门限，请检查诊断"))
        if result["at_bound"]:
            st.warning(t("Estimate touches a search bound; local uncertainty is limited.", "估计值接近搜索边界，局部不确定度的解释受限。"))
        st.dataframe(pd.DataFrame([{"option":k,"original":result["measurement"]["known_config"][k],"estimated":result["estimated_config"][k],"local_sigma":result["local_sigma"][k]} for k in result["selected"]]),hide_index=True)
        comparison=pd.DataFrame({"Voltage (V)":[p["voltage_V"] for p in result["measurement"]["points"]],
            "Measured power (W)":[p["optical_power_W"] for p in result["measurement"]["points"]],
            "Before (W)":[p["optical_power_W"] for p in result["before"]["points"]],
            "Fitted PINN (W)":[p["optical_power_W"] for p in result["after"]["points"]],
            "Physics recheck (W)":[p["optical_power_W"] for p in result["physics_recheck"]["points"]]})
        st.line_chart(comparison,x="Voltage (V)")
        st.json({k:result[k] for k in ["rank","singular_values","physics_error","weighted_residuals","identifiability"]},expanded=False)
        if st.button(t("Apply accepted fitted device", "应用已接受的拟合器件"),disabled=not result["accepted"]):
            st.session_state.laser1d_config=deepcopy(result["estimated_config"])
            st.session_state.laser1d_config_revision+=1
            st.rerun()
        st.download_button(t("Calibration report JSON", "标定报告 JSON"),json.dumps(result,indent=2,allow_nan=False),"tlaser1d_calibration.json","application/json")


def inverse(c,t):
    from .inverse import create,step,target_from_curve,validate_target
    st.subheader(t("Inverse designer", "逆向设计"))
    model=st.session_state.get("laser1d_model")
    if not model or model.guard(c):
        st.info(t("Inverse design requires an accepted model and matching fixed inputs.", "逆向设计需要已通过验证的模型，以及匹配的固定输入。"))
        return
    st.caption(t("Search stays within the model's trained feature bounds. Every experiment is an independent simulator solve; feedback updates are gated on unchanged held-out devices.",
                 "搜索限制在模型的训练特征范围内。每次实验均独立运行物理模拟，反馈更新必须通过不变的留出器件验证。"))
    upload=st.file_uploader(t("Target JSON", "目标 JSON"),type="json",key="laser1d_target_upload")
    if st.button(t("Load target file", "加载目标文件"),disabled=upload is None):
        if upload.size>5_000_000:
            raise ValueError("Target exceeds 5 MB")
        st.session_state.laser1d_target=validate_target(json.loads(upload.getvalue().decode("utf-8-sig")),model)
    if st.button(t("Load delivered synthetic target", "加载内置合成目标")):
        st.session_state.laser1d_target=json_at(ROOT/"examples/target.json")
    last=st.session_state.get("laser1d_result")
    if last and last.get("engine")=="physics" and st.button(t("Use last simulation as target", "使用上次模拟作为目标")):
        st.session_state.laser1d_target=target_from_curve(last)
    target=st.session_state.get("laser1d_target")
    if target:
        st.json(target,expanded=False)
        st.download_button(t("Export target", "导出目标"),json.dumps(target,indent=2,allow_nan=False),"tlaser1d_target.json","application/json")
    if st.button(t("Create campaign", "创建实验任务"),disabled=target is None):
        folder=fresh_folder("campaigns")
        create(target,st.session_state.laser1d_model_path,st.session_state.laser1d_dataset,folder)
        st.session_state.laser1d_campaign=str(folder)
    saved=list((WORKSPACE/"campaigns").glob("*/campaign.json"))
    delivered=ROOT/"results/campaign/campaign.json"
    if delivered.exists():
        saved.insert(0,delivered)
    if saved:
        selected=st.selectbox(t("Saved campaigns", "已保存实验任务"),[str(p.parent) for p in saved],format_func=lambda p:Path(p).name)
        if st.button(t("Open campaign", "打开实验任务")):
            # Delivered evidence remains read-only; clone it before continuing.
            if Path(selected)==delivered.parent:
                from shutil import copytree
                folder=fresh_folder("campaigns")
                copytree(selected,folder,dirs_exist_ok=True)
                st.session_state.laser1d_campaign=str(folder)
            else:
                st.session_state.laser1d_campaign=selected
    path=st.session_state.get("laser1d_campaign")
    if path:
        campaign=json_at(Path(path)/"campaign.json")
        count=st.slider(t("New experiments", "新增实验数"),1,5,1)
        if st.button(t("Run independent experiments and update", "运行独立实验并更新"),type="primary"):
            with st.status(t("Running campaign", "正在运行实验任务"),expanded=True) as status:
                campaign=step(path,count,st.write)
                status.update(label=t("Experiments saved", "实验结果已保存"),state="complete",expanded=False)
        if campaign["experiments"]:
            st.dataframe(pd.DataFrame([{k:e[k] for k in ["iteration","predicted_score","verified_score","feedback"]} for e in campaign["experiments"]]),hide_index=True)
            st.line_chart(pd.DataFrame(campaign["experiments"]),x="iteration",y="verified_score")
        st.caption(campaign["limits"])
        st.download_button(t("Campaign manifest", "实验任务清单"),json.dumps(campaign,indent=2,allow_nan=False),"tlaser1d_campaign.json","application/json")
