"""Presentation translations. Numeric artifacts retain their original schemas."""
import re


def configure_ui_language(language):
    """Keep browser translation from appending a second language to the UI.

    Streamlit widgets and portal tooltips inherit the document's translate flag.
    This uses a fixed, app-owned script; no user content is interpolated.
    """
    import inspect
    import streamlit as st
    locale='zh-CN' if language=='CN' else 'en'
    html="""<script>
(() => {
const doc = document;
doc.documentElement.lang = '"""+locale+"""';
doc.documentElement.setAttribute('translate', 'no');
doc.documentElement.classList.add('notranslate');
let meta = doc.head.querySelector('meta[name="google"]');
if (!meta) {
    meta = doc.createElement('meta');
    meta.name = 'google';
    doc.head.appendChild(meta);
}
meta.content = 'notranslate';
})();
</script>"""
    if 'unsafe_allow_javascript' in inspect.signature(st.html).parameters:
        st.html(html,unsafe_allow_javascript=True)
    else:
        # Compatibility with the older Streamlit versions allowed by requirements.
        import streamlit.components.v1 as components
        components.html(html.replace('const doc = document;','const doc = parent.document;'),height=0,tab_index=-1)


TEXT={
 'Language':'语言','English':'英文','Chinese':'中文','Device family':'器件类型','Mode':'模式',
 'True':'是','False':'否','Rs (Ohm)':'串联电阻 Rs (Ω)','Rsh (Ohm)':'并联电阻 Rsh (Ω)',
 'Nominal surrogate unavailable: ':'标称代理模型不可用：',
 '. Device configuration and simulator remain available.':'。器件配置和模拟器仍可使用。',
 'Error during VCSEL calibration: ':'VCSEL 标定已停止：','Error during calibration: ':'标定已停止：',
 'Error rendering trend chart: ':'无法显示趋势图：','Download saved fit figure':'下载原始拟合图',
 'Approximate neural fields; not Newton-converged. No measured-device accuracy claim.':'神经场为近似结果，不等同于牛顿收敛场，尚无实测器件精度验证。',
 'mesh':'网格','fields':'空间场','longitudinal':'纵向求解','coupled':'耦合求解','training':'训练',
 'Validation gates passed':'验证门限已通过',
 'Trained model needs further validation/training; activation disabled':'训练模型需要进一步验证或训练，暂不能启用',
 'Longitudinal numerical validation checks passed; physical qualification remains separate':'纵向数值验证已通过，物理适用性仍需单独评估',
 'Longitudinal numerical validation checks failed; inspect validation report':'纵向数值验证未通过，请检查验证报告',
 'Parameter':'参数','Value':'数值','Unit':'单位','Original':'原始','Estimated':'估计','Change':'变化',
 'Reference mesh01':'参考网格 01','Split':'数据划分','Output':'输出','Training loss':'训练损失',
 'Potential (V)':'电势 (V)','Electrons (cm⁻³)':'电子浓度 (cm⁻³)','Holes (cm⁻³)':'空穴浓度 (cm⁻³)',
 'Electrostatic |E| (V/cm), derived':'静电场强 |E| (V/cm)，导出量','Temperature (K)':'温度 (K)',
 'Photon population (solver units)':'光子数量（求解器单位）',
 'Power (W)':'光功率 (W)','Carriers (cm⁻³)':'载流子浓度 (cm⁻³)',
 'Material gain (cm⁻¹)':'材料增益 (cm⁻¹)','Photon density (cm⁻³)':'光子密度 (cm⁻³)',
 'Density (cm⁻³)':'浓度 (cm⁻³)','Electrical field (V/cm)':'电场 (V/cm)',
 'Optical amplitude (√W)':'光场振幅 (√W)','Cavity (µm)':'腔长 (µm)','Width (µm)':'宽度 (µm)','Height (µm)':'高度 (µm)',
 'R1':'后端反射率 R1','R2':'前端反射率 R2','L_um':'腔长 (µm)','T0_K':'环境温度 (K)',
 'I_active_A':'有源区电流 (A)','w_um':'有效宽度 (µm)','d_um':'有效厚度 (µm)',
 'Input':'输入','Min':'下限','Max':'上限','Metric':'指标','Simulator':'模拟器',
 'Absolute difference':'绝对差值','Power (mW)':'光功率 (mW)','WPE (%)':'电光转换效率 (%)',
 'Terminal current (A)':'端电流 (A)','Transverse x (µm)':'横向 x (µm)','Vertical y (µm)':'垂直 y (µm)',
 'Forward':'正向','Backward':'反向','Optical power (W)':'光功率 (W)','Carrier density (cm⁻³)':'载流子浓度 (cm⁻³)',
 'Measured':'测量','Target Data':'目标数据','Monitored Data':'监测数据','Manual Slider Fit':'手动拟合',
 'Normalized Profile':'归一化分布','Carrier Density (10^18 cm^-3)':'载流子浓度 (10^18 cm^-3)',
 'Radial Position r (um)':'径向位置 r (µm)','z Position (um)':'纵向位置 z (µm)',
 'Optical Power (mW)':'光功率 (mW)','Output Power (mW)':'输出光功率 (mW)',
 'Terminal Voltage (V)':'端电压 (V)','Injected Current (mA)':'注入电流 (mA)',
 'Current (A)':'电流 (A)','Current (mA)':'电流 (mA)','Voltage (V)':'电压 (V)',
 'Active current (A)':'有源区电流 (A)','Both-facet power':'双端面总光功率',
 'L-I Fit Comparison (Power)':'L–I 拟合对比（光功率）','V-I Fit Comparison (Voltage)':'V–I 拟合对比（电压）',
 '#### 📂 Download Monitored Data Templates':'#### 下载监测数据模板',
 '#### 📂 Download VCSEL Monitored Data Templates':'#### 下载 VCSEL 监测数据模板',
 '#### 🤖 Automated Parameter Calibration':'#### 自动参数标定',
 '#### 🤖 Automated VCSEL Parameter Calibration':'#### VCSEL 自动参数标定',
 '#### 🎚️ Manual Calibration Fine-Tuning Overlay':'#### 手动标定与拟合叠加',
 '#### 🎚️ Manual VCSEL Calibration Fine-Tuning Overlay':'#### VCSEL 手动标定与拟合叠加',
 'Enable Manual Slider Adjustment':'启用手动滑块调整',
 '**Adjust Physical Twin Parameters:**':'**调整物理模型参数：**',
 '**Adjust VCSEL Physical Twin Parameters:**':'**调整 VCSEL 物理模型参数：**',
 'Download CSV Template':'下载 CSV 模板','Download JSON Template':'下载 JSON 模板',
 'Download VCSEL JSON Template':'下载 VCSEL JSON 模板',
 'Upload monitored LIV data (.json/.csv)':'上传监测 LIV 数据（JSON/CSV）',
 'Upload monitored VCSEL LIV data (.json)':'上传监测 VCSEL LIV 数据（JSON）',
 'Internal Loss alpha_i (cm^-1)':'内部光损耗 α_i (cm⁻¹)','Confinement Factor Gamma':'光限制因子 Γ',
 'Auger Multiplier C':'俄歇复合缩放 C','Series Resistance Rs (Ohm)':'串联电阻 Rs (Ω)',
 'Shunt Resistance Rsh (Ohm)':'并联电阻 Rsh (Ω)','Thermal Resistance Rth (K/W)':'热阻 Rth (K/W)',
 'Top DBR Reflectivity R_top':'上 DBR 反射率 R_top','Recombination Mult A':'复合缩放 A',
 '### 📈 Digital Twin Parameter Drift Trends':'### 数字孪生参数变化趋势',
 'Fitted Constants History':'拟合常数历史','Calibration Run Index':'标定序号',
 'No calibration history entries available yet.':'暂无标定历史记录。',
 'Run parameter calibration to begin tracking historical physical trends.':'运行参数标定后可查看物性参数历史趋势。',
 'Please verify that surrogate training has completed and saved model weights successfully.':'请检查代理模型是否训练完成并成功保存权重。',
 '**Last Calibration Run:** ':'**上次标定时间：** ',
 'Internal Loss α_i: ':'内部光损耗 α_i：','Confinement Factor Γ: ':'光限制因子 Γ：',
 'Auger Multiplier C: ':'俄歇复合缩放 C：','Series Resistance Rs: ':'串联电阻 Rs：',
 'Shunt Resistance Rsh: ':'并联电阻 Rsh：','Thermal Resistance Rth: ':'热阻 Rth：',
 'Top DBR Reflectivity R_top: ':'上 DBR 反射率 R_top：',
 'Recombination A Multiplier: ':'复合缩放 A：','Auger Recombination C Multiplier: ':'俄歇复合缩放 C：',
 '**Optimization Success Status:** ':'**优化是否成功：** ','Weighted Fit Residual Loss: ':'加权拟合残差：',
 'queued':'排队中','running':'运行中','completed':'已完成','candidate':'候选结果','failed':'失败',
 'cancelled':'已取消','accepted':'已接受','rejected_by_heldout_gate':'留出验证未通过',
 'pending':'待处理','converged':'已收敛','nonconverged':'未收敛','interrupted':'已中断',
 'Starting worker':'正在启动后台任务','Cancelled by user':'用户已取消',
 'Model did not pass held-out current and power acceptance limits':'模型未通过留出电流和光功率接受门限',
 'Physics changed; generate a new dataset and retrain':'物理模型已变化，请生成新数据集并重新训练',
 'A fixed layer, mesh, material, operating condition or voltage grid differs from training':'固定分层、网格、材料、运行条件或电压网格与训练配置不同',
 'Rechecking fitted parameters with the independent coupled simulator':'正在使用独立耦合模拟器复核拟合参数',
 'Mechanical support and n-side electrical path.':'机械支撑与 n 侧导电通路。',
 'Defect smoothing and transition layer above substrate.':'衬底上方的缺陷缓冲与过渡层。',
 'Lower optical and carrier confinement.':'下侧光学与载流子限制层。',
 'Separate-confinement heterostructure below active region.':'有源区下方的分别限制结构。',
 'Carrier recombination and photon generation region.':'载流子复合与光子产生区域。',
 'Separate-confinement heterostructure above active region.':'有源区上方的分别限制结构。',
 'Narrow ridge waveguide for lateral optical and current confinement.':'实现横向光限制与电流限制的窄脊波导。',
 'Etched p-cladding shoulder after ridge definition.':'脊刻蚀后形成的 p 型包层肩部。',
 'Current blocking and surface passivation.':'电流阻挡与表面钝化。',
 'P-side current injection stripe.':'p 侧电流注入条。','Backside n-side ohmic contact.':'背面 n 侧欧姆接触。',
 'Rear facet coating for cavity feedback.':'提供腔反馈的后端面镀膜。',
 'Output facet coating for controlled emission.':'控制输出的前端面镀膜。',
 'active_current_A':'有源电流 (A)','terminal_current_A':'端电流 (A)','power_mW':'光功率 (mW)',
 'voltage_V':'电压 (V)','wpe_percent':'电光转换效率 (%)','iteration':'迭代',
 'minimum':'最小值','maximum':'最大值','state':'状态','stage':'阶段','epoch':'训练轮数',
 'epochs':'总训练轮数','done':'已完成','total':'总数','sampling':'采样',
 'validation':'验证','independent_test':'独立测试','train':'训练','test':'测试',
 'domain':'学习范围','split_counts':'数据划分','field_status':'物理场状态','worst':'最差误差',
 'current_rms':'电流 RMS 误差','current_max':'电流最大误差','power_rms':'光功率 RMS 误差','power_max':'光功率最大误差',
 'rank':'局部秩','singular_values':'奇异值','physics_error':'原生复核误差','weighted_residuals':'加权残差',
 'success':'成功','iterations':'迭代次数','acceptance_loss_limit':'接受损失门限',
 'bounds_reached':'到达边界','sensitivity':'灵敏度','insensitive_parameters':'低灵敏度参数',
 'jacobian_condition':'雅可比条件数','sampling_ranges':'采样范围','fixed_physical_constants':'固定物性常数',
 'internal_loss_m1':'内部光损耗 (m⁻¹)','cavity_length_um':'腔长 (µm)','ridge_width_um':'脊宽 (µm)',
 'alpha_i':'内部光损耗 α_i','Gamma':'光限制因子 Γ','C_mult':'俄歇复合缩放 C',
 'R_series':'串联电阻 Rs','R_shunt':'并联电阻 Rsh',
}


