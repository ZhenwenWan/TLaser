"""Standalone scientific figures from accepted simulator fields."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def overview(result,output,language='EN'):
    from ui_language import configure_matplotlib
    configure_matplotlib()
    t=lambda en,cn:cn if language=='CN' else en
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    points=result["points"]
    v=np.array([p["voltage_V"] for p in points])
    i=np.array([p["current_A"] for p in points])*1e3
    p=np.array([p["optical_power_W"] for p in points])*1e3
    fig,axes=plt.subplots(2,2,figsize=(11,7),layout="constrained")
    ax=axes[0,0]
    ax.plot(i,p,"o-",color="#087f8c",label=t("Total output","总输出"))
    ax.set(xlabel=t("Terminal current (mA)","端电流 (mA)"),ylabel=t("Optical power (mW)","光功率 (mW)"),title=t("L–I characteristic","L–I 特性"))
    ax.grid(alpha=.2)
    ax=axes[0,1]
    ax.plot(v,i,"o-",color="#375fa0")
    ax.set(xlabel=t("Forward bias (V)","正向偏压 (V)"),ylabel=t("Terminal current (mA)","端电流 (mA)"),title=t("I–V characteristic","I–V 特性"))
    ax.grid(alpha=.2)
    for profile in result["profiles"][-3:]:
        z=np.array(profile["x_m"])*1e6
        axes[1,0].plot(z,profile["temperature_K"],label=f"{profile['voltage_V']:g} V")
    axes[1,0].set(xlabel=t("Depth (µm)","深度 (µm)"),ylabel=t("Temperature (K)","温度 (K)"),title=t("Five-layer thermal profiles","五层温度剖面"))
    axes[1,0].legend()
    axes[1,0].grid(alpha=.2)
    mode=result["mode"]
    z=np.array(mode["x_m"])*1e6
    intensity=np.array(mode["intensity_m1"])/1e6
    ax=axes[1,1]
    ax.plot(z,intensity,color="#087f8c")
    ends=np.cumsum([layer["thickness_um"] for layer in result["config"]["layers"]])
    ax.axvspan(ends[1],ends[2],color="#64d5b5",alpha=.35,label=t("Active layer","有源层"))
    for end in ends[:-1]:
        ax.axvline(end,color="#aab7c8",linewidth=.7)
    ax.set(xlabel=t("Depth (µm)","深度 (µm)"),ylabel=t("Normalized intensity (µm⁻¹)","归一化强度 (µm⁻¹)"),
        title=t('TE0 mode · confinement','TE0 模 · 光限制因子')+f" {mode['confinement']:.3f}")
    ax.legend()
    fig.suptitle(t("TLaser1D · illustrative five-layer effective homojunction","TLaser1D · 五层等效同质结示例"),fontsize=15)
    for ext in ("png","svg"):
        path=output/f"overview.{ext}"
        fig.savefig(path,dpi=180)
        if ext=="svg":
            path.write_text("\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines())+"\n",encoding="utf-8")
    plt.close(fig)
    return output/"overview.png"
