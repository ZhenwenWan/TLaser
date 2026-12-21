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


def html_report(result):
    rows = "".join("<tr>"+"".join(f"<td>{p[k]:.6g}</td>" for k in
        ["voltage_V","current_A","optical_power_W","peak_temperature_K"])+"</tr>" for p in result["points"])
    payload = html.escape(json.dumps(result, indent=2, allow_nan=False))
    return f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>TLaser1D simulation report</title><style>body{{font:16px system-ui;max-width:1000px;margin:3rem auto;padding:1rem;color:#172a45}}td,th{{padding:.6rem;border-bottom:1px solid #ccc;text-align:right}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}</style>
<h1>TLaser1D · simulation report</h1><p>{html.escape(result['scope'])}</p>
<p>Engine: {html.escape(result['engine'])}. Approximate neural fields are not Newton-converged simulator fields.</p>
<p>Effective homojunction; no heterojunction band offsets, quantum wells, longitudinal hole burning or measured-device validation.</p>
<table><tr><th>Voltage (V)</th><th>Current (A)</th><th>Total optical power (W)</th><th>Peak temperature (K)</th></tr>{rows}</table>
<details><summary>Full configuration, fields and diagnostics</summary><pre>{payload}</pre></details></html>'''
