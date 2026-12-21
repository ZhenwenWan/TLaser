"""Private-source public brochures: retained TLaser3D and PDetector-style TLaser1D."""
from pathlib import Path
import html,json,re
from shutil import copyfile,copytree

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(__file__).parent
SITE=OUT/'site'
APP=SITE/'Projects/TLaser1D'
ASSETS=APP/'assets'
ASSETS.mkdir(parents=True,exist_ok=True)
copytree(OUT/'static',SITE,dirs_exist_ok=True)
evidence=json.loads((ROOT/'tlaser1d/results/acceptance.json').read_text(encoding='utf-8'))
assert evidence['passed']
v=evidence['details']['validation']['worst']
test=evidence['details']['independent_test']['worst']
copyfile(OUT/'tlaser1d.css',APP/'tlaser1d.css')
copyfile(ROOT/'tlaser1d/results/example/overview.png',ASSETS/'overview.png')
public={'model':'Five-layer effective homojunction laser','domain':{'internal_loss_m1':[900,1100]},
    'split':{'train':9,'validation':4,'independent_test':4},'validation':v,'independent_test':test,
    'calibration_loss_error_m1':evidence['details']['calibration_internal_loss_error_m1'],
    'best_inverse_score':evidence['details']['best_inverse_verified_score'],
    'scope':'Numerical prototype; no measured-device validation. Relative denominator floors: 1e-9 A and 1e-8 W.'}
(ASSETS/'validation.json').write_text(json.dumps(public,indent=2),encoding='utf-8')


def shell(title,body,cn=False,prefix=''):
    return '<!doctype html><html lang="'+('zh-CN' if cn else 'en')+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+title+'</title><link rel="stylesheet" href="'+prefix+'styles.css"><link rel="stylesheet" href="'+('tlaser1d.css' if prefix else 'Projects/TLaser1D/tlaser1d.css')+'"></head><body><main class="pd-wrap">'+body+'</main></body></html>'


