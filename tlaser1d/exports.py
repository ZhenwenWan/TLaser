"""Portable JSON/CSV and self-contained HTML reports; no executable serialization."""
import csv
import html
import io
import json


def curve_csv(result):
    fields = ["voltage_V", "current_A", "front_power_W", "rear_power_W", "optical_power_W", "peak_temperature_K", "status"]
    out = io.StringIO()
    writer = csv.DictWriter(out, fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(result["points"])
    return out.getvalue()


def profile_csv(profile):
    fields = ["x_m", "potential_V", "electron_m3", "hole_m3", "temperature_K", "donors_m3", "acceptors_m3"]
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(fields)
    writer.writerows(zip(*(profile[key] for key in fields)))
    return out.getvalue()


def html_report(result,language="EN"):
    t=lambda en,cn:cn if language=="CN" else en
    scope=result['scope'] if language!="CN" else ("五层耦合场与 LIV 的离散物理约束神经近似。" if result['engine']=="PINN" else "五层等效同质结激光器的原生耦合场与 LIV 仿真。")
    rows = "".join("<tr>"+"".join(f"<td>{p[k]:.6g}</td>" for k in
        ["voltage_V","current_A","optical_power_W","peak_temperature_K"])+"</tr>" for p in result["points"])
    payload = html.escape(json.dumps(result, indent=2, allow_nan=False))
    return f'''<!doctype html><html lang="{t('en','zh-CN')}"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TLaser1D {t('simulation report','仿真报告')}</title><style>body{{font:16px system-ui;max-width:1000px;margin:3rem auto;padding:1rem;color:#172a45}}td,th{{padding:.6rem;border-bottom:1px solid #ccc;text-align:right}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}</style>
<h1>TLaser1D · {t('simulation report','仿真报告')}</h1><p>{html.escape(scope)}</p>
<p>{t('Engine','引擎')}: {html.escape(result['engine'] if language!='CN' or result['engine']=='PINN' else '原生模拟器')}. {t('Approximate neural fields are not Newton-converged simulator fields.','近似神经场不等同于牛顿收敛的模拟器场。')}</p>
<p>{t('Effective homojunction; no heterojunction band offsets, quantum wells, longitudinal hole burning or measured-device validation.','等效同质结模型，未包含异质结带阶、量子阱、纵向空间烧孔，尚无实测器件验证。')}</p>
<table><tr><th>{t('Voltage (V)','电压 (V)')}</th><th>{t('Current (A)','电流 (A)')}</th><th>{t('Total optical power (W)','总光功率 (W)')}</th><th>{t('Peak temperature (K)','最高温度 (K)')}</th></tr>{rows}</table>
<details><summary>{t('Full configuration, fields and diagnostics','完整配置、物理场与诊断')}</summary><pre>{payload}</pre></details></html>'''