# Shared labels for result views, configuration summaries and chart legends.
# Canonical keys/values in saved files and solver inputs are never translated.
TEXT.update({
 'Injected Current':'注入电流','LP01 Mode':'LP01 模式','Aperture Radius':'孔径半径',
 'Electrons':'电子','Holes':'空穴','Monitored Data':'监测数据',
 'E_plus_real':'正向光场实部','E_plus_imag':'正向光场虚部',
 'E_minus_real':'反向光场实部','E_minus_imag':'反向光场虚部',
 'CONVERGENCE: RELATIVE REDUCTION OF F <= FACTR*EPSMCH':'已收敛：目标函数相对变化满足容差',
 'CONVERGENCE: NORM OF PROJECTED GRADIENT <= PGTOL':'已收敛：投影梯度满足容差',
 '`gtol` termination condition is satisfied.':'梯度容差已满足。',
 '`ftol` termination condition is satisfied.':'目标函数变化容差已满足。',
 '`xtol` termination condition is satisfied.':'参数变化容差已满足。',
 'Approximate neural fields; not Newton-converged':'神经场为近似结果，不等同于牛顿收敛场',
 'app':'应用','schema_version':'格式版本','solver_fingerprint':'求解器指纹',
 'config_id':'配置标识','passed':'已通过','gates':'验证门限','details':'详情',
 'layers':'分层','role':'层类型','n-cladding':'n 型包层','n-waveguide':'n 侧波导',
 'active':'有源层','p-waveguide':'p 侧波导','p-cladding':'p 型包层',
 'thickness_um':'厚度 (µm)','donor_cm3':'施主浓度 (cm⁻³)','acceptor_cm3':'受主浓度 (cm⁻³)',
 'index':'折射率','kappa_W_mK':'热导率 (W/m·K)','cells_per_layer':'每层网格数',
 'gain_m1':'对数增益 (m⁻¹)','tau_s':'载流子寿命 (s)',
 'thermal_resistance_K_W':'封装热阻 (K/W)','ambient_K':'环境温度 (K)',
 'rear_reflectivity':'后镜反射率','front_reflectivity':'前镜反射率',
 'wavelength_nm':'波长 (nm)','group_index':'群折射率','beta':'自发辐射耦合系数',
 'transparency_m3':'透明载流子密度 (m⁻³)','intrinsic_m3':'本征载流子浓度 (m⁻³)',
 'B_m3_s':'辐射复合系数 (m³/s)','C_m6_s':'俄歇复合系数 (m⁶/s)',
 'electron_mobility_m2_Vs':'电子迁移率 (m²/V·s)','hole_mobility_m2_Vs':'空穴迁移率 (m²/V·s)',
 'isothermal':'等温对照','voltages_V':'电压扫描 (V)','voltage_V':'电压 (V)',
 'positive_carriers':'载流子浓度为正','temperature_range_K':'温度范围 (K)',
 'current_mean_A_m2':'平均电流密度 (A/m²)','current_spread_A_m2':'电流密度差值 (A/m²)',
 'current_relative_spread':'电流密度相对差值','heat_integrals_W_m2':'热源积分 (W/m²)',
 'joule':'焦耳热','recombination':'复合','external':'外部热源',
 'heat_outflow_W_m2':'流出热通量 (W/m²)','lattice_balance_W_m2':'晶格热平衡残差 (W/m²)',
 'lattice_balance_relative':'晶格热平衡相对残差','lattice_balance_enforced':'已施加晶格热平衡',
 'gauss_balance_C_m2':'高斯定律残差 (C/m²)','carrier_balance_A_m2':'载流子平衡残差 (A/m²)',
 'electrical_work_W_m2':'电功率密度 (W/m²)','closure':'闭合假设',
 'maximum_residual':'最大残差','photon_residual':'光子平衡残差','history':'历史',
 'residual':'残差','continuation':'延续求解','devices':'器件','limits':'门限',
 'floors':'归一化下限','current_A':'电流 (A)','power_W':'光功率 (W)',
 'baseline_fresh':'基准结果与求解器一致','baseline_nonlinear':'非线性基准已通过',
 'photon_balance':'光子平衡','current_conservation':'电流守恒','heat_conservation':'热量守恒',
 'lasing':'激射','output_below_electrical_input':'光输出低于电输入',
 'dataset_complete_and_fresh':'数据集完整且与求解器一致','whole_device_split_disjoint':'整器件数据划分互不重叠',
 'accepted_neural_model':'神经模型已接受','independent_test_accuracy':'独立测试精度',
 'calibration_fresh_physics_recheck':'标定已通过新的物理复核',
 'calibration_recovered_hidden_option':'标定恢复隐藏参数','inverse_target_match':'逆向目标匹配',
 'campaign_feedback_gated':'实验反馈已通过门限','campaign_physics_verified':'实验已通过物理复核',
 'campaign_fresh':'实验与求解器一致','three_independent_experiments':'三个独立实验',
 'mesh_refinement':'网格加密','scope':'适用范围','comparison':'对比',
 'current_relative_difference':'电流相对差值','power_relative_difference':'光功率相对差值',
 'calibration_internal_loss_error_m1':'标定内部光损耗误差 (m⁻¹)',
 'calibration_physics_error':'标定物理复核误差','best_inverse_verified_score':'最佳逆向复核得分',
 'before':'之前','after':'之后','estimated_config':'估计配置','configuration':'配置',
 'geometry':'几何','optical':'光学','physical':'物性','operating':'运行条件',
 'nodes':'节点数','triangles':'三角形数','material_regions':'材料区域数','dimension':'维度',
 'settings':'设置','kind':'类型','status':'状态','seconds':'耗时 (s)',
 'errors':'误差','feedback':'反馈','native_physics_training':'原生物理训练',
 'front_power_W':'前端面光功率 (W)','rear_power_W':'后端面光功率 (W)',
 'optical_power_W':'光功率 (W)','peak_temperature_K':'最高温度 (K)',
 'photons_m3':'光子密度 (m⁻³)','modal_gain_m1':'模式增益 (m⁻¹)',
 'total_loss_m1':'总光损耗 (m⁻¹)','semiconductor':'半导体模型','terminal_points':'端口曲线点',
 'check':'检查项','checks':'检查项','value':'数值','limit':'门限',
 'numerical_checks_passed':'数值检查已通过','metrics':'指标',
 'Local carrier balance':'局部载流子平衡','Rear mirror boundary':'后镜边界',
 'Front mirror boundary':'前镜边界','Gain consistency':'增益一致性',
 'Facet output accounting':'端面输出核算','Integrated photon transport':'光子输运积分',
 'Adaptive transport residual':'自适应输运残差',
 'Finite positive carriers and powers':'载流子与光功率有限且为正',
 'Nonlinear solver reported convergence':'非线性求解器已报告收敛',
 'Transverse carriers steady-state change':'横向载流子稳态变化',
 'Transverse temperature steady-state change':'横向温度稳态变化',
 'Transverse vectorhelmholtz steady-state change':'横向矢量光场稳态变化',
 'Finite transverse fields':'横向物理场均为有限值',
 'MQW area handoff':'量子阱面积传递','MQW temperature handoff':'量子阱温度传递',
 'Outer loop reported convergence':'外层迭代已报告收敛',
 'Effective common direct-gap material; five-layer doping/index/kappa; Boltzmann; no band offsets or quantum confinement':'统一等效直接带隙材料；五层掺杂、折射率与热导率独立；使用玻尔兹曼统计，未包含带阶或量子限制。',
 'Reduced steady JE + SRH/Auger pair heat + internal photon absorption; radiative/stimulated pair energy escapes. No carrier-energy transport.':'简化稳态焦耳热、SRH／俄歇复合热与内部光子吸收；辐射／受激复合能量逸出，未包含载流子能量输运。',
 'Software and reduced-model numerical verification; not validation against measured devices or a release of the optional external Lasers runtime.':'软件及简化模型数值验证；尚无实测器件验证，未包含可选外部 Lasers 运行环境。',
 '32 versus 64 cells per layer at 0.9 V; each sweep starts from equilibrium':'在 0.9 V 比较每层 32 与 64 个网格；每次扫描从平衡态开始。',
 'synthetic simulator demonstration':'合成模拟器演示','whole device curves':'整器件曲线',
})


