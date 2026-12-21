"""Build bilingual application-access guides for the existing public download URLs."""
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.lib.enums import TA_LEFT
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'publication/static'
OUT.mkdir(exist_ok=True)
pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
for cn in (False,True):
    T=lambda en,zh:zh if cn else en
    name='TLaser_User_Manual'+('_CN' if cn else '')
    title=T('TLaser3D - Application guide','TLaser3D - 应用指南')
    sections=[
      (T('Application access','应用访问'),T('To request TLaser3D or TLaser1D application access or an installation package, contact the project author at aw4wzw@gmail.com. After receiving the application, use the local launch instructions below.','如需申请 TLaser3D 或 TLaser1D 应用访问权限或获取安装包，请通过 aw4wzw@gmail.com 联系项目作者。收到应用后，请按下方本地启动说明运行。')),
      (T('Launch','启动'),T('Run .\\run_tlaser3d.ps1 in PowerShell from the supplied application folder. Open http://127.0.0.1:8501 and keep the terminal open. Ctrl+C stops the server.','在提供的应用文件夹中通过 PowerShell 运行 .\\run_tlaser3d.ps1，打开 http://127.0.0.1:8501，保持终端运行，Ctrl+C 停止服务。')),
      (T('Startup and updates','启动与更新'),T('Normal startup uses local files. Use -CheckOnly to check dependencies and geometry; use -Port 8511 when the default port is occupied. -Update explicitly checks authenticated updates with a 15-second fetch timeout. Training uses PyTorch; bundled prediction uses equivalent numeric inference.','正常启动使用本地文件。-CheckOnly 检查依赖与几何；默认端口占用时可使用 -Port 8511。-Update 显式检查经过认证的更新，拉取超时为 15 秒。训练使用 PyTorch，内置预测使用等价数值推理。')),
      (T('Device workflow','器件工作流'),T('Geometry: edit dimensions and save or load a complete case. Mesh: inspect reference geometry and configure meshing. Simulator: configure physical field jobs or run an L-I-V sweep. PINN: generate data, train, inspect gates and activate accepted models. Prediction: inspect power, efficiency and profiles. Calibration: upload compatible measurements or use a labeled synthetic demo; review and apply accepted fits. Changed cases mark old results as stale.','几何：编辑尺寸并保存或加载完整配置。网格：检查参考几何并配置网格。模拟器：配置物理场任务或运行 L-I-V 扫描。PINN：生成数据、训练、查看门限并启用已接受模型。预测：查看功率、效率及剖面。标定：上传兼容测量或使用明确标记的合成演示，审查并应用已接受拟合。配置变化会将旧结果标为过期。')),
      (T('Model scope','模型范围'),T('TLaser3D couples longitudinal 1D and transverse 2D modeling. Its 3D assembly is a geometry reference. External spatial field jobs require a compatible Lasers/Elmer/Gmsh environment. Synthetic agreement does not establish measured-device accuracy. TLaser1D runs separately with .\\run_tlaser1d.ps1 at port 8502.','TLaser3D 耦合纵向一维与横向二维模型，三维装配用于几何参考。外部空间场任务需要兼容的 Lasers/Elmer/Gmsh 环境。合成数据一致性不代表实测器件精度。TLaser1D 使用 .\\run_tlaser1d.ps1 独立运行于 8502 端口。')),
      (T('Full project documentation','完整项目说明'),'https://zhenwenwan.github.io/Pages/TLaser3D'+('_CN' if cn else '')+'.html')]
    md='# '+title+'\n\n'+'\n\n'.join('## '+h+'\n\n'+p for h,p in sections)+'\n'
    (OUT/(name+'.md')).write_text(md,encoding='utf-8')
    font='STSong-Light' if cn else 'Helvetica'
    body=ParagraphStyle('Body',fontName=font,fontSize=10.5,leading=16,textColor=colors.HexColor('#243b53'),spaceAfter=12,wordWrap='CJK' if cn else None)
    head=ParagraphStyle('Head',parent=body,fontSize=13,leading=18,textColor=colors.HexColor('#106e64'),spaceBefore=8,spaceAfter=6)
    main=ParagraphStyle('Title',parent=body,fontSize=23,leading=30,spaceAfter=20)
    flow=[Paragraph(title,main)]
    for h,p in sections:
        flow += [Paragraph(h,head),Paragraph(p.replace('aw4wzw@gmail.com','<link href="mailto:aw4wzw@gmail.com">aw4wzw@gmail.com</link>'),body)]
    pdf=OUT/(name+'.pdf')
    SimpleDocTemplate(str(pdf),pagesize=(595,842),leftMargin=48,rightMargin=48,topMargin=42,bottomMargin=42,title=title,author='TLaser').build(flow)
    extracted='\n'.join(p.extract_text() for p in PdfReader(pdf).pages)
    assert 'github.com' not in extracted and 'git clone' not in extracted
    print(name,len(PdfReader(pdf).pages),'page(s), privacy check passed')