for cn in (False,True):
    s='_CN' if cn else ''
    T=lambda en,zh:zh if cn else en
    access_text=T('To request application access or an installation package, contact the project author at aw4wzw@gmail.com. After receiving the application, open its folder and follow the launch instructions below. Keep the terminal open while using the app; Ctrl+C stops it.',
        '如需申请应用访问权限或获取安装包，请通过 aw4wzw@gmail.com 联系项目作者。收到应用后，打开应用文件夹并按下方启动说明运行。使用期间保持终端开启，按 Ctrl+C 停止服务。')
    access=html.escape(access_text).replace('aw4wzw@gmail.com','<a href="mailto:aw4wzw@gmail.com">aw4wzw@gmail.com</a>')
    top='<div class="pd-top"><a href="../../TLaser'+s+'.html">← TLaser</a><span><a href="../../TLaser3D'+s+'.html">TLaser3D</a> · <a href="index'+('' if cn else '_CN')+'.html">'+T('中文版','English')+'</a></span></div>'
    hero='<header class="pd-hero"><div class="pd-kicker">'+T('Five-layer semiconductor laser','五层半导体激光器')+'</div><h1>TLaser1D</h1><p class="pd-subtitle">'+T('A closed-loop workspace for laser simulation, learning, calibration and inverse design.','连接激光器仿真、学习、标定与逆向设计的闭环工作区。')+'</p><p class="pd-lead">'+T('A compact five-layer physical model connects a native simulator, a guarded physics-informed surrogate, parameter calibration and iterative-experiment based design.','紧凑的五层物理模型连接原生模拟器、经过验证的物理信息代理模型、参数标定和基于迭代实验的设计。')+'</p><div class="pd-actions"><a class="pd-btn" href="#user-guide">'+T('User guide','用户指南')+'</a><a class="pd-btn secondary" href="#implementation">'+T('Validation evidence','验证证据')+'</a></div></header>'
    nav='<nav class="pd-nav">'+''.join('<a href="#'+key+'">'+label+'</a>' for key,label in [('introduction',T('Introduction','简介')),('features',T('Features','功能')),('methodology',T('Methodology','方法')),('implementation',T('Implementation & validation','实现与验证')),('user-guide',T('User guide','用户指南'))])+'</nav>'
    intro='<section class="pd-section" id="introduction"><h2>'+T('Introduction','简介')+'</h2><p>'+T('TLaser1D features a four-workspace design. The five regions are n-cladding, n-waveguide, active layer, p-waveguide and p-cladding. Each layer has independent thickness, donor/acceptor density, refractive index and thermal conductivity.','TLaser1D 采用四工作区设计。五层依次为 n 型包层、n 侧波导、有源层、p 侧波导与 p 型包层。各层的厚度、施主/受主掺杂、折射率和热导率独立设置。')+'</p></section>'
    features=[(T('Simulator','模拟器'),T('Edit layer, cavity, transport, thermal and voltage-sweep inputs. Inspect LIV, efficiency and bias-selectable depth profiles with layer shading, then export results.','编辑分层、谐振腔、输运、热学及电压扫描输入。查看 LIV、效率及带分层背景的可选偏压深度剖面，并导出结果。')),
        (T('PINN surrogate','PINN 代理模型'),T('Configure learning bounds, device splits and training controls. Use the separate verification view to compare learned responses and fields with fresh native solves, including RMS and maximum errors.','配置学习范围、器件划分及训练控件。在独立验证视图中，将已学习响应与物理场对照新的原生求解，查看 RMS 与最大误差。')),
        (T('Calibrator','参数标定'),T('Edit LIV data, positive uncertainties, initial estimates and fit bounds. Review initial/fitted response overlays, native rechecks, residuals and local uncertainty before applying accepted estimates.','编辑 LIV 数据、正值不确定度、初始估计与拟合范围。应用已接受估计前，检查初始/拟合响应叠加、原生复核、残差及局部不确定度。')),
        (T('Inverse designer','逆向设计'),T('Edit target responses and campaign controls. Track predicted and independently verified scores, accepted model updates, best parameters and native responses through iterative experiments.','编辑目标响应与实验任务控件。通过迭代实验跟踪预测与独立复核得分、已接受模型更新、最佳参数及原生响应。'))]
    cards='<section class="pd-section" id="features"><h2>'+T('Features','功能')+'</h2><div class="pd-grid">'+''.join('<article class="pd-card"><h3>'+a+'</h3><p>'+b+'</p></article>' for a,b in features)+'</div></section>'
    method='<section class="pd-section" id="methodology"><h2>'+T('Methodology','方法')+'</h2><p>'+T('Finite-volume Poisson and Scharfetter–Gummel electron/hole transport couple to steady layer-dependent heat conduction. A transverse TE0 eigenmode supplies confinement and a positive cavity photon unknown joins the damped sparse Newton solve. Voltage continuation subdivides failed steps; nonconverged fields are not experimental truth.','有限体积泊松与 Scharfetter–Gummel 电子/空穴输运耦合分层稳态热传导。横向 TE0 本征模提供光限制因子，正值腔光子未知量加入阻尼稀疏牛顿求解。电压延续对失败步细分，不将未收敛场作为实验真值。')+'</p><pre class="pd-code"><code>Poisson + electron/hole continuity + lattice heat\n      ↕ active SRH / radiative / Auger / stimulated rates\nTransverse TE0 mode ↔ cavity photon balance\n      ↓ whole-device data\nPINN → calibration → simulator experiments → gated update</code></pre><p>'+T('The discrete physics-informed neural decoder learns reduced fields and LIV. The accepted bundle is evaluated with equivalent NumPy dense/tanh operations; PyTorch remains the training engine. Numerical equality is checked against the trained model.','离散物理约束神经解码器学习降阶场与 LIV。已接受模型通过等价的 NumPy 全连接/tanh 运算预测，PyTorch 仍用于训练，并通过数值等价性检查。')+'</p></section>'
    rows=[(T('Whole-device split','完整器件划分'),'9 / 4 / 4 '+T('train / validation / independent test','训练 / 验证 / 独立测试')),
        (T('Validation worst current RMS / max','验证集最差电流 RMS / 最大误差'),f'{100*v["current_rms"]:.5f}% / {100*v["current_max"]:.5f}%'),
        (T('Validation worst power RMS / max','验证集最差功率 RMS / 最大误差'),f'{100*v["power_rms"]:.5f}% / {100*v["power_max"]:.5f}%'),
        (T('Independent test current / power RMS','独立测试电流 / 功率 RMS'),f'{100*test["current_rms"]:.5f}% / {100*test["power_rms"]:.5f}%'),
        (T('Synthetic calibration','合成标定'),'1040 → 1039.9924 m⁻¹'),
        (T('Inverse design','逆向设计'),'3 '+T('independent experiments; best score','次独立实验；最佳分数')+f' {100*public["best_inverse_score"]:.5f}%')]
    validation='<section class="pd-section" id="implementation"><h2>'+T('Implementation and validation','实现与验证')+'</h2><div class="pd-table-wrap"><table class="pd-table"><thead><tr><th>'+T('Validation item','验证项')+'</th><th>'+T('Delivered evidence','交付证据')+'</th></tr></thead><tbody>'+''.join('<tr><td>'+a+'</td><td>'+b+'</td></tr>' for a,b in rows)+'</tbody></table></div><figure class="pd-figure"><img src="assets/overview.png" alt="TLaser1D LIV, five-layer thermal profiles and TE0 optical mode" loading="lazy"><figcaption>'+T('Illustrative effective-homojunction baseline. Numerical agreement is with this reduced simulator, not measured devices.','等效同质结基线示例。数值一致性针对该简化模拟器，并非实测器件精度。')+'</figcaption></figure><div class="pd-note scope">'+T('The delivered surrogate varies only internal optical loss from 900 to 1100 m⁻¹; every other input and voltage point is fixed. Error denominator floors are 1e-9 A and 1e-8 W. A wider trial failed the near-threshold power gate and was rejected.','内置代理模型仅改变 900–1100 m⁻¹ 的内部光损耗，其余输入与电压点固定。误差分母下限为 1e-9 A 和 1e-8 W。更宽范围试验未通过阈值附近的功率门限，已被拒绝。')+'</div><p>'+T('Layers share a common effective direct-gap carrier material. Heterojunction band offsets, quantum wells, degeneracy, longitudinal spatial hole burning and transient behavior are outside the model. Neural fields are approximations, not Newton-converged simulator fields. Local sensitivity does not prove global uniqueness, and bounded search does not prove global optimality. Reused feedback holdouts introduce selection bias.','各层共享统一的等效直接带隙载流子材料。未包含异质结带阶、量子阱、简并、纵向空间烧孔及瞬态行为。神经场为近似结果，不等同于牛顿收敛场。局部敏感度不证明全局唯一性，有限搜索不保证全局最优；反馈重复使用留出集存在选择偏差。')+'</p><p><a href="assets/validation.json">'+T('Download numerical validation summary','下载数值验证摘要')+'</a></p></section>'
    guide='<section class="pd-section" id="user-guide"><h2>'+T('User guide','用户指南')+'</h2><h3>'+T('Application access','应用访问')+'</h3><p>'+access+'</p><pre class="pd-code"><code>.\\run_tlaser1d.ps1\n# http://127.0.0.1:8502\n# TLaser3D in another terminal:\n.\\run_tlaser3d.ps1\n# http://127.0.0.1:8501</code></pre><div class="pd-grid pd-steps">'+''.join('<article class="pd-card"><h3 class="pd-step">'+a+'</h3><p>'+b+'</p></article>' for a,b in features)+'</div><p>'+T('Normal startup uses the local installation and does not fetch updates or load the training framework. Use -Update only when you explicitly want an authenticated update. Positive forward bias is on the p contact. Measurements use total front + rear optical power. CSV columns are voltage_V,current_A,optical_power_W,sigma_current_A,sigma_power_W; both uncertainties must be positive.','正常启动使用本地安装，不拉取更新或加载训练框架。仅在需要经过认证的更新时使用 -Update。正向偏置施加于 p 端，测量使用前后端面总光功率。CSV 列为 voltage_V,current_A,optical_power_W,sigma_current_A,sigma_power_W，两项不确定度必须为正。')+'</p><div class="pd-actions"><a class="pd-btn secondary" href="User_Guide_EN.md" download>English user guide</a><a class="pd-btn secondary" href="User_Guide_CN.md" download>中文用户指南</a></div></section>'
    footer='<footer class="pd-footer"><span>'+T('TLaser1D · Local scientific prototype','TLaser1D · 本地科研原型')+'</span><span><a href="../../TLaser3D'+s+'.html">TLaser3D</a> · <a href="../../TLaser'+s+'.html">TLaser</a></span></footer>'
    (APP/f'index{s}.html').write_text(shell('TLaser1D · '+T('Five-layer laser design','五层激光器设计'),top+hero+nav+intro+cards+method+validation+guide+footer,cn,'../../'),encoding='utf-8')
    md='# TLaser1D\n\n'+access_text.replace('aw4wzw@gmail.com','<aw4wzw@gmail.com>')+'\n\n'+T('## Launch','## 启动')+'\n\n```powershell\n.\\run_tlaser1d.ps1\n# http://127.0.0.1:8502\n```\n\n'+'\n\n'.join('### '+a+'\n\n'+b for a,b in features)+'\n\n'+public['scope']+'\n'
    (APP/('User_Guide_CN.md' if cn else 'User_Guide_EN.md')).write_text(md,encoding='utf-8')
    (SITE/f'TLaser1D{s}.html').write_text('<!doctype html><html lang="'+('zh-CN' if cn else 'en')+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="0;url=Projects/TLaser1D/index'+s+'.html"><title>TLaser1D</title></head><body><a href="Projects/TLaser1D/index'+s+'.html">TLaser1D</a></body></html>',encoding='utf-8')
    copyfile(OUT/f'templates/TLaser3D{s}.html',SITE/f'TLaser3D{s}.html')
    guide3='<div class="pd-top"><a href="TLaser3D'+s+'.html">← TLaser3D</a></div><section class="pd-section"><h1>TLaser3D</h1><p>'+access+'</p><pre class="pd-code"><code>.\\run_tlaser3d.ps1\n# http://127.0.0.1:8501</code></pre><p>'+T('The existing Geometry, Mesh, Simulator, PINN, Prediction and Calibration workspaces remain available. Spatial field jobs require the compatible external Lasers/Elmer/Gmsh environment. The 3D assembly is a geometry reference; the connected physics couples longitudinal 1D and transverse 2D. Keep the terminal open; Ctrl+C stops the server.','保留原有几何、网格、模拟器、PINN、预测和标定工作区。空间场作业需要兼容的外部 Lasers/Elmer/Gmsh 环境。三维装配用于几何参考，物理模型耦合纵向一维与横向二维。保持终端运行，Ctrl+C 停止服务。')+'</p></section>'
    (SITE/f'TLaser3D_User_Guide{s}.html').write_text(shell('TLaser3D · User guide',guide3,cn),encoding='utf-8')
    family='<div class="pd-top"><a href="index.html">← '+T('All projects','项目首页')+'</a><a href="TLaser'+('' if cn else '_CN')+'.html">'+T('中文版','English')+'</a></div><header class="pd-hero"><div class="pd-kicker">'+T('Semiconductor laser modeling','半导体激光器建模')+'</div><h1>TLaser</h1><p class="pd-subtitle">TLaser3D + TLaser1D</p><p class="pd-lead">'+T('Two independent applications: a quasi-3D (coupled 1D–2D) modeling and a compact five-layer 1D laser workspace.','两个独立应用：准三维（一维—二维耦合）建模与紧凑的五层一维激光器工作区。')+'</p></header><section class="pd-section"><div class="pd-grid">'+''.join('<article class="pd-card"><h2>'+app+'</h2><p>'+desc+'</p><a class="pd-btn" href="'+app+s+'.html">'+T('Application overview','应用介绍')+'</a></article>' for app,desc in [('TLaser3D',T('Coupled longitudinal and transverse laser modeling, engineering diagrams, demonstrations and device calibration.','纵向与横向耦合激光器建模、工程映射图、演示及器件标定。')),('TLaser1D',T('Five-layer semiconductor transport, optical and thermal coupling, four design workspaces and numerical validation.','五层半导体输运、光热耦合、四个设计工作区及数值验证。'))])+'</div></section>'
    family+='<section class="pd-section" id="application-access"><h2>'+T('Application access','应用访问')+'</h2><p>'+access+'</p><pre class="pd-code"><code>.\\run_tlaser3d.ps1\n# http://127.0.0.1:8501\n\n.\\run_tlaser1d.ps1\n# http://127.0.0.1:8502</code></pre></section>'
    (SITE/f'TLaser{s}.html').write_text(shell('TLaser · TLaser3D & TLaser1D',family,cn),encoding='utf-8')

for path in SITE.rglob('*'):
    if path.suffix in ('.html','.md','.json'):
        text=path.read_text(encoding='utf-8')
        assert not re.search(r'github\.com/|git\s+clone',text,re.I),path
print('Built retained TLaser3D pages and PDetector-style TLaser1D, without repository or clone links.')