def translate(value,language='EN'):
    value=str(value)
    bilingual=re.fullmatch(r'([^\u4e00-\u9fff]+?)\s*/\s*([\u4e00-\u9fff].*)',value)
    if bilingual:return bilingual[2] if language=='CN' else bilingual[1].strip()
    if language!='CN':
        return value
    if value in TEXT:
        return TEXT[value]
    value=value.replace(' magnitude (solver units)',' 幅值（求解器单位）').replace(' (solver units)','（求解器单位）')
    # Prefixes retain numbers, units and paths while translating the prose.
    for en,cn in sorted(TEXT.items(),key=lambda item:-len(item[0])):
        if (en.endswith((': ',':','：')) or en.rstrip().endswith(':**')) and value.startswith(en):
            return cn+translate(value[len(en):],language)
    return value


def present(value,t):
    """Localized read-only views; never modify a solver or export artifact."""
    lang=t('EN','CN')
    if hasattr(value,'columns') and hasattr(value,'map'):
        return value.rename(columns=lambda column:translate(column,lang)).map(lambda item:present(item,t))
    if isinstance(value,dict):
        return {translate(k,lang):present(v,t) for k,v in value.items()}
    if isinstance(value,(list,tuple)):
        return [present(v,t) for v in value]
    if isinstance(value,str):
        return translate(value,lang)
    return value


