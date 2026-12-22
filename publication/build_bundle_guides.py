"""Write matching user-facing guides into application bundles and the Pages checkout."""
import argparse
from pathlib import Path
from download_guides import markdown


def pdetector(cn):
    T=lambda en,zh:zh if cn else en
    workflows=[
      (T('Simulator','仿真器'),T('Edit the five-layer thicknesses, doping, illumination, thermal conditions, mesh and reverse-bias sweep. Run simulator, then inspect I–V, convergence and bias-selectable depth fields. Save/export inputs and download full numerical results. Nonconverged points cannot be used as experimental truth.','编辑五层厚度、掺杂、光照、热条件、网格与反向偏压扫描。运行仿真后，检查 I–V、收敛状态与可切换偏压的深度场。保存或导出输入，并下载完整数值结果。未收敛点不能作为实验真值。')),
      (T('PINN surrogate','PINN 代理模型'),T('Select feature bounds and whole-device data splits. Generate or select data, set training controls and train. Review held-out curves, errors and loss plots. Verify current case runs fresh native physics. Import/export numeric model.zip files. Every held-out curve must pass 2% RMS and 5% maximum current error. The delivered domain is n-layer thickness 1.1–1.3 μm and ionization scale 0.9–1.1; other inputs and biases remain fixed.','选择特征范围与完整器件数据划分。生成或选择数据，设置训练控件并训练。检查留出曲线、误差与损失图。核验当前配置时会执行新的原生物理求解。支持导入/导出数值 model.zip。每条留出曲线须通过 2% RMS 与 5% 最大电流误差门限。内置模型范围为 n 层厚度 1.1–1.3 μm、电离缩放 0.9–1.1，其余输入与偏压固定。')),
      (T('Calibrator','参数标定'),T('Load example measurements, JSON or CSV. CSV columns are voltage_V,current_A,sigma_A; current and positive uncertainty are in amperes. Provide known device conditions, select unknowns, bounds and initial estimates. Fit with the accepted model, then inspect the native recheck, residuals and local identifiability. Local rank does not establish a globally unique solution.','载入示例测量、JSON 或 CSV。CSV 列为 voltage_V,current_A,sigma_A，电流与正值不确定度均使用安培。提供已知器件条件，选择未知量、边界及初值。用已接受模型拟合后，检查原生复核、残差与局部可辨识性。局部秩不证明解在全局唯一。')),
      (T('Inverse designer','逆向设计'),T('Load a target curve and design bounds. Create/open a campaign, run simulator iterations or ingest a completed experiment. Review target overlays, independently verified error, remaining candidate ranges and accepted/rejected model updates. Campaign checkpoints persist under pdetector/workspace. Reopened unfinished jobs are marked interrupted. Experiments here are independent simulator runs; search envelopes are heuristic and do not prove global optimality.','载入目标曲线与设计边界。创建或打开设计任务，运行仿真迭代，或导入已完成实验。查看目标叠加、独立核验误差、剩余候选范围与模型更新的接受/拒绝记录。检查点保存在 pdetector/workspace，重启后的未完成任务会标记为中断。此处实验指独立仿真，搜索包络具有启发性，不证明全局最优。')),
      (T('Model scope','模型范围'),T('Numerical prototype with no established measured-device validation. The native model is a 1D five-layer all-InP local-avalanche model. Heterojunction offsets, tunneling, nonlocal avalanche, transient/Geiger operation and 2D/3D device physics are outside its scope. The eight holdouts also gate adaptive model updates, so separate final test data are needed.','这是尚未建立实测器件验证的数值原型。原生模型为一维五层全 InP 局域雪崩模型，未包含异质结带阶、隧穿、非局域雪崩、瞬态/盖革运行及二维/三维器件物理。八个留出器件也用于自适应模型更新门限，因此最终评估需要独立测试数据。'))]
    return markdown(cn,'PDetector','PDetector')+'\n'+'\n\n'.join('## '+h+'\n\n'+p for h,p in workflows)+'\n'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tlaser',type=Path,required=True)
    parser.add_argument('--pdetector',type=Path)
    parser.add_argument('--pages',type=Path,required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parent
    for cn in (False,True):
        lang='CN' if cn else 'EN'
        one=(root/'site/Projects/TLaser1D'/f'User_Guide_{lang}.md').read_text(encoding='utf-8')
        (args.tlaser/f'TLaser1D_User_Guide_{lang}.md').write_text(one,encoding='utf-8')
        three=(root/'static'/('TLaser_User_Manual'+('_CN' if cn else '')+'.md')).read_text(encoding='utf-8')
        (args.tlaser/f'TLaser3D_User_Guide_{lang}.md').write_text(three,encoding='utf-8')
        if args.pdetector:
            (args.pdetector/f'User_Guide_{lang}.md').write_text(pdetector(cn),encoding='utf-8')
        (args.pages/'Projects/PDetector'/f'User_Guide_{lang}.md').write_text(pdetector(cn),encoding='utf-8')
    for bundle,app in [(args.tlaser,'TLaser')]+([(args.pdetector,'PDetector')] if args.pdetector else []):
        (bundle/'README_FIRST.md').write_text(f'# {app}\n\nWindows x64 · CPython 3.12\n\n1. Install Python 3.12 x64 / 安装 64 位 Python 3.12。\n2. Double-click Install.cmd / 双击 Install.cmd。\n3. Double-click Start_*.cmd / 双击相应 Start_*.cmd。\n\nRead the included English or Chinese User Guide for full instructions.\n请阅读随附的中英文 User Guide 获取完整说明。\n',encoding='utf-8')
