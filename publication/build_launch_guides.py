"""Build bilingual source-install manuals in Markdown and PDF."""
from pathlib import Path
import os
from download_guides import sections as download_sections
from html import escape
import re
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.lib.enums import TA_LEFT
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'publication/static'
OUT.mkdir(exist_ok=True)
pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
chinese_font='STSong-Light'
for candidate in (Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts/msyh.ttc',
                  Path('/usr/share/fonts/truetype/wqy/wqy-microhei.ttc')):
    if candidate.is_file():
        try:
            pdfmetrics.registerFont(TTFont('TLaserChinese',str(candidate),subfontIndex=0))
            chinese_font='TLaserChinese'
            break
        except Exception:
            continue
for cn in (False,True):
    T=lambda en,zh:zh if cn else en
    name='TLaser_User_Manual'+('_CN' if cn else '')
    title=T('TLaser3D - Application guide','TLaser3D - 应用指南')
    sections=download_sections(cn,workspace='TLaser3D')+[
      (T('Device workflow','器件工作流'),T('Geometry: edit dimensions and save or load a complete case. Mesh: inspect reference geometry and configure meshing. Simulator: configure physical field jobs or run an L-I-V sweep. PINN: generate data, train, inspect gates and activate accepted models. Prediction: inspect power, efficiency and profiles. Calibration: upload compatible measurements or use a labeled synthetic demo; review and apply accepted fits. Changed cases mark old results as stale.','几何：编辑尺寸并保存或加载完整配置。网格：检查参考几何并配置网格。模拟器：配置物理场任务或运行 L-I-V 扫描。PINN：生成数据、训练、查看门限并启用已接受模型。预测：查看功率、效率及剖面。标定：上传兼容测量或使用明确标记的合成演示，审查并应用已接受拟合。配置变化会将旧结果标为过期。')),
      (T('Model scope','模型范围'),T('TLaser3D couples longitudinal 1D and transverse 2D modeling. Its 3D assembly is a geometry reference. External spatial field jobs require a compatible Lasers/Elmer/Gmsh environment. Synthetic agreement does not establish measured-device accuracy. TLaser1D runs separately with run_tlaser1d.ps1 at port 8502.','TLaser3D 耦合纵向一维与横向二维模型，三维装配用于几何参考。外部空间场任务需要兼容的 Lasers/Elmer/Gmsh 环境。合成数据一致性不代表实测器件精度。TLaser1D 使用 run_tlaser1d.ps1 独立运行于 8502 端口。')),
      (T('Full project documentation','完整项目说明'),'https://zhenwenwan.github.io/Pages/TLaser3D'+('_CN' if cn else '')+'.html')]
    md='# '+title+'\n\n'+'\n\n'.join('## '+h+'\n\n'+p for h,p in sections)+'\n'
    (OUT/(name+'.md')).write_text(md,encoding='utf-8')
    font=chinese_font if cn else 'Helvetica'
    body=ParagraphStyle('Body',fontName=font,fontSize=10,leading=14,textColor=colors.HexColor('#243b53'),spaceAfter=9,wordWrap='CJK' if cn else None)
    head=ParagraphStyle('Head',parent=body,fontSize=13,leading=18,textColor=colors.HexColor('#106e64'),spaceBefore=7,spaceAfter=5,keepWithNext=True)
    main=ParagraphStyle('Title',parent=body,fontSize=23,leading=30,spaceAfter=20)
    flow=[Paragraph(title,main)]
    for h,p in sections:
        text=escape(p)
        text=text.replace('python3.12 -m venv .venv','python3.12&nbsp;-m&nbsp;venv&nbsp;.venv')
        text=re.sub(r'https?://[^\s<>\u3000-\u9fff，。；！？]+',lambda m:'<link href="'+m[0].rstrip('.,')+'">'+m[0].rstrip('.,')+'</link>'+m[0][len(m[0].rstrip('.,')):],text)
        flow += [Paragraph(h,head),Paragraph(text,body)]
    pdf=OUT/(name+'.pdf')
    SimpleDocTemplate(str(pdf),pagesize=(595,842),leftMargin=48,rightMargin=48,topMargin=42,bottomMargin=42,title=title,author='TLaser').build(flow)
    extracted='\n'.join(p.extract_text() for p in PdfReader(pdf).pages)
    assert 'github.com/ZhenwenWan/TLaser' in extracted
    links=[a.get_object().get('/A',{}).get('/URI','') for page in PdfReader(pdf).pages for a in page.get('/Annots',[])]
    assert 'https://github.com/ZhenwenWan/TLaser' in links
    assert all(url.isascii() for url in links)
    print(name,len(PdfReader(pdf).pages),'page(s), public source guidance present')