def error_text(error,t):
    value=str(error)
    if t('EN','CN')!='CN':return value
    localized=translate(value,'CN')
    if localized!=value or re.search('[\u4e00-\u9fff]',value):return localized
    match=re.fullmatch(r'(.+) is outside the trained domain',value)
    if match:return translate(match[1],'CN')+'超出训练范围。'
    match=re.fullmatch(r'(.+) must be (?:in|between) (.+)',value)
    if match:return translate(match[1],'CN')+'必须在 '+match[2]+' 范围内。'
    if isinstance(error,(OSError,FileNotFoundError)):
        return '无法读取或写入所需文件，请检查文件路径、格式与目录权限。'
    return '输入或计算未通过检查，请核对参数范围、文件格式及模型兼容性。'


def progress_text(value,t):
    value=str(value)
    if t('EN','CN')!='CN':return value
    match=re.fullmatch(r'(train|validation|test) device (\d+/\d+)',value)
    if match:return translate(match[1],'CN')+'器件 '+match[2]
    match=re.fullmatch(r'Experiment (\d+): independent simulator solve',value)
    if match:return '实验 '+match[1]+'：独立原生求解'
    if value.startswith('Model accepted:'):
        return '模型'+('已接受' if value.startswith('Model accepted: True') else '未通过验证')+'；验证误差已记录。'
    translated=translate(value,'CN')
    if translated==value and re.search(r'[A-Za-z]{3,} [A-Za-z]{3,}',value):
        return '计算进度已更新，请检查结果与验证状态。'
    return translated


def configure_matplotlib():
    """Use an installed CJK-capable font for plot labels in either language."""
    from matplotlib import font_manager,rcParams
    installed={font.name for font in font_manager.fontManager.ttflist}
    for name in ['Noto Sans CJK SC','Microsoft YaHei','SimHei','SimSun']:
        if name in installed:
            rcParams['font.family']=[name,'DejaVu Sans']
            break
    rcParams['axes.unicode_minus']=False


def language_choice(kind,label,options,*,key,t,_sidebar=False,**settings):
    """Remount translated browser controls while retaining their canonical values."""
    import streamlit as st
    from contextlib import nullcontext
    options=list(options)
    if kind=='multiselect':
        initial=settings.pop('default',[])
        current=[value for value in st.session_state.get(key,initial) if value in options]
    else:
        index=settings.pop('index',0)
        initial=options[index] if options and index is not None else None
        current=st.session_state.get(key,initial)
        if current not in options:current=initial
    st.session_state[key]=current
    widget=key+'__'+t('EN','CN')
    st.session_state[widget]=current
    def remember():
        st.session_state[key]=st.session_state[widget]
    with st.sidebar if _sidebar else nullcontext():
        return getattr(st,kind)(label,options,key=widget,on_change=remember,**settings)
